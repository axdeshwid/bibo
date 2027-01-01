"""Tests for the enhanced interactive shell (REPL) and its CLI entry point."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

from bibo import __version__
from bibo.repl import (
    BANNER,
    REPL_COMMANDS_HELP,
    completion_candidates,
    run_repl,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def cli(*args: str, input_text: str = "", timeout: int = 60) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(PROJECT_ROOT),
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


class ReplToolsTests(unittest.TestCase):
    def test_banner_mentions_help_and_version(self):
        self.assertIn(f"Bibo {__version__} - interactive shell", BANNER)
        self.assertIn(":help", BANNER)

    def test_completion_candidates(self):
        names = ["print", "private", "x", "while", "when"]
        self.assertEqual(completion_candidates("pri", names), ["print", "private"])
        self.assertEqual(completion_candidates("wh", names), ["when", "while"])
        self.assertEqual(completion_candidates("x + pr", names), ["print", "private"])
        self.assertEqual(completion_candidates("print(", names), [])
        self.assertEqual(completion_candidates("x", names), [])
        self.assertEqual(completion_candidates("", names), [])

    def test_meta_commands_help_vars_and_quit(self):
        import io

        stdin = io.StringIO(
            ":help\n"
            ":vars\n"
            "x = 5\n"
            "fn add(a, b) { return a + b }\n"
            ":vars\n"
            "unknown\n"
            ":bogus\n"
            "x + 1\n"
            ":exit\n"
            "print(\"not reached\")\n"
        )
        stdout = io.StringIO()
        code = run_repl(stdin=stdin, stdout=stdout)
        output = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("REPL commands:", output)
        self.assertIn("No variables defined yet.", output)
        self.assertIn("  x = 5", output)
        self.assertIn("  add = <function add(a, b)>", output)
        self.assertIn("Unknown REPL command ':bogus'", output)
        self.assertIn("RuntimeError: Variable 'unknown' is not defined", output)
        self.assertIn("6\n", output)
        self.assertNotIn("not reached", output)

    def test_quit_works_inside_unfinished_block(self):
        import io

        stdin = io.StringIO("if true {\n:quit\n")
        stdout = io.StringIO()
        self.assertEqual(run_repl(stdin=stdin, stdout=stdout), 0)
        output = stdout.getvalue()
        self.assertIn("  ... ", output)
        self.assertNotIn("SyntaxError", output)

    def test_repl_cli_help_and_errors(self):
        helped = cli("repl", "--help")
        self.assertEqual(helped.returncode, 0)
        self.assertIn("bibo repl", helped.stdout)
        self.assertIn(":vars", helped.stdout)
        main_help = cli("--help")
        self.assertEqual(main_help.returncode, 0)
        self.assertIn("bibo repl", main_help.stdout)
        bad = cli("repl", "--bogus")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("unknown option", bad.stderr)

    def test_repl_cli_session(self):
        result = cli("repl", input_text="x = 21\nx * 2\n:vars\n:quit\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = result.stdout
        self.assertIn("Bibo 2.11.0 - interactive shell", output)
        self.assertIn("42", output)
        self.assertIn("  x = 21", output)
        self.assertIn(":help", REPL_COMMANDS_HELP)


if __name__ == "__main__":
    unittest.main()
