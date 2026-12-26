"""Tests for the v0.7 performance work.

The Python backend is the default engine; the bytecode VM stays available with
backend="vm" and ``bibo --vm``. These tests compare both engines on examples,
tricky evaluation order, errors and generated programs, and cover the new
command-line options.
"""

from __future__ import annotations

import io
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bibo import BiboError, run
from bibo.errors import BiboExit
from bibo.pybackend import PyBackend, emit_python

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = PROJECT_ROOT / "examples"
BENCHMARKS_DIR = PROJECT_ROOT / "tools" / "benchmarks"

EXAMPLE_STDIN = {
    "even_or_odd.bibo": "14\n",
    "todo_list.bibo": "buy milk\nlist\ndone\n",
    "guess_number.bibo": "99\n40\n70\n95\n",
}


def run_cli(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(PROJECT_ROOT),
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )


def outcome(
    source: str,
    stdin: str = "",
    argv: list[str] | None = None,
    base_dir=None,
    backend: str = "python",
    echo: bool = False,
):
    """Run a program and return a comparable result tuple for either backend."""
    stdout = io.StringIO()
    try:
        run(
            source,
            stdout=stdout,
            stdin=io.StringIO(stdin),
            argv=argv,
            base_dir=base_dir,
            backend=backend,
            echo=echo,
        )
    except BiboError as error:
        return (
            "error",
            stdout.getvalue(),
            type(error).__name__,
            error.message,
            error.line,
            error.col,
            list(error.trace),
            str(error.filename) if error.filename is not None else None,
        )
    except BiboExit as stop:
        return ("exit", stdout.getvalue(), stop.code)
    return ("ok", stdout.getvalue())


class TestBackendParity(unittest.TestCase):
    def assert_same(self, source: str, stdin: str = "", base_dir=None, echo: bool = False):
        vm = outcome(source, stdin=stdin, base_dir=base_dir, backend="vm", echo=echo)
        fast = outcome(source, stdin=stdin, base_dir=base_dir, backend="python", echo=echo)
        self.assertEqual(vm, fast, msg=f"Backends differ for:\n{source}")
        return fast

    def test_all_examples_match(self):
        for path in sorted(EXAMPLES_DIR.glob("*.bibo")):
            with self.subTest(example=path.name):
                source = path.read_text(encoding="utf-8")
                stdin = EXAMPLE_STDIN.get(path.name, "")
                result = self.assert_same(source, stdin=stdin)
                self.assertEqual(result[0], "ok")

    def test_benchmark_outputs_match(self):
        for name in (
            "fib.bibo",
            "loop.bibo",
            "loop_local.bibo",
            "for_range.bibo",
            "closures.bibo",
            "string_build.bibo",
            "map_ops.bibo",
            "startup_empty.bibo",
        ):
            with self.subTest(benchmark=name):
                source = (BENCHMARKS_DIR / name).read_text(encoding="utf-8")
                result = self.assert_same(source)
                self.assertEqual(result[0], "ok")

    def test_curated_language_features_match(self):
        programs = [
            'print("age: " + 5, 5 + " years", [1] + [2])',
            'print(2.5 * 2, 6 / 2, 7 % 3, 2 ** 10, -5 + 2)',
            'print(1 == true, 0 == false, null == null, "1" == 1)',
            'print(0 < 5, 5 <= 5, 3 > 9, 9 >= 9, "a" < "b")',
            'print(0 < 3 < 8, 0 < 3 > 8, 1 in [1, 2, 3], 4 not in [1, 2])',
            'print(1 / 0)',
            'print(true and 2, false and 1 / 0, 0 or "fallback", 1 or error("no"))',
            'x = 5\nx += 2\nx *= 3\nx -= 1\nx /= 2\nx %= 5\nprint(x)',
            'items = [1, 2]\nitems[0] += 5\nitems[1] *= 3\nprint(items)',
            'a, b = [10, 20]\nprint(a + b)',
            'm = {"a": 1, "b": 2}\nprint(m["a"], m["b"], len(m), m)',
            'print([1, 2, 3, 4][1:3], "abcdef"[:3], "abcdef"[2:])',
            'import math\nprint(math.sqrt(81), math.idiv(7, 2))',
            'fn add(a, b = 10) { return a + b }\nprint(add(5), add(1, 2))',
            'fn make(n) {\n    fn inner(x) { return x + n }\n    return inner\n}\nf = make(5)\nprint(f(3))',
            'fn f(n) {\n    if n <= 1 { return 1 }\n    return n * f(n - 1)\n}\nprint(f(10))',
            'try {\n    print(1 / 0)\n} catch err {\n    print("caught", err)\n}',
            'fn outer() {\n    try {\n        return 1\n    } catch e {\n        return 2\n    }\n}\nprint(outer())',
            'for i in range(3) { print(i) }\nfor i in range(0) { print("never") }',
            'text = ""\nfor i in range(500) { text = text + "x" }\nprint(len(text))',
            'a = "x"\na = a + 5\nprint(a)',
            'try { x = true + 1 } catch e { print(e) }',
            'try { print(missing) } catch e { print(e) }',
            'fn f() {\n    try {\n        return x\n    } catch e {\n        return e\n    }\n    x = 1\n}\nprint(f())',
            'print("a\\nb", "tab\\there")',
            'total = 0\nfor n in [1, 2, 3, 4] { total += n }\nprint(total)',
            'i = 0\nwhile true {\n    i += 1\n    if i == 3 { break }\n}\nprint(i)',
            'for i in range(6) {\n    if i == 2 { continue }\n    if i == 5 { break }\n    print(i)\n}',
            'print(type(1), type(1.5), type("a"), type(true), type(null), type([]), type({}))',
            'fn f() {}\nprint(f(), f(1, 2))',
        ]
        for source in programs:
            with self.subTest(source=source):
                self.assert_same(source)

    def test_error_parity(self):
        programs = [
            'print(missing)',
            'totl = 1\nprint(total)',
            'total = 1\nprint(totl)',
            'pritn(1)',
            'x = 1\nx(2)',
            'print("a" - "b")',
            'print(1 < "a")',
            'fn f(a) { return a }\nf()',
            'fn f(a) { return a }\nf(1, 2, 3)',
            'fn f(a, b = 2) { return a + b }\nf()',
            'fn f() { return x }\nf()',
            'fn f() { print(x)\nx = 1 }\nf()',
            'items = [1]\nprint(items[5])',
            'items = [1]\nitems[1.5] = 2',
            'm = {"a": 1}\nprint(m["b"])',
            'm = {1: 2}',
            'print(1 in 5)',
            'print(10 / 0)',
            'print(10 % 0)',
            'print(0 ** -1)',
            'import no_such_module',
            'from math import nope',
            'import math\nprint(math.nope)',
            'import text\ntext.uper("x")',
            'x = 1\nprint(x.y)',
            'print([1, 2] + 3)',
            'error("boom")',
            'fn a() { error("inner") }\nfn b() { return a() }\nprint(b())',
            'fn a(x) { return x / 0 }\nfn b() { return a(1) }\ntry { b() } catch e { print(e) }',
            'try {\n    error("one")\n} catch e {\n    try {\n        error("two")\n    } catch e2 {\n        print(e, e2)\n    }\n}',
            'try { exit(3) } catch e { print("no") }',
            'fn f(x) {\n    try {\n        return 10 / x\n    } catch e {\n        return e\n    }\n}\nprint(f(2), f(0))',
            'def = 5\nprint(def)',
            'lambda = 2\nprint(lambda + 1)',
            '__builtins__ = 7\nprint(__builtins__)',
            'fn class(pass, global) { return pass + global }\nprint(class(2, 3))',
            'café = 4\nfn dédouble(x) { return x * 2 }\nprint(dédouble(café))',
        ]
        for source in programs:
            with self.subTest(source=source):
                self.assert_same(source)

    def test_module_error_parity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "helper.bibo").write_text(
                "fn boom() {\n    return 1 / 0\n}\nvalue = 42\n_hidden = 1\n", encoding="utf-8"
            )
            (root / "bad_top.bibo").write_text("x = 1\nprint(x / 0)\n", encoding="utf-8")
            (root / "cyc_a.bibo").write_text("import cyc_b\nx = 1\n", encoding="utf-8")
            (root / "cyc_b.bibo").write_text("import cyc_a\ny = 2\n", encoding="utf-8")
            (root / "class.bibo").write_text(
                "fn lambda(def) { return def + 1 }\nprint(\"loaded\")\n", encoding="utf-8"
            )
            programs = [
                "import helper\nprint(helper.value, helper.boom())",
                "import helper\nprint(helper._hidden)",
                "import bad_top",
                "import cyc_a",
                "from helper import value\nprint(value)",
                "import class\nprint(class.lambda(4))",
                "import helper\nprint(helper.boom())",
            ]
            for source in programs:
                with self.subTest(source=source):
                    self.assert_same(source, base_dir=root)

    def test_echo_mode_matches(self):
        source = 'x = 1\nx + 2\nprint("hi")\nnull\n"text"\nfn f() { return 5 }\nf()'
        result = self.assert_same(source, echo=True)
        self.assertEqual(result[0], "ok")
        self.assertIn("3\n", result[1])
        self.assertIn('"text"\n', result[1])


class TestEvaluationOrder(unittest.TestCase):
    def assert_same(self, source: str):
        vm = outcome(source, backend="vm")
        fast = outcome(source, backend="python")
        self.assertEqual(vm, fast, msg=f"Backends differ for:\n{source}")
        self.assertEqual(vm[0], "ok", msg=f"Program failed: {vm}")
        return vm

    def test_pure_expression_before_call_is_evaluated_first(self):
        source = (
            "state = [5]\n"
            "fn bump() {\n    state[0] = 100\n    return 1\n}\n"
            "print(state[0] + bump(), state[0])\n"
            "state = [5]\n"
            "print(bump() + state[0], state[0])\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "6 100\n101 100\n")

    def test_call_argument_order_and_short_circuit(self):
        source = (
            "log = []\n"
            "fn mark(x) {\n    append(log, x)\n    return x\n}\n"
            "fn pair(a, b) { return a + b }\n"
            "print(pair(mark(1), mark(2)))\n"
            "print(log)\n"
            "print(false and mark(3), true or mark(4), true and mark(5), false or mark(6))\n"
            "print(log)\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "3\n[1, 2]\nfalse true 5 6\n[1, 2, 5, 6]\n")

    def test_chained_comparison_is_lazy_and_evaluates_operands_once(self):
        source = (
            "log = []\n"
            "fn mark(x) {\n    append(log, x)\n    return x\n}\n"
            "print(1 < mark(2) < 3)\n"
            "print(mark(5) < mark(1) < mark(9))\n"
            "print(log)\n"
            "print(mark(1) < 2 < 3)\n"
            "print(log)\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "true\nfalse\n[2, 5, 1]\ntrue\n[2, 5, 1, 1]\n")

    def test_index_assignment_evaluation_order(self):
        source = (
            "log = []\n"
            "fn value() {\n    append(log, \"value\")\n    return 7\n}\n"
            "fn target() {\n    append(log, \"target\")\n    return [0, 0]\n}\n"
            "fn index() {\n    append(log, \"index\")\n    return 1\n}\n"
            "target()[index()] = value()\n"
            "print(log)\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], '["value", "target", "index"]\n')

    def test_augmented_index_order(self):
        source = (
            "log = []\n"
            "data = [10]\n"
            "fn target() {\n    append(log, \"target\")\n    return data\n}\n"
            "fn index() {\n    append(log, \"index\")\n    return 0\n}\n"
            "fn value() {\n    append(log, \"value\")\n    return 5\n}\n"
            "target()[index()] += value()\n"
            "print(data[0], log)\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], '15 ["target", "index", "value"]\n')

    def test_augmented_variable_reads_old_value_before_right_side(self):
        source = (
            "x = 5\n"
            "state = [0]\n"
            "fn change() {\n    state[0] = 1\n    return 10\n}\n"
            "x += change()\n"
            "print(x, state[0])\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "15 1\n")

    def test_callee_is_evaluated_before_arguments(self):
        source = (
            "fn first(x) { return x + 1 }\n"
            "fn second(x) { return x + 100 }\n"
            "holder = [first]\n"
            "fn change() {\n    holder[0] = second\n    return 5\n}\n"
            "print(holder[0](change()), holder[0](5))\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "6 105\n")

    def test_global_function_can_be_replaced_after_a_call(self):
        source = (
            "fn first() { return 1 }\n"
            "fn swap() {\n    fn inner() { return 2 }\n    return inner\n}\n"
            "fn pick(f) { return f() }\n"
            "print(pick(first))\n"
            "first = swap()\n"
            "print(pick(first), first())\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "1\n2 2\n")

    def test_default_values_evaluate_left_to_right(self):
        source = (
            "log = []\n"
            "fn mark(x) {\n    append(log, x)\n    return x\n}\n"
            "fn f(a = mark(1), b = mark(2)) { return a + b }\n"
            "print(log, f())\n"
        )
        result = self.assert_same(source)
        self.assertEqual(result[1], "[1, 2] 3\n")


class TestRandomExpressions(unittest.TestCase):
    def test_random_pure_expressions_match_vm(self):
        rng = random.Random(20261226)
        atoms = [
            "a", "b", "c", "0", "1", "2", "3", "7", "2.5", "-1",
            "true", "false", "null", '"x"', '"ab"', "[]", "[1, 2]",
            "{}", '{"k": 1}',
        ]
        binary_ops = ["+", "-", "*", "/", "%", "**", "==", "!=", "<", "<=", ">", ">=", "in", "not in", "and", "or"]
        compare_ops = ["<", "<=", ">", ">=", "==", "!="]

        def expression(depth: int) -> str:
            if depth <= 0 or rng.random() < 0.35:
                return rng.choice(atoms)
            choice = rng.random()
            if choice < 0.15:
                return f"({rng.choice(['-', 'not '])}{expression(depth - 1)})"
            if choice < 0.30:
                left = expression(depth - 1)
                right = expression(depth - 1)
                op1, op2 = rng.choice(compare_ops), rng.choice(compare_ops)
                return f"({left} {op1} {expression(depth - 1)} {op2} {right})"
            op = rng.choice(binary_ops)
            left = expression(depth - 1)
            right = expression(depth - 1)
            if op == "**":
                right = rng.choice(["0", "1", "2", "3", "-1", "a"])
            return f"({left} {op} {right})"

        a_values = ["2", "3", "0", "1.5", "true", "null", '"q"']
        b_values = ["1", "4", "2.5", "false", "[1]", '"r"']
        c_values = ["1", "2", "0", "true", '"z"']
        for index in range(120):
            expr = expression(2)
            source = "a = " + rng.choice(a_values) + "\n"
            source += "b = " + rng.choice(b_values) + "\n"
            source += "c = " + rng.choice(c_values) + "\n"
            source += f"print({expr})\n"
            with self.subTest(case=index, source=source):
                vm = outcome(source, backend="vm")
                fast = outcome(source, backend="python")
                self.assertEqual(vm, fast)


class TestFastBackendDetails(unittest.TestCase):
    def test_direct_python_function_object_has_no_effect_on_builtins(self):
        source = (
            "type = 5\n"
            "int = \"hello\"\n"
            "print(type + 1, int + \"!\")\n"
        )
        vm = outcome(source, backend="vm")
        fast = outcome(source, backend="python")
        self.assertEqual(vm, fast)
        self.assertEqual(fast[1], "6 hello!\n")

    def test_emit_python_returns_compilable_code(self):
        source = 'fn square(x) { return x * x }\nprint(square(6))\n'
        generated = emit_python(source)
        self.assertIn("Generated by the Bibo Python backend", generated)
        self.assertIn("make_function", generated)
        compile(generated, "<emitted>", "exec")

    def test_python_engine_supports_repeated_echo_runs(self):
        stdout = io.StringIO()
        engine = PyBackend(stdout=stdout, stdin=io.StringIO(""), echo=True)
        program1 = "x = 10\nx\n"
        program2 = "x + 5\n"
        from bibo.lexer import Lexer
        from bibo.parser import Parser

        engine.run(Parser(Lexer(program1).tokenize()).parse(), program1)
        engine.run(Parser(Lexer(program2).tokenize()).parse(), program2)
        self.assertIn("10\n", stdout.getvalue())
        self.assertIn("15\n", stdout.getvalue())
        self.assertEqual(engine.globals["x"], 10)

    def test_function_error_trace_and_formatting_match(self):
        source = "fn load(x) {\n    return x / 0\n}\nfn go() {\n    return load(1)\n}\nprint(go())\n"
        errors = []
        for backend in ("vm", "python"):
            stdout = io.StringIO()
            try:
                run(source, stdout=stdout, stdin=io.StringIO(""), backend=backend)
            except BiboError as error:
                errors.append(error)
        self.assertEqual(len(errors), 2)
        vm_error, fast_error = errors
        self.assertEqual(fast_error.message, vm_error.message)
        self.assertEqual((fast_error.line, fast_error.col), (vm_error.line, vm_error.col))
        self.assertEqual(fast_error.trace, vm_error.trace)
        from bibo import format_error

        self.assertEqual(format_error(fast_error, source, "demo.bibo"), format_error(vm_error, source, "demo.bibo"))


class TestCommandLineV07(unittest.TestCase):
    def test_vm_option_runs_program(self):
        result = run_cli("--vm", "examples/hello.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Hello, Bibo!", result.stdout)

    def test_python_option_runs_program(self):
        result = run_cli("--python", "examples/hello.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Hello, Bibo!", result.stdout)

    def test_emit_python_option(self):
        result = run_cli("--emit-python", "examples/hello.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Generated by the Bibo Python backend", result.stdout)
        self.assertIn("def __bibo", result.stdout)
        self.assertNotIn("Hello, Bibo!\nI'm Axdesh", result.stdout)

    def test_emit_python_does_not_run_the_program(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.bibo"
            path.write_text("print(1 / 0)\n", encoding="utf-8")
            result = run_cli("--emit-python", str(path))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Generated by the Bibo Python backend", result.stdout)

    def test_emit_python_with_syntax_error_reports_bibo_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.bibo"
            path.write_text("print(1 +\n", encoding="utf-8")
            result = run_cli("--emit-python", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("SyntaxError:", result.stderr)

    def test_vm_and_emit_python_script_arguments_are_not_swallowed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "args.bibo"
            path.write_text("print(args)\n", encoding="utf-8")
            result = run_cli("--vm", str(path), "--vm", "x")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, '["--vm", "x"]\n')

    def test_missing_file_after_option(self):
        result = run_cli("--vm", "does_not_exist.bibo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("file not found", result.stderr)

    def test_missing_file_name_after_option(self):
        result = run_cli("--vm")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing file", result.stderr)

    def test_help_lists_backend_options(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--vm", result.stdout)
        self.assertIn("--emit-python", result.stdout)

    def test_argument_starting_with_dash_after_file_still_works(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "args.bibo"
            path.write_text("print(args)\n", encoding="utf-8")
            result = run_cli(str(path), "-x", "--help")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, '["-x", "--help"]\n')


if __name__ == "__main__":
    unittest.main()
