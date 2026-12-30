"""Tests for the v2.2.0 release.

Covers dotted imports and packages, the linter (bibo lint), the Bibo project
test runner (bibo test with test_*.bibo files), the browser playground bundle
and the pure-Python wheel/source packaging tool.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from bibo import BiboError, run
from bibo.linter import lint_source

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def result_of(source: str, backend: str, base_dir=None):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend, base_dir=base_dir)
        return ("ok", out.getvalue())
    except BiboError as error:
        return ("error", out.getvalue(), error.kind, error.message, error.line, tuple(error.trace))


def both(test: unittest.TestCase, source: str, base_dir=None):
    fast = result_of(source, "python", base_dir)
    vm = result_of(source, "vm", base_dir)
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_output(test: unittest.TestCase, source: str, base_dir=None) -> str:
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "ok", msg=f"{source}\n{result!r}")
    return result[1]


def both_error(test: unittest.TestCase, source: str, base_dir=None):
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "error", msg=f"{source}\n{result!r}")
    return result


def cli(*args: str, cwd=None, stdin: str = "") -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(PROJECT_ROOT) + (os.pathsep + existing if existing else "")
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(cwd or PROJECT_ROOT),
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )


class DottedImportTests(unittest.TestCase):
    def make_project(self, folder: Path) -> None:
        (folder / "pkg").mkdir()
        (folder / "pkg" / "sub").mkdir()
        (folder / "pkg" / "__init__.bibo").write_text(
            'name = "pkg"\nfn hello() { return "hello " + name }\n', encoding="utf-8"
        )
        (folder / "pkg" / "mathx.bibo").write_text(
            "fn double(n) { return n * 2 }\nvalue = 7\n_hidden = 9\n", encoding="utf-8"
        )
        (folder / "pkg" / "sub" / "deep.bibo").write_text("fn deep() { return 42 }\n", encoding="utf-8")
        (folder / "pkg" / "sub" / "__init__.bibo").write_text('fn init() { return "sub" }\n', encoding="utf-8")

    def test_package_and_dotted_module_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            cases = [
                ("import pkg\nprint(pkg.hello(), pkg.name)\n", "hello pkg pkg\n"),
                ("import pkg.mathx\nprint(mathx.double(4), mathx.value)\n", "8 7\n"),
                ("import pkg.mathx as m\nprint(m.double(5))\n", "10\n"),
                ("from pkg.mathx import double, value\nprint(double(3), value)\n", "6 7\n"),
                ("from pkg.sub.deep import deep\nprint(deep())\n", "42\n"),
                ("import pkg.sub as s\nprint(s.init())\n", "sub\n"),
            ]
            for source, expected in cases:
                with self.subTest(source=source):
                    self.assertEqual(both_output(self, source, base_dir=root), expected)

    def test_dotted_import_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            for source, expected in [
                ("import pkg.nope\n", "Module 'pkg.nope' was not found."),
                ("from pkg.mathx import nope\n", "Module 'pkg.mathx' has no member 'nope'."),
                ("import pkg.mathx\nprint(mathx._hidden)\n", "has no member '_hidden'."),
            ]:
                with self.subTest(source=source):
                    result = both_error(self, source, base_dir=root)
                    self.assertIn(expected, result[3])

    def test_lsp_completion_resolves_dotted_module(self):
        from bibo.lsp import BiboLanguageServer

        server = BiboLanguageServer()
        uri = "file:///tmp/playground-import.bibo"
        server.handle(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {
                    "textDocument": {
                        "uri": uri,
                        "languageId": "bibo",
                        "version": 1,
                        "text": "import pkg.mathx as m\nm.\n",
                    }
                },
            }
        )
        result = server.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "textDocument/completion",
                "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 2}},
            }
        )[0]["result"]
        self.assertEqual(result["items"], [])  # the local package is not in /tmp
        source = "import math as m\nm.\n"
        server.handle(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didChange",
                "params": {
                    "textDocument": {"uri": uri, "version": 2},
                    "contentChanges": [{"text": source}],
                },
            }
        )
        result = server.handle(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "textDocument/completion",
                "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 2}},
            }
        )[0]["result"]
        self.assertIn("sqrt", {item["label"] for item in result["items"]})


class LinterTests(unittest.TestCase):
    SOURCE = (
        "import math\n"
        "import text as t\n"
        "fn demo(print, a) {\n"
        "    x = 1\n"
        "    y = 2\n"
        '    m = {"a": 1, "a": 2}\n'
        "    return x\n"
        "    print(a)\n"
        "}\n"
        "print(demo(1, 2))\n"
    )

    def test_reports_unused_imports_variables_shadowing_and_unreachable_code(self):
        codes = {item.code for item in lint_source(self.SOURCE)}
        self.assertEqual(codes, {"W001", "W002", "W003", "W004", "W005"})
        messages = [item.message for item in lint_source(self.SOURCE)]
        self.assertIn("Import 'math' is never used.", messages)
        self.assertIn("Local variable 'y' is assigned but never used.", messages)
        self.assertIn("Local variable 'm' is assigned but never used.", messages)
        self.assertIn("Parameter 'print' shadows the built-in 'print'.", messages)
        self.assertIn("Unreachable code after 'return'.", messages)
        self.assertIn("Duplicate map key 'a'.", messages)

    def test_clean_source_has_no_diagnostics(self):
        source = (
            "import math\n"
            "fn square(x) {\n"
            "    return x * x\n"
            "}\n"
            "print(square(math.sqrt(16)))\n"
        )
        self.assertEqual(lint_source(source), [])

    def test_underscore_names_and_closure_reads_are_not_flagged(self):
        source = (
            "fn outer() {\n"
            "    _tmp = 1\n"
            "    value = 2\n"
            "    fn inner() { return value }\n"
            "    return inner\n"
            "}\n"
            "print(outer())\n"
        )
        self.assertEqual(lint_source(source), [])

    def test_cli_lint_files_folders_json_and_stdin(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            clean = root / "clean.bibo"
            messy = root / "messy.bibo"
            clean.write_text("x = 1\nprint(x)\n", encoding="utf-8")
            messy.write_text("import math\nx = 1\nprint(x)\n", encoding="utf-8")
            result = cli("lint", str(clean))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = cli("lint", str(messy))
            self.assertEqual(result.returncode, 1)
            self.assertIn("W001", result.stdout)
            result = cli("lint", "--json", folder)
            self.assertEqual(result.returncode, 1)
            data = json.loads(result.stdout)
            self.assertEqual(data[0]["code"], "W001")
            self.assertEqual(data[0]["severity"], "warning")
            stdin_result = cli("lint", "--stdin", stdin="import math\nprint(1)\n")
            self.assertEqual(stdin_result.returncode, 1)
            self.assertIn("Import 'math' is never used.", stdin_result.stdout)
            clean_stdin = cli("lint", "--stdin", stdin="print(1)\n")
            self.assertEqual(clean_stdin.returncode, 0)
            broken = root / "broken.bibo"
            broken.write_text("if true {\n", encoding="utf-8")
            syntax = cli("lint", str(broken))
            self.assertEqual(syntax.returncode, 1)
            self.assertIn("SyntaxError", syntax.stderr)

    def test_lsp_publishes_lint_warnings(self):
        from bibo.lsp import BiboLanguageServer

        server = BiboLanguageServer()
        uri = "file:///tmp/lint-lsp.bibo"
        messages = server.handle(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {
                    "textDocument": {
                        "uri": uri,
                        "languageId": "bibo",
                        "version": 1,
                        "text": "import math\nprint(1)\n",
                    }
                },
            }
        )
        diagnostics = messages[0]["params"]["diagnostics"]
        self.assertEqual(len(diagnostics), 1)
        self.assertEqual(diagnostics[0]["code"], "W001")
        self.assertEqual(diagnostics[0]["severity"], 2)


class UserTestRunnerTests(unittest.TestCase):
    def make_project(self, root: Path, failing: bool = False) -> None:
        (root / "tests").mkdir()
        (root / "calc.bibo").write_text("fn add(a, b) { return a + b }\n", encoding="utf-8")
        expected = "6" if failing else "5"
        (root / "tests" / "test_calc.bibo").write_text(
            "import calc\n\n"
            "fn test_add() {\n"
            "    assert_equal(calc.add(2, 3), 5)\n"
            "    assert_true(calc.add(1, 1) == 2)\n"
            "    assert_false(calc.add(1, 1) == 3)\n"
            "    assert_not_equal(calc.add(1, 1), 3)\n"
            "}\n\n"
            "fn test_more() {\n"
            "    items = [1, 2]\n"
            "    append(items, 3)\n"
            "    assert(items == [1, 2, 3])\n"
            f"    assert_equal(calc.add(2, 3), {expected}, \"wrong sum\")\n"
            "}\n\n"
            'test("add works", test_add)\n'
            'test("more works", test_more)\n',
            encoding="utf-8",
        )

    def test_bibo_test_runs_project_test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root)
            result = cli("test", cwd=root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("add works", result.stdout)
            self.assertIn("more works", result.stdout)
            self.assertIn("2 passed, 0 failed.", result.stdout)
            named = cli("test", "calc", cwd=root)
            self.assertEqual(named.returncode, 0, named.stdout + named.stderr)
            self.assertIn("test_calc.bibo", named.stdout)

    def test_bibo_test_reports_failure_and_continues_other_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_project(root, failing=True)
            result = cli("test", cwd=root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("PASS", result.stdout)
            self.assertIn("FAIL", result.stdout)
            self.assertIn("wrong sum", result.stdout)
            self.assertIn("1 passed, 1 failed.", result.stdout)

    def test_direct_bibo_test_file_and_implicit_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            direct = root / "test_direct.bibo"
            direct.write_text(
                'fn check() {\n    assert_equal(1 + 1, 2)\n}\ntest("one", check)\n', encoding="utf-8"
            )
            result = cli("test", str(direct), cwd=root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("1 passed, 0 failed.", result.stdout)
            script = root / "test_script.bibo"
            script.write_text("x = 1\nassert_equal(x, 1)\n", encoding="utf-8")
            result = cli("test", str(script), cwd=root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("1 passed, 0 failed.", result.stdout)

    def test_assertion_helpers_work_on_both_engines_and_fail_cleanly(self):
        passing = (
            "assert(true)\n"
            "assert_equal(1 + 1, 2)\n"
            "assert_not_equal(1, 2)\n"
            "assert_true(1)\n"
            "assert_false(0)\n"
            "print(\"ok\")\n"
        )
        self.assertEqual(both_output(self, passing), "ok\n")
        result = both_error(self, 'assert_equal(1, 2, "custom failure")\n')
        self.assertEqual(result[3], "custom failure")
        result = both_error(self, "assert_equal(1, 2)\n")
        self.assertIn("Assertion failed: expected 2, got 1.", result[3])
        result = both_error(self, 'fail("stopped")\n')
        self.assertEqual(result[3], "stopped")

    def test_test_builtin_requires_runner(self):
        result = both_error(self, "test(\"x\", print)\n")
        self.assertIn("can only be used in test files", result[3])


class PackagingTests(unittest.TestCase):
    def test_wheel_and_sdist_contain_the_runtime(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            result = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "tools" / "build_package.py"), "--output", str(output)],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            wheels = list(output.glob("bibo_lang-2.10.0-py3-none-any.whl"))
            sdists = list(output.glob("bibo_lang-2.10.0.tar.gz"))
            self.assertEqual(len(wheels), 1)
            self.assertEqual(len(sdists), 1)
            with zipfile.ZipFile(wheels[0]) as archive:
                names = set(archive.namelist())
                for needed in (
                    "bibo/__init__.py",
                    "bibo/formatter.py",
                    "bibo/linter.py",
                    "bibo/assets/logo-96.png",
                    "bibo/manual_data/README.md",
                    "bibo/manual_data/docs/ide.md",
                    "bibo/manual_data/docs/tr/ide.md",
                    "bibo/lsp.py",
                    "bibo/testrunner.py",
                    "bibo/lib/files.bibo",
                    "bibo_lang-2.10.0.dist-info/METADATA",
                    "bibo_lang-2.10.0.dist-info/entry_points.txt",
                    "bibo_lang-2.10.0.dist-info/RECORD",
                ):
                    self.assertIn(needed, names)
                metadata = archive.read("bibo_lang-2.10.0.dist-info/METADATA").decode("utf-8")
                self.assertIn("Name: bibo-lang", metadata)
                self.assertIn("Version: 2.10.0", metadata)
                entry_points = archive.read("bibo_lang-2.10.0.dist-info/entry_points.txt").decode("utf-8")
                self.assertIn("bibo = bibo.__main__:main", entry_points)
            with tarfile.open(sdists[0], "r:gz") as archive:
                names = set(archive.getnames())
                self.assertIn("bibo_lang-2.10.0/pyproject.toml", names)
                self.assertIn("bibo_lang-2.10.0/bibo/linter.py", names)
                self.assertIn("bibo_lang-2.10.0/bibo/manual_data/docs/offline-docs.md", names)


if __name__ == "__main__":
    unittest.main()
