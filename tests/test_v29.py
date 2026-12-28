"""Tests for the v2.9.0 debugger, profiler and extended fuzz corpus."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bibo import BiboError, run
from bibo.debugger import debug_program, profile_program
from bibo.lexer import Lexer
from bibo.parser import Parser

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEMO_SOURCE = (
    "fn add(a, b) {\n"
    "    total = a + b\n"
    "    return total\n"
    "}\n"
    "\n"
    "x = 1\n"
    "y = add(x, 5)\n"
    'print("sum:", y)\n'
    "z = 0\n"
    "while z < 3 {\n"
    "    z = z + 1\n"
    "}\n"
    'print("done", z)\n'
)
FIB_SOURCE = (
    "fn fib(n) {\n"
    "    if n < 2 {\n"
    "        return n\n"
    "    }\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "}\n"
    "\n"
    "fn workload() {\n"
    "    return fib(10) + fib(10) + fib(10)\n"
    "}\n"
    '\nprint("answer:", workload())\n'
)


def parse(source: str):
    return Parser(Lexer(source).tokenize()).parse()


def run_debug(source: str, commands: str, initial_breakpoints=None):
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as folder:
        main_path = Path(folder) / "demo.bibo"
        (main_path).write_text(source, encoding="utf-8")
        code = debug_program(
            parse(source),
            source,
            main_path,
            folder,
            [],
            io.StringIO(commands),
            out,
            initial_breakpoints,
        )
    return code, out.getvalue()


def run_profile(source: str, sort: str = "total", limit: int = 20, as_json: bool = False):
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as folder:
        main_path = Path(folder) / "fib.bibo"
        (main_path).write_text(source, encoding="utf-8")
        code = profile_program(
            parse(source),
            source,
            main_path,
            folder,
            [],
            io.StringIO(""),
            out,
            sort,
            limit,
            as_json,
        )
    return code, out.getvalue()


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


def both_run(source: str):
    results = []
    for backend in ("python", "vm"):
        out = io.StringIO()
        try:
            run(source, stdout=out, stdin=io.StringIO(""), backend=backend)
            results.append(("ok", out.getvalue()))
        except BiboError as error:
            results.append(("error", error.kind, error.message))
    return results


class DebuggerTests(unittest.TestCase):
    def test_breakpoint_print_next_and_continue(self):
        commands = "break 7\nrun\nprint x\nnext\nprint y\ncontinue\n"
        code, output = run_debug(DEMO_SOURCE, commands)
        self.assertEqual(code, 0)
        self.assertIn("Bibo debugger (VM). Type help for commands.", output)
        self.assertIn("Breakpoint at line 7.", output)
        self.assertIn("Stopped at demo.bibo:7 [breakpoint]", output)
        self.assertIn("  7: y = add(x, 5)", output)
        self.assertIn("x = 1", output)
        self.assertIn("Stopped at demo.bibo:8 [next]", output)
        self.assertIn("y = 6", output)
        self.assertIn("sum: 6", output)
        self.assertIn("done 3", output)
        self.assertIn("Program finished.", output)

    def test_step_into_function_locals_backtrace_and_list(self):
        commands = "break 7\nrun\nstep\nlocals\nbt\nnext\nprint total\nnext\nlist\nquit\n"
        code, output = run_debug(DEMO_SOURCE, commands)
        self.assertEqual(code, 0)
        self.assertIn("Stopped at demo.bibo:2 [step]", output)
        self.assertIn("  a = 1", output)
        self.assertIn("  b = 5", output)
        self.assertIn("#0 in add at demo.bibo:2", output)
        self.assertIn("#1 in main at demo.bibo:7", output)
        self.assertIn("Stopped at demo.bibo:3 [next]", output)
        self.assertIn("total = 6", output)
        self.assertIn("Stopped at demo.bibo:8 [next]", output)
        self.assertIn(">    8 | print(\"sum:\", y)", output)
        self.assertIn("Debugger quit.", output)
        self.assertNotIn("done 3", output)

    def test_breakpoint_commands_and_validation(self):
        source = "x = 1\ny = 2\nprint(x + y)\n"
        commands = (
            "breakpoints\n"
            "break 0\n"
            "break 99\n"
            "break abc\n"
            "break 2\n"
            "break 2\n"
            "breakpoints\n"
            "clear 2\n"
            "clear 2\n"
            "list\n"
            "help\n"
            "break 1\n"
            "run\n"
            "continue\n"
        )
        code, output = run_debug(source, commands)
        self.assertEqual(code, 0)
        self.assertIn("No breakpoints.", output)
        self.assertIn("Line 0 is outside the file (1-4).", output)
        self.assertIn("Line 99 is outside the file (1-4).", output)
        self.assertIn("Usage: break <line>", output)
        self.assertIn("Breakpoint at line 2.", output)
        self.assertIn("Breakpoint at line 2 is already set.", output)
        self.assertIn("Cleared breakpoint at line 2.", output)
        self.assertIn("No breakpoint at line 2.", output)
        self.assertIn("No source available.", output)
        self.assertIn("break <line>", output)
        self.assertIn("Stopped at demo.bibo:1 [breakpoint]", output)
        self.assertIn("3", output)
        self.assertIn("Program finished.", output)

    def test_before_start_messages_unknown_command_and_eof(self):
        commands = "print x\nlocals\nbt\nstep\nbogus\nrun\ncontinue\n"
        code, output = run_debug("x = 1\nprint(x)\n", commands)
        self.assertEqual(code, 0)
        self.assertIn("The program has not started. Use run first.", output)
        self.assertIn("The program has not started. Use run first.", output)
        self.assertIn("The program has not started. Use run first.", output)
        self.assertIn("Unknown command 'bogus'. Type help for commands.", output)
        self.assertIn("Program finished.", output)

        quit_code, quit_output = run_debug("print(1)\n", "quit\n")
        self.assertEqual(quit_code, 0)
        self.assertIn("Debugger quit.", quit_output)
        self.assertNotIn("Program finished.", quit_output)

        eof_code, eof_output = run_debug("print(1)\n", "")
        self.assertEqual(eof_code, 0)
        self.assertIn("Debugger quit.", eof_output)

    def test_initial_breakpoints_and_print_validation(self):
        commands = "run\nprint\nprint 1bad\nprint missing\nprint total\nclear 3\ncontinue\n"
        code, output = run_debug(
            "total = 0\nfor i in range(3) {\n    total = total + i\n}\nprint(total)\n",
            commands,
            initial_breakpoints=[3],
        )
        self.assertEqual(code, 0)
        self.assertIn("Breakpoint at line 3.", output)
        self.assertIn("Usage: print <name>", output)
        self.assertIn("Name 'missing' is not defined.", output)
        self.assertIn("Stopped at demo.bibo:3 [breakpoint]", output)
        self.assertIn("total = 0", output)
        self.assertIn("Program finished.", output)

    def test_program_exit_code_and_runtime_error(self):
        exit_code, exit_output = run_debug('print("bye")\nexit(3)\n', "run\n")
        self.assertEqual(exit_code, 3)
        self.assertIn("bye", exit_output)
        self.assertIn("Program exited with code 3.", exit_output)
        with self.assertRaises(BiboError) as context:
            run_debug("x = 1\ny = 1 / 0\n", "run\n")
        self.assertEqual(context.exception.kind, "RuntimeError")

    def test_debugger_runs_imported_module_code(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "helper.bibo").write_text(
                "fn triple(n) {\n    return n * 3\n}\n", encoding="utf-8"
            )
            source = "import helper\nresult = helper.triple(4)\nprint(result)\n"
            main_path = root / "main.bibo"
            main_path.write_text(source, encoding="utf-8")
            out = io.StringIO()
            commands = "run\nstep\nprint n\ncontinue\n"
            code = debug_program(
                parse(source), source, main_path, folder, [], io.StringIO(commands), out,
                initial_breakpoints=[2],
            )
            output = out.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("Stopped at main.bibo:2 [breakpoint]", output)
            self.assertIn("Stopped at helper.bibo:2 [step]", output)
            self.assertIn("n = 4", output)
            self.assertIn("12", output)
            self.assertIn("Program finished.", output)


class ProfilerTests(unittest.TestCase):
    def test_profile_json_counts_and_sorting(self):
        code, output = run_profile(FIB_SOURCE, sort="name", limit=0, as_json=True)
        self.assertEqual(code, 0)
        self.assertTrue(output.startswith("answer: 165\n"), msg=output)
        report = json.loads(output[output.index("{") :])
        self.assertEqual(report["file"], "fib.bibo")
        rows = report["functions"]
        self.assertEqual([row["name"] for row in rows], ["fib", "workload"])
        fib, workload = rows
        self.assertEqual(fib["calls"], 531)
        self.assertEqual(workload["calls"], 1)
        for row in rows:
            self.assertGreaterEqual(row["total_ms"], 0.0)
            self.assertGreaterEqual(row["self_ms"], 0.0)
            self.assertGreaterEqual(row["average_ms"], 0.0)
            self.assertLessEqual(row["self_ms"], row["total_ms"] + 0.001)
        self.assertAlmostEqual(fib["average_ms"], round(fib["total_ms"] / 531, 3), places=3)
        self.assertAlmostEqual(workload["average_ms"], workload["total_ms"], places=3)

    def test_profile_table_limit_and_order(self):
        code, output = run_profile(FIB_SOURCE, sort="calls", limit=1, as_json=False)
        self.assertEqual(code, 0)
        self.assertIn("Bibo profile (VM): fib.bibo", output)
        self.assertIn("Function", output)
        self.assertIn("Calls", output)
        self.assertIn("fib", output)
        self.assertNotIn("workload", output)
        self.assertIn("answer: 165", output)

        _, options = run_profile(FIB_SOURCE, sort="total", limit=20, as_json=True)
        report = json.loads(options[options.index("{") :])
        self.assertEqual(len(report["functions"]), 2)
        names = [row["name"] for row in report["functions"]]
        self.assertEqual(sorted(names), ["fib", "workload"])
        kept_code, limited = run_profile(FIB_SOURCE, sort="total", limit=1, as_json=True)
        self.assertEqual(kept_code, 0)
        limited_report = json.loads(limited[limited.index("{") :])
        self.assertEqual(len(limited_report["functions"]), 1)

    def test_profile_error_exit_and_no_calls(self):
        with self.assertRaises(BiboError) as context:
            run_profile("fn boom() {\n    return 1 / 0\n}\nboom()\n", as_json=True)
        self.assertEqual(context.exception.kind, "RuntimeError")
        code, output = run_profile('print("no functions")\nexit(4)\n', as_json=False)
        self.assertEqual(code, 4)
        self.assertIn("no functions", output)
        self.assertIn("No function calls were recorded.", output)

    def test_profile_module_functions_and_both_engines_normal_run(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "helper.bibo").write_text(
                "fn triple(n) {\n    return n * 3\n}\n", encoding="utf-8"
            )
            source = "import helper\nprint(helper.triple(7))\n"
            main_path = root / "main.bibo"
            main_path.write_text(source, encoding="utf-8")
            out = io.StringIO()
            code = profile_program(
                parse(source), source, main_path, folder, [], io.StringIO(""), out,
                sort="name", limit=0, as_json=True,
            )
            output = out.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("21", output)
            report = json.loads(output[output.index("{") :])
            self.assertEqual([(row["name"], row["calls"]) for row in report["functions"]], [("triple", 1)])

        results = both_run(FIB_SOURCE)
        self.assertEqual(results[0], ("ok", "answer: 165\n"))
        self.assertEqual(results[1], results[0])

    def test_fuzz_corpus_is_extended_and_parity_clean(self):
        corpus_path = PROJECT_ROOT / "tests" / "fuzz_corpus.json"
        seeds = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(seeds), 38)
        self.assertTrue(all(isinstance(seed, str) and seed.strip() for seed in seeds))
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        try:
            import fuzz
        finally:
            sys.path.pop(0)
        for index, seed in enumerate(seeds):
            self.assertIsNone(fuzz.compare(seed), msg=f"seed #{index}: {seed!r}")


class DebugProfileCliTests(unittest.TestCase):
    def test_debug_cli_options_and_errors(self):
        helped = cli("debug", "--help")
        self.assertEqual(helped.returncode, 0)
        self.assertIn("bibo debug [--break LINE]", helped.stdout)
        missing = cli("debug")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("missing file name", missing.stderr)
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "demo.bibo"
            script.write_text(DEMO_SOURCE, encoding="utf-8")
            no_file = cli("debug", str(Path(folder) / "missing.bibo"))
            self.assertEqual(no_file.returncode, 2)
            self.assertIn("file not found", no_file.stderr)
            bad_line = cli("debug", "--break", "abc", str(script))
            self.assertEqual(bad_line.returncode, 2)
            self.assertIn("needs a line number", bad_line.stderr)
            zero_line = cli("debug", "--break", "0", str(script))
            self.assertEqual(zero_line.returncode, 2)
            self.assertIn("positive line number", zero_line.stderr)
            outside = cli("debug", "--break", "99", str(script))
            self.assertEqual(outside.returncode, 2)
            self.assertIn("outside the file", outside.stderr)
            unknown = cli("debug", "--bogus", str(script))
            self.assertEqual(unknown.returncode, 2)
            self.assertIn("unknown option", unknown.stderr)
            syntax = Path(folder) / "bad.bibo"
            syntax.write_text("fn (\n", encoding="utf-8")
            broken = cli("debug", str(syntax))
            self.assertEqual(broken.returncode, 1)
            self.assertIn("SyntaxError", broken.stderr)
            session = cli("debug", "--break", "7", str(script), input_text="run\ncontinue\n")
            self.assertEqual(session.returncode, 0, session.stdout + session.stderr)
            self.assertIn("Stopped at demo.bibo:7 [breakpoint]", session.stdout)
            self.assertIn("Program finished.", session.stdout)
            self.assertEqual(cli("--help").returncode, 0)
            self.assertIn("bibo profile", cli("--help").stdout)

    def test_profile_cli_options_and_errors(self):
        helped = cli("profile", "--help")
        self.assertEqual(helped.returncode, 0)
        self.assertIn("bibo profile", helped.stdout)
        missing = cli("profile")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("missing file name", missing.stderr)
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "fib.bibo"
            script.write_text(FIB_SOURCE, encoding="utf-8")
            not_found = cli("profile", str(Path(folder) / "missing.bibo"))
            self.assertEqual(not_found.returncode, 2)
            self.assertIn("file not found", not_found.stderr)
            bad_sort = cli("profile", "--sort", "bogus", str(script))
            self.assertEqual(bad_sort.returncode, 2)
            self.assertIn("--sort must be total, self, calls or name", bad_sort.stderr)
            bad_limit = cli("profile", "--limit", "abc", str(script))
            self.assertEqual(bad_limit.returncode, 2)
            self.assertIn("needs a whole number", bad_limit.stderr)
            negative = cli("profile", "--limit", "-1", str(script))
            self.assertEqual(negative.returncode, 2)
            self.assertIn("zero or greater", negative.stderr)
            unknown = cli("profile", "--bogus", str(script))
            self.assertEqual(unknown.returncode, 2)
            self.assertIn("unknown option", unknown.stderr)
            missing_value = cli("profile", "--sort")
            self.assertEqual(missing_value.returncode, 2)
            reported = cli("profile", "--json", "--sort", "name", str(script))
            self.assertEqual(reported.returncode, 0, reported.stdout + reported.stderr)
            self.assertIn("answer: 165", reported.stdout)
            report = json.loads(reported.stdout[reported.stdout.index("{") :])
            self.assertEqual([row["name"] for row in report["functions"]], ["fib", "workload"])
            table = cli("profile", "--sort", "calls", "--limit", "1", str(script))
            self.assertEqual(table.returncode, 0, table.stdout + table.stderr)
            self.assertIn("Bibo profile (VM): fib.bibo", table.stdout)
            self.assertIn("fib", table.stdout)
            self.assertNotIn("workload", table.stdout)
            failing = Path(folder) / "failing.bibo"
            failing.write_text("fn boom() {\n    return 1 / 0\n}\nboom()\n", encoding="utf-8")
            failed = cli("profile", str(failing))
            self.assertEqual(failed.returncode, 1)
            self.assertIn("Bibo profile (VM): failing.bibo", failed.stdout)
            self.assertIn("boom", failed.stdout)
            self.assertIn("RuntimeError", failed.stderr)


if __name__ == "__main__":
    unittest.main()
