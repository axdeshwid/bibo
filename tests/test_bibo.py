"""Bibo v0.3.0 test suite.

Run from the project root with:

    python -m unittest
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
from bibo.repl import run_repl

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = PROJECT_ROOT / "examples"


def run_source(source: str, stdin: str = "") -> str:
    """Run Bibo source code and return everything it printed."""
    stdout = io.StringIO()
    run(source, stdout=stdout, stdin=io.StringIO(stdin))
    return stdout.getvalue()


def run_expecting_error(source: str, stdin: str = "") -> BiboError:
    """Run source code that must fail and return the error it raised."""
    stdout = io.StringIO()
    try:
        run(source, stdout=stdout, stdin=io.StringIO(stdin))
    except BiboError as error:
        return error
    raise AssertionError(f"Expected an error, but the program ran fine: {source!r}\nOutput: {stdout.getvalue()!r}")


def run_repl_text(lines: list[str]) -> str:
    stdout = io.StringIO()
    run_repl(stdin=io.StringIO("".join(lines)), stdout=stdout)
    return stdout.getvalue()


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


# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------

class TestArithmetic(unittest.TestCase):
    def test_addition_and_subtraction(self):
        self.assertEqual(run_source("print(10 + 5 - 3)"), "12\n")

    def test_multiplication_has_higher_precedence(self):
        self.assertEqual(run_source("print(2 + 3 * 4)"), "14\n")

    def test_parentheses_override_precedence(self):
        self.assertEqual(run_source("print((2 + 3) * 4)"), "20\n")

    def test_division_can_be_decimal(self):
        self.assertEqual(run_source("print(10 / 4)"), "2.5\n")

    def test_exact_division_is_shown_without_point_zero(self):
        self.assertEqual(run_source("print(6 / 2)"), "3\n")

    def test_modulo(self):
        self.assertEqual(run_source("print(10 % 3)"), "1\n")

    def test_unary_minus(self):
        self.assertEqual(run_source("print(-5 + 2)"), "-3\n")

    def test_unary_minus_with_parentheses(self):
        self.assertEqual(run_source("print(-(2 + 3))"), "-5\n")

    def test_decimal_numbers(self):
        self.assertEqual(run_source("print(0.5 + 1.25)"), "1.75\n")

    def test_float_representation(self):
        self.assertEqual(run_source("print(0.1 + 0.2)"), "0.30000000000000004\n")

    def test_big_integers_stay_exact(self):
        self.assertEqual(run_source("print(2 * 1000000000)"), "2000000000\n")

    def test_division_by_zero(self):
        error = run_expecting_error("print(10 / 0)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Division by zero", error.message)
        self.assertEqual(error.line, 1)

    def test_modulo_by_zero(self):
        error = run_expecting_error("print(10 % 0)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("modulo", error.message)

    def test_untaken_branch_is_not_evaluated(self):
        self.assertEqual(run_source('if false {\n    print(1 / 0)\n}\nprint("ok")'), "ok\n")


# ---------------------------------------------------------------------------
# Strings
# ---------------------------------------------------------------------------

class TestStrings(unittest.TestCase):
    def test_concatenation(self):
        self.assertEqual(run_source('print("Mer" + "haba")'), "Merhaba\n")

    def test_single_quotes(self):
        self.assertEqual(run_source("print('hello')"), "hello\n")

    def test_escape_newline_and_tab(self):
        self.assertEqual(run_source('print("a\\nb")'), "a\nb\n")
        self.assertEqual(run_source('print("a\\tb")'), "a\tb\n")

    def test_escape_quotes(self):
        self.assertEqual(run_source('print("she said: \\"hi\\"")'), 'she said: "hi"\n')
        self.assertEqual(run_source("print('it\\'s ok')"), "it's ok\n")

    def test_escape_backslash(self):
        self.assertEqual(run_source('print("a\\\\b")'), "a\\b\n")

    def test_unicode_text(self):
        self.assertEqual(run_source('print("héllo 世界")'), "héllo 世界\n")

    def test_empty_string(self):
        self.assertEqual(run_source('print("", "end")'), " end\n")

    def test_url_is_not_a_comment(self):
        self.assertEqual(run_source('print("http://example.com")'), "http://example.com\n")

    def test_comment_after_code(self):
        self.assertEqual(run_source('print("ok") // this is ignored'), "ok\n")

    def test_cannot_add_string_and_number(self):
        error = run_expecting_error('print("age: " + 5)')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("'+' needs two numbers, two strings or two lists", error.message)
        self.assertIn("str(number)", error.message)

    def test_cannot_subtract_strings(self):
        error = run_expecting_error('print("a" - "b")')
        self.assertIn("'-' needs two numbers", error.message)

    def test_string_comparison(self):
        self.assertEqual(run_source('print("abc" < "abd", "a" == "a", "a" != "b")'), "true true true\n")


# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------

class TestVariables(unittest.TestCase):
    def test_assignment_and_print(self):
        self.assertEqual(run_source("age = 20\nprint(age)"), "20\n")

    def test_reassignment(self):
        self.assertEqual(run_source("x = 1\nx = x + 5\nprint(x)"), "6\n")

    def test_identifier_with_underscore_and_digits(self):
        self.assertEqual(run_source("item_2 = 7\nprint(item_2)"), "7\n")

    def test_unicode_identifiers(self):
        self.assertEqual(run_source("yaş = 16\nprint(yaş)"), "16\n")

    def test_undefined_variable(self):
        error = run_expecting_error("print(1)\nprint(x)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Variable 'x' is not defined", error.message)
        self.assertEqual(error.line, 2)

    def test_keywords_cannot_be_variable_names(self):
        for source in ("if = 5", "else = 1", "while = 2", "true = 3", "null = 4", "and = 5"):
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn("keyword", error.message)

    def test_single_equals_in_condition_is_caught(self):
        error = run_expecting_error("x = 5\nif x = 5 {\n    print(1)\n}")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Use '=='", error.message)
        self.assertEqual(error.line, 2)

    def test_assignment_inside_block_is_visible_outside(self):
        self.assertEqual(run_source("if true {\n    x = 10\n}\nprint(x)"), "10\n")

    def test_comments_and_blank_lines(self):
        source = "// first line is a comment\n\nx = 3 // trailing comment\n\n// another comment\nprint(x)\n"
        self.assertEqual(run_source(source), "3\n")

    def test_file_without_trailing_newline(self):
        self.assertEqual(run_source("print(1)"), "1\n")

    def test_windows_line_endings(self):
        self.assertEqual(run_source("x = 1\r\nprint(x + 1)\r\n"), "2\n")

    def test_semicolons_separate_statements(self):
        self.assertEqual(run_source("x = 1; y = 2; print(x + y);"), "3\n")
        self.assertEqual(run_source("print(1); print(2)"), "1\n2\n")


# ---------------------------------------------------------------------------
# Booleans and logic
# ---------------------------------------------------------------------------

class TestLogic(unittest.TestCase):
    def test_boolean_printing(self):
        self.assertEqual(run_source("print(true, false)"), "true false\n")

    def test_comparisons(self):
        self.assertEqual(
            run_source("print(1 < 2, 2 <= 2, 3 > 4, 4 >= 5, 5 == 5, 5 != 5)"),
            "true true false false true false\n",
        )

    def test_and_or_not(self):
        source = "print(true and true, true and false, false or true, false or false, not true, not false)"
        self.assertEqual(run_source(source), "true false true false false true\n")

    def test_precedence(self):
        self.assertEqual(run_source("print(true or false and false)"), "true\n")
        self.assertEqual(run_source("print((true or false) and false)"), "false\n")
        self.assertEqual(run_source("print(not 1 == 2)"), "true\n")
        self.assertEqual(run_source("print(not (true and false))"), "true\n")
        self.assertEqual(run_source("print(not true and false)"), "false\n")

    def test_short_circuit_and(self):
        self.assertEqual(run_source("print(false and 1 / 0 == 0)"), "false\n")

    def test_short_circuit_or(self):
        self.assertEqual(run_source("print(true or 1 / 0 == 0)"), "true\n")

    def test_equality_across_types(self):
        source = 'print(1 == "1", 1 == true, null == null, null == 0, 1 != "1", 1.0 == 1)'
        self.assertEqual(run_source(source), "false false true false true true\n")

    def test_and_requires_booleans(self):
        error = run_expecting_error("print(1 and true)")
        self.assertIn("'and' needs true/false values", error.message)

    def test_or_requires_booleans(self):
        error = run_expecting_error("print(false or 1)")
        self.assertIn("'or' needs true/false values", error.message)

    def test_short_circuit_or_skips_right_side_even_if_it_is_invalid(self):
        self.assertEqual(run_source("print(true or 1)"), "true\n")

    def test_not_requires_boolean(self):
        error = run_expecting_error("print(not 1)")
        self.assertIn("'not' needs a true/false value", error.message)

    def test_null_printing(self):
        self.assertEqual(run_source("print(null)"), "null\n")

    def test_no_arithmetic_with_null(self):
        error = run_expecting_error("print(null + 1)")
        self.assertIn("'+' needs two numbers, two strings or two lists", error.message)

    def test_booleans_are_not_numbers(self):
        error = run_expecting_error("print(true + 1)")
        self.assertIn("'+' needs two numbers, two strings or two lists", error.message)

    def test_unary_minus_on_boolean(self):
        error = run_expecting_error("print(-true)")
        self.assertIn("Unary '-' works only on numbers", error.message)


# ---------------------------------------------------------------------------
# if / else if / else
# ---------------------------------------------------------------------------

class TestIf(unittest.TestCase):
    def test_true_branch_runs(self):
        self.assertEqual(run_source('if 3 > 2 {\n    print("yes")\n}'), "yes\n")

    def test_false_branch_does_not_run(self):
        self.assertEqual(run_source('if 1 > 2 {\n    print("no")\n}'), "")

    def test_else_branch(self):
        source = 'if 1 > 2 {\n    print("a")\n} else {\n    print("b")\n}\n'
        self.assertEqual(run_source(source), "b\n")

    def test_else_branch_skipped_when_if_is_true(self):
        source = 'if 2 > 1 {\n    print("a")\n} else {\n    print("b")\n}\n'
        self.assertEqual(run_source(source), "a\n")

    def test_else_if_chain(self):
        source = (
            'score = 75\n'
            'if score >= 90 { print("A") } else if score >= 70 { print("B") } else { print("C") }\n'
        )
        self.assertEqual(run_source(source), "B\n")

    def test_nested_if(self):
        source = (
            "x = 10\n"
            "if x > 0 {\n"
            "    if x % 2 == 0 {\n"
            '        print("positive even")\n'
            "    } else {\n"
            '        print("positive odd")\n'
            "    }\n"
            "} else {\n"
            '    print("not positive")\n'
            "}\n"
        )
        self.assertEqual(run_source(source), "positive even\n")

    def test_one_line_block(self):
        self.assertEqual(run_source('if true { print("one line") }'), "one line\n")

    def test_else_on_its_own_line(self):
        source = 'if false {\n    print("a")\n}\nelse {\n    print("b")\n}\n'
        self.assertEqual(run_source(source), "b\n")

    def test_opening_brace_on_next_line(self):
        source = 'if true\n{\n    print("ok")\n}\n'
        self.assertEqual(run_source(source), "ok\n")

    def test_statement_after_block_on_same_line(self):
        self.assertEqual(run_source("if true { print(1) } print(2)"), "1\n2\n")

    def test_condition_must_be_boolean(self):
        error = run_expecting_error('if 1 {\n    print("a")\n}')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("'if' condition must be true or false", error.message)
        self.assertIn("a number", error.message)
        self.assertEqual(error.line, 1)

    def test_condition_undefined_variable(self):
        error = run_expecting_error("if x { }")
        self.assertIn("Variable 'x' is not defined", error.message)

    def test_unclosed_block(self):
        error = run_expecting_error('if true {\n    print("a")\n')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("never closed: expected '}'", error.message)
        self.assertEqual(error.line, 1)

    def test_unexpected_else(self):
        error = run_expecting_error("else { print(1) }")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unexpected 'else'", error.message)
        self.assertEqual(error.line, 1)

    def test_unexpected_closing_brace(self):
        error = run_expecting_error("print(1)\n}")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unexpected '}'", error.message)
        self.assertEqual(error.line, 2)

    def test_missing_brace_after_if(self):
        error = run_expecting_error("if true print(1)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected '{' after the 'if' condition, but found 'print'", error.message)

    def test_missing_brace_after_else(self):
        error = run_expecting_error("if true { } else print(1)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected '{' or 'if' after 'else'", error.message)

    def test_missing_brace_on_next_line(self):
        error = run_expecting_error("if true\nprint(1)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected '{' after the 'if' condition, but found 'print'", error.message)
        self.assertEqual(error.line, 2)

    def test_one_line_if_else_if_else(self):
        source = 'n = 4\nif n == 1 { print("one") } else if n == 2 { print("two") } else { print("many") }\n'
        self.assertEqual(run_source(source), "many\n")


# ---------------------------------------------------------------------------
# while
# ---------------------------------------------------------------------------

class TestWhile(unittest.TestCase):
    def test_countdown(self):
        source = "count = 3\nwhile count > 0 {\n    print(count)\n    count = count - 1\n}\nprint(count)\n"
        self.assertEqual(run_source(source), "3\n2\n1\n0\n")

    def test_loop_that_never_runs(self):
        source = 'while false {\n    print("never")\n}\nprint("done")'
        self.assertEqual(run_source(source), "done\n")

    def test_nested_loops(self):
        source = (
            "row = 1\n"
            "while row <= 3 {\n"
            '    stars = ""\n'
            "    count = 1\n"
            "    while count <= row {\n"
            '        stars = stars + "*"\n'
            "        count = count + 1\n"
            "    }\n"
            "    print(stars)\n"
            "    row = row + 1\n"
            "}\n"
        )
        self.assertEqual(run_source(source), "*\n**\n***\n")

    def test_condition_is_checked_again_each_time(self):
        self.assertEqual(run_source("x = 0\nwhile x < 5 {\n    x = x + 2\n}\nprint(x)"), "6\n")

    def test_one_line_while(self):
        self.assertEqual(run_source("x = 0; while x < 3 { x = x + 1 }; print(x)"), "3\n")

    def test_condition_must_be_boolean(self):
        error = run_expecting_error("while 5 {\n    print(1)\n}")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("'while' condition must be true or false", error.message)

    def test_unclosed_loop_block(self):
        error = run_expecting_error("while true {\n    print(1)\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("never closed: expected '}'", error.message)
        self.assertEqual(error.line, 1)

    def test_missing_brace_after_while(self):
        error = run_expecting_error("while true print(1)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected '{' after the 'while' condition", error.message)


# ---------------------------------------------------------------------------
# Built-in functions
# ---------------------------------------------------------------------------

class TestBuiltins(unittest.TestCase):
    def test_print_multiple_arguments(self):
        self.assertEqual(run_source('print("a", 1, true, null)'), "a 1 true null\n")

    def test_print_without_arguments_prints_empty_line(self):
        self.assertEqual(run_source("print()"), "\n")

    def test_number_formatting(self):
        self.assertEqual(run_source("print(1.0, 2.5, 6 / 2, 0.1 + 0.2)"), "1 2.5 3 0.30000000000000004\n")

    def test_input_with_prompt(self):
        source = 'name = input("Name: ")\nprint("Hello,", name)'
        self.assertEqual(run_source(source, stdin="Axdesh\n"), "Name: Hello, Axdesh\n")

    def test_input_without_prompt(self):
        self.assertEqual(run_source("print(input())", stdin="selam\n"), "selam\n")

    def test_input_strips_crlf(self):
        self.assertEqual(run_source("print(len(input()))", stdin="abc\r\n"), "3\n")

    def test_input_at_eof(self):
        error = run_expecting_error("input()")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("EOF", error.message)

    def test_input_too_many_arguments(self):
        error = run_expecting_error('input("a", "b")')
        self.assertIn("at most 1 argument", error.message)

    def test_len(self):
        self.assertEqual(run_source('print(len("Bibo"), len("a b"), len(""))'), "4 3 0\n")

    def test_len_rejects_numbers(self):
        error = run_expecting_error("len(5)")
        self.assertIn("'len' expects a string or a list, but got a number", error.message)

    def test_len_argument_count(self):
        self.assertIn("expects exactly 1 argument", run_expecting_error("len()").message)
        self.assertIn("expects exactly 1 argument, but got 2", run_expecting_error('len("a", "b")').message)

    def test_type(self):
        source = 'print(type(1), type(1.5), type("a"), type(true), type(null), type(print))'
        self.assertEqual(run_source(source), "number number string bool null function\n")

    def test_type_argument_count(self):
        self.assertIn("expects exactly 1 argument", run_expecting_error("type()").message)

    def test_str(self):
        source = 'print(str(5) + "!", str(true), str(null), str(2.5))'
        self.assertEqual(run_source(source), "5! true null 2.5\n")

    def test_num_conversions(self):
        source = 'print(num("42") + 1, num("3.5") * 2, num(7), num("  12  "), num("-4"))'
        self.assertEqual(run_source(source), "43 7 7 12 -4\n")

    def test_num_decimal(self):
        self.assertEqual(run_source('print(num("2.5"))'), "2.5\n")

    def test_num_invalid_string(self):
        error = run_expecting_error('num("abc")')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn('Cannot convert "abc" to a number', error.message)

    def test_num_rejects_boolean(self):
        error = run_expecting_error("num(true)")
        self.assertIn("'num' can only convert numbers and strings", error.message)

    def test_undefined_function(self):
        error = run_expecting_error("foo(1)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Function 'foo' is not defined", error.message)
        self.assertIn("print", error.message)

    def test_calling_a_non_function(self):
        error = run_expecting_error("x = 5\nx(1)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("'x' is not a function (it is a number)", error.message)
        self.assertEqual(error.line, 2)

    def test_shadowing_a_builtin(self):
        error = run_expecting_error("print = 5\nprint(1)")
        self.assertIn("'print' is not a function", error.message)

    def test_functions_are_values(self):
        self.assertEqual(run_source("print(print)"), "<function print>\n")
        self.assertEqual(run_source('say = print\nsay("hi")'), "hi\n")

    def test_names_are_case_sensitive(self):
        error = run_expecting_error("Print(1)")
        self.assertIn("Function 'Print' is not defined", error.message)


# ---------------------------------------------------------------------------
# Lists and indexing
# ---------------------------------------------------------------------------

class TestLists(unittest.TestCase):
    def test_list_literal_printing(self):
        self.assertEqual(run_source("print([1, 2, 3])"), "[1, 2, 3]\n")
        self.assertEqual(run_source("print([])"), "[]\n")

    def test_strings_inside_lists_are_quoted(self):
        self.assertEqual(run_source('print(["a", "b"])'), '["a", "b"]\n')
        self.assertEqual(run_source('print(["a", 1, true, null])'), '["a", 1, true, null]\n')
        self.assertEqual(run_source('print([1, "x", [true, "y"]])'), '[1, "x", [true, "y"]]\n')

    def test_trailing_comma(self):
        self.assertEqual(run_source("print([1, 2,])"), "[1, 2]\n")

    def test_multiline_list_literal(self):
        source = "numbers = [\n    1,\n    2,\n    3,\n]\nprint(numbers)"
        self.assertEqual(run_source(source), "[1, 2, 3]\n")

    def test_expressions_inside_list(self):
        self.assertEqual(run_source("x = 2\nprint([x, x * 2, x + 1])"), "[2, 4, 3]\n")

    def test_positive_indexing(self):
        self.assertEqual(run_source("items = [10, 20, 30]\nprint(items[0], items[1], items[2])"), "10 20 30\n")
        self.assertEqual(run_source("print([10, 20, 30][1])"), "20\n")

    def test_negative_indexing(self):
        self.assertEqual(run_source('items = ["a", "b", "c"]\nprint(items[-1], items[-3])'), "c a\n")

    def test_nested_indexing(self):
        self.assertEqual(run_source("m = [[1, 2], [3, 4]]\nprint(m[1][0], m[0][1])"), "3 2\n")

    def test_index_out_of_range(self):
        error = run_expecting_error("print([1, 2][5])")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("List index 5 is out of range for a list of length 2.", error.message)

    def test_negative_index_out_of_range(self):
        error = run_expecting_error("print([1, 2][-3])")
        self.assertIn("List index -3 is out of range for a list of length 2.", error.message)

    def test_index_must_be_a_number(self):
        error = run_expecting_error('print([1, 2]["0"])')
        self.assertIn("List indices must be numbers, but got a string.", error.message)

    def test_index_must_be_whole(self):
        error = run_expecting_error("print([1, 2][0.5])")
        self.assertIn("List indices must be whole numbers, but got 0.5.", error.message)

    def test_whole_float_index_works(self):
        self.assertEqual(run_source("print([10, 20][1.0])"), "20\n")

    def test_cannot_index_a_number(self):
        error = run_expecting_error("x = 5\nprint(x[0])")
        self.assertIn("Cannot index a number. Only lists and strings can be indexed.", error.message)
        self.assertEqual(error.line, 2)

    def test_index_assignment(self):
        source = "items = [1, 2, 3]\nitems[0] = 10\nitems[-1] = 30\nprint(items)"
        self.assertEqual(run_source(source), "[10, 2, 30]\n")

    def test_nested_index_assignment(self):
        source = "m = [[1, 2], [3, 4]]\nm[0][1] = 20\nprint(m)"
        self.assertEqual(run_source(source), "[[1, 20], [3, 4]]\n")

    def test_index_assignment_out_of_range(self):
        error = run_expecting_error("items = [1]\nitems[3] = 5")
        self.assertIn("List index 3 is out of range for a list of length 1.", error.message)

    def test_strings_cannot_be_changed(self):
        error = run_expecting_error('s = "abc"\ns[0] = "x"')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Strings cannot be changed", error.message)
        self.assertEqual(error.line, 2)

    def test_cannot_assign_to_index_of_number(self):
        error = run_expecting_error("x = 5\nx[0] = 1")
        self.assertIn("Only lists support index assignment", error.message)

    def test_lists_are_shared_through_variables(self):
        source = "a = [1, 2]\nb = a\nb[0] = 99\nprint(a[0], b[0], a == b)"
        self.assertEqual(run_source(source), "99 99 true\n")

    def test_separate_lists_are_independent(self):
        source = "a = [1]\nb = [1]\nappend(a, 2)\nprint(a, b)"
        self.assertEqual(run_source(source), "[1, 2] [1]\n")

    def test_concatenation_creates_a_new_list(self):
        source = "a = [1, 2]\nb = a + [3]\nprint(a, b, [] + [1])"
        self.assertEqual(run_source(source), "[1, 2] [1, 2, 3] [1]\n")

    def test_cannot_add_list_and_number(self):
        error = run_expecting_error("print([1] + 1)")
        self.assertIn("'+' needs two numbers, two strings or two lists, but got a list and a number.", error.message)

    def test_list_equality(self):
        source = 'print([1, 2] == [1, 2], [1, 2] == [1, 3], [1] == 1, [[1]] == [[1]], [1] == ["1"], [true] == [1])'
        self.assertEqual(run_source(source), "true false false true false false\n")

    def test_lists_cannot_be_ordered(self):
        error = run_expecting_error("print([1] < [2])")
        self.assertIn("'<' needs two numbers or two strings to compare", error.message)

    def test_type_and_len(self):
        self.assertEqual(run_source("print(type([]), type([1]), len([]), len([1, 2, 3]))"), "list list 0 3\n")

    def test_len_message_for_numbers(self):
        error = run_expecting_error("len(5)")
        self.assertIn("'len' expects a string or a list, but got a number.", error.message)

    def test_str_of_list(self):
        self.assertEqual(run_source('print(str(["a", 1]))'), '["a", 1]\n')


class TestListFunctions(unittest.TestCase):
    def test_append_changes_the_list(self):
        source = "items = [1]\nresult = append(items, 2)\nprint(items, result)"
        self.assertEqual(run_source(source), "[1, 2] null\n")

    def test_append_can_add_any_value(self):
        source = 'items = []\nappend(items, [1, 2])\nappend(items, "x")\nprint(items)'
        self.assertEqual(run_source(source), '[[1, 2], "x"]\n')

    def test_append_errors(self):
        self.assertIn(
            "'append' expects a list as its first argument, but got a number.",
            run_expecting_error("append(5, 1)").message,
        )
        self.assertIn("'append' expects exactly 2 arguments, but got 1.", run_expecting_error("append([1])").message)

    def test_pop_removes_and_returns_last(self):
        source = "items = [1, 2, 3]\nprint(pop(items), items)"
        self.assertEqual(run_source(source), "3 [1, 2]\n")

    def test_pop_on_empty_list(self):
        error = run_expecting_error("pop([])")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Cannot pop from an empty list.", error.message)

    def test_pop_errors(self):
        self.assertIn("'pop' expects a list, but got a string.", run_expecting_error('pop("abc")').message)
        self.assertIn("'pop' expects exactly 1 argument, but got 0.", run_expecting_error("pop()").message)

    def test_range(self):
        source = "print(range(4), range(1, 4), range(0, 10, 3), range(3, 0, -1), range(0))"
        self.assertEqual(run_source(source), "[0, 1, 2, 3] [1, 2, 3] [0, 3, 6, 9] [3, 2, 1] []\n")

    def test_range_errors(self):
        self.assertIn("'range' step cannot be 0.", run_expecting_error("range(1, 5, 0)").message)
        self.assertIn("'range' expects numbers, but got a string.", run_expecting_error('range("a")').message)
        self.assertIn("'range' expects whole numbers, but got 1.5.", run_expecting_error("range(1.5)").message)
        self.assertIn("'range' expects 1 to 3 arguments, but got 0.", run_expecting_error("range()").message)
        self.assertIn("'range' expects 1 to 3 arguments, but got 4.", run_expecting_error("range(1, 2, 3, 4)").message)

    def test_range_result_is_a_normal_list(self):
        source = "numbers = range(3)\nappend(numbers, 99)\nprint(numbers, len(numbers))"
        self.assertEqual(run_source(source), "[0, 1, 2, 99] 4\n")


class TestStringIndexing(unittest.TestCase):
    def test_string_indexing(self):
        self.assertEqual(run_source('print("hello"[0], "hello"[-1], "hello"[4])'), "h o o\n")

    def test_string_index_out_of_range(self):
        error = run_expecting_error('print("abc"[3])')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("String index 3 is out of range for a string of length 3.", error.message)

    def test_string_index_errors(self):
        self.assertIn(
            "String indices must be numbers, but got a boolean.",
            run_expecting_error('print("abc"[true])').message,
        )
        self.assertIn(
            "String indices must be whole numbers, but got 0.5.",
            run_expecting_error('print("abc"[0.5])').message,
        )

    def test_indexing_result_of_a_call(self):
        source = 'fn letters() {\n    return ["a", "b", "c"]\n}\nprint(letters()[2], letters()[-1])'
        self.assertEqual(run_source(source), "c c\n")


# ---------------------------------------------------------------------------
# for loops
# ---------------------------------------------------------------------------

class TestForLoops(unittest.TestCase):
    def test_loop_over_list(self):
        self.assertEqual(run_source("for n in [1, 2, 3] {\n    print(n)\n}"), "1\n2\n3\n")

    def test_loop_over_range(self):
        source = "total = 0\nfor n in range(1, 6) {\n    total = total + n\n}\nprint(total)"
        self.assertEqual(run_source(source), "15\n")

    def test_loop_over_string(self):
        self.assertEqual(run_source('for ch in "abc" {\n    print(ch)\n}'), "a\nb\nc\n")

    def test_loop_over_empty_list(self):
        self.assertEqual(run_source('for x in [] {\n    print("never")\n}\nprint("done")'), "done\n")

    def test_one_line_for(self):
        self.assertEqual(run_source("for n in [1, 2, 3] { print(n * n) }"), "1\n4\n9\n")

    def test_break(self):
        source = 'for n in [1, 2, 3, 4] {\n    if n == 3 { break }\n    print(n)\n}\nprint("after", n)'
        self.assertEqual(run_source(source), "1\n2\nafter 3\n")

    def test_continue(self):
        source = "for n in range(6) {\n    if n % 2 == 0 { continue }\n    print(n)\n}"
        self.assertEqual(run_source(source), "1\n3\n5\n")

    def test_nested_for_loops(self):
        source = "for a in [1, 2] {\n    for b in [10, 20] {\n        print(a, b)\n    }\n}"
        self.assertEqual(run_source(source), "1 10\n1 20\n2 10\n2 20\n")

    def test_break_only_leaves_inner_for_loop(self):
        source = (
            "for a in [1, 2] {\n"
            "    for b in [10, 20] {\n"
            "        if b == 20 { break }\n"
            "        print(a, b)\n"
            "    }\n"
            "}\n"
        )
        self.assertEqual(run_source(source), "1 10\n2 10\n")

    def test_loop_variable_keeps_last_value(self):
        self.assertEqual(run_source("for x in [10, 20] {\n}\nprint(x)"), "20\n")

    def test_loop_variable_inside_function_is_local(self):
        source = (
            "for n in [1, 2, 3] {\n"
            "}\n"
            "fn double_all(numbers) {\n"
            "    result = []\n"
            "    for n in numbers {\n"
            "        append(result, n * 2)\n"
            "    }\n"
            "    return result\n"
            "}\n"
            "print(double_all([1, 2, 3]), n)\n"
        )
        # The 'n' inside the function is local to that call and does not change
        # the global 'n' left over from the first loop.
        self.assertEqual(run_source(source), "[2, 4, 6] 3\n")

    def test_return_from_inside_for(self):
        source = (
            "fn first_even(numbers) {\n"
            "    for n in numbers {\n"
            "        if n % 2 == 0 { return n }\n"
            "    }\n"
            "    return null\n"
            "}\n"
            "print(first_even([1, 3, 4, 6]), first_even([1, 3]))\n"
        )
        self.assertEqual(run_source(source), "4 null\n")

    def test_sum_with_function_and_for(self):
        source = (
            "fn sum(numbers) {\n"
            "    total = 0\n"
            "    for n in numbers {\n"
            "        total = total + n\n"
            "    }\n"
            "    return total\n"
            "}\n"
            "print(sum([1, 2, 3, 4]))\n"
        )
        self.assertEqual(run_source(source), "10\n")

    def test_for_over_non_iterable(self):
        error = run_expecting_error("for x in 5 {\n    print(x)\n}")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("'for' can only loop over a list or a string, but got a number.", error.message)
        self.assertEqual(error.line, 1)

    def test_for_over_null(self):
        error = run_expecting_error("for x in null { }")
        self.assertIn("'for' can only loop over a list or a string, but got null.", error.message)

    def test_missing_in(self):
        error = run_expecting_error("for x [1, 2] { }")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected 'in' after the loop variable, but found '['.", error.message)

    def test_keyword_as_loop_variable(self):
        error = run_expecting_error("for if in [1] { }")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("'if' is a keyword and cannot be used as a loop variable name.", error.message)

    def test_missing_loop_variable(self):
        error = run_expecting_error("for 1 in [1] { }")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected a variable name after 'for', but found number (1).", error.message)

    def test_missing_brace_after_for(self):
        error = run_expecting_error("for x in [1] print(x)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected '{' after the 'for' expression, but found 'print'.", error.message)

    def test_unclosed_for_block(self):
        error = run_expecting_error("for x in [1] {\n    print(x)\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("never closed: expected '}'", error.message)
        self.assertEqual(error.line, 1)

    def test_in_and_for_are_keywords(self):
        self.assertIn("keyword", run_expecting_error("in = 5").message)
        self.assertIn("keyword", run_expecting_error("for = 5").message)


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------

class TestFunctions(unittest.TestCase):
    def test_simple_function(self):
        source = 'fn greet(name) {\n    return "Hello, " + name + "!"\n}\nprint(greet("Bibo"))'
        self.assertEqual(run_source(source), "Hello, Bibo!\n")

    def test_one_line_function(self):
        self.assertEqual(run_source("fn square(x) { return x * x }\nprint(square(7))"), "49\n")

    def test_function_without_return_gives_null(self):
        self.assertEqual(run_source("fn noop() {}\nprint(noop())"), "null\n")
        self.assertEqual(run_source("fn noop() {\n    x = 1\n}\nprint(noop())"), "null\n")

    def test_bare_return_gives_null(self):
        self.assertEqual(run_source("fn f() {\n    return\n}\nprint(f())"), "null\n")

    def test_locals_and_parameters(self):
        source = "fn add(a, b) {\n    result = a + b\n    return result\n}\nprint(add(2, 3))"
        self.assertEqual(run_source(source), "5\n")

    def test_no_parameters_call(self):
        self.assertEqual(run_source("fn answer() { return 42 }\nprint(answer())"), "42\n")

    def test_trailing_comma_in_parameters(self):
        self.assertEqual(run_source("fn add(a, b,) { return a + b }\nprint(add(1, 2))"), "3\n")

    def test_return_stops_the_function(self):
        source = 'fn check(n) {\n    if n < 0 { return "negative" }\n    return "ok"\n}\nprint(check(-1), check(5))'
        self.assertEqual(run_source(source), "negative ok\n")

    def test_return_from_inside_a_loop(self):
        source = (
            "fn first_square_over(limit) {\n"
            "    n = 1\n"
            "    while true {\n"
            "        if n * n > limit {\n"
            "            return n\n"
            "        }\n"
            "        n = n + 1\n"
            "    }\n"
            "}\n"
            "print(first_square_over(20))\n"
        )
        self.assertEqual(run_source(source), "5\n")

    def test_recursive_factorial(self):
        source = (
            "fn factorial(n) {\n"
            "    if n <= 1 {\n"
            "        return 1\n"
            "    }\n"
            "    return n * factorial(n - 1)\n"
            "}\n"
            "print(factorial(5), factorial(10))\n"
        )
        self.assertEqual(run_source(source), "120 3628800\n")

    def test_recursive_fibonacci(self):
        source = "fn fib(n) {\n    if n < 2 { return n }\n    return fib(n - 1) + fib(n - 2)\n}\nprint(fib(10))"
        self.assertEqual(run_source(source), "55\n")

    def test_mutual_recursion(self):
        source = (
            "fn is_even(n) {\n"
            "    if n == 0 { return true }\n"
            "    return is_odd(n - 1)\n"
            "}\n"
            "fn is_odd(n) {\n"
            "    if n == 0 { return false }\n"
            "    return is_even(n - 1)\n"
            "}\n"
            "print(is_even(10), is_odd(7), is_even(7))\n"
        )
        self.assertEqual(run_source(source), "true true false\n")

    def test_moderate_recursion_depth(self):
        source = "fn down(n) {\n    if n == 0 { return 0 }\n    return down(n - 1)\n}\nprint(down(50))"
        self.assertEqual(run_source(source), "0\n")

    def test_infinite_recursion_gives_a_clean_error(self):
        source = "fn down(n) {\n    if n == 0 { return 0 }\n    return down(n - 1)\n}\ndown(100000)"
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Maximum recursion depth exceeded", error.message)
        self.assertEqual(error.line, 3)

    def test_wrong_argument_count(self):
        error = run_expecting_error("fn add(a, b) { return a + b }\nadd(1)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Function 'add' expects 2 arguments, but got 1.", error.message)
        self.assertEqual(error.line, 2)

    def test_wrong_argument_count_singular(self):
        error = run_expecting_error("fn square(x) { return x * x }\nsquare()")
        self.assertIn("Function 'square' expects 1 argument, but got 0.", error.message)

    def test_arguments_are_evaluated_once_before_the_call(self):
        source = 'fn show(x) {\n    print("got", x)\n    return x\n}\nprint(show(1 + 2))'
        self.assertEqual(run_source(source), "got 3\n3\n")

    def test_functions_are_values(self):
        source = "fn add(a, b) { return a + b }\nplus = add\nprint(plus(2, 3), type(add), add)"
        self.assertEqual(run_source(source), "5 function <function add(a, b)>\n")

    def test_function_as_argument(self):
        source = (
            "fn apply(f, x) {\n"
            "    return f(x)\n"
            "}\n"
            "fn double(n) { return n * 2 }\n"
            "print(apply(double, 21))\n"
        )
        self.assertEqual(run_source(source), "42\n")

    def test_builtin_as_argument(self):
        source = 'fn apply(f, x) {\n    return f(x)\n}\nprint(apply(len, "Bibo"))'
        self.assertEqual(run_source(source), "4\n")

    def test_function_equality(self):
        source = "fn f() { return 1 }\ng = f\nprint(f == g, f == print, f != g)"
        self.assertEqual(run_source(source), "true false false\n")

    def test_function_can_shadow_a_builtin(self):
        source = "fn len(x) { return x + 1 }\nprint(len(41))"
        self.assertEqual(run_source(source), "42\n")


# ---------------------------------------------------------------------------
# Scopes and closures
# ---------------------------------------------------------------------------

class TestScopesAndClosures(unittest.TestCase):
    def test_function_can_read_outer_variable(self):
        source = "x = 10\nfn show() { print(x) }\nshow()"
        self.assertEqual(run_source(source), "10\n")

    def test_assignment_inside_function_creates_a_local(self):
        source = "x = 1\nfn change() {\n    x = 2\n}\nchange()\nprint(x)"
        self.assertEqual(run_source(source), "1\n")

    def test_local_variable_can_be_printed_inside_the_function(self):
        source = "x = 1\nfn change() {\n    x = 2\n    print(x)\n}\nchange()\nprint(x)"
        self.assertEqual(run_source(source), "2\n1\n")

    def test_new_variable_inside_function_does_not_leak(self):
        error = run_expecting_error("fn f() {\n    secret = 42\n}\nf()\nprint(secret)")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Variable 'secret' is not defined", error.message)
        self.assertEqual(error.line, 5)

    def test_parameter_does_not_leak(self):
        error = run_expecting_error("fn f(a) { return a }\nf(5)\nprint(a)")
        self.assertIn("Variable 'a' is not defined", error.message)

    def test_return_value_must_be_assigned_to_change_outer_variable(self):
        source = "count = 1\nfn increased(n) {\n    return n + 1\n}\ncount = increased(count)\nprint(count)"
        self.assertEqual(run_source(source), "2\n")

    def test_recursion_uses_fresh_locals_each_call(self):
        source = (
            'result = "global"\n'
            "fn factorial(n) {\n"
            "    result = 1\n"
            "    if n <= 1 { return 1 }\n"
            "    return n * factorial(n - 1)\n"
            "}\n"
            "print(factorial(5))\n"
            "print(result)\n"
        )
        self.assertEqual(run_source(source), "120\nglobal\n")

    def test_loop_and_if_do_not_create_new_scopes(self):
        source = "if true {\n    x = 1\n}\nwhile x < 3 {\n    x = x + 1\n}\nprint(x)"
        self.assertEqual(run_source(source), "3\n")

    def test_closure_remembers_outer_variable(self):
        source = (
            "fn make_adder(amount) {\n"
            "    fn add(number) {\n"
            "        return number + amount\n"
            "    }\n"
            "    return add\n"
            "}\n"
            "add5 = make_adder(5)\n"
            "add10 = make_adder(10)\n"
            "print(add5(3), add10(3))\n"
        )
        self.assertEqual(run_source(source), "8 13\n")

    def test_separate_closures_are_independent(self):
        source = (
            "fn make_adder(amount) {\n"
            "    fn add(number) { return number + amount }\n"
            "    return add\n"
            "}\n"
            "add1 = make_adder(1)\n"
            "add2 = make_adder(100)\n"
            "print(add1(5), add2(5), add1(0))\n"
        )
        self.assertEqual(run_source(source), "6 105 1\n")

    def test_nested_closures(self):
        source = (
            "fn a(x) {\n"
            "    fn b(y) {\n"
            "        fn c(z) {\n"
            "            return x + y + z\n"
            "        }\n"
            "        return c\n"
            "    }\n"
            "    return b\n"
            "}\n"
            "ab = a(1)\n"
            "abc = ab(2)\n"
            "print(abc(3))\n"
        )
        self.assertEqual(run_source(source), "6\n")


# ---------------------------------------------------------------------------
# break / continue
# ---------------------------------------------------------------------------

class TestBreakAndContinue(unittest.TestCase):
    def test_break_leaves_the_loop(self):
        source = "n = 0\nwhile true {\n    n = n + 1\n    if n == 3 { break }\n}\nprint(n)"
        self.assertEqual(run_source(source), "3\n")

    def test_continue_skips_to_the_next_iteration(self):
        source = (
            "n = 0\n"
            "total = 0\n"
            "while n < 10 {\n"
            "    n = n + 1\n"
            "    if n % 2 == 0 { continue }\n"
            "    total = total + n\n"
            "}\n"
            "print(total)\n"
        )
        self.assertEqual(run_source(source), "25\n")

    def test_break_only_exits_the_innermost_loop(self):
        source = (
            "row = 0\n"
            "while row < 3 {\n"
            "    row = row + 1\n"
            "    col = 0\n"
            "    while true {\n"
            "        col = col + 1\n"
            "        if col == 2 { break }\n"
            "    }\n"
            "    print(row, col)\n"
            "}\n"
        )
        self.assertEqual(run_source(source), "1 2\n2 2\n3 2\n")

    def test_continue_in_outer_loop(self):
        source = (
            "row = 0\n"
            "while row < 5 {\n"
            "    row = row + 1\n"
            "    if row % 2 == 0 { continue }\n"
            "    print(row)\n"
            "}\n"
        )
        self.assertEqual(run_source(source), "1\n3\n5\n")

    def test_break_and_continue_inside_a_function(self):
        source = (
            "fn sum_until_over(limit) {\n"
            "    total = 0\n"
            "    n = 0\n"
            "    while true {\n"
            "        n = n + 1\n"
            "        if n % 2 == 0 { continue }\n"
            "        if total + n > limit { break }\n"
            "        total = total + n\n"
            "    }\n"
            "    return total\n"
            "}\n"
            "print(sum_until_over(10))\n"
        )
        # 1 + 3 + 5 = 9; adding 7 would exceed 10, so the loop breaks.
        self.assertEqual(run_source(source), "9\n")


# ---------------------------------------------------------------------------
# Syntax errors
# ---------------------------------------------------------------------------

class TestSyntaxErrors(unittest.TestCase):
    def test_unclosed_call(self):
        error = run_expecting_error("print(1 + 2")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected ')' to close the call to 'print'", error.message)
        self.assertEqual(error.line, 1)

    def test_unclosed_parenthesis(self):
        error = run_expecting_error("x = (1 + 2\nprint(x)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected ')' to close this parenthesized expression", error.message)
        self.assertEqual((error.line, error.col), (1, 5))

    def test_extra_closing_parenthesis(self):
        error = run_expecting_error("print(1))")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected end of statement (newline or ';'), but found ')'", error.message)

    def test_unexpected_character(self):
        error = run_expecting_error("x = 5 ! 3")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unexpected character: '!'", error.message)
        self.assertEqual((error.line, error.col), (1, 7))

    def test_unterminated_string_at_end_of_file(self):
        error = run_expecting_error('print("hello')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unterminated string", error.message)
        self.assertEqual((error.line, error.col), (1, 7))

    def test_unterminated_string_at_end_of_line(self):
        error = run_expecting_error('print("hello\n')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unterminated string", error.message)
        self.assertEqual((error.line, error.col), (1, 7))

    def test_number_followed_by_letter(self):
        error = run_expecting_error("x = 12abc")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("number cannot be directly followed by a letter: '12abc'", error.message)
        self.assertEqual((error.line, error.col), (1, 5))

    def test_two_statements_on_one_line(self):
        error = run_expecting_error("x = 1 y = 2")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected end of statement (newline or ';')", error.message)

    def test_missing_expression_after_equals(self):
        error = run_expecting_error("x = \n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected an expression, but found end of line", error.message)
        self.assertEqual((error.line, error.col), (1, 5))

    def test_if_without_condition(self):
        error = run_expecting_error("if\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected an expression, but found end of line", error.message)

    def test_unknown_escape_sequence(self):
        error = run_expecting_error('print("a\\qb")')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unknown escape sequence: \\q", error.message)
        self.assertEqual(error.line, 1)

    def test_empty_program(self):
        self.assertEqual(run_source(""), "")

    def test_only_comments(self):
        self.assertEqual(run_source("// nothing here\n\n// really\n"), "")

    def test_hash_is_not_a_comment(self):
        error = run_expecting_error("print(1) # comment")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unexpected character: '#'", error.message)

    def test_return_outside_function(self):
        error = run_expecting_error("return 5")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("'return' can only be used inside a function", error.message)
        self.assertEqual(error.line, 1)

    def test_break_outside_loop(self):
        error = run_expecting_error("break")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("'break' can only be used inside a loop", error.message)

    def test_continue_outside_loop(self):
        error = run_expecting_error("continue")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("'continue' can only be used inside a loop", error.message)

    def test_break_inside_function_inside_loop_is_rejected(self):
        source = "while true {\n    fn f() {\n        break\n    }\n}\n"
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("'break' can only be used inside a loop", error.message)
        self.assertEqual(error.line, 3)

    def test_return_inside_if_inside_function_is_allowed(self):
        self.assertEqual(run_source("fn f() {\n    if true { return 1 }\n}\nprint(f())"), "1\n")

    def test_keyword_as_function_name(self):
        error = run_expecting_error("fn if() { }")
        self.assertIn("'if' is a keyword and cannot be used as a function name", error.message)

    def test_missing_function_name(self):
        error = run_expecting_error("fn 123() { }")
        self.assertIn("Expected a function name after 'fn', but found number (123)", error.message)

    def test_keyword_as_parameter_name(self):
        error = run_expecting_error("fn f(if) { }")
        self.assertIn("'if' is a keyword and cannot be used as a parameter name", error.message)

    def test_non_identifier_parameter(self):
        error = run_expecting_error("fn f(1) { }")
        self.assertIn("Expected a parameter name, but found number (1)", error.message)

    def test_duplicate_parameter_name(self):
        error = run_expecting_error("fn f(a, a) { return a }")
        self.assertIn("Duplicate parameter name 'a' in function 'f'", error.message)

    def test_unclosed_parameter_list(self):
        error = run_expecting_error("fn f(a { }")
        self.assertIn("Expected ')' to close the parameter list of 'f'", error.message)

    def test_missing_open_paren_after_function_name(self):
        error = run_expecting_error("fn f { }")
        self.assertIn("Expected '(' after the function name 'f'", error.message)

    def test_missing_function_body(self):
        error = run_expecting_error("fn f() print(1)")
        self.assertIn("Expected '{' to start the body of 'f', but found 'print'", error.message)

    def test_unclosed_function_body(self):
        error = run_expecting_error("fn f() {\n    return 1\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("never closed: expected '}'", error.message)
        self.assertEqual(error.line, 1)

    def test_fn_keyword_cannot_be_variable(self):
        error = run_expecting_error("fn = 5")
        self.assertIn("'fn' is a keyword and cannot be used as a variable name", error.message)

    def test_unclosed_list(self):
        error = run_expecting_error("x = [1, 2")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected ']' to close this list.", error.message)
        self.assertEqual((error.line, error.col), (1, 5))

    def test_missing_comma_in_list(self):
        error = run_expecting_error("x = [1 2]")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected ',' or ']' in the list, but found number (2).", error.message)

    def test_unclosed_index(self):
        error = run_expecting_error("x = [1]\nprint(x[0)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected ']' to close this index expression.", error.message)
        self.assertEqual(error.line, 2)

    def test_invalid_assignment_target(self):
        error = run_expecting_error("5 = x")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable or a list element.", error.message)

    def test_expression_cannot_be_an_assignment_target(self):
        error = run_expecting_error("x = 1\ny = 2\nx + y = 3")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable or a list element.", error.message)
        self.assertEqual(error.line, 3)

    def test_chained_assignment_is_rejected(self):
        error = run_expecting_error("x = y = 1")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Chained assignment is not supported", error.message)

    def test_multiline_function_call(self):
        self.assertEqual(run_source("print(\n    1,\n    2\n)"), "1 2\n")

    def test_format_error_shows_location_and_caret(self):
        source = 'if age = 18 {\n    print("ok")\n}\n'
        error = run_expecting_error(source)
        text = format_error(error, source, "test.bibo")
        self.assertIn("SyntaxError: Single '=' is for assignment. Use '==' to compare values.", text)
        self.assertIn("(test.bibo, line 1, column 8)", text)
        lines = text.splitlines()
        self.assertEqual(lines[1], "  1 | if age = 18 {")
        self.assertTrue(lines[2].endswith("^"))
        caret_index = lines[2].index("^")
        self.assertEqual(lines[1][caret_index], "=")


# ---------------------------------------------------------------------------
# REPL
# ---------------------------------------------------------------------------

class TestRepl(unittest.TestCase):
    def test_expression_is_echoed(self):
        output = run_repl_text(["2 + 3 * 4\n"])
        self.assertIn("14\n", output)

    def test_print_is_not_echoed_twice(self):
        output = run_repl_text(["print(5)\n"])
        self.assertIn("bibo> 5\nbibo> \n", output)
        self.assertEqual(output.count("5"), 1)

    def test_strings_are_echoed_in_quotes(self):
        self.assertIn('"abc"\n', run_repl_text(['"ab" + "c"\n']))

    def test_boolean_echo(self):
        self.assertIn("true\n", run_repl_text(["1 < 2\n"]))

    def test_multiline_block(self):
        lines = ["count = 2\n", "while count > 0 {\n", "    print(count)\n", "    count = count - 1\n", "}\n"]
        output = run_repl_text(lines)
        self.assertIn("2\n1\n", output)
        self.assertIn("  ... ", output)

    def test_variables_persist_between_lines(self):
        output = run_repl_text(["x = 10\n", "x + 5\n"])
        self.assertIn("15\n", output)

    def test_syntax_error_then_continue(self):
        output = run_repl_text(["1 +\n", "3 + 4\n"])
        self.assertIn("SyntaxError:", output)
        self.assertIn("7\n", output)

    def test_runtime_error_then_continue(self):
        output = run_repl_text(["x = 1\n", "y == 2\n", "x + 1\n"])
        self.assertIn("RuntimeError: Variable 'y' is not defined", output)
        self.assertIn("2\n", output)

    def test_one_line_if(self):
        self.assertIn('yes\n', run_repl_text(['if true { print("yes") }\n']))

    def test_stray_closing_brace(self):
        output = run_repl_text(["}\n", "1 + 1\n"])
        self.assertIn("SyntaxError: Unexpected '}'", output)
        self.assertIn("2\n", output)

    def test_unterminated_string_then_continue(self):
        output = run_repl_text(['print("abc\n', "1 + 1\n"])
        self.assertIn("Unterminated string", output)
        self.assertIn("2\n", output)

    def test_define_and_call_function(self):
        output = run_repl_text(["fn add(a, b) { return a + b }\n", "add(2, 3)\n"])
        self.assertIn("5\n", output)

    def test_multiline_function_definition(self):
        lines = ["fn square(x) {\n", "    return x * x\n", "}\n", "square(7)\n"]
        output = run_repl_text(lines)
        self.assertIn("49\n", output)

    def test_function_error_then_continue(self):
        output = run_repl_text(["fn add(a, b) { return a + b }\n", "add(1)\n", "add(1, 2)\n"])
        self.assertIn("RuntimeError: Function 'add' expects 2 arguments, but got 1.", output)
        self.assertIn("3\n", output)

    def test_return_outside_function_in_repl(self):
        output = run_repl_text(["return 5\n", "1 + 1\n"])
        self.assertIn("SyntaxError: 'return' can only be used inside a function.", output)
        self.assertIn("2\n", output)

    def test_multiline_list_and_indexing(self):
        lines = ["numbers = [\n", "    1,\n", "    2,\n", "    3,\n", "]\n", "len(numbers)\n", "numbers[-1]\n"]
        output = run_repl_text(lines)
        self.assertIn("  ... ", output)
        # 'len(numbers)' and 'numbers[-1]' both print 3
        self.assertTrue(output.endswith("3\nbibo> \n"))

    def test_for_loop_in_repl(self):
        lines = ["total = 0\n", "for n in [1, 2, 3] {\n", "    total = total + n\n", "}\n", "total\n"]
        self.assertIn("6\n", run_repl_text(lines))

    def test_multiline_call_in_repl(self):
        lines = ["print(\n", "    1,\n", "    2\n", ")\n"]
        self.assertIn("1 2\n", run_repl_text(lines))

    def test_list_is_echoed(self):
        self.assertIn('["a", "b"]\n', run_repl_text(['["a", "b"]\n']))

    def test_eof_exits_cleanly(self):
        output = run_repl_text([])
        self.assertIn("interactive shell", output)
        self.assertTrue(output.endswith("bibo> \n"))


# ---------------------------------------------------------------------------
# Examples
# ---------------------------------------------------------------------------

class TestExamples(unittest.TestCase):
    def load(self, name: str) -> str:
        return (EXAMPLES_DIR / name).read_text(encoding="utf-8")

    def test_hello(self):
        expected = "Hello, Bibo!\nI'm Axdesh and I'm building this language in the open.\n"
        self.assertEqual(run_source(self.load("hello.bibo")), expected)

    def test_factorial(self):
        self.assertEqual(run_source(self.load("factorial.bibo")), "5 factorial = 120\n")

    def test_even_or_odd_even(self):
        self.assertEqual(run_source(self.load("even_or_odd.bibo"), stdin="14\n"), "Enter a number: 14 is even.\n")

    def test_even_or_odd_odd(self):
        self.assertEqual(run_source(self.load("even_or_odd.bibo"), stdin="7\n"), "Enter a number: 7 is odd.\n")

    def test_star_triangle(self):
        self.assertEqual(run_source(self.load("star_triangle.bibo")), "*\n**\n***\n****\n*****\n")

    def test_sum_1_to_10(self):
        self.assertEqual(run_source(self.load("sum_1_to_10.bibo")), "The sum of numbers from 1 to 10 is 55\n")

    def test_fizzbuzz(self):
        expected = "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n"
        self.assertEqual(run_source(self.load("fizzbuzz.bibo")), expected)

    def test_functions(self):
        expected = "Hello, Bibo!\nHello, world!\n2 + 3 = 5\ndouble twice: 20\n"
        self.assertEqual(run_source(self.load("functions.bibo")), expected)

    def test_recursion(self):
        expected = "5! = 120\n10! = 3628800\nfib(10) = 55\n"
        self.assertEqual(run_source(self.load("recursion.bibo")), expected)

    def test_closures(self):
        self.assertEqual(run_source(self.load("closures.bibo")), "3 + 5 = 8\n3 + 10 = 13\n")

    def test_break_continue(self):
        self.assertEqual(run_source(self.load("break_continue.bibo")), "1\n3\n5\n7\n")

    def test_lists(self):
        expected = '["apple", "banana", "cherry"]\napple cherry\n["apple", "blueberry", "cherry"] 3 date\n'
        self.assertEqual(run_source(self.load("lists.bibo")), expected)

    def test_for_loop(self):
        self.assertEqual(run_source(self.load("for_loop.bibo")), "sum: 8\n")

    def test_times_table(self):
        expected = "".join(f"7 x {n} = {7 * n}\n" for n in range(1, 11))
        self.assertEqual(run_source(self.load("times_table.bibo")), expected)

    def test_todo_list(self):
        expected = "> Added: buy milk\n> - buy milk\n> TODO: buy milk\n"
        self.assertEqual(run_source(self.load("todo_list.bibo"), stdin="buy milk\nlist\ndone\n"), expected)

    def test_todo_list_empty(self):
        self.assertEqual(run_source(self.load("todo_list.bibo"), stdin="list\ndone\n"), "> Nothing to do yet.\n> ")

    def test_string_loop(self):
        expected = "programming has 3 vowels\nfirst letter: p | last letter: g\n"
        self.assertEqual(run_source(self.load("string_loop.bibo")), expected)

    def test_all_examples_are_covered(self):
        files = {path.name for path in EXAMPLES_DIR.glob("*.bibo")}
        self.assertEqual(
            files,
            {
                "hello.bibo",
                "factorial.bibo",
                "even_or_odd.bibo",
                "star_triangle.bibo",
                "sum_1_to_10.bibo",
                "fizzbuzz.bibo",
                "functions.bibo",
                "recursion.bibo",
                "closures.bibo",
                "break_continue.bibo",
                "lists.bibo",
                "for_loop.bibo",
                "times_table.bibo",
                "todo_list.bibo",
                "string_loop.bibo",
            },
        )


class TestBenchmarks(unittest.TestCase):
    def test_fib_benchmark_result(self):
        source = (PROJECT_ROOT / "benchmarks" / "fib.bibo").read_text(encoding="utf-8")
        self.assertEqual(run_source(source), "75025\n")

    def test_loop_benchmark_result(self):
        source = (PROJECT_ROOT / "benchmarks" / "loop.bibo").read_text(encoding="utf-8")
        self.assertEqual(run_source(source), "20000100000\n")


# ---------------------------------------------------------------------------
# Command line interface
# ---------------------------------------------------------------------------

class TestCommandLine(unittest.TestCase):
    def test_run_example_file(self):
        result = run_cli("examples/hello.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(
            result.stdout,
            "Hello, Bibo!\nI'm Axdesh and I'm building this language in the open.\n",
        )
        self.assertEqual(result.stderr, "")

    def test_example_with_input(self):
        result = run_cli("examples/even_or_odd.bibo", stdin="4\n")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, "Enter a number: 4 is even.\n")

    def test_run_recursion_example(self):
        result = run_cli("examples/recursion.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, "5! = 120\n10! = 3628800\nfib(10) = 55\n")

    def test_version(self):
        result = run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Bibo 0.3.0\n")

    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stdout)
        self.assertIn("python -m bibo <file.bibo>", result.stdout)

    def test_missing_file(self):
        result = run_cli("does_not_exist.bibo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("file not found", result.stderr)

    def test_unknown_option(self):
        result = run_cli("--nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown option", result.stderr)

    def test_two_files(self):
        result = run_cli("examples/hello.bibo", "examples/factorial.bibo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("only one file", result.stderr)

    def test_syntax_error_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.bibo"
            path.write_text("if true {\n    print(1)\n", encoding="utf-8")
            result = run_cli(str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("SyntaxError: This block was never closed: expected '}'.", result.stderr)
        self.assertIn("1 | if true {", result.stderr)
        self.assertIn("^", result.stderr)

    def test_runtime_error_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "boom.bibo"
            path.write_text("print(1 / 0)\n", encoding="utf-8")
            result = run_cli(str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("RuntimeError: Division by zero is not allowed.", result.stderr)
        self.assertIn("line 1", result.stderr)

    def test_repl_without_arguments(self):
        result = run_cli(stdin="2 + 2\n")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("4\n", result.stdout)


if __name__ == "__main__":
    unittest.main()
