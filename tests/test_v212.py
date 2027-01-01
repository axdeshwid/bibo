"""Regression cases for the first Bibo 2.12 core work."""

import io
import random
import unittest
from unittest.mock import patch

from bibo import bytecode as bc, run
from bibo.compiler import _optimize, compile_program
from bibo.formatter import format_source
from bibo.lexer import Lexer
from bibo.repl import _needs_more
from bibo.parser import Parser
from bibo.vm import VM
from tools import fuzz


def compile_source(source):
    return compile_program(Parser(Lexer(source).tokenize()).parse())


class EngineParity(unittest.TestCase):
    def both(self, source, expected):
        for backend in ("vm", "python"):
            with self.subTest(backend=backend, source=source):
                self.assertEqual(fuzz.execute(source, backend), ("ok", expected))

    def location(self, source, line, col):
        vm = fuzz.execute(source, "vm")
        self.assertEqual(vm[0], "error", vm)
        self.assertEqual(vm[4:6], (line, col))
        self.assertEqual(vm, fuzz.execute(source, "python"))

    def test_trailing_identifier(self):
        for name in ("f", "F"):
            self.both(f"{name} = 42\nx = {name}", "")
            self.location(name, 1, 1)
            self.both(f'print({name}"value {{2}}")', "value 2\n")

    def test_operand_columns(self):
        for source, line, col in (
            ("x = x + 1", 1, 5),
            ("n = 1\nn = n + missing", 2, 9),
            ("n = 1\nv = missing + n", 2, 5),
            ("n = 1\nprint(n + missing)", 2, 11),
            ("if bad < other { print(0) }", 1, 4),
            ("n = 1\nif n < bad { print(2) }", 2, 8),
            ("n = 1\nv = n +\n    missing", 3, 5),
            ("fn f() { return x + 1\nx = 2 }\nf()", 1, 17),
            ("fn f(x) { if x < zz { return 1 }\nzz = 2 }\nf(1)", 1, 18),
            ("fn f(x) { x = x + z\nz = 2 }\nf(1)", 1, 19),
            ("fn f() { a = a + 2 }\nf()", 1, 14),
            ("fn f() { if a < 0 { return 1 }\na = 2 }\nf()", 1, 13),
            ("fn f(x) { return x + z\nz = 2 }\nf(1)", 1, 22),
        ):
            with self.subTest(source=source):
                self.location(source, line, col)

    def test_calls_distinguish_argument_operator_and_callee(self):
        self.location("print(nope)", 1, 7)
        self.location("print(type(nope))", 1, 12)
        self.location("fn f() { print(x)\nx = 1 }\nf()", 1, 16)
        self.location('fn f(x) { print(x - 1) }\nf("hi")', 1, 19)
        self.location("for i in range(1) { print(missing) }", 1, 27)
        self.location("fn f(n) { return f(missing) }\nf(1)", 1, 20)
        self.location("a = []\nappend(a, missing)", 2, 11)
        self.location("append(null, missing)", 1, 14)
        self.location("unknown(nope)", 1, 1)

    def test_suggestions_require_already_bound_names(self):
        for source, suggest in (("tptal = 0\ntotal = tota + 1", False),
                                ("total = 0\nanswer = tota + 1", True)):
            result = fuzz.execute(source, "vm")
            self.assertEqual(result, fuzz.execute(source, "python"))
            self.assertEqual("Did you mean 'total'?" in result[3], suggest)

    def test_catch_observes_position_after_nested_return(self):
        self.both("fn one() { return 1 }\nfn f() { x = one()\n"
                  "try { print(x + z) } catch e { print(e.line, e.col) }\nz = 2 }\nf()", "3 17\n")

    def test_fuzzer_detects_column_only_differences(self):
        a = ("error", "", "RuntimeError", "example", 1, 2, ())
        b = a[:5] + (3, ())
        with patch.object(fuzz, "execute", side_effect=[a, b]):
            self.assertIn("engine mismatch", fuzz.compare(""))

    def test_loop_exit_and_empty_target(self):
        self.both("n = 7\nfor n in [] { print(n) }\nprint(n)\n"
                  "fn f(n) { for n in lazy_range(0) { return 0 }\nreturn n }\nprint(f(8))", "7\n8\n")

    def test_nested_loops_unwind(self):
        self.both("""fn total(xs) {
    s = 0
    for x in xs {
        for y in range(5) {
            try {
                if y == 1 { continue }
                if y == 3 { break }
                s += x + y
            } finally { s += 1 }
        }
    }
    return s
}
for a in [1, 2] { print(total([a])) }
""", "8\n10\n")

    def test_iteration_protocol_and_shadowing(self):
        self.both('fn range(n) { return [n, n + 2] }\nfor i in range(4) { print(i) }\n'
                  'for ch in "çğ" { print(ch) }\nfor k in {"k": 1} { print(k) }\n'
                  'for x in {1, 1, 2} { print(x) }', "4\n6\nç\nğ\nk\n1\n2\n")

    def test_loop_bytecode_and_targets(self):
        code = compile_source("fn f() { for i in range(4) { continue } }\nfor n in [1] { f() }")
        for block, expected in ((code, bc.FOR_GLOBAL), (code.functions[0], bc.FOR_LOCAL)):
            index = next(i for i, (op, _) in enumerate(block.ops) if op == expected)
            exit_ip = block.ops[index][1][-1]
            self.assertLess(index, exit_ip)
            self.assertLessEqual(exit_ip, len(block.ops))
            self.assertIn((bc.JUMP, index), block.ops)
            self.assertEqual(len(block.ops), len(block.positions))

    def test_loop_fusion_respects_entry_points_and_lines(self):
        ops = [(bc.FOR_ITER, 2), (bc.STORE_LOCAL, 0)]
        for sequence, positions in (
            (ops, [(2, 1), (1, 1)]),
            (ops + [(bc.JUMP, 1)], [(1, 1)] * 3),
        ):
            self.assertEqual(_optimize(sequence, positions)[0], sequence)

    def test_debugger_observes_previous_loop_target(self):
        events = []

        class Observer:
            def on_line(self, line, values, names, globals_, *unused):
                events.append((line, globals_.get("n")))

        vm = VM(stdout=io.StringIO())
        vm.debugger = Observer()
        vm.run_code(compile_source("for n in [1, 2] {\nprint(n)\n}"), None)
        self.assertEqual([v for line, v in events if line == 2], [1, 2])
        self.assertEqual([v for line, v in events if line == 1], [None, 1, 2])

    def test_sort_stable_copy_and_boundaries(self):
        rng = random.Random(212)
        inputs = [[], [1], [2, 1], ["ç", "z", "a", "a"], [2, 1.0, 1, 2.0],
                  list(range(100)), list(range(100, -1, -1))]
        inputs.extend([rng.randrange(-12, 12) for _ in range(n)] for n in (3, 7, 17, 33, 67, 127))
        for backend in ("python", "vm"):
            machine = run("from lists import sort", backend=backend)
            for values in inputs:
                with self.subTest(backend=backend, length=len(values)):
                    original = values[:]
                    answer = machine.call_function(machine.globals["sort"], [values], 1, 1)
                    expected = sorted(original)
                    self.assertEqual(answer, expected)
                    self.assertEqual(list(map(type, answer)), list(map(type, expected)))
                    self.assertEqual(values, original)
                    self.assertIsNot(answer, values)

    def test_sort_mixed_values(self):
        source = 'import lists\nlists.sort([3, 1, 2, "x"])'
        result = fuzz.execute(source, "vm")
        self.assertEqual(result, fuzz.execute(source, "python"))
        self.assertEqual(result[0], "error")
        self.assertIn("'>' needs two numbers or two strings", result[3])

    def test_power_assignment(self):
        self.both('x = 2\nx **= 3 ** 2\nm = {"x": 4}\nm["x"] **= -1\n'
                  'raise = 3\nraise **= 2\nprint(x, m["x"], raise)', "512 0.25 9\n")
        self.both("fn square(x) { x **= 2\nreturn x }\nprint(square(-3))", "9\n")

    def test_power_assignment_evaluates_index_and_rhs_once(self):
        self.both("""xs = [2]
fn target() { print("target")
return xs }
fn index() { print("index")
return 0 }
fn exponent() { print("rhs")
xs[0] = 7
return 3 }
target()[index()] **= exponent()
print(xs)""", "target\nindex\nrhs\n[8]\n")

    def test_power_assignment_errors(self):
        for initial, power, reason in (("0", "-1", "Cannot raise 0"), ("true", "2", "two numbers"),
                                       ("-1", "0.5", "fractional"), ("10.0", "500", "numeric range")):
            source = f"x = {initial}\nx **= {power}"
            self.location(source, 2, 1)
            self.assertIn(reason, fuzz.execute(source, "vm")[3])
        self.both("x = 0\ntry { x **= -1 } catch e { print(x) }", "0\n")

    def test_power_assignment_formatting_and_continuation(self):
        self.assertTrue(_needs_more(Lexer("a **=").tokenize()))
        source = "a=2\na**=3\nprint(a)"
        pretty = format_source(source)
        self.assertIn("a **= 3", pretty)
        self.assertEqual(format_source(pretty), pretty)
        self.both("a = 2\na **=\n3\nprint(a)", "8\n")

    def test_augmented_arithmetic_keeps_dynamic_semantics(self):
        self.both("""fn adjust(x, y) {
    x += y
    return x
}
a = [1]
b = a
a += [2]
print(a, b, adjust(2, 3), adjust(1.5, 2), adjust("x", 4))
x = 3
x *= -2
x -= 1
print(x)""", "[1, 2] [1] 5 3.5 x4\n-7\n")
        self.location("x = true\nx += 2", 2, 1)
        self.location("x += x", 1, 1)
        self.location("a = 1\na -= missing", 2, 6)

    def test_augmented_assignment_with_rhs_effects(self):
        self.both("""calls = []
fn inc() { append(calls, 1)
return 3 }
s = 1
s *= inc()
s += inc()
s -= inc()
print(s, len(calls))""", "3 3\n")
