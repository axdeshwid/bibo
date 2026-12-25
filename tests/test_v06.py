"""Tests for the v0.6 language features.

Maps, slicing, augmented assignment, in / not in, **, try / catch, default
parameters, unpacking, f-strings, triple-quoted strings, lazy range loops,
files, args, exit, is_number and the new standard library helpers.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bibo import BiboError, BiboRuntimeError, BiboSyntaxError, format_error, run
from bibo.errors import BiboExit
from bibo.repl import run_repl

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_source(source: str, stdin: str = "", argv: list[str] | None = None, cwd: str | Path | None = None) -> str:
    stdout = io.StringIO()
    old_cwd = os.getcwd()
    if cwd is not None:
        os.chdir(cwd)
    try:
        run(source, stdout=stdout, stdin=io.StringIO(stdin), argv=argv)
    finally:
        os.chdir(old_cwd)
    return stdout.getvalue()


def run_expecting_error(source: str, stdin: str = "", cwd: str | Path | None = None) -> BiboError:
    stdout = io.StringIO()
    old_cwd = os.getcwd()
    if cwd is not None:
        os.chdir(cwd)
    try:
        try:
            run(source, stdout=stdout, stdin=io.StringIO(stdin))
        except BiboExit:
            raise
        except BiboError as error:
            return error
    finally:
        os.chdir(old_cwd)
    raise AssertionError(f"Expected an error, but the program ran fine: {source!r}\nOutput: {stdout.getvalue()!r}")


def run_cli(*args: str, cwd: str | Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(cwd if cwd is not None else PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )


class TestMaps(unittest.TestCase):
    def test_map_literal_and_indexing(self):
        source = 'user = {"name": "Sam", "age": 18}\nprint(user["name"], user["age"])'
        self.assertEqual(run_source(source), "Sam 18\n")

    def test_empty_map(self):
        self.assertEqual(run_source('m = {}\nprint(m, len(m), type(m))'), "{} 0 map\n")

    def test_map_index_assignment_and_insertion(self):
        source = 'm = {"a": 1}\nm["b"] = 2\nm["a"] = 10\nprint(m, len(m))'
        self.assertEqual(run_source(source), '{"a": 10, "b": 2} 2\n')

    def test_missing_key_error(self):
        error = run_expecting_error('m = {"a": 1}\nprint(m["b"])')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertEqual(error.message, "Key 'b' was not found in the map.")
        self.assertEqual(error.line, 2)

    def test_keys_must_be_strings(self):
        for source, kind in [
            ('m = {1: "a"}', "a number"),
            ('m = {"a": 1}\nm[2]', "a number"),
            ('m = {"a": 1}\nm[null] = 2', "null"),
            ('m = {"a": 1}\nm[true]', "a boolean"),
        ]:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertEqual(error.message, f"Map keys must be strings, but got {kind}.")

    def test_map_membership(self):
        source = 'm = {"name": "Sam"}\nprint("name" in m, "age" in m, 1 in m, "name" not in m)'
        self.assertEqual(run_source(source), "true false false false\n")

    def test_for_over_map_iterates_keys_in_order(self):
        source = 'm = {"b": 2, "a": 1, "c": 3}\nfor key in m {\n    print(key, m[key])\n}'
        self.assertEqual(run_source(source), "b 2\na 1\nc 3\n")

    def test_map_truthiness(self):
        source = 'if {} { print("yes") } else { print("empty") }\nif {"a": 1} { print("full") }'
        self.assertEqual(run_source(source), "empty\nfull\n")

    def test_map_equality_ignores_order_but_not_types(self):
        source = (
            'print({"a": 1, "b": [2]} == {"b": [2], "a": 1})\n'
            'print({"a": 1} == {"a": true})\n'
            'print({"a": 1} == {"a": 1.0})\n'
            'print({"a": 1} == {"b": 1})\n'
            'print({"a": 1} == [1])\n'
        )
        self.assertEqual(run_source(source), "true\nfalse\ntrue\nfalse\nfalse\n")

    def test_nested_maps(self):
        source = 'data = {"user": {"name": "Sam"}, "scores": [1, 2]}\nprint(data["user"]["name"], data["scores"][1])'
        self.assertEqual(run_source(source), "Sam 2\n")

    def test_map_is_shared_by_reference(self):
        source = 'a = {"x": 1}\nb = a\nb["x"] = 5\nprint(a["x"])'
        self.assertEqual(run_source(source), "5\n")

    def test_map_inside_list_and_double_quoted_printing(self):
        source = 'items = [{"name": "Sam"}, {"name": "Ada"}]\nprint(items)'
        self.assertEqual(run_source(source), '[{"name": "Sam"}, {"name": "Ada"}]\n')

    def test_string_join_with_map_uses_repr(self):
        self.assertEqual(run_source('print("data: " + {"a": 1})'), 'data: {"a": 1}\n')

    def test_add_of_two_maps_is_an_error(self):
        error = run_expecting_error('print({"a": 1} + {"b": 2})')
        self.assertIn("'+' cannot combine a map and a map.", error.message)

    def test_duplicate_literal_keys_keep_last_value_first_position(self):
        source = 'm = {"a": 1, "b": 2, "a": 3}\nprint(m)'
        self.assertEqual(run_source(source), '{"a": 3, "b": 2}\n')

    def test_map_literal_can_span_lines(self):
        source = 'm = {\n    "a": 1,\n    "b": 2,\n}\nprint(len(m))'
        self.assertEqual(run_source(source), "2\n")

    def test_map_literal_missing_colon_and_close(self):
        error = run_expecting_error('m = {"a" 1}')
        self.assertIn("Expected ':' after the key in a map literal", error.message)
        error = run_expecting_error('m = {"a": 1')
        self.assertIn("Expected '}' to close this map", error.message)


class TestMapsModule(unittest.TestCase):
    def test_keys_values_items(self):
        source = (
            "import maps\n"
            'user = {"name": "Sam", "age": 18}\n'
            "print(maps.keys(user))\n"
            "print(maps.values(user))\n"
            "print(maps.items(user))\n"
        )
        self.assertEqual(
            run_source(source),
            '["name", "age"]\n["Sam", 18]\n[["name", "Sam"], ["age", 18]]\n',
        )

    def test_get(self):
        source = (
            "import maps\n"
            'user = {"name": "Sam"}\n'
            'print(maps.get(user, "name", "none"), maps.get(user, "city", "none"))\n'
        )
        self.assertEqual(run_source(source), "Sam none\n")

    def test_remove(self):
        source = 'import maps\nm = {"a": 1, "b": 2}\nprint(maps.remove(m, "a"), m)\n'
        self.assertEqual(run_source(source), '1 {"b": 2}\n')

    def test_remove_missing_key(self):
        error = run_expecting_error('import maps\nm = {"a": 1}\nmaps.remove(m, "b")\n')
        self.assertEqual(error.message, "maps.remove: key 'b' was not found in the map.")

    def test_argument_checks(self):
        cases = [
            ("import maps\nmaps.keys([])", "maps.keys needs a map, but got list."),
            ('import maps\nmaps.get([], "a", 1)', "maps.get needs a map, but got list."),
            ('import maps\nmaps.get({}, 1, 1)', "maps.get needs a string key, but got number."),
            ('import maps\nmaps.remove({}, 1)', "maps.remove needs a string key, but got number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)


class TestSlicing(unittest.TestCase):
    def test_list_slices(self):
        source = (
            "a = [10, 20, 30, 40, 50]\n"
            "print(a[1:4], a[:2], a[3:], a[:], a[1:99], a[-3:-1], a[2:1])\n"
        )
        self.assertEqual(
            run_source(source),
            "[20, 30, 40] [10, 20] [40, 50] [10, 20, 30, 40, 50] [20, 30, 40, 50] [30, 40] []\n",
        )

    def test_string_slices(self):
        source = 's = "bibo"\nprint(s[1:3], s[:2], s[-2:], s[:-1], s[:])'
        self.assertEqual(run_source(source), "ib bi bo bib bibo\n")

    def test_slice_is_a_new_list(self):
        source = "a = [1, 2, 3]\nb = a[0:2]\nb[0] = 99\nprint(a, b)"
        self.assertEqual(run_source(source), "[1, 2, 3] [99, 2]\n")

    def test_slice_of_slice(self):
        self.assertEqual(run_source('print("abcdef"[1:5][1:3])'), "cd\n")

    def test_float_whole_bounds_are_accepted(self):
        self.assertEqual(run_source("print([1, 2, 3][1.0:3.0])"), "[2, 3]\n")

    def test_slice_bound_errors(self):
        for source, expected in [
            ('print("abc"["a":])', "Slice bounds must be whole numbers, but got a string."),
            ('print("abc"[1.5:])', "Slice bounds must be whole numbers, but got 1.5."),
            ("print(5[1:2])", "Cannot slice a number. Only lists and strings can be sliced."),
        ]:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_slice_with_step_is_rejected_for_now(self):
        error = run_expecting_error("a = [1, 2, 3]\nprint(a[::2])")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Slices with a step", error.message)
        error = run_expecting_error("a = [1, 2, 3]\nprint(a[1:2:1])")
        self.assertIn("Slices with a step", error.message)

    def test_slice_assignment_is_rejected(self):
        error = run_expecting_error("a = [1, 2, 3]\na[1:2] = [9]")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable, a list element or a map entry.", error.message)

    def test_slice_missing_bracket(self):
        error = run_expecting_error("a = [1, 2, 3]\nprint(a[1:2)")
        self.assertIn("Expected ']' to close this slice expression.", error.message)


class TestOperatorsV06(unittest.TestCase):
    def test_augmented_assignment_on_variables(self):
        source = "x = 10\nx += 5\nx -= 3\nx *= 2\nx /= 4\nx %= 4\nprint(x)"
        self.assertEqual(run_source(source), "2\n")

    def test_augmented_assignment_on_strings_and_lists(self):
        source = 's = "bi"\ns += "bo"\na = [1]\na += [2, 3]\nprint(s, a)'
        self.assertEqual(run_source(source), "bibo [1, 2, 3]\n")

    def test_augmented_assignment_on_index(self):
        source = 'a = [1, 2]\na[0] += 10\nm = {"k": 5}\nm["k"] *= 3\nprint(a, m)'
        self.assertEqual(run_source(source), '[11, 2] {"k": 15}\n')

    def test_augmented_index_target_is_evaluated_once(self):
        source = (
            "calls = [0]\n"
            "fn target() {\n"
            "    calls[0] += 1\n"
            "    return [10]\n"
            "}\n"
            "target()[0] += 5\n"
            "print(calls[0])\n"
        )
        self.assertEqual(run_source(source), "1\n")

    def test_augmented_assignment_to_undefined_variable(self):
        error = run_expecting_error("x += 1")
        self.assertIn("Variable 'x' is not defined.", error.message)

    def test_augmented_assignment_needs_assignable_target(self):
        error = run_expecting_error("x = 1\nx + 1 += 2")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable, a list element or a map entry.", error.message)

    def test_in_and_not_in(self):
        source = (
            'print(2 in [1, 2, 3], 4 in [1, 2, 3], 4 not in [1, 2, 3])\n'
            'print("bi" in "bibo", "up" in "bibo", "up" not in "bibo")\n'
            'print("a" in {"a": 1}, "b" not in {"a": 1})\n'
        )
        self.assertEqual(run_source(source), "true false true\ntrue false true\ntrue true\n")

    def test_in_uses_bibo_equality(self):
        self.assertEqual(run_source("print(1 in [true], true in [1], [1, 2] in [[1, 2]])"), "false false true\n")

    def test_in_errors(self):
        cases = [
            ('print(1 in "abc")', "'in' needs a string on the left when the right side is a string, but got a number."),
            ("print(1 in 5)", "'in' needs a list, a string or a map on the right, but got a number."),
            ("print(1 not in 5)", "'not in' needs a list, a string or a map on the right, but got a number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_not_x_in_y_means_not_x_in_y(self):
        self.assertEqual(run_source("print(not 2 in [1, 2, 3], not 5 in [1, 2, 3])"), "false true\n")

    def test_in_inside_if(self):
        source = 'name = "Sam"\nif "am" in name {\n    print("match")\n}'
        self.assertEqual(run_source(source), "match\n")

    def test_power_operator(self):
        source = "print(2 ** 10, 4 ** 0.5, 2 ** -1, 2 ** 0, 0 ** 0)"
        self.assertEqual(run_source(source), "1024 2 0.5 1 1\n")

    def test_power_precedence_and_associativity(self):
        source = "print(-2 ** 2, (-2) ** 2, 2 ** 3 ** 2, 2 * 3 ** 2)"
        self.assertEqual(run_source(source), "-4 4 512 18\n")

    def test_power_errors(self):
        cases = [
            ('print("a" ** 2)', "'**' needs two numbers, but got a string and a number."),
            ("print((-1) ** 0.5)", "'**' cannot take a negative number to a fractional power."),
            ("print(0 ** -1)", "Cannot raise 0 to a negative power."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_underscore_underscore_is_not_floor_division(self):
        error = run_expecting_error("print(7 // 2)")
        self.assertIsInstance(error, BiboSyntaxError)

    def test_chained_comparisons(self):
        source = "x = 5\nprint(0 < x < 10, 0 < x < 3, 10 > x >= 5, 1 < 2 < 3 < 4, 3 == 3 != 4)\n"
        self.assertEqual(run_source(source), "true false true true true\n")

    def test_chained_comparison_evaluates_operands_once_and_short_circuits(self):
        source = (
            "calls = [0]\n"
            "fn next() {\n"
            "    calls[0] += 1\n"
            "    return calls[0]\n"
            "}\n"
            "print(next() < next() < next(), calls[0])\n"
            "calls[0] = 0\n"
            "print(next() < next() < 0, calls[0])\n"
            "calls[0] = 0\n"
            "print(5 < 3 < next(), calls[0])\n"
        )
        self.assertEqual(run_source(source), "true 3\nfalse 2\nfalse 0\n")

    def test_chained_comparison_with_in(self):
        source = 'x = 2\nprint(0 < x in [1, 2, 3], 0 < x in [5], "a" not in "xyz" == true)\n'
        self.assertEqual(run_source(source), "true false false\n")

    def test_chained_comparison_inside_function_and_loop(self):
        source = (
            "fn between(x, low, high) { return low <= x <= high }\n"
            "count = 0\n"
            "for n in [1, 2, 5, 9, 12] {\n"
            "    if between(n, 2, 9) { count += 1 }\n"
            "}\n"
            "print(count)\n"
        )
        self.assertEqual(run_source(source), "3\n")

    def test_chained_comparison_error(self):
        error = run_expecting_error('print(1 < "a" < 3)')
        self.assertIn("'<' needs two numbers or two strings to compare", error.message)


class TestTryCatch(unittest.TestCase):
    def test_catches_runtime_error(self):
        source = 'try {\n    print(1 / 0)\n} catch err {\n    print("caught:", err)\n}\nprint("after")'
        self.assertEqual(run_source(source), "caught: Division by zero is not allowed.\nafter\n")

    def test_catches_error_builtin(self):
        source = 'try {\n    error("stopped")\n} catch problem {\n    print(problem)\n}'
        self.assertEqual(run_source(source), "stopped\n")

    def test_catches_error_from_nested_function(self):
        source = (
            "fn inner(x) {\n    return x / 0\n}\n"
            "fn outer() {\n    return inner(1)\n}\n"
            "try {\n    outer()\n} catch err {\n    print(err)\n}\n"
            'print("continues")\n'
        )
        self.assertEqual(run_source(source), "Division by zero is not allowed.\ncontinues\n")

    def test_state_is_restored_after_catch(self):
        source = (
            "fn double(x) { return x * 2 }\n"
            "try {\n"
            "    double(1 / 0)\n"
            "} catch err {\n"
            "    print(\"caught\")\n"
            "}\n"
            "total = 0\n"
            "for n in [1, 2, 3] { total += n }\n"
            "print(double(total))\n"
        )
        self.assertEqual(run_source(source), "caught\n12\n")

    def test_error_inside_catch_reaches_outer_catch(self):
        source = (
            "try {\n"
            "    try {\n"
            '        error("first")\n'
            "    } catch inner {\n"
            '        error("second: " + inner)\n'
            "    }\n"
            "} catch outer {\n"
            "    print(outer)\n"
            "}\n"
        )
        self.assertEqual(run_source(source), "second: first\n")

    def test_return_inside_try(self):
        source = (
            "fn pick(flag) {\n"
            "    try {\n"
            "        if flag { return 1 }\n"
            "        error(\"no\")\n"
            "    } catch err {\n"
            "        return 2\n"
            "    }\n"
            "}\n"
            "print(pick(true), pick(false))\n"
        )
        self.assertEqual(run_source(source), "1 2\n")

    def test_break_and_continue_inside_try_in_loop(self):
        source = (
            "result = []\n"
            "for n in [1, 2, 3, 4, 5] {\n"
            "    try {\n"
            "        if n == 2 { continue }\n"
            "        if n == 4 { break }\n"
            "        append(result, n)\n"
            "    } catch err {\n"
            "        append(result, 0)\n"
            "    }\n"
            "}\n"
            "print(result)\n"
            "error(\"after loop\")\n"
        )
        error = run_expecting_error(source)
        self.assertEqual(error.message, "after loop")

    def test_break_inside_try_in_while(self):
        source = (
            "n = 0\nwhile true {\n    try {\n        n += 1\n        if n == 3 { break }\n"
            "    } catch err {\n        print(\"no\")\n    }\n}\nprint(n)\n"
        )
        self.assertEqual(run_source(source), "3\n")

    def test_try_does_not_catch_syntax_errors(self):
        error = run_expecting_error("try {\n    if true {\n} catch err {\n    print(err)\n}")
        self.assertIsInstance(error, BiboSyntaxError)

    def test_try_syntax_errors(self):
        cases = [
            ("try {\n    print(1)\n}", "Expected 'catch' after the 'try' block"),
            ("catch err {\n}", "Unexpected 'catch': there is no matching 'try'."),
            ("try {\n    print(1)\n} catch {\n}", "Expected a variable name after 'catch'"),
            ("try {\n    print(1)\n} catch if {\n}", "is a keyword and cannot be used as an error variable name"),
            ("try\n    print(1)", "Expected '{' after 'try'"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn(expected, error.message)

    def test_uncaught_error_has_call_sites(self):
        source = (
            "fn load(x) {\n    return x / 0\n}\n"
            "fn run() {\n    return load(5)\n}\n"
            "print(run())\n"
        )
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertEqual(error.message, "Division by zero is not allowed.")
        self.assertEqual(error.trace, [("run", 5, 0), ("main", 7, 0)])
        text = format_error(error, source, "demo.bibo")
        self.assertIn("demo.bibo, line 2", text)
        self.assertIn("called from line 5, in run", text)
        self.assertIn("called from line 7, in main", text)

    def test_try_variable_is_local_in_function(self):
        source = (
            "fn f() {\n"
            "    try {\n"
            '        error("boom")\n'
            "    } catch err {\n"
            "        return err\n"
            "    }\n"
            "}\n"
            "print(f())\n"
            "print(err)\n"
        )
        error = run_expecting_error(source)
        self.assertIn("Variable 'err' is not defined.", error.message)


class TestDefaultParameters(unittest.TestCase):
    def test_default_values(self):
        source = (
            'fn greet(name, greeting = "Hello", mark = "!") {\n'
            '    return greeting + ", " + name + mark\n'
            "}\n"
            'print(greet("Sam"))\n'
            'print(greet("Sam", "Hi"))\n'
            'print(greet("Sam", "Hi", "?"))\n'
        )
        self.assertEqual(run_source(source), "Hello, Sam!\nHi, Sam!\nHi, Sam?\n")

    def test_default_expression_is_evaluated_once_at_definition(self):
        source = (
            "calls = [0]\n"
            "fn next_value() {\n"
            "    calls[0] += 1\n"
            "    return calls[0]\n"
            "}\n"
            "fn get(value = next_value()) {\n"
            "    return value\n"
            "}\n"
            "print(calls[0], get(), get(), get(9), calls[0])\n"
        )
        self.assertEqual(run_source(source), "1 1 1 9 1\n")

    def test_default_can_use_variable_from_outer_scope(self):
        source = 'base = 10\nfn add(x, y = base) { return x + y }\nprint(add(5), add(5, 1))'
        self.assertEqual(run_source(source), "15 6\n")

    def test_default_in_nested_function_and_closure(self):
        source = (
            "fn make(step) {\n"
            "    fn add(x, times = 1) { return x + step * times }\n"
            "    return add\n"
            "}\n"
            "f = make(10)\n"
            "print(f(1), f(1, 3))\n"
        )
        self.assertEqual(run_source(source), "11 31\n")

    def test_arity_messages_with_defaults(self):
        source = 'fn greet(name, greeting = "Hello") { return name }\n'
        self.assertEqual(
            run_expecting_error(source + "greet()").message,
            "Function 'greet' expects at least 1 argument, but got 0.",
        )
        self.assertEqual(
            run_expecting_error(source + 'greet("a", "b", "c")').message,
            "Function 'greet' expects at most 2 arguments, but got 3.",
        )
        self.assertEqual(
            run_expecting_error('fn f(a = 1) { return a }\nf(1, 2)').message,
            "Function 'f' expects at most 1 argument, but got 2.",
        )

    def test_non_default_after_default_is_a_syntax_error(self):
        error = run_expecting_error("fn bad(a = 1, b) { return a }\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Parameter 'b' without a default cannot come after a parameter with a default.", error.message)

    def test_python_api_call_function_uses_defaults(self):
        from bibo import VM
        from bibo.lexer import Lexer
        from bibo.parser import Parser

        machine = VM(stdout=io.StringIO())
        program = Parser(Lexer("fn add(a, b = 10) { return a + b }\nresult = add\n").tokenize()).parse()
        machine.run(program)
        self.assertEqual(machine.call_function(machine.globals["result"], [5], 1, 1), 15)
        self.assertEqual(machine.call_function(machine.globals["result"], [5, 6], 1, 1), 11)
        with self.assertRaises(BiboRuntimeError) as caught:
            machine.call_function(machine.globals["result"], [], 1, 1)
        self.assertIn("expects at least 1 argument, but got 0", caught.exception.message)


class TestUnpacking(unittest.TestCase):
    def test_unpack_list(self):
        self.assertEqual(run_source("a, b = [1, 2]\nprint(a, b)"), "1 2\n")

    def test_unpack_three_and_swap(self):
        source = "a, b, c = [1, 2, 3]\na, b = [b, a]\nprint(a, b, c)"
        self.assertEqual(run_source(source), "2 1 3\n")

    def test_unpack_result_of_function(self):
        source = (
            "import lists\n"
            "fn min_max(items) {\n"
            "    return [lists.min(items), lists.max(items)]\n"
            "}\n"
            "low, high = min_max([4, 9, 2])\n"
            "print(low, high)\n"
        )
        self.assertEqual(run_source(source), "2 9\n")

    def test_unpack_declares_locals_in_function(self):
        source = "fn f() {\n    a, b = [3, 4]\n    return a * b\n}\nprint(f())"
        self.assertEqual(run_source(source), "12\n")

    def test_unpack_from_args(self):
        self.assertEqual(run_source("first, second = args\nprint(first, second)", argv=["x", "y"]), "x y\n")

    def test_unpack_errors(self):
        cases = [
            ("a, b = [1, 2, 3]", "Cannot unpack a list of 3 items into 2 variables."),
            ("a, b = 5", "Only a list can be unpacked into variables, but got a number."),
            ('a, b = "xy"', "Only a list can be unpacked into variables, but got a string."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_unpack_syntax_errors(self):
        cases = [
            ("a, a = [1, 2]", "Duplicate variable name 'a' in unpacking assignment."),
            ("a, b", "Expected ',' or '=' after the variable name"),
            ("a, 1 = [1, 2]", "Expected a variable name after ','"),
            ("a, if = [1, 2]", "is a keyword and cannot be used as a variable name."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn(expected, error.message)


class TestStringsV06(unittest.TestCase):
    def test_fstring_basic(self):
        source = 'name = "Sam"\nage = 18\nprint(f"Hello, {name}! You are {age}.")'
        self.assertEqual(run_source(source), "Hello, Sam! You are 18.\n")

    def test_fstring_expressions_and_indexes(self):
        source = (
            'user = {"name": "Sam"}\nitems = [1, 2, 3]\n'
            'print(f"{user[\'name\']} has {len(items)} items, first {items[0]}, sum {items[0] + items[1]}")'
        )
        self.assertEqual(run_source(source), "Sam has 3 items, first 1, sum 3\n")

    def test_fstring_result_is_always_a_string(self):
        self.assertEqual(run_source('n = 5\nprint(f"{n}", type(f"{n}"), f"{null}", f"{true}", f"{[1, 2]}")'), '5 string null true [1, 2]\n')

    def test_fstring_escaped_braces(self):
        self.assertEqual(run_source('name = "Sam"\nprint(f"{{ {name} }} and {{braces}}")'), "{ Sam } and {braces}\n")

    def test_fstring_only_text(self):
        self.assertEqual(run_source('print(f"plain text")'), "plain text\n")

    def test_fstring_adjacent_placeholders(self):
        self.assertEqual(run_source('a = 1\nb = 2\nprint(f"{a}{b}")'), "12\n")

    def test_fstring_nested_strings_in_expression(self):
        self.assertEqual(run_source('print(f"{\'x\' + \'y\'}")'), "xy\n")
        self.assertEqual(run_source('import text\nprint(f"{text.upper(\'bibo\')}")'), "BIBO\n")

    def test_fstring_keeps_plain_strings_with_braces(self):
        self.assertEqual(run_source('print("{name}")'), "{name}\n")

    def test_triple_quoted_string(self):
        source = 's = """line one\nline "two"\nline three"""\nprint(s)\nprint(len(s))'
        self.assertEqual(run_source(source), 'line one\nline "two"\nline three\n30\n')

    def test_triple_single_quotes_and_escapes(self):
        source = "s = '''it\\'s\nmulti'''\nprint(s)"
        self.assertEqual(run_source(source), "it's\nmulti\n")

    def test_triple_fstring(self):
        source = 'name = "Sam"\nprint(f"""Hello,\n{name}!""")'
        self.assertEqual(run_source(source), "Hello,\nSam!\n")

    def test_fstring_with_newlines_inside_expression(self):
        self.assertEqual(run_source('print(f"{(1 +\n 2)}")'), "3\n")

    def test_fstring_errors(self):
        cases = [
            ('f"{}"', "Empty expression in an f-string."),
            ('f"{   }"', "Empty expression in an f-string."),
            ('f"single } brace"', "A single '}' is not allowed in an f-string. Use '}}' for a literal '}'."),
            ('f"unclosed {name"', "expected '}' to close the expression"),
            ('f"no end', "Unterminated f-string: the line ended before the closing quote."),
            ('f"line\nbreak"', "Unterminated f-string: the line ended before the closing quote."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error("name = 1\n" + source)
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn(expected, error.message)

    def test_unterminated_triple_string(self):
        error = run_expecting_error('s = """never ends\nprint(1)')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unterminated multi-line string", error.message)
        error = run_expecting_error('s = """never ends')
        self.assertIn("Unterminated multi-line string", error.message)

    def test_error_after_triple_string_has_right_line(self):
        error = run_expecting_error('s = """a\nb\nc"""\nprint(missing)')
        self.assertEqual(error.line, 4)
        self.assertIn("Variable 'missing' is not defined.", error.message)


class TestRangeV06(unittest.TestCase):
    def test_for_range_values(self):
        self.assertEqual(run_source("for n in range(4) { print(n) }"), "0\n1\n2\n3\n")
        self.assertEqual(run_source("for n in range(3, 0, -1) { print(n) }"), "3\n2\n1\n")
        self.assertEqual(run_source("for n in range(0) { print(n) }\nprint(\"done\")"), "done\n")

    def test_for_range_with_break_and_continue(self):
        source = (
            "out = []\nfor n in range(1, 10) {\n    if n % 2 == 0 { continue }\n"
            "    if n > 7 { break }\n    append(out, n)\n}\nprint(out)\n"
        )
        self.assertEqual(run_source(source), "[1, 3, 5, 7]\n")

    def test_for_range_arguments_evaluated_once(self):
        source = (
            "calls = [0]\nfn limit() {\n    calls[0] += 1\n    return 3\n}\n"
            "total = 0\nfor n in range(limit()) { total += n }\nprint(total, calls[0])\n"
        )
        self.assertEqual(run_source(source), "3 1\n")

    def test_for_range_errors_match_builtin(self):
        for source, expected in [
            ("for n in range(1, 5, 0) { print(n) }", "'range' step cannot be 0."),
            ('for n in range("a") { print(n) }', "'range' expects numbers, but got a string."),
            ("for n in range(1.5) { print(n) }", "'range' expects whole numbers, but got 1.5."),
        ]:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_range_outside_for_is_still_a_list(self):
        self.assertEqual(
            run_source("numbers = range(3)\nappend(numbers, 9)\nprint(numbers, type(numbers))"),
            "[0, 1, 2, 9] list\n",
        )

    def test_reassigned_range_is_respected(self):
        source = "fn my_range(n) { return [7, 8] }\nrange = my_range\nfor x in range(5) { print(x) }\n"
        self.assertEqual(run_source(source), "7\n8\n")

    def test_function_with_range_parameter_is_respected(self):
        source = "fn show(range) {\n    for x in range {\n        print(x)\n    }\n}\nshow([4, 5])\n"
        self.assertEqual(run_source(source), "4\n5\n")


class TestFilesAndCliV06(unittest.TestCase):
    def test_files_write_read_append_exists(self):
        with tempfile.TemporaryDirectory() as folder:
            source = (
                "import files\n"
                'print(files.exists("notes.txt"))\n'
                'files.write("notes.txt", "Hello\\n")\n'
                'files.append("notes.txt", "World\\n")\n'
                'print(files.exists("notes.txt"), files.exists("other.txt"))\n'
                'print(files.read("notes.txt"))\n'
            )
            self.assertEqual(run_source(source, cwd=folder), "false\ntrue false\nHello\nWorld\n\n")
            self.assertEqual(Path(folder, "notes.txt").read_text(encoding="utf-8"), "Hello\nWorld\n")

    def test_files_write_replaces(self):
        with tempfile.TemporaryDirectory() as folder:
            source = 'import files\nfiles.write("a.txt", "one")\nfiles.write("a.txt", "two")\nprint(files.read("a.txt"))'
            self.assertEqual(run_source(source, cwd=folder), "two\n")

    def test_files_reads_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "data.txt").write_text("café\n", encoding="utf-8")
            self.assertEqual(run_source('import files\nprint(files.read("data.txt"))', cwd=folder), "café\n\n")

    def test_files_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            error = run_expecting_error('import files\nfiles.read("missing.txt")', cwd=folder)
            self.assertEqual(error.message, "File 'missing.txt' was not found.")
            self.assertTrue(any(name == "main" for name, _, _ in error.trace))

    def test_files_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "bad.bin").write_bytes(b"\xff\xfe\x00")
            error = run_expecting_error('import files\nfiles.read("bad.bin")', cwd=folder)
            self.assertEqual(error.message, "File 'bad.bin' is not valid UTF-8 text.")

    def test_files_write_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            error = run_expecting_error('import files\nfiles.write("no_such_folder/a.txt", "x")', cwd=folder)
            self.assertIn("Could not write file 'no_such_folder/a.txt':", error.message)
            error = run_expecting_error('import files\nfiles.write("a.txt", 5)', cwd=folder)
            self.assertEqual(error.message, "files.write needs text as a string, but got number.")
            error = run_expecting_error('import files\nfiles.append("a.txt", 5)', cwd=folder)
            self.assertEqual(error.message, "files.append needs text as a string, but got number.")
            error = run_expecting_error("import files\nfiles.read(5)", cwd=folder)
            self.assertEqual(error.message, "files.read needs a file path as a string, but got number.")

    def test_cli_exit_code(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "stop.bibo"
            path.write_text('print("before")\nexit(3)\nprint("after")\n', encoding="utf-8")
            result = run_cli(str(path))
        self.assertEqual(result.returncode, 3)
        self.assertEqual(result.stdout, "before\n")
        self.assertEqual(result.stderr, "")

    def test_exit_default_and_not_caught_by_try(self):
        with self.assertRaises(BiboExit) as caught:
            run_source("exit()")
        self.assertEqual(caught.exception.code, 0)
        with self.assertRaises(BiboExit) as caught:
            run_source('try {\n    exit(4)\n} catch err {\n    print("caught")\n}\nprint("after")')
        self.assertEqual(caught.exception.code, 4)

    def test_exit_errors(self):
        self.assertIn("'exit' expects whole numbers, but got 1.5.", run_expecting_error("exit(1.5)").message)
        self.assertIn("'exit' accepts at most 1 argument, but got 2.", run_expecting_error("exit(1, 2)").message)

    def test_args_default_empty(self):
        self.assertEqual(run_source("print(args, len(args))"), "[] 0\n")

    def test_is_number(self):
        source = (
            'print(is_number(5), is_number("3.5"), is_number("-2"), is_number(" 12 "))\n'
            'print(is_number("abc"), is_number(""), is_number(true), is_number(null), is_number([1]))\n'
        )
        self.assertEqual(run_source(source), "true true true true\nfalse false false false false\n")

    def test_help_mentions_arguments(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("bibo <file.bibo>", result.stdout)
        self.assertIn("[arguments...]", result.stdout)


class TestBuiltinsV06(unittest.TestCase):
    def test_len_and_type_for_maps(self):
        self.assertEqual(run_source('print(len({"a": 1, "b": 2}), type({}), type({"a": 1}))'), "2 map map\n")

    def test_stdlib_map_filter_reduce_zip(self):
        source = (
            "import lists\n"
            "fn double(x) { return x * 2 }\n"
            "fn add(a, b) { return a + b }\n"
            "fn even(x) { return x % 2 == 0 }\n"
            "print(lists.map([1, 2, 3], double))\n"
            "print(lists.filter([1, 2, 3, 4], even))\n"
            "print(lists.reduce([1, 2, 3, 4], add, 0))\n"
            "print(lists.zip([1, 2, 3], [\"a\", \"b\"]))\n"
        )
        self.assertEqual(run_source(source), '[2, 4, 6]\n[2, 4]\n10\n[[1, "a"], [2, "b"]]\n')

    def test_stdlib_higher_order_with_builtin_function(self):
        self.assertEqual(run_source("import lists\nprint(lists.map([1, 2, 3], str))"), '["1", "2", "3"]\n')

    def test_stdlib_higher_order_errors(self):
        cases = [
            ("import lists\nlists.map([1], 5)", "lists.map needs a function, but got number."),
            ("import lists\nlists.filter(5, str)", "lists.filter needs a list, but got number."),
            ("import lists\nlists.reduce([1], 5, 0)", "lists.reduce needs a function, but got number."),
            ("import lists\nlists.zip(5, [])", "lists.zip needs a list, but got number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_stdlib_text_helpers(self):
        source = (
            "import text\n"
            'print(text.count("banana", "an"), text.count("aaaa", "aa"), text.count("abc", "x"))\n'
            'print(text.title("hello world, bibo 2code"), text.title(""))\n'
            'print("[" + text.pad_left("7", 3, "0") + "]", "[" + text.pad_right("ab", 5, ".") + "]")\n'
            'print(text.pad_left("long", 2, "-"), text.pad_right("ab", 4, "x"))\n'
            'print(text.lines("a\\r\\nb\\n"), text.lines("a\\n\\n"), text.lines(""), text.lines("one"))\n'
            'print(text.slice("bibo", 1, 3), text.slice("bibo", -2, 4), text.slice("bibo", 3, 1))\n'
        )
        self.assertEqual(
            run_source(source),
            '2 2 0\nHello World, Bibo 2code \n[007] [ab...]\nlong abxx\n'
            '["a", "b"] ["a", ""] [] ["one"]\nib bo \n',
        )

    def test_stdlib_text_helper_errors(self):
        cases = [
            ('import text\ntext.count("a", "")', "text.count needs a piece of text to count, but got an empty string."),
            ('import text\ntext.pad_left(5, 3, "0")', "text.pad_left needs a string, but got number."),
            ('import text\ntext.pad_left("a", "3", "0")', "text.pad_left needs a whole number width, but got 3."),
            ('import text\ntext.pad_left("a", 3, "ab")', "text.pad_left needs a fill of exactly one character, but got 2."),
            ('import text\ntext.pad_right("a", 3.5, "0")', "text.pad_right needs a whole number width, but got 3.5."),
            ('import text\ntext.pad_right("a", 3, "")', "text.pad_right needs a fill of exactly one character, but got 0."),
            ("import text\ntext.slice(5, 1, 2)", "text.slice needs a string, but got number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_expecting_error(source).message, expected)

    def test_math_idiv(self):
        source = "import math\nprint(math.idiv(7, 2), math.idiv(-7, 2), math.idiv(9, 3), math.floor(7 / 2))"
        self.assertEqual(run_source(source), "3 -4 3 3\n")
        error = run_expecting_error("import math\nmath.idiv(1, 0)")
        self.assertEqual(error.message, "math.idiv cannot divide by zero.")
        error = run_expecting_error('import math\nmath.idiv("a", 2)')
        self.assertEqual(error.message, "math.idiv needs a number, but got string.")

    def test_string_helpers_suggestion(self):
        error = run_expecting_error('import text\ntext.uper("a")')
        self.assertIn("Module 'text' has no member 'uper'. Did you mean 'upper'?", error.message)


class TestSuggestionsAndReplV06(unittest.TestCase):
    def test_undefined_variable_suggestion(self):
        error = run_expecting_error("total = 1\nprint(totl)")
        self.assertEqual(
            error.message,
            "Variable 'totl' is not defined. Create it first with 'totl = ...'. Did you mean 'total'?",
        )

    def test_undefined_function_suggestion(self):
        error = run_expecting_error("pritn(1)")
        self.assertIn("Function 'pritn' is not defined.", error.message)
        self.assertIn("Did you mean 'print'?", error.message)

    def test_no_suggestion_for_unrelated_name(self):
        error = run_expecting_error("print(zzzzzz)")
        self.assertEqual(
            error.message,
            "Variable 'zzzzzz' is not defined. Create it first with 'zzzzzz = ...'.",
        )

    def test_repl_new_features(self):
        out = io.StringIO()
        code = (
            'items = [1, 2, 3]\n'
            'items[1:3]\n'
            'm = {"a": 1}\n'
            "m\n"
            'f"value {m["a"]}"\n'
            'try { error("boom") } catch e { print(e) }\n'
            'total = 0\n'
            'for n in range(4) { total += n }\n'
            'total\n'
        )
        run_repl(stdin=io.StringIO(code), stdout=out)
        text = out.getvalue()
        self.assertIn("[2, 3]\n", text)
        self.assertIn('{"a": 1}\n', text)
        self.assertIn('"value 1"\n', text)
        self.assertIn("boom\n", text)
        self.assertIn("6\n", text)


if __name__ == "__main__":
    unittest.main()
