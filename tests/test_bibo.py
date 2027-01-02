"""Bibo test suite (v0.1 to v0.6 language features).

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
from bibo import bytecode as bc
from bibo.compiler import compile_program
from bibo.lexer import Lexer
from bibo.parser import Parser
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


def run_source_in(folder, source: str, stdin: str = "") -> str:
    """Run Bibo source with local modules looked up in folder."""
    stdout = io.StringIO()
    run(source, stdout=stdout, stdin=io.StringIO(stdin), base_dir=folder)
    return stdout.getvalue()


def run_expecting_error_in(folder, source: str, stdin: str = "") -> BiboError:
    """Run source that must fail and return the error it raised."""
    stdout = io.StringIO()
    try:
        run(source, stdout=stdout, stdin=io.StringIO(stdin), base_dir=folder)
    except BiboError as error:
        return error
    raise AssertionError(f"Expected an error, but the program ran fine: {source!r}\nOutput: {stdout.getvalue()!r}")


def run_repl_text(lines: list[str]) -> str:
    stdout = io.StringIO()
    run_repl(stdin=io.StringIO("".join(lines)), stdout=stdout)
    return stdout.getvalue()


def compile_source(source: str):
    """Compile Bibo source and return the top-level Code object."""
    return compile_program(Parser(Lexer(source).tokenize()).parse())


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
        self.assertEqual(run_source('print("Hel" + "lo")'), "Hello\n")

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

    def test_plus_with_string_joins_as_text(self):
        self.assertEqual(run_source('print("age: " + 5)'), "age: 5\n")
        self.assertEqual(run_source('print(5 + " years")'), "5 years\n")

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
        self.assertEqual(run_source("café = 16\nprint(café)"), "16\n")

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

    def test_and_returns_an_operand(self):
        self.assertEqual(run_source("print(1 and 2)"), "2\n")
        self.assertEqual(run_source("print(0 and 2)"), "0\n")
        self.assertEqual(run_source('print("" and 2)'), "\n")
        self.assertEqual(run_source('print("a" and 2)'), "2\n")
        self.assertEqual(run_source('print(true and "yes")'), "yes\n")

    def test_or_returns_an_operand(self):
        self.assertEqual(run_source("print(0 or 5)"), "5\n")
        self.assertEqual(run_source('print("first" or "second")'), "first\n")
        self.assertEqual(run_source('print("" or "fallback")'), "fallback\n")
        self.assertEqual(run_source('print(null or false or 0 or "last")'), "last\n")

    def test_short_circuit_or_skips_right_side(self):
        self.assertEqual(run_source("print(true or 1 / 0 == 0)"), "true\n")
        self.assertEqual(run_source('print("left" or 1 / 0)'), "left\n")

    def test_not_uses_truthiness(self):
        source = 'print(not 1, not 0, not "x", not "", not [1], not [], not null, not true, not false)'
        self.assertEqual(run_source(source), "false true false true false true true false true\n")

    def test_null_printing(self):
        self.assertEqual(run_source("print(null)"), "null\n")

    def test_no_arithmetic_with_null(self):
        error = run_expecting_error("print(null + 1)")
        self.assertIn("'+' cannot combine null and a number", error.message)
        self.assertIn("Use two numbers, two lists, or a string", error.message)

    def test_booleans_are_not_numbers(self):
        error = run_expecting_error("print(true + 1)")
        self.assertIn("'+' cannot combine a boolean and a number", error.message)
        self.assertIn("Use two numbers, two lists, or a string", error.message)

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

    def test_condition_uses_truthiness(self):
        source = (
            'if 1 { print("number is true") }\n'
            'if 0 { print("zero is true") } else { print("zero is false") }\n'
            'if "yes" { print("text is true") }\n'
            'if "" { print("empty is true") } else { print("empty is false") }\n'
        )
        self.assertEqual(
            run_source(source),
            "number is true\nzero is false\ntext is true\nempty is false\n",
        )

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

    def test_condition_uses_truthiness(self):
        source = 'x = 3\nwhile x {\n    print(x)\n    x = x - 1\n}\nprint("done")\n'
        self.assertEqual(run_source(source), "3\n2\n1\ndone\n")

    def test_empty_list_condition_is_false(self):
        source = 'while [] {\n    print("never")\n}\nprint("skipped")\n'
        self.assertEqual(run_source(source), "skipped\n")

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
        self.assertEqual(run_source("print(input())", stdin="hello\n"), "hello\n")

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
        self.assertIn("'len' expects a string, a list or a map, but got a number", error.message)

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
        self.assertIn("Cannot index a number. Only lists, strings and maps can be indexed.", error.message)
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
        self.assertIn("Only lists and maps support index assignment", error.message)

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
        self.assertIn("'+' cannot combine a list and a number.", error.message)
        self.assertIn("Use two numbers, two lists, or a string to join values as text.", error.message)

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
        self.assertIn("'len' expects a string, a list or a map, but got a number.", error.message)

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
        self.assertIn("'for' can only loop over a list, a string or a map, but got a number.", error.message)
        self.assertEqual(error.line, 1)

    def test_for_over_null(self):
        error = run_expecting_error("for x in null { }")
        self.assertIn("'for' can only loop over a list, a string or a map, but got null.", error.message)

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
        self.assertIn("Expected an expression, but found end of file", error.message)
        self.assertEqual((error.line, error.col), (2, 1))

    def test_if_without_condition(self):
        error = run_expecting_error("if\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected an expression, but found end of file", error.message)
        self.assertEqual((error.line, error.col), (2, 1))

    def test_unknown_escape_sequence(self):
        error = run_expecting_error('print("a\\qb")')
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Unknown escape sequence: \\q", error.message)
        self.assertEqual(error.line, 1)

    def test_empty_program(self):
        self.assertEqual(run_source(""), "")

    def test_only_comments(self):
        self.assertEqual(run_source("// nothing here\n\n// really\n"), "")

    def test_hash_starts_a_comment(self):
        self.assertEqual(run_source("print(1) # comment"), "1\n")
        self.assertEqual(run_source("# full line\nx = 2 # trailing\nprint(x) # end"), "2\n")
        self.assertEqual(run_source('print("# not a comment")'), "# not a comment\n")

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
        self.assertIn("You can only assign to a variable, a list element or a map entry.", error.message)

    def test_expression_cannot_be_an_assignment_target(self):
        error = run_expecting_error("x = 1\ny = 2\nx + y = 3")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable, a list element or a map entry.", error.message)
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
        self.assertEqual(output.count("5\n"), 1)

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
        output = run_repl_text(["x = 1 y = 2\n", "3 + 4\n"])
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

    def test_trailing_operator_continues_on_next_line(self):
        output = run_repl_text(["1 +\n", "2 * 3\n"])
        self.assertIn("  ... ", output)
        self.assertIn("7\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_trailing_assignment_continues_on_next_line(self):
        output = run_repl_text(["x =\n", "5\n", "x\n"])
        self.assertIn("  ... ", output)
        self.assertNotIn("SyntaxError", output)
        self.assertTrue(output.endswith("5\nbibo> \n"))

    def test_trailing_keywords_continue_on_next_line(self):
        self.assertIn("false\n", run_repl_text(["true and\n", "false\n"]))
        self.assertIn("true\n", run_repl_text(["not\n", "false\n"]))
        self.assertIn("7\n", run_repl_text(["false or\n", "7\n"]))

    def test_multiline_elif_in_repl(self):
        lines = [
            "x = 1\n",
            "if x == 2 {\n",
            '    print("two")\n',
            "} elif\n",
            "x == 1 {\n",
            '    print("one")\n',
            "} else {\n",
            '    print("other")\n',
            "}\n",
        ]
        output = run_repl_text(lines)
        self.assertIn("  ... ", output)
        self.assertIn("one\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_else_can_continue_on_next_line(self):
        lines = [
            "if false {\n",
            "    print(1)\n",
            "} else\n",
            "{\n",
            "    print(2)\n",
            "}\n",
        ]
        output = run_repl_text(lines)
        self.assertIn("2\n", output)
        self.assertNotIn("SyntaxError", output)

    def test_hash_comment_in_repl(self):
        output = run_repl_text(["# only a comment\n", "x = 4 # set x\n", "x + 1 # echo\n"])
        self.assertNotIn("SyntaxError", output)
        self.assertTrue(output.endswith("5\nbibo> \n"))

    def test_incomplete_input_at_eof_exits_cleanly(self):
        output = run_repl_text(["1 +\n"])
        self.assertIn("  ... ", output)
        self.assertTrue(output.endswith("  ... \n"))

    def test_eof_exits_cleanly(self):
        output = run_repl_text([])
        self.assertIn("interactive shell", output)
        self.assertTrue(output.endswith("bibo> \n"))

    def test_import_and_module_member_in_repl(self):
        output = run_repl_text(["import math\n", "math.sqrt(16)\n", "from text import upper\n", 'upper("hi")\n'])
        self.assertIn("4\n", output)
        self.assertIn('"HI"\n', output)
        self.assertNotIn("Error", output)

    def test_module_import_persists_and_error_does_not_stop_repl(self):
        output = run_repl_text(
            [
                "import math as m\n",
                "m.pi\n",
                "import no_such_module\n",
                "m.floor(2.9)\n",
            ]
        )
        self.assertIn("3.141592653589793\n", output)
        self.assertIn("RuntimeError: Module 'no_such_module' was not found.", output)
        self.assertIn("2\n", output)


# ---------------------------------------------------------------------------
# Lenient operators (v0.4)
# ---------------------------------------------------------------------------

class TestMixedOperators(unittest.TestCase):
    def test_plus_joins_text_with_every_value_type(self):
        source = (
            'print("v=" + 5, 2.5 + "!", "b=" + true, "n=" + null, '
            '"l=" + [1, "a"], [1, 2] + " end")'
        )
        self.assertEqual(
            run_source(source),
            'v=5 2.5! b=true n=null l=[1, "a"] [1, 2] end\n',
        )

    def test_plus_formats_whole_floats_like_print(self):
        self.assertEqual(run_source('print("x" + (6 / 2), (2 / 2) + "y", 2.5 + "z")'), "x3 1y 2.5z\n")

    def test_plus_still_adds_numbers_and_joins_lists(self):
        self.assertEqual(run_source('print(2 + 3, 2.5 + 1, "a" + "b", [1] + [2])'), "5 3.5 ab [1, 2]\n")

    def test_plus_rejects_other_combinations(self):
        cases = [
            ("print(true + 1)", "'+' cannot combine a boolean and a number."),
            ("print(1 + false)", "'+' cannot combine a number and a boolean."),
            ("print(null + 1)", "'+' cannot combine null and a number."),
            ("print(1 + null)", "'+' cannot combine a number and null."),
            ("print(true + false)", "'+' cannot combine a boolean and a boolean."),
            ("print([1] + 1)", "'+' cannot combine a list and a number."),
            ("print(1 + [1])", "'+' cannot combine a number and a list."),
            ("print([1] + true)", "'+' cannot combine a list and a boolean."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertIn(expected, error.message)
                self.assertIn(
                    "Use two numbers, two lists, or a string to join values as text.",
                    error.message,
                )

    def test_string_repeat_in_both_orders(self):
        self.assertEqual(run_source('print("ab" * 3, 3 * "ab")'), "ababab ababab\n")
        self.assertEqual(run_source('print(len("a" * 0), len("a" * -2), len("a" * 2.0))'), "0 0 2\n")
        self.assertEqual(run_source('print("0" * 3, 2.0 * "xy")'), "000 xyxy\n")

    def test_list_repeat_in_both_orders(self):
        self.assertEqual(
            run_source("print([1, 2] * 2, 2 * [0], 2.0 * [3])"),
            "[1, 2, 1, 2] [0, 0] [3, 3]\n",
        )
        self.assertEqual(run_source("print([] * 5, [1] * 0, [1] * -2, len([7] * 2.0))"), "[] [] [] 2\n")
        self.assertEqual(run_source("print(len([] * 5), len([1] * 0), len([1] * -2))"), "0 0 0\n")

    def test_repeat_requires_a_whole_number(self):
        cases = [
            ('print("a" * 1.5)', "'*' cannot repeat a value 1.5 times. Use a whole number."),
            ("print([1] * 0.5)", "'*' cannot repeat a value 0.5 times. Use a whole number."),
            ('print(2.5 * "a")', "'*' cannot repeat a value 2.5 times. Use a whole number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertEqual(error.message, expected)
                self.assertEqual(error.line, 1)

    def test_repeat_rejects_other_types(self):
        cases = [
            (
                'print("a" * "b")',
                "'*' needs two numbers, or a string or list and a whole number, but got a string and a string.",
            ),
            (
                "print([1] * [2])",
                "'*' needs two numbers, or a string or list and a whole number, but got a list and a list.",
            ),
            (
                'print("a" * true)',
                "'*' needs two numbers, or a string or list and a whole number, but got a string and a boolean.",
            ),
            (
                "print(null * 2)",
                "'*' needs two numbers, or a string or list and a whole number, but got null and a number.",
            ),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertEqual(error.message, expected)

    def test_other_arithmetic_stays_numeric(self):
        cases = [
            ('print("a" - "b")', "'-' needs two numbers, but got a string and a string."),
            ('print("a" / 2)', "'/' needs two numbers, but got a string and a number."),
            ('print("a" % 2)', "'%' needs two numbers, but got a string and a number."),
            ("print(null - 1)", "'-' needs two numbers, but got null and a number."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertEqual(error.message, expected)


# ---------------------------------------------------------------------------
# Truthiness and operand logic (v0.4)
# ---------------------------------------------------------------------------

class TestTruthiness(unittest.TestCase):
    def test_which_values_are_true(self):
        source = (
            "fn is_true(value) {\n"
            "    if value { return true }\n"
            "    return false\n"
            "}\n"
            'print(is_true(0), is_true(0.0), is_true(""), is_true([]), is_true(null), is_true(false), is_true(None))\n'
            'print(is_true(1), is_true(-0.5), is_true("0"), is_true([0]), is_true(true))\n'
        )
        self.assertEqual(
            run_source(source),
            "false false false false false false false\ntrue true true true true\n",
        )

    def test_while_uses_list_truthiness(self):
        source = 'items = [1, 2]\nwhile items {\n    print(pop(items))\n}\nprint("empty")\n'
        self.assertEqual(run_source(source), "2\n1\nempty\n")

    def test_and_or_short_circuit_skips_calls(self):
        source = (
            "fn noisy() {\n"
            '    print("ran")\n'
            "    return true\n"
            "}\n"
            "print(false and noisy())\n"
            "print(true or noisy())\n"
            'print("ok" and noisy())\n'
            'print("" or noisy())\n'
        )
        self.assertEqual(run_source(source), "false\ntrue\nran\ntrue\nran\ntrue\n")

    def test_and_or_not_precedence_with_operands(self):
        self.assertEqual(run_source("print(0 or 1 and 2)"), "2\n")
        self.assertEqual(run_source("print(1 or 0 and 2)"), "1\n")
        self.assertEqual(run_source("print(not 0 and 5)"), "5\n")
        self.assertEqual(run_source('print(not (0 or "x"))'), "false\n")


# ---------------------------------------------------------------------------
# Flexible syntax (v0.4)
# ---------------------------------------------------------------------------

class TestFlexibleSyntax(unittest.TestCase):
    def test_hash_comments_everywhere(self):
        source = (
            "# a full-line comment with + * = and 'quotes'\n"
            "x = 4 # trailing comment\n"
            "print(x)# no space needed\n"
            'print("# inside a string", "// also text") // slash comment\n'
        )
        self.assertEqual(run_source(source), "4\n# inside a string // also text\n")

    def test_elif_chain(self):
        for n, expected in [(1, "one\n"), (2, "two\n"), (3, "three\n"), (9, "many\n")]:
            with self.subTest(n=n):
                source = (
                    f"n = {n}\n"
                    'if n == 1 { print("one") }\n'
                    'elif n == 2 { print("two") }\n'
                    'elif n == 3 { print("three") }\n'
                    'else { print("many") }\n'
                )
                self.assertEqual(run_source(source), expected)

    def test_elif_and_else_can_start_on_new_lines(self):
        source = (
            "score = 85\n"
            'if score >= 90 { print("A") }\n'
            "elif\n"
            "score >= 80\n"
            "{\n"
            '    print("B")\n'
            "}\n"
            'else { print("C") }\n'
        )
        self.assertEqual(run_source(source), "B\n")

    def test_elif_and_else_if_are_the_same(self):
        source = (
            "n = 2\n"
            'if n == 1 { print("one") }\n'
            'else if n == 2 { print("two") }\n'
            'elif n == 3 { print("three") }\n'
            'else { print("many") }\n'
        )
        self.assertEqual(run_source(source), "two\n")
        self.assertEqual(run_source(source.replace("n = 2", "n = 3", 1)), "three\n")
        self.assertEqual(run_source(source.replace("n = 2", "n = 9", 1)), "many\n")

    def test_elif_errors(self):
        error = run_expecting_error("elif true { print(1) }")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertEqual(error.message, "Unexpected 'elif': there is no matching 'if'.")
        self.assertEqual((error.line, error.col), (1, 1))

        error = run_expecting_error("if false { } elif true print(1)")
        self.assertIn("Expected '{' after the 'elif' condition, but found 'print'.", error.message)

        error = run_expecting_error("if false { }\nelif true\nprint(1)")
        self.assertIn("Expected '{' after the 'elif' condition, but found 'print'.", error.message)
        self.assertEqual(error.line, 3)

        error = run_expecting_error("if false { } else elif true { }")
        self.assertIn("Expected '{' or 'if' after 'else', but found 'elif'.", error.message)

    def test_true_false_none_aliases(self):
        source = (
            "print(True, False, None, True == true, False == false, None == null)\n"
            "if True and not False { print(None) }\n"
            "print(type(True), type(None))\n"
        )
        self.assertEqual(run_source(source), "true false null true true true\nnull\nbool null\n")

    def test_aliases_are_keywords(self):
        for name in ("True", "False", "None", "elif"):
            with self.subTest(name=name):
                error = run_expecting_error(f"{name} = 1")
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn("keyword", error.message)

    def test_line_continuation_after_each_operator(self):
        cases = [
            ("x = 1 +\n2\nprint(x)", "3\n"),
            ("x = 5 -\n2\nprint(x)", "3\n"),
            ("x = 3 *\n4\nprint(x)", "12\n"),
            ("x = 12 /\n4\nprint(x)", "3\n"),
            ("x = 10 %\n3\nprint(x)", "1\n"),
            ("x = 1 ==\n1\nprint(x)", "true\n"),
            ("x = 1 !=\n2\nprint(x)", "true\n"),
            ("x = 1 <\n2\nprint(x)", "true\n"),
            ("x = 2 <=\n2\nprint(x)", "true\n"),
            ("x = 3 >\n2\nprint(x)", "true\n"),
            ("x = 2 >=\n2\nprint(x)", "true\n"),
            ("x =\n5\nprint(x)", "5\n"),
            ("x = -\n5\nprint(x)", "-5\n"),
            ("x = true and\nfalse\nprint(x)", "false\n"),
            ("x = false or\ntrue\nprint(x)", "true\n"),
            ("x = not\nfalse\nprint(x)", "true\n"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(run_source(source), expected)

    def test_line_continuation_with_blank_lines_and_comments(self):
        source = (
            "total = 1 +\n"
            "\n"
            "# a comment between parts\n"
            "\n"
            "2 * 3\n"
            "print(total)\n"
        )
        self.assertEqual(run_source(source), "7\n")

    def test_long_expression_split_over_many_lines(self):
        source = (
            "total = 1 +\n"
            "    2 *\n"
            "    3\n"
            "ok = 1 <\n"
            "    2 and\n"
            '    "a" ==\n'
            '    "a"\n'
            "print(total, ok)\n"
        )
        self.assertEqual(run_source(source), "7 true\n")

    def test_operator_at_start_of_next_line_is_not_continued(self):
        error = run_expecting_error("x = 1\n  + 2\nprint(x)")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("Expected an expression, but found '+'.", error.message)
        self.assertEqual((error.line, error.col), (2, 3))

    def test_indentation_does_not_matter(self):
        source = (
            "if true {\n"
            'print("a")\n'
            "        if true {\n"
            '\tprint("b")\n'
            "  }\n"
            "}\n"
            "for n in [1, 2] {\n"
            "print(n)\n"
            "}\n"
            "fn add(a, b) {\n"
            "return a + b\n"
            "}\n"
            "print(add(\n"
            "1,\n"
            "2\n"
            "))\n"
        )
        self.assertEqual(run_source(source), "a\nb\n1\n2\n3\n")

    def test_braces_and_statements_do_not_need_extra_newlines(self):
        source = (
            "if true{print(1)}else{print(2)}\n"
            "if false{print(3)}else if false{print(4)}else{print(5)}\n"
            "fn seven(){return 7}print(seven())\n"
            "x = 0\n"
            "while x < 3{x = x + 1}\n"
            "print(x)\n"
        )
        self.assertEqual(run_source(source), "1\n5\n7\n3\n")

    def test_newlines_inside_parentheses(self):
        source = (
            "x = (1\n"
            "     + 2\n"
            "     * 3)\n"
            "print(x)\n"
            "print(\n"
            '    "sum",\n'
            "    1 +\n"
            "    2\n"
            ")\n"
        )
        self.assertEqual(run_source(source), "7\nsum 3\n")

    def test_newlines_inside_lists_and_indexes(self):
        source = (
            "numbers = [\n"
            "    1\n"
            "    + 2,\n"
            "    3\n"
            "    * 4,\n"
            "]\n"
            "print(numbers, numbers[\n"
            "    0\n"
            "    +\n"
            "    1\n"
            "])\n"
        )
        self.assertEqual(run_source(source), "[3, 12] 12\n")

    def test_newlines_after_if_else_and_elif_keywords(self):
        source = (
            "if\n"
            "true\n"
            "{\n"
            '    print("ok")\n'
            "}\n"
            "if false\n"
            "{ print(1) }\n"
            "else\n"
            "if true\n"
            "{ print(2) }\n"
        )
        self.assertEqual(run_source(source), "ok\n2\n")


# ---------------------------------------------------------------------------
# Bytecode compiler, VM, and lexical locals (v0.4)
# ---------------------------------------------------------------------------

class TestBytecodeFusion(unittest.TestCase):
    def test_optimizer_generates_all_fused_opcodes(self):
        source = (
            "total = 0\n"
            "i = 1\n"
            "while i <= 3 {\n"
            "    total = total + i\n"
            "    i = i + 1\n"
            "}\n"
            "a = total + 1\n"
            "b = total + a\n"
            "c = total == a\n"
            "fn add1(n) { return n + 1 }\n"
            "fn calc(x, y) {\n"
            "    z = x + y\n"
            "    z = z + 1\n"
            "    x = x + y\n"
            "    return z + x\n"
            "}\n"
            "print(add1(5))\n"
            "print(calc(3, 4), b, c)\n"
        )
        self.assertEqual(run_source(source), "6\n15 13 false\n")

        code = compile_source(source)
        found: set[int] = set()
        pending = [code]
        while pending:
            current = pending.pop()
            found.update(op for op, _ in current.ops)
            pending.extend(current.functions)

        expected = {
            bc.LOCAL_CONST_BINOP,
            bc.GLOBAL_CONST_BINOP,
            bc.LOCAL_LOCAL_BINOP,
            bc.GLOBAL_GLOBAL_BINOP,
            bc.LOCAL_CONST_UPDATE,
            bc.GLOBAL_CONST_UPDATE,
            bc.LOCAL_LOCAL_UPDATE,
            bc.GLOBAL_GLOBAL_UPDATE,
            bc.CALL_GLOBAL,
        }
        self.assertTrue(expected <= found, f"missing fused opcodes: {expected - found}")

    def test_jump_targets_stay_valid_after_optimization(self):
        source = (
            "result = []\n"
            "for n in range(5) {\n"
            "    if n == 1 { continue }\n"
            "    if n == 4 { break }\n"
            "    if n > 1 and n < 4 { append(result, n) }\n"
            "}\n"
            "i = 0\n"
            "while i < 3 {\n"
            "    i = i + 1\n"
            "}\n"
            "print(result, i)\n"
        )
        self.assertEqual(run_source(source), "[2, 3] 3\n")

        jump_ops = {bc.JUMP, bc.POP_JUMP_IF_FALSE, bc.JUMP_IF_FALSE, bc.JUMP_IF_TRUE, bc.FOR_ITER}
        pending = [compile_source(source)]
        while pending:
            current = pending.pop()
            for op, arg in current.ops:
                if op in jump_ops:
                    self.assertIsInstance(arg, int)
                    self.assertGreaterEqual(arg, 0)
                    self.assertLessEqual(arg, len(current.ops))
            pending.extend(current.functions)

    def test_fused_global_const_binop_with_every_type(self):
        source = (
            "n = 2.5\n"
            "print(n + 1, n * 2, n < 3, n == 2.5)\n"
            's = "x"\n'
            'print(s + 1, s * 3, s == "x", s < "y")\n'
            "items = [1, 2]\n"
            "print(items * 2, items == items)\n"
            "flag = true\n"
            "print(flag == true, flag != false)\n"
            "nothing = null\n"
            "print(nothing == null, nothing != null)\n"
        )
        self.assertEqual(
            run_source(source),
            "3.5 5 true true\n"
            "x1 xxx true true\n"
            "[1, 2, 1, 2] true\n"
            "true true\n"
            "true false\n",
        )

    def test_fused_updates_keep_lenient_rules(self):
        source = (
            "x = 1\n"
            "x = x + 2\n"
            "x = x * 3\n"
            "x = x - 1\n"
            "x = x == 8\n"
            "print(x)\n"
            's = "a"\n'
            's = s + "b"\n'
            "s = s * 2\n"
            "print(s)\n"
            'mixed = "n="\n'
            "mixed = mixed + 5\n"
            "print(mixed)\n"
            "items = [1, 2]\n"
            "items = items * 2\n"
            "print(items)\n"
        )
        self.assertEqual(run_source(source), "true\nabab\nn=5\n[1, 2, 1, 2]\n")

    def test_fused_local_operations(self):
        source = (
            "fn mix(a, b) {\n"
            "    a = a + b\n"
            "    a = a * 2\n"
            "    c = a == 14\n"
            "    return [a, b, c]\n"
            "}\n"
            "fn join(a, b) { return a + b }\n"
            "print(mix(3, 4))\n"
            'print(join("x", 1), join([1], [2]))\n'
        )
        self.assertEqual(run_source(source), "[14, 4, true]\nx1 [1, 2]\n")

    def test_fused_call_global_argument_forms(self):
        source = (
            "fn zero() { return 7 }\n"
            "fn one(x) { return x }\n"
            "fn two(x, y) { return x + y }\n"
            "a = 5\n"
            "fn run(n) {\n"
            "    return zero() + one(4) + one(n) + one(a) + one(n - 1) + two(2, 3)\n"
            "}\n"
            "print(run(10))\n"
        )
        self.assertEqual(run_source(source), "40\n")

    def test_fused_call_global_errors(self):
        cases = [
            ("foo()", "Function 'foo' is not defined. Built-in functions:", 1),
            ("foo(1)", "Function 'foo' is not defined. Built-in functions:", 1),
            ("x = 5\nx(1)", "'x' is not a function (it is a number).", 2),
            ("fn f() { return 1 }\nf(5)", "Function 'f' expects 0 arguments, but got 1.", 2),
            ("fn f(a) { return a }\nf()", "Function 'f' expects 1 argument, but got 0.", 2),
            (
                "fn one(x) { return x }\nfn g() {\n    return one(y)\n    y = 1\n}\ng()",
                "Variable 'y' is not defined yet.",
                3,
            ),
            (
                "fn one(x) { return x }\nprint(one(missing))",
                "Variable 'missing' is not defined. Create it first with 'missing = ...'.",
                2,
            ),
            (
                "fn one(x) { return x }\nfn g() {\n    return one(y + 1)\n    y = 1\n}\ng()",
                "Variable 'y' is not defined yet.",
                3,
            ),
            (
                'fn one(x) { return x }\nfn g(y) { return one(y - "a") }\ng(1)',
                "'-' needs two numbers, but got a number and a string.",
                2,
            ),
        ]
        for source, expected_message, expected_line in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertIn(expected_message, error.message)
                self.assertEqual(error.line, expected_line)

    def test_fused_operation_errors_use_the_operator_line_and_column(self):
        error = run_expecting_error('x = "a"\nx = x - 1')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertEqual(error.message, "'-' needs two numbers, but got a string and a number.")
        self.assertEqual((error.line, error.col), (2, 7))

        error = run_expecting_error('fn f(x) { return x + true }\nf(1)')
        self.assertEqual(
            error.message,
            "'+' cannot combine a number and a boolean. "
            "Use two numbers, two lists, or a string to join values as text.",
        )
        self.assertEqual((error.line, error.col), (1, 20))

        error = run_expecting_error('a = 1\nb = "x"\nprint(a - b)')
        self.assertEqual(error.message, "'-' needs two numbers, but got a number and a string.")
        self.assertEqual((error.line, error.col), (3, 9))

        error = run_expecting_error("a = 1\nb = [2]\na = a + b")
        self.assertEqual(
            error.message,
            "'+' cannot combine a number and a list. "
            "Use two numbers, two lists, or a string to join values as text.",
        )
        self.assertEqual((error.line, error.col), (3, 7))


class TestStaticLocalsAndVM(unittest.TestCase):
    def test_reading_before_assignment_in_a_function_is_an_error(self):
        source = (
            "x = 10\n"
            "fn show() {\n"
            "    print(x)\n"
            "    x = 1\n"
            "}\n"
            "show()\n"
        )
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn(
            "Variable 'x' is not defined yet. Assign it before reading it.",
            error.message,
        )
        self.assertEqual(error.line, 3)

    def test_fused_update_on_unassigned_local_reports_not_defined_yet(self):
        source = "fn f() {\n    x = x + 1\n}\nf()\n"
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Variable 'x' is not defined yet.", error.message)
        self.assertEqual(error.line, 2)

    def test_local_assigned_only_in_a_branch_is_unbound_on_the_other_path(self):
        source = (
            "fn f(flag) {\n"
            "    if flag {\n"
            "        y = 1\n"
            "    }\n"
            "    return y\n"
            "}\n"
            "print(f(false))\n"
        )
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Variable 'y' is not defined yet.", error.message)
        self.assertEqual(error.line, 5)
        self.assertEqual(run_source(source.replace("false", "true")), "1\n")

    def test_closure_reads_outer_local_after_assignment(self):
        source = (
            "fn outer() {\n"
            "    x = 10\n"
            "    fn inner() { return x }\n"
            "    x = x + 5\n"
            "    return inner()\n"
            "}\n"
            "print(outer())\n"
        )
        self.assertEqual(run_source(source), "15\n")

    def test_closure_reading_before_outer_assignment_fails(self):
        source = (
            "fn outer() {\n"
            "    fn inner() { return x }\n"
            "    return inner()\n"
            "    x = 5\n"
            "}\n"
            "print(outer())\n"
        )
        error = run_expecting_error(source)
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Variable 'x' is not defined yet.", error.message)
        self.assertEqual(error.line, 2)

    def test_return_from_nested_for_cleans_the_operand_stack(self):
        source = (
            "fn find() {\n"
            "    for a in [1] {\n"
            "        for b in [2] {\n"
            "            return a + b\n"
            "        }\n"
            "    }\n"
            "    return 0\n"
            "}\n"
            "print(100 + find(), 200 + find())\n"
            "fn first_even(numbers) {\n"
            "    for n in numbers {\n"
            "        if n % 2 == 0 { return n }\n"
            "    }\n"
            "    return null\n"
            "}\n"
            "print(first_even([1, 3, 4, 6]) + 10)\n"
            "print(first_even([1, 3]), first_even([2, 5]))\n"
        )
        self.assertEqual(run_source(source), "103 203\n14\nnull 2\n")


# ---------------------------------------------------------------------------
# Modules and standard library (v0.5)
# ---------------------------------------------------------------------------

class TestErrorBuiltin(unittest.TestCase):
    def test_error_stops_program_with_message(self):
        error = run_expecting_error('print("before")\nerror("Something went wrong")\nprint("after")\n')
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertEqual(error.message, "Something went wrong")
        self.assertEqual((error.line, error.col), (2, 1))

    def test_error_converts_value_to_text(self):
        self.assertEqual(run_expecting_error("error(404)\n").message, "404")

    def test_error_needs_one_argument(self):
        error = run_expecting_error("error()\n")
        self.assertIn("'error' expects exactly 1 argument, but got 0.", error.message)


class TestModules(unittest.TestCase):
    def test_import_standard_library_module(self):
        source = (
            "import math\n"
            "print(math.sqrt(16), math.pi)\n"
            "print(type(math))\n"
        )
        self.assertEqual(run_source(source), "4 3.141592653589793\nmodule\n")

    def test_import_with_alias_and_multiple_modules(self):
        source = (
            "import math as m, text as t\n"
            'print(m.abs(-5), t.upper("bibo"))\n'
        )
        self.assertEqual(run_source(source), "5 BIBO\n")

    def test_from_import_names_and_alias(self):
        source = (
            "from math import sqrt, pi as circle\n"
            "from text import upper\n"
            'print(sqrt(81), circle, upper("ok"))\n'
        )
        self.assertEqual(run_source(source), "9 3.141592653589793 OK\n")

    def test_module_value_display_and_identity(self):
        source = (
            "import math as m\n"
            "import math\n"
            "print(m, m == math, m == 5)\n"
            "print(math.sqrt)\n"
        )
        self.assertEqual(run_source(source), "<module math> true false\n<function sqrt(x)>\n")

    def test_local_module_runs_once_and_keeps_its_own_globals(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "helper.bibo").write_text(
                'print("helper loaded")\n'
                "factor = 3\n"
                "_hidden = 99\n"
                "fn triple(n) { return n * factor }\n"
                'fn describe(n) { return "value " + triple(n) }\n',
                encoding="utf-8",
            )
            source = (
                "import helper\n"
                "import helper\n"
                "print(helper.triple(4), helper.describe(2))\n"
                "print(helper.factor)\n"
            )
            self.assertEqual(run_source_in(root, source), "helper loaded\n12 value 6\n3\n")

    def test_local_module_can_use_another_module(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "shout.bibo").write_text(
                "import text\n"
                'fn loud(s) { return text.upper(s) + "!" }\n',
                encoding="utf-8",
            )
            self.assertEqual(run_source_in(root, 'import shout\nprint(shout.loud("hi"))\n'), "HI!\n")

    def test_module_state_can_change_through_a_list(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "counter.bibo").write_text(
                "count = [0]\n"
                "fn tick() {\n"
                "    count[0] = count[0] + 1\n"
                "    return count[0]\n"
                "}\n",
                encoding="utf-8",
            )
            source = "import counter\nprint(counter.tick(), counter.tick(), counter.count)\n"
            self.assertEqual(run_source_in(root, source), "1 2 [2]\n")

    def test_local_module_cannot_replace_a_standard_library_module(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "lists.bibo").write_text("fn sum(items) { return 999 }\n", encoding="utf-8")
            source = (
                "import lists\n"
                "from lists import sum\n"
                "print(lists.sum([1, 2, 3]), sum([1, 2, 3]))\n"
            )
            self.assertEqual(run_source_in(root, source), "6 6\n")

    def test_missing_module_lists_the_standard_library(self):
        error = run_expecting_error("import no_such_module\n")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Module 'no_such_module' was not found.", error.message)
        for name in ("lists", "math", "random", "text"):
            self.assertIn(name, error.message)
        self.assertEqual(error.line, 1)

    def test_missing_member_lists_available_names(self):
        error = run_expecting_error("import math\nprint(math.nope)\n")
        self.assertIsInstance(error, BiboRuntimeError)
        self.assertIn("Module 'math' has no member 'nope'.", error.message)
        self.assertIn("sqrt", error.message)
        self.assertEqual((error.line, error.col), (2, 12))

    def test_private_names_are_not_exported(self):
        for source in (
            "import text\nprint(text._lowercase)\n",
            "from text import _lowercase\n",
        ):
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIn("has no member '_lowercase'.", error.message)
                self.assertIn("private", error.message)

    def test_from_import_missing_member(self):
        error = run_expecting_error("from math import nope\n")
        self.assertIn("Module 'math' has no member 'nope'.", error.message)
        self.assertEqual(error.line, 1)

    def test_circular_import(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.bibo").write_text("import b\nx = 1\n", encoding="utf-8")
            b_path = root / "b.bibo"
            b_path.write_text("import a\ny = 2\n", encoding="utf-8")
            error = run_expecting_error_in(root, "import a\n")
            self.assertIsInstance(error, BiboRuntimeError)
            self.assertEqual(error.message, "Circular import: a -> b -> a.")
            self.assertEqual(Path(error.filename or ""), b_path.resolve())
            self.assertIn("import a", error.source or "")
            self.assertEqual((error.line, error.col), (1, 1))

    def test_attribute_on_non_module(self):
        error = run_expecting_error("x = 5\nprint(x.y)\n")
        self.assertIn("Cannot read member 'y' from a number. Only modules have members.", error.message)
        self.assertEqual((error.line, error.col), (2, 9))

    def test_import_inside_a_function_is_local(self):
        source = (
            "fn root(n) {\n"
            "    import math as m\n"
            "    return m.sqrt(n)\n"
            "}\n"
            "print(root(16))\n"
            "print(m)\n"
        )
        error = run_expecting_error(source)
        self.assertIn("Variable 'm' is not defined.", error.message)
        self.assertEqual(error.line, 6)
        self.assertEqual(run_source("fn root(n) {\n    import math as m\n    return m.sqrt(n)\n}\nprint(root(16))"), "4\n")

    def test_reading_a_local_import_before_the_import_line(self):
        source = (
            "fn f() {\n"
            "    print(math.pi)\n"
            "    import math\n"
            "}\n"
            "f()\n"
        )
        error = run_expecting_error(source)
        self.assertIn("Variable 'math' is not defined yet.", error.message)
        self.assertEqual(error.line, 2)

    def test_error_inside_a_module_has_its_file_and_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "boom.bibo"
            path.write_text("fn go() {\n    return 1 / 0\n}\nprint(go())\n", encoding="utf-8")
            error = run_expecting_error_in(root, "import boom\n")
            self.assertIsInstance(error, BiboRuntimeError)
            self.assertEqual(error.message, "Division by zero is not allowed.")
            self.assertEqual(Path(error.filename or ""), path.resolve())
            self.assertIn("return 1 / 0", error.source or "")
            self.assertEqual((error.line, error.col), (2, 14))

    def test_syntax_error_inside_a_module_has_its_file_and_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "bad.bibo"
            path.write_text("if true {\n    print(1)\n", encoding="utf-8")
            error = run_expecting_error_in(root, "import bad\n")
            self.assertIsInstance(error, BiboSyntaxError)
            self.assertIn("This block was never closed", error.message)
            self.assertEqual(Path(error.filename or ""), path.resolve())
            self.assertIn("if true {", error.source or "")

    def test_module_file_must_be_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "broken.bibo").write_bytes(b"\xff\xfe\x00bad")
            error = run_expecting_error_in(root, "import broken\n")
            self.assertIn("is not valid UTF-8", error.message)
            self.assertEqual(error.line, 1)

    def test_calling_the_result_of_a_call(self):
        source = (
            "fn make_adder(n) {\n"
            "    fn add(x) { return x + n }\n"
            "    return add\n"
            "}\n"
            "print(make_adder(5)(3), make_adder(10)(1))\n"
        )
        self.assertEqual(run_source(source), "8 11\n")

    def test_calling_a_value_from_a_call_that_is_not_a_function(self):
        error = run_expecting_error("fn five() { return 5 }\nfive()()\n")
        self.assertIn("This value is not a function (it is a number).", error.message)

    def test_module_member_that_is_not_a_function(self):
        error = run_expecting_error("import math\nmath.pi(1)\n")
        self.assertIn("'pi' is not a function (it is a number).", error.message)

    def test_module_members_cannot_be_assigned(self):
        error = run_expecting_error("import math\nmath.pi = 3\n")
        self.assertIsInstance(error, BiboSyntaxError)
        self.assertIn("You can only assign to a variable, a list element or a map entry.", error.message)

    def test_import_syntax_errors(self):
        cases = [
            ("import\n", "Expected a module name, but found end of line."),
            ("import 5\n", "Expected a module name, but found number (5)."),
            ("import if\n", "'if' is a keyword and cannot be used as a module name."),
            ("import pkg.\n", "Expected a module name after '.', but found end of line."),
            ("import math as\n", "Expected a name after 'as', but found end of line."),
            ("import math as 5\n", "Expected a name after 'as', but found number (5)."),
            ("import math as if\n", "'if' is a keyword and cannot be used as an alias name."),
            ("from\n", "Expected a module name after 'from', but found end of line."),
            ("from if import x\n", "'if' is a keyword and cannot be used as a module name."),
            ("from math sqrt\n", "Expected 'import' after 'from math', but found 'sqrt'."),
            ("from math import *\n", "'from module import *' is not supported."),
            ("from math import\n", "Expected a member name, but found end of line."),
            ("from math import sqrt as\n", "Expected a name after 'as', but found end of line."),
            ("from math import if\n", "'if' is a keyword and cannot be used as a member name."),
            ("import = 5\n", "'import' is a keyword and cannot be used as a variable name."),
            ("from = 5\n", "'from' is a keyword and cannot be used as a variable name."),
            ("as = 5\n", "'as' is a keyword and cannot be used as a variable name."),
            ("import math\nprint(math.)\n", "Expected a member name after '.', but found ')'."),
            ("import math\nprint(math.if)\n", "'if' is a keyword and cannot be used as a member name."),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                error = run_expecting_error(source)
                self.assertIsInstance(error, BiboSyntaxError)
                self.assertIn(expected, error.message)

    def test_import_errors_report_their_line(self):
        error = run_expecting_error("x = 1\nimport no_such_module\n")
        self.assertEqual(error.line, 2)
        error = run_expecting_error("x = 1\nfrom math import sqrt as 5\n")
        self.assertEqual(error.line, 2)


class TestStandardLibrary(unittest.TestCase):
    def test_math_functions(self):
        source = (
            "import math\n"
            "print(math.abs(-4), math.abs(2), math.min(3, 7), math.max(3, 7))\n"
            'print(math.min("b", "a"), math.max("b", "a"))\n'
            "print(math.floor(2.9), math.floor(-2.1), math.ceil(2.1), math.ceil(-2.9))\n"
            "print(math.round(2.4), math.round(2.5), math.round(-2.5))\n"
            "print(math.sqrt(0), math.sqrt(16), math.sqrt(0.25), math.sqrt(2))\n"
            "print(math.sqrt(1 / 100000000), math.sqrt(10000000000 * 10000000000 * 10000000000 * 10000000000 * 10000000000))\n"
            "print(math.power(2, 10), math.power(2, 0), math.power(2, -2), math.power(0.5, 2))\n"
            "print(math.power(2, 100) == 2 * math.power(2, 99))\n"
            "print(math.gcd(48, 18), math.gcd(0, 5), math.gcd(-12, 8), math.factorial(0), math.factorial(5))\n"
            "print(math.clamp(15, 0, 10), math.clamp(-3, 0, 10), math.clamp(5, 0, 10))\n"
        )
        expected = (
            "4 2 3 7\n"
            "a b\n"
            "2 -3 3 -2\n"
            "2 3 -3\n"
            "0 4 0.5 1.414213562373095\n"
            "9.999999999999999e-05 1e+25\n"
            "1024 1 0.25 0.25\n"
            "true\n"
            "6 5 4 1 120\n"
            "10 0 5\n"
        )
        self.assertEqual(run_source(source), expected)

    def test_math_errors(self):
        cases = [
            ("math.sqrt(-1)", "math.sqrt needs a number that is 0 or more, but got -1."),
            ('math.abs("x")', "math.abs needs a number, but got string."),
            ("math.power(2, 1.5)", "math.power needs a whole number exponent, but got 1.5."),
            ('math.power(2, "x")', "math.power needs a number, but got string."),
            ("math.gcd(2.5, 5)", "math.gcd needs whole numbers, but got 2.5 and 5."),
            ('math.gcd("x", 2)', "math.gcd needs a number, but got string."),
            ("math.factorial(-1)", "math.factorial needs a whole number that is 0 or more, but got -1."),
            ("math.factorial(2.5)", "math.factorial needs a whole number that is 0 or more, but got 2.5."),
            ('math.factorial("x")', "math.factorial needs a number, but got string."),
            ('math.min("a", 1)', "math.min needs two values of the same type, but got string and number."),
            ("math.max(true, 1)", "math.max needs two numbers or two strings, but got bool and number."),
            ("math.clamp(5, 10, 0)", "math.clamp needs low <= high, but got 10 and 0."),
            ("math.power(0, -1)", "Division by zero is not allowed."),
        ]
        for call, expected in cases:
            with self.subTest(call=call):
                error = run_expecting_error(f"import math\n{call}\n")
                self.assertIsInstance(error, BiboRuntimeError)
                self.assertEqual(error.message, expected)
                self.assertEqual(Path(error.filename or "").name, "math.bibo")

    def test_text_functions(self):
        source = (
            "import text\n"
            'print(text.upper("Hello, Bibo 123!"), "|", text.lower("Hello, Bibo 123!"))\n'
            'print(text.capitalize("bibo"), "|", text.capitalize(""))\n'
            'print("[" + text.trim("  hi there \\n\\t") + "]", "[" + text.trim_left("  x  ") + "]", "[" + text.trim_right("  x  ") + "]")\n'
            'print(text.starts_with("bibo", "bi"), text.starts_with("bibo", "bibo"), text.starts_with("bibo", "x"), text.starts_with("bi", "bibo"), text.starts_with("bibo", ""))\n'
            'print(text.ends_with("bibo", "bo"), text.ends_with("bibo", "bibo"), text.ends_with("bibo", "x"), text.ends_with("b", "bibo"), text.ends_with("bibo", ""))\n'
            'print(text.contains("bibo", "ib"), text.contains("bibo", ""), text.contains("bibo", "zz"), text.index_of("bibo", "o"), text.index_of("bibo", "z"))\n'
            'print(text.replace("a-b-c", "-", " + "), "|", text.replace("aaaa", "aa", "b"), "|", text.replace("abc", "z", "y"))\n'
            'print(text.split("a,b,c", ","), text.split("a--b--", "--"), text.split("abc", ","), text.split("", ","))\n'
            'print(text.words("  one   two\\tthree\\n"), text.words("   "))\n'
            'print(text.join(["a", "b", "c"], "-"), "|", text.join([], "-"), "|", text.join([1, 2, 3], ", "))\n'
            'print(text.reverse("bibo"), "|", text.reverse(""))\n'
        )
        expected = (
            "HELLO, BIBO 123! | hello, bibo 123!\n"
            "Bibo | \n"
            "[hi there] [x  ] [  x]\n"
            "true true false false true\n"
            "true true false false true\n"
            "true true false 3 -1\n"
            "a + b + c | bb | abc\n"
            '["a", "b", "c"] ["a", "b", ""] ["abc"] [""]\n'
            '["one", "two", "three"] []\n'
            'a-b-c |  | 1, 2, 3\n'
            "obib | \n"
        )
        self.assertEqual(run_source(source), expected)

    def test_text_errors(self):
        cases = [
            (
                'text.replace("abc", "", "x")',
                "text.replace needs a piece of text to replace, but got an empty string.",
            ),
            (
                'text.split("abc", "")',
                "text.split needs a separator, but got an empty string.",
            ),
            ("text.upper(5)", "text.upper needs a string, but got number."),
            ('text.starts_with("a", 1)', "text.starts_with needs a string, but got number."),
            ('text.join("abc", ",")', "text.join needs a list, but got string."),
            ('text.join([], 5)', "text.join needs a string, but got number."),
        ]
        for call, expected in cases:
            with self.subTest(call=call):
                error = run_expecting_error(f"import text\n{call}\n")
                self.assertEqual(error.message, expected)
                self.assertEqual(Path(error.filename or "").name, "text.bibo")

    def test_lists_functions(self):
        source = (
            "import lists\n"
            "numbers = [3, 1, 2]\n"
            "print(lists.sum([]), lists.sum(numbers), lists.min(numbers), lists.max(numbers))\n"
            'print(lists.sum(["a", "b"]), lists.sum([[1], [2, 3]]), lists.min(["b", "a"]), lists.max(["b", "a"]))\n'
            "print(lists.contains(numbers, 2), lists.contains(numbers, 9))\n"
            "print(lists.index_of(numbers, 3), lists.index_of(numbers, 9))\n"
            "print(lists.reverse(numbers), lists.slice(numbers, 1, 3), lists.slice(numbers, -2, 3), lists.slice(numbers, 0, 10), lists.slice(numbers, 5, 9), lists.slice(numbers, -9, 1))\n"
            'print(lists.sort(numbers), lists.sort(["b", "a", "c"]), lists.sort([]), lists.unique([1, 2, 1, 3, 2]), lists.unique([]))\n'
            "print(numbers)\n"
        )
        expected = (
            "0 6 1 3\n"
            "ab [1, 2, 3] a b\n"
            "true false\n"
            "0 -1\n"
            "[2, 1, 3] [1, 2] [1, 2] [3, 1, 2] [] [3]\n"
            '[1, 2, 3] ["a", "b", "c"] [] [1, 2, 3] []\n'
            "[3, 1, 2]\n"
        )
        self.assertEqual(run_source(source), expected)

    def test_lists_errors(self):
        cases = [
            ("lists.min([])", "lists.min needs a list with at least one item."),
            ("lists.max([])", "lists.max needs a list with at least one item."),
            ("lists.sum(5)", "lists.sum needs a list, but got number."),
            ('lists.sort("cba")', "lists.sort needs a list, but got string."),
            ('lists.contains("abc", "a")', "lists.contains needs a list, but got string."),
        ]
        for call, expected in cases:
            with self.subTest(call=call):
                error = run_expecting_error(f"import lists\n{call}\n")
                self.assertEqual(error.message, expected)
                self.assertEqual(Path(error.filename or "").name, "lists.bibo")
        error = run_expecting_error('import lists\nlists.sort([1, "a"])\n')
        self.assertIn("'>' needs two numbers or two strings to compare", error.message)

    def test_random_is_deterministic_after_seed(self):
        source = (
            "import random\n"
            "random.seed(42)\n"
            'print(random.random(), random.randint(1, 6), random.randint(1, 6), random.choice(["a", "b", "c"]))\n'
            "random.seed(42)\n"
            "print(random.random())\n"
            "random.seed(1)\n"
            "items = [1, 2, 3, 4]\n"
            "print(random.shuffle(items))\n"
            "random.seed(0)\n"
            "print(random.random(), random.randint(5, 8), random.randint(5, 8))\n"
            "random.seed(7)\n"
            "print(random.randint(1, 100000))\n"
        )
        expected = (
            "0.2523451747838408 3 4 b\n"
            "0.2523451747838408\n"
            "[2, 4, 3, 1]\n"
            "0.23606797284446657 5 7\n"
            "67195\n"
        )
        self.assertEqual(run_source(source), expected)

    def test_random_values_stay_in_range(self):
        source = (
            "import random\n"
            "random.seed(123)\n"
            "ok = true\n"
            "high = false\n"
            "i = 0\n"
            "while i < 100 {\n"
            "    value = random.random()\n"
            "    if value < 0 or value >= 1 { ok = false }\n"
            "    number = random.randint(3, 6)\n"
            "    if number < 3 or number > 6 or number != number - number % 1 { ok = false }\n"
            "    big = random.randint(1, 100000)\n"
            "    if big < 1 or big > 100000 or big != big - big % 1 { ok = false }\n"
            "    if big > 65536 { high = true }\n"
            "    i = i + 1\n"
            "}\n"
            "print(ok, high)\n"
        )
        self.assertEqual(run_source(source), "true true\n")

    def test_random_errors(self):
        cases = [
            ('random.seed("x")', "random.seed needs a number, but got string."),
            ("random.seed(1.5)", "random.seed needs a whole number, but got 1.5."),
            ("random.randint(1.5, 3)", "random.randint needs whole numbers, but got 1.5."),
            ("random.randint(5, 1)", "random.randint needs low <= high, but got 5 and 1."),
            ("random.choice([])", "random.choice needs a list with at least one item."),
            ('random.choice("abc")', "random.choice needs a list, but got string."),
            ('random.shuffle("abc")', "random.shuffle needs a list, but got string."),
        ]
        for call, expected in cases:
            with self.subTest(call=call):
                error = run_expecting_error(f"import random\n{call}\n")
                self.assertEqual(error.message, expected)
                self.assertEqual(Path(error.filename or "").name, "random.bibo")

    def test_random_state_is_private(self):
        error = run_expecting_error("import random\nprint(random._state)\n")
        self.assertIn("has no member '_state'.", error.message)

    def test_every_standard_library_file_is_importable(self):
        lib_dir = PROJECT_ROOT / "bibo" / "lib"
        modules = sorted(path.stem for path in lib_dir.glob("*.bibo"))
        self.assertEqual(modules, ["csv", "files", "game", "gui", "json", "lists", "maps", "math", "media", "native", "net", "numeric", "paths", "process", "py", "random", "sqlite", "text", "time", "web"])
        for module in modules:
            with self.subTest(module=module):
                self.assertEqual(run_source(f"import {module}\nprint(type({module}))"), "module\n")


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

    def test_flexible_syntax(self):
        expected = (
            "Hello, Bibo! Age: 7\n"
            "Grade: B\n"
            "Numbers: [3, 12]\n"
            "The list is empty.\n"
            "Text is truthy: true\n"
        )
        self.assertEqual(run_source(self.load("flexible_syntax.bibo")), expected)

    def test_repeat_and_join(self):
        expected = (
            "------------------------\n"
            " Bibo v0.4 \n"
            "------------------------\n"
            "*** ready ***\n"
            "Level 4 unlocked\n"
            "Start: [0, 0, 0, 0, 0]\n"
            "After: [0, 0, 0, 0, 0, 1, 2, 1, 2]\n"
            "Items: 9\n"
        )
        self.assertEqual(run_source(self.load("repeat_and_join.bibo")), expected)

    def test_modules(self):
        expected = (
            "sqrt(144) = 12\n"
            "2^10 = 1024\n"
            "gcd(84, 30) = 6\n"
            "BIBO MAKES PROGRAMMING FRIENDLY\n"
            "Bibo | makes | programming | friendly\n"
            "sum: 24\n"
            "sorted: [2, 2, 4, 7, 9]\n"
            "unique: [7, 2, 9, 4]\n"
            "max: 9\n"
            "dice: 4, 6\n"
            "pick: lists\n"
        )
        self.assertEqual(run_source(self.load("modules.bibo")), expected)

    def test_word_stats(self):
        expected = (
            "Sentence: Bibo has a compiler and its own virtual machine\n"
            "Words: 9\n"
            "Longest word: compiler (8 letters)\n"
            "Reversed: enihcam lautriv nwo sti dna relipmoc a sah obiB\n"
            "Upper: BIBO HAS A COMPILER AND ITS OWN VIRTUAL MACHINE\n"
        )
        self.assertEqual(run_source(self.load("word_stats.bibo")), expected)

    def test_guess_number(self):
        expected = (
            "I picked a number from 1 to 100. Can you guess it?\n"
            "Your guess: Too high.\n"
            "Your guess: Too low.\n"
            "Your guess: Too low.\n"
            "Your guess: Correct! You needed 4 tries.\n"
        )
        self.assertEqual(run_source(self.load("guess_number.bibo"), "99\n40\n70\n95\n"), expected)

    def test_maps(self):
        expected = (
            "Ada: 90\n"
            "Sam: 80\n"
            "Lee: 84\n"
            "Kai: 88\n"
            'names: ["Ada", "Sam", "Lee", "Kai"]\n'
            "average: 85.5\n"
        )
        self.assertEqual(run_source(self.load("maps.bibo")), expected)

    def test_word_frequency(self):
        expected = "and: 2\nbird: 1\ncat: 1\ndog: 1\nthe: 3\n"
        self.assertEqual(run_source(self.load("word_frequency.bibo")), expected)

    def test_try_catch(self):
        expected = "5\nCannot divide: Division by zero is not allowed.\nnull\n"
        self.assertEqual(run_source(self.load("try_catch.bibo")), expected)

    def test_stream_rows(self):
        self.assertEqual(run_source(self.load("stream_rows.bibo")), "4\n9\n2\n")

    def test_all_examples_are_covered(self):
        files = {path.name for path in EXAMPLES_DIR.glob("*.bibo")}
        self.assertEqual(
            files,
            {
                "hello.bibo",
                "stream_rows.bibo",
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
                "flexible_syntax.bibo",
                "repeat_and_join.bibo",
                "modules.bibo",
                "word_stats.bibo",
                "guess_number.bibo",
                "maps.bibo",
                "word_frequency.bibo",
                "try_catch.bibo",
            },
        )


class TestBenchmarks(unittest.TestCase):
    def test_fib_benchmark_result(self):
        source = (PROJECT_ROOT / "tools" / "benchmarks" / "fib.bibo").read_text(encoding="utf-8")
        self.assertEqual(run_source(source), "75025\n")

    def test_loop_benchmark_result(self):
        source = (PROJECT_ROOT / "tools" / "benchmarks" / "loop.bibo").read_text(encoding="utf-8")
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
        self.assertEqual(result.stdout, "Bibo 2.12.2\n")

    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stdout)
        self.assertIn("bibo <file.bibo>", result.stdout)
        self.assertIn("python -m bibo", result.stdout)

    def test_missing_file(self):
        result = run_cli("does_not_exist.bibo")
        self.assertEqual(result.returncode, 2)
        self.assertIn("file not found", result.stderr)

    def test_unknown_option(self):
        result = run_cli("--nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown option", result.stderr)

    def test_script_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "show_args.bibo"
            path.write_text("print(args)\n", encoding="utf-8")
            result = run_cli(str(path), "alpha", "beta gamma", "3")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, '["alpha", "beta gamma", "3"]\n')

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

    def test_runtime_error_inside_a_local_module_shows_module_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            helper = root / "helper.bibo"
            helper.write_text("fn boom() {\n    return 1 / 0\n}\n", encoding="utf-8")
            main = root / "main.bibo"
            main.write_text("import helper\nprint(helper.boom())\n", encoding="utf-8")
            result = run_cli(str(main))
        self.assertEqual(result.returncode, 1)
        self.assertIn("RuntimeError: Division by zero is not allowed.", result.stderr)
        self.assertIn("helper.bibo", result.stderr)
        self.assertIn("return 1 / 0", result.stderr)

    def test_run_module_example(self):
        result = run_cli("examples/modules.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("sqrt(144) = 12\n", result.stdout)
        self.assertIn("dice: 4, 6\n", result.stdout)

    def test_repl_without_arguments(self):
        result = run_cli(stdin="2 + 2\n")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("4\n", result.stdout)


if __name__ == "__main__":
    unittest.main()
