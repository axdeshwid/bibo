"""Tests for the v0.10 development work.

The current release is still v0.9.0; these tests cover the Unreleased work:

- files.make_dir, list_dir, copy and remove
- web.escape, web.json_parse and web.today
- the bibo run, bibo serve and bibo test commands
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bibo import BiboError, run

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_source(source: str, backend: str = "python") -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
    return out.getvalue()


def run_both(test: unittest.TestCase, source: str) -> str:
    fast = run_source(source, "python")
    vm = run_source(source, "vm")
    test.assertEqual(fast, vm)
    return fast


def error_from(source: str) -> str:
    try:
        run_source(source)
    except BiboError as error:
        return error.message
    return "<no error>"


def run_cli(*args: str, cwd: Path | str = PROJECT_ROOT, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=timeout,
    )


class FilesHelperTests(unittest.TestCase):
    def test_make_dir_copy_list_and_remove(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).as_posix()
            source = (
                "import files\n"
                f'root = "{root}"\n'
                'files.make_dir(root + "/a/b")\n'
                'files.write(root + "/a/b/hello.txt", "hello\\nworld")\n'
                'print(files.exists(root + "/a/b/hello.txt"))\n'
                'files.copy(root + "/a/b/hello.txt", root + "/x/y/copy.txt")\n'
                'print(files.read(root + "/x/y/copy.txt"))\n'
                'print(files.list_dir(root + "/a/b"))\n'
                'files.make_dir(root + "/a/b")\n'
                'files.remove(root + "/a")\n'
                'print(files.exists(root + "/a"), files.exists(root + "/x/y/copy.txt"))\n'
                'files.remove(root + "/x/y/copy.txt")\n'
                'print(files.exists(root + "/x/y/copy.txt"))\n'
            )
            expected = "true\nhello\nworld\n[\"hello.txt\"]\nfalse true\nfalse\n"
            self.assertEqual(run_both(self, source), expected)

    def test_file_helper_errors_are_friendly(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).as_posix()
            cases = [
                (
                    'import files\nfiles.copy("no-such-file-v10.txt", "out.txt")\n',
                    "File 'no-such-file-v10.txt' was not found.",
                ),
                (
                    'import files\nfiles.remove("no-such-path-v10")\n',
                    "Path 'no-such-path-v10' was not found.",
                ),
                (
                    'import files\nfiles.list_dir("no-such-folder-v10")\n',
                    "Folder 'no-such-folder-v10' was not found.",
                ),
            ]
            for source, expected in cases:
                self.assertEqual(error_from(source), expected)
            # A file cannot be used as a folder.
            source = (
                "import files\n"
                f'root = "{root}"\n'
                'files.write(root + "/plain.txt", "x")\n'
                'files.make_dir(root + "/plain.txt")\n'
            )
            message = error_from(source)
            self.assertIn("Could not create folder", message)
            self.assertIn("plain.txt", message)


class WebHelperTests(unittest.TestCase):
    def test_json_parse_returns_bibo_values(self):
        source = (
            "import web\n"
            'data = web.json_parse("{\\"ok\\": true, \\"items\\": [1, 2.5, null], \\"name\\": \\"Ada\\"}")\n'
            'print(data["ok"], data["items"][0], data["items"][1], data["items"][2], data["name"])\n'
            'print(len(data["items"]), type(data["items"]), type(data))\n'
        )
        self.assertEqual(run_both(self, source), "true 1 2.5 null Ada\n3 list map\n")

    def test_json_parse_errors_are_friendly(self):
        message = error_from('import web\nweb.json_parse("{bad")\n')
        self.assertIn("web.json_parse could not read JSON at line 1, column 2", message)
        self.assertEqual(error_from("import web\nweb.json_parse(5)\n"), "web: json_parse needs JSON text as a string.")
        self.assertEqual(error_from("import web\nweb.json_parse(null)\n"), "web: json_parse needs JSON text as a string.")

    def test_escape_and_today(self):
        source = (
            "import web\n"
            'print(web.escape("<b> & \\"q\\" \'x\'"))\n'
            "day = web.today()\n"
            "print(len(day), day[4], day[7])\n"
        )
        expected = "&lt;b&gt; &amp; &quot;q&quot; &#x27;x&#x27;\n10 - -\n"
        self.assertEqual(run_both(self, source), expected)


class CliTargetTests(unittest.TestCase):
    def test_one_plus_one(self):
        self.assertEqual(1 + 1, 2)


class TestBiboCommandsV10(unittest.TestCase):
    def test_help_lists_bibo_commands(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        for text in ("bibo run", "bibo serve", "bibo test", "--vm", "--emit-python"):
            self.assertIn(text, result.stdout)
        test_help = run_cli("test", "--help")
        self.assertEqual(test_help.returncode, 0, msg=test_help.stderr)
        self.assertIn("bibo test v08 -v", test_help.stdout)
        self.assertIn("website", test_help.stdout)

    def test_run_command_passes_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "args.bibo"
            path.write_text("print(args)\n", encoding="utf-8")
            result = run_cli("run", str(path), "--vm", "x")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, '["--vm", "x"]\n')

    def test_run_and_serve_accept_backend_options_before_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "args.bibo"
            path.write_text("print(args)\n", encoding="utf-8")
            run_result = run_cli("run", "--vm", str(path), "one")
            serve_result = run_cli("serve", "--vm", str(path), "8080")
        self.assertEqual(run_result.returncode, 0, msg=run_result.stderr)
        self.assertEqual(run_result.stdout, '["one"]\n')
        self.assertEqual(serve_result.returncode, 0, msg=serve_result.stderr)
        self.assertEqual(serve_result.stdout, '["8080"]\n')

    def test_serve_runs_a_file(self):
        result = run_cli("serve", "examples/hello.bibo")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Hello, Bibo!", result.stdout)

    def test_run_and_serve_need_a_file(self):
        for command in ("run", "serve"):
            result = run_cli(command)
            self.assertEqual(result.returncode, 2)
            self.assertIn("missing file", result.stderr)

    def test_test_command_runs_one_test_name(self):
        result = run_cli("test", "tests.test_v10.CliTargetTests.test_one_plus_one", "-v")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Bibo", result.stdout)
        self.assertIn("test_one_plus_one", result.stderr)
        self.assertIn("Ran 1 test", result.stderr)
        self.assertIn("OK", result.stderr)

    def test_test_command_reports_failures(self):
        with tempfile.TemporaryDirectory() as folder:
            tests_dir = Path(folder) / "tests"
            tests_dir.mkdir()
            (tests_dir / "__init__.py").write_text("", encoding="utf-8")
            (tests_dir / "test_fail.py").write_text(
                "import unittest\n\n\nclass Failing(unittest.TestCase):\n    def test_wrong(self):\n        self.assertEqual(1, 2)\n",
                encoding="utf-8",
            )
            result = run_cli("test", cwd=folder)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Ran 1 test", result.stderr)
        self.assertIn("FAILED (failures=1)", result.stderr)

    def test_test_command_needs_the_project_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            result = run_cli("test", cwd=folder)
        self.assertEqual(result.returncode, 2)
        self.assertIn("tests folder was not found", result.stderr)

    def test_test_command_rejects_bad_arguments(self):
        option = run_cli("test", "--nope")
        self.assertEqual(option.returncode, 2)
        self.assertIn("unknown option for bibo test", option.stderr)
        extra = run_cli("test", "v08", "v09")
        self.assertEqual(extra.returncode, 2)
        self.assertIn("takes one test name", extra.stderr)


if __name__ == "__main__":
    unittest.main()
