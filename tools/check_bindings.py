"""Compare Bibo scope collectors before migrating them to shared analysis.

Only parse repository programs. Handwritten fixtures supply an independent
oracle for the names and slot order inside a function.
"""

import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bibo import ast_nodes as ast
from bibo.bindings import analyze, scope_names
from bibo.compiler import Compiler
from bibo.lexer import Lexer
from bibo.linter import _children
from bibo.parser import Parser
from bibo.pybackend import _legacy_scope_names
from bibo.repl import run_repl

# Parameters, function body, expected locals (including parameters).
CASES = [
    ("", "return global_name", ""),
    ("a, b = outer", "return a + b", "a b"),
    ("x", "x = x + 1", "x"),
    ("", "return x\nx = 2", "x"),
    ("", "if false { x = 1 } else { y = 2 }", "x y"),
    ("", "while false { a = 1 }", "a"),
    ("", "for n in [] { k = n }", "n k"),
    ("", "a, b = pair", "a b"),
    ("", "x += 1", "x"),
    ("", "x **= 3", "x"),
    ("", "xs[i] = 1\nxs[i] += 2", ""),
    ("", "fn inc(x) { nested = x\nreturn nested }", "inc"),
    ("", "fn late() { return cell }\ncell = 3", "late cell"),
    ("value", "fn shadow(value) { return value }", "value shadow"),
    ("", "import pkg.utils, math as m", "utils m"),
    ("", "from pkg.utils import a, b as c", "a c"),
    ("", "try { x = 1 } catch e { y = e } finally { z = 1 }", "e x y z"),
    ("e", "try { return e } catch e { return e }", "e"),
    ("", "try { a = 1 } finally { b = a }", "a b"),
    ("", "if flag { x = 1 }\nx = 2\nfn f() { return x }", "x f"),
]


def functions(node):
    if isinstance(node, ast.FunctionDef):
        yield node
    for child in _children(node):
        yield from functions(child)


def check_scope(label, fn, expected=None):
    compiler = Compiler(name=fn.name, params=fn.params)
    compiler._legacy_collect_locals(fn.body)
    vm = compiler.local_names
    python = list(dict.fromkeys([*fn.params, *_legacy_scope_names(fn.body)]))
    shared = list(dict.fromkeys([*fn.params, *scope_names(fn.body)]))
    if shared != vm or vm != python or (expected is not None and vm != expected):
        raise AssertionError(f"{label} {fn.name}@{fn.line}: VM {vm}, Python {python}, shared {shared}, expected {expected}")


def main():
    for index, (params, body, names) in enumerate(CASES, 1):
        source = f"fn probe({params}) {{\n{body}\n}}"
        program = Parser(Lexer(source).tokenize()).parse()
        check_scope(f"case {index}", program.statements[0], names.split())

    # The REPL reuses an engine across statements, unlike script execution.
    output = io.StringIO()
    run_repl(io.StringIO("x = 2\nfn read() { return x }\nx = 9\nprint(read())\n"), output)
    if output.getvalue().partition("bibo> ")[2].replace("bibo> ", "").strip() != "9":
        raise AssertionError(output.getvalue())

    outer = Parser(Lexer("fn a(v) { fn b() { fn c() { return v } } }").tokenize()).parse()
    scopes = list(analyze(outer.statements).walk())
    if scopes[-1].captures != {"v": 2} or "v" not in scopes[1].used:
        raise AssertionError("nested capture did not resolve to the grandparent")

    files = count = 0
    for folder in ("bibo/lib", "examples", "docs/comparisons", "docs/website", "tools/benchmarks"):
        for path in sorted((ROOT / folder).rglob("*.bibo")):
            program = Parser(Lexer(path.read_text(encoding="utf-8-sig")).tokenize()).parse()
            files += 1
            for fn in functions(program):
                check_scope(path.relative_to(ROOT), fn)
                count += 1
    print(f"Bindings passed: {len(CASES)} fixtures, REPL redefinition, {count} functions in {files} files.")


if __name__ == "__main__":
    main()
