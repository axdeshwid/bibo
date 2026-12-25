"""Bibo v0.1.0 test suite.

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
        self.assertIn("'+' needs two numbers or two strings", error.message)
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
        self.assertIn("'+' needs two numbers or two strings", error.message)

    def test_booleans_are_not_numbers(self):
        error = run_expecting_error("print(true + 1)")
        self.assertIn("'+' needs two numbers or two strings", error.message)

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
        self.assertIn("'len' expects a string, but got a number", error.message)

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
            },
        )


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

    def test_version(self):
        result = run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Bibo 0.1.0\n")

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
