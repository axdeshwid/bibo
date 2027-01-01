"""Tests for the v0.10.0 work and the v1.0.0 additions.

These tests cover the v0.10.0 additions and optimizations and the v1.0.0
fast-backend and launcher work:

- files.make_dir, list_dir, copy and remove
- web.escape, web.json_parse and web.today
- the bibo run, bibo serve and bibo test commands
- fast-backend optimizations and the release check script
- leaf factory calls, shared depth checks and the fast launcher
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


def both_errors(test: unittest.TestCase, source: str):
    """Run a program that must fail on both engines and compare the errors."""
    results = []
    for backend in ("python", "vm"):
        out = io.StringIO()
        try:
            run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
        except BiboError as error:
            results.append((error.message, error.line, error.col, list(error.trace)))
        else:
            results.append(("no error", out.getvalue()))
    test.assertEqual(results[0], results[1], msg=source)
    return results[0]


class FastBackendOptimizationTests(unittest.TestCase):
    def test_top_level_locals_are_published_to_module_members(self):
        source = "a = 2\nb = 3\ntotal = a + b\nprint(total)\n"
        self.assertEqual(run_both(self, source), "5\n")
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "helper.bibo").write_text(
                "value = 21\nfn double(n) { return n * 2 }\ndoubled = double(value)\n",
                encoding="utf-8",
            )
            program = "import helper\nprint(helper.value, helper.doubled, helper.double(4))\n"
            outputs = []
            for backend in ("python", "vm"):
                out = io.StringIO()
                run(program, stdout=out, stdin=io.StringIO(""), base_dir=folder, backend=backend)
                outputs.append(out.getvalue())
        self.assertEqual(outputs, ["21 42 8\n", "21 42 8\n"])

    def test_top_level_unassigned_names_still_error_clearly(self):
        cases = (
            ("print(x)\nx = 1\n", 1),
            ("if false { x = 1 }\nprint(x)\n", 2),
            ("x = x + 1\n", 1),
        )
        for source, expected_line in cases:
            results = []
            for backend in ("python", "vm"):
                try:
                    run(source, stdout=io.StringIO(), stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
                except BiboError as error:
                    results.append((error.message, error.line))
            self.assertEqual(len(results), 2)
            for message, line in results:
                self.assertIn("Variable 'x' is not defined", message)
                self.assertEqual(line, expected_line)
        message, line, _col, _trace = both_errors(self, "print(g())\nfn g() { return 1 }\n")
        self.assertIn("Function 'g' is not defined", message)
        self.assertEqual(line, 1)

    def test_inferred_local_types_fall_back_when_types_mix(self):
        cases = {
            'x = 1\nx = x + 1.5\nprint(x)\n': "2.5\n",
            'x = 1\nx = x + "a"\nprint(x)\n': "1a\n",
            "total = 0\nfor i in range(3) {\n    total = total + i\n}\nprint(total, i)\n": "3 2\n",
            'fn join_parts(n) {\n    text = ""\n    for i in range(n) {\n        text = text + i\n    }\n    return text\n}\nprint(join_parts(4))\n': "0123\n",
            'v = "a"\nv = v * 3\nprint(v)\n': "aaa\n",
            "fn f(flag) {\n    x = 1\n    if flag { x = \"many\" }\n    return x + \"!\"\n}\nprint(f(true), f(false))\n": "many! 1!\n",
        }
        for source, expected in cases.items():
            with self.subTest(source=source.splitlines()[0]):
                self.assertEqual(run_both(self, source), expected)

    def test_self_recursive_calls_keep_bibo_arity_errors_and_closures(self):
        message, _line, _col, _trace = both_errors(
            self, "fn f(n) {\n    return f(n, 1)\n}\nf(1)\n"
        )
        self.assertIn("Function 'f' expects 1 argument, but got 2.", message)
        source = (
            "fn outer() {\n"
            "    fn down(n) {\n"
            "        if n <= 0 { return 0 }\n"
            "        return n + down(n - 1)\n"
            "    }\n"
            "    return down(10)\n"
            "}\n"
            "print(outer())\n"
        )
        self.assertEqual(run_both(self, source), "55\n")
        source = (
            "fn make_counter() {\n"
            "    state = [0]\n"
            "    fn next_value() {\n"
            "        state[0] = state[0] + 1\n"
            "        return state[0]\n"
            "    }\n"
            "    return next_value\n"
            "}\n"
            "next_value = make_counter()\n"
            "total = 0\n"
            "for i in range(5) {\n"
            "    total = total + next_value()\n"
            "}\n"
            "print(total)\n"
        )
        self.assertEqual(run_both(self, source), "15\n")

    def test_inline_index_and_string_fast_paths_keep_errors(self):
        self.assertEqual(
            run_both(self, 'items = [10, 20]\nprint(items[0], items[1], items[-1])\n'),
            "10 20 20\n",
        )
        self.assertEqual(run_both(self, 'print("ab"[1], "k" + 4, 4 + "k")\n'), "b k4 4k\n")
        message, _line, _col, _trace = both_errors(self, "x = []\nprint(x[0])\n")
        self.assertIn("List index 0 is out of range for a list of length 0.", message)
        message, _line, _col, _trace = both_errors(self, "x = [1]\nx[0] = 2\nprint(x[5])\n")
        self.assertIn("List index 5 is out of range for a list of length 1.", message)
        message, _line, _col, _trace = both_errors(self, "print(true + 1)\n")
        self.assertIn("'+' cannot combine a boolean and a number.", message)

    def test_loop_condition_type_cache_keeps_fallbacks(self):
        source = (
            "fn sum_to(limit) {\n"
            "    total = 0\n"
            "    i = 1\n"
            "    while i <= limit {\n"
            "        total = total + i\n"
            "        i = i + 1\n"
            "    }\n"
            "    return total\n"
            "}\n"
            "print(sum_to(4), sum_to(2.5), sum_to(4.5))\n"
        )
        self.assertEqual(run_both(self, source), "10 3 10\n")
        source = (
            "fn shrink() {\n"
            "    limit = 3\n"
            "    i = 0\n"
            "    while i < limit {\n"
            "        limit = limit - 1\n"
            "        i = i + 1\n"
            "    }\n"
            "    return i\n"
            "}\n"
            "print(shrink())\n"
        )
        self.assertEqual(run_both(self, source), "2\n")
        source = 'while false and missing < 1 { print("no") }\nprint("ok")\n'
        self.assertEqual(run_both(self, source), "ok\n")

    def test_typed_list_elements_keep_guards_when_lists_can_change(self):
        source = (
            "fn make() {\n"
            "    s = [0, 10]\n"
            "    fn inc() {\n"
            "        s[1] = s[1] + s[0]\n"
            "        s[0] = s[0] + 1\n"
            "        return s[1]\n"
            "    }\n"
            "    return inc\n"
            "}\n"
            "c = make()\n"
            "print(c(), c())\n"
        )
        self.assertEqual(run_both(self, source), "10 11\n")
        # Lists that escape, grow or change item types must keep the general rules.
        self.assertEqual(
            run_both(self, 's = [1]\nappend(s, "x")\nprint(s[0] + 1, s[1] + 1)\n'),
            "2 x1\n",
        )
        self.assertEqual(
            run_both(self, "s = [0]\ni = 0\ns[i] = 7\nprint(s[0] + 1)\n"),
            "8\n",
        )
        message, _line, _col, _trace = both_errors(self, "s = []\ns[0] = 1\n")
        self.assertIn("List index 0 is out of range for a list of length 0.", message)
        self.assertEqual(
            run_both(self, 's = [0]\ni = 0\ns[i] = "x"\nprint(s[0] + 1)\n'),
            "x1\n",
        )
        source = (
            "fn make() {\n"
            "    s = [0]\n"
            "    fn inc() { s[0] += 2\n return s[0] }\n"
            "    return inc\n"
            "}\n"
            "c = make()\n"
            "print(c(), c(), c())\n"
        )
        self.assertEqual(run_both(self, source), "2 4 6\n")

    def test_map_index_and_store_fast_paths_keep_bibo_errors(self):
        self.assertEqual(
            run_both(self, 'm = {"a": null, "b": false, "c": 0}\nprint(m["a"], m["b"], m["c"], m["a"] == null)\n'),
            "null false 0 true\n",
        )
        self.assertEqual(
            run_both(self, 'm = {}\nkey = "x"\nm[key] = 7\nprint(m[key] + 1, m["x"])\n'),
            "8 7\n",
        )
        self.assertEqual(
            run_both(self, 'm = {}\nfor i in range(3) { m["k" + i] = i * 2 }\nprint(m["k0"], m["k1"], m["k2"])\n'),
            "0 2 4\n",
        )
        message, _line, _col, _trace = both_errors(self, 'm = {"a": 1}\nprint(m["b"])\n')
        self.assertIn("Key 'b' was not found in the map.", message)
        message, _line, _col, _trace = both_errors(self, "m = {}\nk = 1\nm[k] = 2\n")
        self.assertIn("Map keys must be strings, but got a number.", message)
        message, _line, _col, _trace = both_errors(self, 'm = {"a": 1}\nk = 1\nprint(m[k])\n')
        self.assertIn("Map keys must be strings, but got a number.", message)
        self.assertEqual(run_both(self, 'm = {"a": "x"}\nprint(m["a"] + 1)\n'), "x1\n")

    def test_int_specialized_functions_keep_limits_and_mixed_types(self):
        source = (
            "fn fib(n) {\n"
            "    if n < 2 { return n }\n"
            "    return fib(n - 1) + fib(n - 2)\n"
            "}\n"
            "fn sum_to(limit) {\n"
            "    total = 0\n"
            "    i = 0\n"
            "    while i < limit {\n"
            "        i += 1\n"
            "        if i == 2 { continue }\n"
            "        if i > 5 { break }\n"
            "        total += i * 2\n"
            "    }\n"
            "    return total\n"
            "}\n"
            "fn fact(n) {\n"
            "    if n <= 1 { return 1 }\n"
            "    return n * fact(n - 1)\n"
            "}\n"
            "print(fib(10), fib(4.5), sum_to(0), sum_to(4), sum_to(50), sum_to(2.5), fact(10))\n"
        )
        self.assertEqual(run_both(self, source), "55 5.5 0 16 26 8 3628800\n")
        message, _line, _col, _trace = both_errors(
            self,
            "fn sum_to(limit) {\n    total = 0\n    i = 1\n    while i <= limit {\n"
            "        total = total + i\n        i = i + 1\n    }\n    return total\n}\n"
            "print(sum_to())\n",
        )
        self.assertIn("Function 'sum_to' expects 1 argument, but got 0.", message)
        message, _line, _col, _trace = both_errors(
            self,
            "fn sum_to(limit) {\n    total = 0\n    i = 1\n    while i <= limit {\n"
            "        total = total + i\n        i = i + 1\n    }\n    return total\n}\n"
            'print(sum_to("x"))\n',
        )
        self.assertIn("'<=' needs two numbers or two strings to compare", message)
        # The call-depth limit and its trace are the same as the VM's.
        down = "fn down(n) {\n    if n == 0 { return 0 }\n    return down(n - 1)\n}\n"
        self.assertEqual(run_both(self, down + "print(down(999))\n"), "0\n")
        message, line, col, trace = both_errors(self, down + "print(down(1000))\n")
        self.assertIn("Maximum recursion depth exceeded", message)
        self.assertEqual((line, col), (3, 12))
        self.assertEqual(len(trace), 1000)
        self.assertEqual(trace[-1], ("main", 5, 0))

    def test_leaf_factory_calls_keep_errors_and_arity_checks(self):
        source = (
            "fn make_counter() {\n"
            "    state = [0]\n"
            "    fn next_value() {\n"
            "        state[0] = state[0] + 1\n"
            "        return state[0]\n"
            "    }\n"
            "    return next_value\n"
            "}\n"
            "next_value = make_counter()\n"
            "total = 0\n"
            "for i in range(5) { total = total + next_value() }\n"
            "print(total, next_value())\n"
        )
        self.assertEqual(run_both(self, source), "15 6\n")
        bad = (
            "fn make() {\n"
            "    fn add_one(x) { return x + 1 }\n"
            "    return add_one\n"
            "}\n"
            "add = make()\n"
            "print(add(4), add(1, 2))\n"
        )
        message, _line, _col, _trace = both_errors(self, bad)
        self.assertIn("Function 'add_one' expects 1 argument, but got 2.", message)
        changed = (
            "fn make() {\n"
            "    fn f() { return 1 }\n"
            "    return f\n"
            "}\n"
            "g = make()\n"
            "g = 5\n"
            "print(g())\n"
        )
        message, _line, _col, _trace = both_errors(self, changed)
        self.assertIn("not a function", message)
        branch = (
            "fn pick(flag) {\n"
            "    fn one() { return 1 }\n"
            "    fn two() { return 2 }\n"
            "    if flag { return one }\n"
            "    return two\n"
            "}\n"
            "a = pick(true)\n"
            "b = pick(false)\n"
            "print(a(), b())\n"
        )
        self.assertEqual(run_both(self, branch), "1 2\n")
        nested_call = (
            "fn make() {\n"
            "    fn show() { return str(5) }\n"
            "    return show\n"
            "}\n"
            "show = make()\n"
            "print(show())\n"
        )
        self.assertEqual(run_both(self, nested_call), "5\n")

    def test_two_self_calls_share_one_depth_check_safely(self):
        tree = (
            "fn tree(n) {\n"
            "    if n <= 0 { return 1 }\n"
            "    return tree(n - 1) + tree(n - 1)\n"
            "}\n"
        )
        self.assertEqual(run_both(self, tree + "print(tree(5))\n"), "32\n")
        message, line, col, trace = both_errors(self, tree + "print(tree(5000))\n")
        self.assertIn("Maximum recursion depth exceeded", message)
        self.assertEqual((line, col), (3, 12))
        self.assertEqual(len(trace), 1000)
        # A conditional second call still checks depth when the first is skipped.
        guarded = (
            "fn choose(n, flag) {\n"
            "    if n <= 0 { return 0 }\n"
            "    if flag { return choose(n - 1, flag) }\n"
            "    return 1 + choose(n - 1, flag)\n"
            "}\n"
        )
        self.assertEqual(run_both(self, guarded + "print(choose(10, false))\n"), "10\n")
        message, line, col, _trace = both_errors(self, guarded + "print(choose(5000, false))\n")
        self.assertIn("Maximum recursion depth exceeded", message)
        self.assertEqual((line, col), (4, 16))

    def test_reused_engine_keeps_published_globals(self):
        source_one = "x = 10\nx\n"
        source_two = "x + 5\n"
        from bibo.lexer import Lexer
        from bibo.parser import Parser
        from bibo.pybackend import PyBackend

        out = io.StringIO()
        engine = PyBackend(stdout=out, stdin=io.StringIO(""), echo=True)
        engine.run(Parser(Lexer(source_one).tokenize()).parse(), source_one)
        engine.run(Parser(Lexer(source_two).tokenize()).parse(), source_two)
        self.assertIn("10\n", out.getvalue())
        self.assertIn("15\n", out.getvalue())
        self.assertEqual(engine.globals["x"], 10)


class CliTargetTests(unittest.TestCase):
    def test_one_plus_one(self):
        self.assertEqual(1 + 1, 2)


class TestBiboCommandsV10(unittest.TestCase):
    def test_fast_launcher_runs_programs_and_version(self):
        launcher = str(PROJECT_ROOT / "bibo" / "launcher.py")
        version = subprocess.run(
            [sys.executable, "-S", launcher, "--version"],
            cwd=str(PROJECT_ROOT), capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(version.returncode, 0, msg=version.stderr)
        self.assertIn("Bibo 2.11.0", version.stdout)
        result = subprocess.run(
            [sys.executable, "-S", launcher, "run", "examples/hello.bibo"],
            cwd=str(PROJECT_ROOT), capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Hello", result.stdout)

    def test_help_lists_bibo_commands(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        for text in ("bibo run", "bibo serve", "bibo test", "--vm", "--emit-python"):
            self.assertIn(text, result.stdout)
        test_help = run_cli("test", "--help")
        self.assertEqual(test_help.returncode, 0, msg=test_help.stderr)
        self.assertIn("bibo test v08 -v", test_help.stdout)
        self.assertIn("v10", test_help.stdout)
        self.assertIn("v11", test_help.stdout)
        self.assertIn("v12", test_help.stdout)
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


class ReleaseCheckTests(unittest.TestCase):
    def test_release_check_passes(self):
        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "tools" / "release_check.py")],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
        self.assertIn("Release check passed for Bibo", result.stdout)


if __name__ == "__main__":
    unittest.main()
