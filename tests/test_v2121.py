"""2.12.1 startup, scanner and counted-loop regression tests."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bibo import ast_nodes, bindings, tokens
from bibo.lexer import Lexer, Token, TokenType
from bibo.parser import Parser
from bibo.pybackend import PyBackend, generate_python, py_identifier
from bibo.vm import VM
from tools.fuzz import execute

ROOT = Path(__file__).resolve().parents[1]


class StartupTests(unittest.TestCase):
    def test_default_imports(self):
        self.check_imports("python", ["bibo.tokens", "bibo.bindings", "bibo.vm", "bibo.linter"])

    def test_vm_imports(self):
        self.check_imports("vm", ["bibo.tokens", "bibo.bindings", "bibo.pybackend", "bibo.linter"])

    def check_imports(self, engine, forbidden):
        source = f"""
import sys
from bibo.__main__ import main
before = set(sys.modules)
assert main(['--{engine}', 'tools/benchmarks/startup_empty.bibo']) == 0
assert not (set(sys.modules) - before).intersection({forbidden!r})
"""
        subprocess.run([sys.executable, "-S", "-c", source], cwd=ROOT, check=True, timeout=30)

    def test_vm_directory_snapshot(self):
        with patch("os.getcwd", return_value=str(ROOT)):
            vm = VM()
        self.assertEqual(vm.base_dir, ROOT)
        self.assertEqual(vm.stdlib_dir, ROOT / "bibo" / "lib")
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "example.bibo"
            target.write_text("a = 1", encoding="utf8")
            vm.base_dir = folder
            self.assertEqual(vm.find_module("example", 1, 1), target.resolve())
            vm.stdlib_dir = folder
            self.assertEqual(vm.stdlib_dir, Path(folder))

    def test_compatible_imports(self):
        self.assertIs(tokens.Token, Token)
        self.assertIs(tokens.TokenType, TokenType)
        self.assertIs(bindings.declarations, ast_nodes.declarations)
        self.assertIs(bindings.scope_names, ast_nodes.scope_names)

    def test_custom_builtin_and_isolation(self):
        first = PyBackend()
        second = PyBackend()
        first.builtins["__custom"] = first.builtins["print"]
        ns = first._new_namespace(False)
        self.assertIs(ns[py_identifier("__custom")], first.builtins["print"])
        self.assertNotIn("__custom", second.builtins)
        self.assertIsNot(ns["print"], second.builtins["print"])

    def test_unicode_coordinates(self):
        stream = Lexer(" \tçığ_2 = 1 // ö\n   değer = çığ_2 # done").tokenize()
        words = [(t.value, t.line, t.col) for t in stream if t.type is TokenType.IDENT]
        self.assertEqual(words, [("çığ_2", 1, 3), ("değer", 2, 4), ("çığ_2", 2, 12)])
        self.assertEqual(stream[-1].col, 24)

    def test_comments_and_nested_newlines(self):
        self.assertEqual(execute("x = [1, // x\n 2]\nprint(x) # end", "python"), ("ok", "[1, 2]\n"))
        self.assertEqual(Lexer("# last").tokenize()[0].col, 7)


class CountedLoopTests(unittest.TestCase):
    def compare(self, source, expected, optimized=True):
        code = generate_python(Parser(Lexer(source).tokenize()).parse()).source
        self.assertEqual("__bibo_counted_range(" in code, optimized)
        for engine in ("vm", "python"):
            self.assertEqual(execute(source, engine), ("ok", expected + "\n"))

    def test_bounds_and_final_values(self):
        for op, delta, end in [("<", "+=", 4), ("<=", "+=", 5), (">", "-=", 4), (">=", "-=", 3)]:
            start = 2 if delta == "+=" else 6
            self.compare(f"i = {start}\nwhile i {op} 4 {{ i {delta} 1 }}\nprint(i)", str(end))

    def test_no_iteration(self):
        self.compare("i = 8\nwhile i < 2 { i += 1 }\nprint(i)", "8")

    def test_integer_twin_and_float_fallback(self):
        self.compare("fn f(n) { i = 0\ns = 0\nwhile i < n { s += i\ni += 1 }\nreturn s }\n"
                     "print(f(4), f(4.1), f(0))", "6 10 0")

    def test_large_negative_and_shadowed_range(self):
        self.compare("range = 9\ni = -2\nwhile i <= 0 { i = i + 1 }\nprint(i, range)", "1 9")
        self.compare("i = 99999999999999999999999\nwhile i < 100000000000000000000000 { i += 1 }\nprint(i)",
                     "100000000000000000000000")

    def test_bound_mutation(self):
        self.compare("i = 0\nn = 6\nwhile i < n { n -= 1\ni += 1 }\nprint(i, n)", "3 3", False)

    def test_counter_mutation(self):
        self.compare("i = 0\nwhile i < 5 { i += 1\ni += 1 }\nprint(i)", "6", False)

    def test_early_exit(self):
        self.compare("i = 0\nwhile i < 8 { if i == 2 { break }\ni += 1 }\nprint(i)", "2", False)

    def test_error_keeps_visible_counter(self):
        self.compare("i = 0\ntry { while i < 4 { x = 1 / (i - 2)\ni += 1 } } catch e { print(i) }", "2")
