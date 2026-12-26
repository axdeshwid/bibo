"""Tests for the v0.11.0 language pack.

The same programs run on both engines (fast backend and reference VM):

- bitwise operators: & | ^ ~ << >> and their augmented forms
- sets: literals, set(), add/remove/discard, operations, loops, templates
- slice steps: items[start:end:step] for lists and strings
- try / catch / finally
- the json module: parse, stringify and pretty
- the time module: timestamp, today, now, clock and sleep
"""

from __future__ import annotations

import io
import unittest
from pathlib import Path

from bibo import BiboError, run
from bibo.errors import BiboExit
from bibo.repl import run_repl

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_source(source: str, backend: str = "python") -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
    return out.getvalue()


def run_both(test: unittest.TestCase, source: str) -> str:
    fast = run_source(source, "python")
    vm = run_source(source, "vm")
    test.assertEqual(fast, vm, msg=source)
    return fast


def result_of(source: str, backend: str):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
        return ("ok", out.getvalue(), None)
    except BiboExit as stop:
        return ("exit", out.getvalue(), stop.code)
    except BiboError as error:
        return ("err", out.getvalue(), (error.message, error.line, error.col, list(error.trace)))


def both_results(test: unittest.TestCase, source: str):
    fast = result_of(source, "python")
    vm = result_of(source, "vm")
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_errors(test: unittest.TestCase, source: str):
    result = both_results(test, source)
    test.assertEqual(result[0], "err", msg=source)
    return result[2]


class BitwiseTests(unittest.TestCase):
    def test_bitwise_operators_and_precedence(self):
        source = (
            "print(6 & 3, 6 | 3, 6 ^ 3, ~5, 1 << 8, 256 >> 4)\n"
            "print(-7 >> 1, -7 & 3, 5 | 2 ^ 3 & 6, 1 + 2 << 3, 7 & 3 == 3)\n"
            "print(2 ** 3 << 1, 16 >> 1 >> 2, ~-1, ~0)\n"
            "a = 12\nb = 10\na &= b\na |= 1\na ^= 3\na <<= 2\na >>= 1\nprint(a)\n"
            "s = 0\nfor i in range(5) { s = s | (1 << i) }\nprint(s, s & 8, ~s)\n"
        )
        self.assertEqual(
            run_both(self, source),
            "2 7 5 -6 256 16\n-4 1 5 24 true\n16 2 0 -1\n20\n31 8 -32\n",
        )

    def test_bitwise_errors_are_friendly(self):
        cases = (
            ("print(~true)\n", "'~' works only on whole numbers, but got a boolean."),
            ("print(1 & true)\n", "'&' needs two whole numbers, but got a number and a boolean."),
            ("print(1 | 2.5)\n", "'|' needs two whole numbers, but got a number and a number."),
            ("print(1 << -1)\n", "Cannot shift by a negative number."),
            ("print(4 >> -2)\n", "Cannot shift by a negative number."),
            ('print(~"x")\n', "'~' works only on whole numbers, but got a string."),
            ("print(true & false)\n", "'&' needs two whole numbers, but got a boolean and a boolean."),
            ('print(1 ^ "x")\n', "'^' needs two whole numbers, but got a number and a string."),
        )
        for source, expected in cases:
            with self.subTest(source=source.strip()):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertEqual(message, expected)

    def test_bitwise_in_templates(self):
        source = (
            "import web\n"
            'print(web.render("{{ (6 & 3) }} {{ (1 << 3) }}", {}))\n'
            'print(web.render("{{ (7 ^ 1) }}", {}))\n'
        )
        self.assertEqual(run_both(self, source), "2 8\n6\n")


class SetTests(unittest.TestCase):
    def test_set_literals_display_and_set_builtin(self):
        source = (
            "s = {1, 2, 3, 2, 1}\n"
            "print(s, len(s), type(s), 2 in s, 5 in s, 5 not in s)\n"
            'print({}, type({}), len({}), set(), type(set()), {1}, len({1}))\n'
            'print(set([1, 2, 2, 3]), set("aba"), set({1, 2}))\n'
            'print({1, 1.0, true, false, null, "a", "a"})\n'
        )
        self.assertEqual(
            run_both(self, source),
            '{1, 2, 3} 3 set true false true\n'
            "{} map 0 set() set {1} 1\n"
            '{1, 2, 3} {"a", "b"} {1, 2}\n'
            '{1, true, false, null, "a"}\n',
        )

    def test_set_membership_loops_truthiness_and_changes(self):
        source = (
            "s = {3, 1, 2}\n"
            "for x in s { print(x) }\n"
            'if {1} { print("truthy") }\n'
            'if set() { print("bad") } else { print("empty false") }\n'
            "t = set()\nadd(t, 5)\nadd(t, 2)\nadd(t, 5)\nremove(t, 5)\ndiscard(t, 9)\n"
            "print(t, len(t))\n"
            "u = {1, 2}\nv = u\nadd(u, 3)\nprint(v, 3 in u)\n"
        )
        self.assertEqual(
            run_both(self, source),
            "3\n1\n2\ntruthy\nempty false\n{2} 1\n{1, 2, 3} true\n",
        )

    def test_set_operations_and_equality(self):
        source = (
            "s = {1, 2}\nt = {2, 3}\n"
            "print(s | t, s & t, s - t, s ^ t)\n"
            "print({1, 2} | {2, 3}, {1, 2} & {2, 3}, {1, 2} - {2, 3}, {1, 2} ^ {2, 3})\n"
            "print({1, 2} == {2, 1}, {1, 2} == {1, 2, 3}, {1, true} == {1, true})\n"
            "print({1, 2} != {2, 1}, {1, 2} == 5, set() == {}, set() == [], {1} == [1])\n"
            "print(({1, 2} | {3}) & {2, 3}, {1, 2, 3} - {2} - {3})\n"
        )
        self.assertEqual(
            run_both(self, source),
            "{1, 2, 3} {2} {1} {1, 3}\n"
            "{1, 2, 3} {2} {1} {1, 3}\n"
            "true false true\n"
            "false false false false false\n"
            "{2, 3} {1}\n",
        )

    def test_set_errors_are_friendly(self):
        cases = (
            ("print({[1], 2})\n", "Sets can contain only numbers, text, booleans and null, but got a list."),
            ('print({{"a": 1}})\n', "Sets can contain only numbers, text, booleans and null, but got a map."),
            ("print({{1, 2}})\n", "Sets can contain only numbers, text, booleans and null, but got a set."),
            ("print({1, 2} & 3)\n", "'&' needs two whole numbers or two sets, but got a set and a number."),
            ('print({1, 2} | "x")\n', "'|' needs two whole numbers or two sets, but got a set and a string."),
            ("print({1, 2} - 1)\n", "'-' needs two numbers or two sets, but got a set and a number."),
            ("s = {1, 2}\nremove(s, 5)\n", "Value 5 was not found in the set."),
            ("print(add([1], 2))\n", "'add' expects a set as its first argument, but got a list."),
            ("print(set(5))\n", "'set' expects a list, a string or a set, but got a number."),
        )
        for source, expected in cases:
            with self.subTest(source=source.strip()):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertEqual(message, expected)
        self.assertEqual(run_both(self, "print(remove({1, 2}, 1), discard({1}, 1))\n"), "null null\n")

    def test_sets_in_templates(self):
        source = (
            "import web\n"
            'print(web.render("{{ {1, 2, 2} }}", {}))\n'
            'print(web.render("{{ 2 in items }} {{ 5 in items }} {{ items == other }}", {"items": {1, 2}, "other": {2, 1}}))\n'
            'print(web.render("{% for x in items %}{{ x }},{% endfor %}", {"items": {3, 1, 2}}))\n'
            'print(web.render("{{ (a | b) }} {{ (a & b) }}", {"a": {1, 2}, "b": {2, 3}}))\n'
        )
        self.assertEqual(
            run_both(self, source),
            "{1, 2}\ntrue false true\n3,1,2,\n{1, 2, 3} {2}\n",
        )


class SliceStepTests(unittest.TestCase):
    def test_slice_step_lists_and_strings(self):
        source = (
            'print("abcdef"[::2], "abcdef"[::-1], "abcdef"[1:5:2], "abcdef"[4:1:-1])\n'
            "a = [0, 1, 2, 3, 4, 5]\n"
            "print(a[::2], a[::-1], a[1:5:2], a[4:1:-1], a[:], a[::])\n"
            "print(a[1:4:1], a[10:20], a[-2::-1], a[5:1:-2], a[::2.0])\n"
            'print("hello"[0:3], "hello"[2:], "hello"[:-2], "abcdef"[1 : 5 : 2], "abcdef"[1 : : 3])\n'
            'fn part(start, end, step) { return "abcdef"[start:end:step] }\n'
            "print(part(1, 5, 2), part(null, null, -1))\n"
        )
        self.assertEqual(
            run_both(self, source),
            "ace fedcba bd edc\n"
            "[0, 2, 4] [5, 4, 3, 2, 1, 0] [1, 3] [4, 3, 2] [0, 1, 2, 3, 4, 5] [0, 1, 2, 3, 4, 5]\n"
            "[1, 2, 3] [] [4, 3, 2, 1, 0] [5, 3] [0, 2, 4]\n"
            "hel llo hel bd be\n"
            "bd fedcba\n",
        )

    def test_slice_step_errors(self):
        cases = (
            ('print("abc"[::0])\n', "Slice step cannot be 0."),
            ('print("abc"[::"x"])\n', "Slice step must be a whole number, but got a string."),
            ('print("abc"[::true])\n', "Slice step must be a whole number, but got a boolean."),
            ('print("abc"[::2.5])\n', "Slice step must be a whole number, but got 2.5."),
            ('print({"a": 1}[::2])\n', "Cannot slice a map. Only lists and strings can be sliced."),
            ('print("abc"[1:2:3:4])\n', "Expected ']' to close this slice expression."),
        )
        for source, expected in cases:
            with self.subTest(source=source.strip()):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertEqual(message, expected)


class FinallyTests(unittest.TestCase):
    def test_finally_runs_on_normal_flow_and_errors(self):
        source = (
            'try { print("try") } catch e { print("catch") } finally { print("finally") }\n'
            'try { print("only try") } finally { print("only finally") }\n'
            'try { error("boom") } catch e { print("caught", e) } finally { print("after catch") }\n'
        )
        self.assertEqual(
            run_both(self, source),
            "try\nfinally\nonly try\nonly finally\ncaught boom\nafter catch\n",
        )
        message, line, col, trace = both_errors(
            self, 'fn f() {\n    try {\n        error("bad")\n    } finally {\n        print("cleaned")\n    }\n}\nf()\n'
        )
        self.assertEqual((message, line, col), ("bad", 3, 9))
        self.assertEqual(trace, [("main", 8, 0)])
        self.assertEqual(
            both_results(self, 'try { error("x") } finally { print("cleaned") }\n'),
            ("err", "cleaned\n", ("x", 1, 7, [])),
        )

    def test_finally_with_return_break_and_continue(self):
        source = (
            'fn f() { try { return 1 } finally { print("fin") } }\nprint(f())\n'
            'fn g() { try { return 1 } finally { return 2 } }\nprint(g())\n'
            'fn h() { try { error("x") } catch e { return "caught" } finally { print("fin2") } }\nprint(h())\n'
            'fn nested() { try { try { return 1 } finally { print("inner") } } finally { print("outer") } }\nprint(nested())\n'
            "i = 0\nwhile true { i += 1\n try { if i == 2 { break } } finally { print(\"fin\", i) } }\nprint(\"done\", i)\n"
            'for i in range(3) { try { if i == 1 { continue }\n print("body", i) } finally { print("fin3", i) } }\n'
            "for i in range(3) {\n    try {\n        try {\n            if i == 1 { break }\n        } finally { print(\"inner\", i) }\n    } finally { print(\"outer\", i) }\n}\nprint(\"end\")\n"
        )
        self.assertEqual(
            run_both(self, source),
            "fin\n1\n2\nfin2\ncaught\ninner\nouter\n1\n"
            "fin 1\nfin 2\ndone 2\n"
            "body 0\nfin3 0\nfin3 1\nbody 2\nfin3 2\n"
            "inner 0\nouter 0\ninner 1\nouter 1\nend\n",
        )

    def test_finally_error_override_and_traces(self):
        source = (
            'try { error("one") } catch e { print("caught") } finally { print("fin")\n error("two") }\n'
        )
        message, _line, _col, _trace = both_errors(self, source)
        self.assertEqual(message, "two")
        source = (
            'try {\n    try { error("one") } finally { print("fin")\n error("two") }\n} catch e { print("outer", e) }\n'
        )
        self.assertEqual(run_both(self, source), "fin\nouter two\n")
        source = (
            'fn g() { error("deep") }\nfn h() { g() }\nfn f() {\n    try {\n        h()\n    } finally {\n        print("cleaned")\n    }\n}\nf()\n'
        )
        message, line, col, trace = both_errors(self, source)
        self.assertEqual((message, line, col), ("deep", 1, 10))
        self.assertEqual(trace, [("h", 2, 0), ("f", 5, 0), ("main", 10, 0)])
        source = (
            'fn f() {\n    try {\n        error("bad")\n    } finally {\n        error("worse")\n    }\n}\nf()\n'
        )
        message, line, col, trace = both_errors(self, source)
        self.assertEqual((message, line, col), ("worse", 5, 9))
        self.assertEqual(trace, [("main", 8, 0)])

    def test_finally_with_exit_and_repl(self):
        source = "try { print(\"before\")\n exit(0) } catch e { print(\"caught\") } finally { print(\"finally\") }\nprint(\"after\")\n"
        result = both_results(self, source)
        self.assertEqual(result, ("exit", "before\nfinally\n", 0))
        source = "try { error(\"one\") } finally { print(\"fin\")\n exit(3) }\n"
        self.assertEqual(both_results(self, source), ("exit", "fin\n", 3))
        source = "fn f() { try { exit(4) } finally { return 7 } }\nprint(f())\n"
        self.assertEqual(run_both(self, source), "7\n")
        lines = [
            "try {\n", '    print("a")\n', "}\n", "finally {\n", '    print("b")\n', "}\n",
            'try {\n    error("x")\n}\n', "catch e {\n", '    print("caught", e)\n', "} finally {\n",
            '    print("clean")\n', "}\n", "1 + 1\n",
        ]
        out = io.StringIO()
        run_repl(stdin=io.StringIO("".join(lines)), stdout=out)
        text = out.getvalue()
        self.assertIn("a\nb\n", text)
        self.assertIn("caught x\nclean\n", text)
        self.assertIn("2\n", text)

    def test_try_finally_syntax_errors(self):
        cases = (
            ("finally {\n    print(1)\n}\n", "Unexpected 'finally': there is no matching 'try'."),
            ("try {\n    print(1)\n} finally\n", "Expected '{' after 'finally'"),
            ("try {\n    print(1)\n} finally {\n    print(2)\n", "This block was never closed"),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[0]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)
        # Existing try/catch errors keep their wording.
        message, _line, _col, _trace = both_errors(self, "try {\n    print(1)\n}\n")
        self.assertIn("Expected 'catch' after the 'try' block", message)


class JsonModuleTests(unittest.TestCase):
    def test_json_parse_and_stringify(self):
        source = (
            "import json\n"
            'data = json.parse(\'{"a": 1, "b": [true, null, "x"], "c": 2.5}\')\n'
            'print(type(data), data["a"], data["b"][0], data["b"][1], data["b"][2], data["c"])\n'
            'print(json.stringify({"a": 1, "b": [true, null, "x"], "c": 2.5}))\n'
            'print(json.stringify({"a": [1, 2]}, true))\n'
            'print(json.pretty({"a": 1}))\n'
            'text = json.stringify({"list": [1, 2, 3], "ok": true})\n'
            "print(json.parse(text))\n"
            "print(json.stringify(null), json.stringify(true), json.stringify(2.5))\n"
        )
        expected = (
            "map 1 true null x 2.5\n"
            '{"a": 1, "b": [true, null, "x"], "c": 2.5}\n'
            '{\n  "a": [\n    1,\n    2\n  ]\n}\n'
            '{\n  "a": 1\n}\n'
            '{"list": [1, 2, 3], "ok": true}\n'
            "null true 2.5\n"
        )
        self.assertEqual(run_both(self, source), expected)

    def test_json_errors_are_friendly(self):
        cases = (
            ('import json\njson.parse("{bad")\n', "json.parse could not read JSON at line 1, column 2"),
            ("import json\njson.parse(5)\n", "json.parse needs JSON text as a string."),
            ("import json\njson.stringify({1, 2})\n", "JSON cannot store a set. Convert it to a list first."),
            ('import json\njson.stringify({"a": {1, 2}})\n', "JSON cannot store a set. Convert it to a list first."),
            ("import json\njson.stringify({}, 1)\n", "json.stringify's pretty argument must be true or false, but got a number."),
            ("import json\nfn f() { return 1 }\njson.stringify({\"f\": f})\n", "JSON cannot store a function."),
            ("import json\njson.stringify(1, false, 3)\n", "Function 'stringify' expects at most 2 arguments, but got 3."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)

    def test_json_and_web_json_helpers_still_agree(self):
        source = (
            "import json\nimport web\n"
            'text = json.stringify({"name": "Ada", "items": [1, 2]})\n'
            'print(json.stringify(web.json_parse(text)))\n'
            'print(web.json({"ok": true})["body"])\n'
        )
        self.assertEqual(
            run_both(self, source),
            '{"name": "Ada", "items": [1, 2]}\n{"ok": true}\n',
        )
        message, _line, _col, _trace = both_errors(self, 'import web\nweb.json_parse("{bad")\n')
        self.assertIn("web.json_parse could not read JSON at line 1, column 2", message)


class TimeModuleTests(unittest.TestCase):
    def test_time_module_values(self):
        source = (
            "import time\n"
            "t = time.timestamp()\n"
            'print(type(t) == "number", t > 1700000000)\n'
            "today = time.today()\n"
            'print(len(today) == 10, today[4] == "-", today[7] == "-")\n'
            "n = time.now()\n"
            'print(type(n) == "map", n["date"] == today, type(n["year"]) == "number", type(n["hour"]) == "number")\n'
            'print(n["hour"] >= 0, n["hour"] <= 23, n["minute"] >= 0, n["minute"] <= 59, n["second"] >= 0, n["second"] <= 60)\n'
            "a = time.clock()\n"
            "time.sleep(0)\n"
            "time.sleep(0.01)\n"
            "b = time.clock()\n"
            'print(type(a) == "number", b >= a, b - a >= 0.001)\n'
            "print(time.sleep(0))\n"
        )
        self.assertEqual(
            run_both(self, source),
            "true true\ntrue true true\ntrue true true true\ntrue true true true true true\ntrue true true\nnull\n",
        )

    def test_time_errors_are_friendly(self):
        cases = (
            ("import time\ntime.sleep(-1)\n", "'time.sleep' cannot wait a negative time: -1."),
            ('import time\ntime.sleep("1")\n', "'time.sleep' needs a number of seconds, but got a string."),
            ("import time\ntime.sleep(true)\n", "'time.sleep' needs a number of seconds, but got a boolean."),
            ("import time\ntime.sleep()\n", "Function 'sleep' expects 1 argument, but got 0."),
            ("import time\ntime.timestamp(1)\n", "Function 'timestamp' expects 0 arguments, but got 1."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)


if __name__ == "__main__":
    unittest.main()
