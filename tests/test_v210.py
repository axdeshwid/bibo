"""Tests for the performance work: startup, fast paths, caches and SQLite."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bibo import BiboError, run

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


class BuiltinFastPathTests(unittest.TestCase):
    def test_append_and_pop_success_both_engines(self):
        source = """
items = []
append(items, 1)
append(items, "two")
append(items, [3])
print(len(items), items)
last = pop(items)
print(last, len(items), pop([7, 8]))
"""
        self.assertEqual(both_output(self, source), "3 [1, \"two\", [3]]\n[3] 2 8\n")

    def test_append_pop_errors_and_shadowing(self):
        cases = [
            ("append(5, 1)\n", "expects a list as its first argument"),
            ("x = []\nappend(x, 1)\nprint(x[3])\n", "out of range"),
            ("print(pop([]))\n", "Cannot pop from an empty list."),
            ("print(pop(5))\n", "expects a list"),
            ("append = 5\nappend([], 1)\n", "is not a function"),
            ("append = 5\nprint(append)\n", "5"),
            ("str = 5\nprint(str)\n", "5"),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both(self, source)
                if result[0] == "error":
                    self.assertIn(needle, result[3])
                else:
                    self.assertEqual(result[1].strip(), needle)

    def test_append_pop_shadowed_by_parameter_and_local(self):
        source = """
fn push(values, value) {
    append(values, value)
    return values
}

fn use_parameter(append) {
    return append([1], 2)
}

fn local_shadow() {
    append = 7
    return append
}

values = []
push(values, 4)
print(values, use_parameter(push), local_shadow())
"""
        self.assertEqual(both_output(self, source), "[4] [1, 2] 7\n")

    def test_append_argument_order_and_errors(self):
        source = """
log = []
fn note(value) {
    append(log, value)
    return value
}
target = []
append(note(target), note(5))
print(target, log)
try {
    append(5, note(9))
} catch err {
    print(err.message)
}
print(log)
"""
        self.assertEqual(
            both_output(self, source),
            "[5] [[5], 5]\n'append' expects a list as its first argument, but got a number.\n[[5], 5, 9]\n",
        )

    def test_len_and_str_fast_paths_and_errors(self):
        source = """
items = [1, 2, 3]
print(len(items), len("hello"), len({"a": 1, "b": 2}))
print(str(42), str(-7), str("same"), str(true), str(false), str(null), str(3.5))
number = 10
text_value = "abc"
print(str(number), str(text_value), len(text_value))
try {
    len(5)
} catch err {
    print(err.message)
}
try {
    len(null)
} catch err {
    print(err.message)
}
"""
        self.assertEqual(
            both_output(self, source),
            "3 5 2\n42 -7 same true false null 3.5\n10 abc 3\n"
            "'len' expects a string, a list or a map, but got a number.\n"
            "'len' expects a string, a list or a map, but got null.\n",
        )

    def test_append_reassignment_in_function_disables_fast_path(self):
        source = """
fn patch(values) {
    append = 3
    return append
}
print(patch([1]))
"""
        self.assertEqual(both_output(self, source), "3\n")


class TemplateCacheTests(unittest.TestCase):
    def test_inline_render_values_and_errors_are_not_cached(self):
        from bibo import webtemplate

        webtemplate._parse_inline.cache_clear()
        webtemplate._compile_expression.cache_clear()
        first = webtemplate.render_string("{{ name }}: {{ items | length }}", {"name": "Ada", "items": [1, 2]}, ".")
        second = webtemplate.render_string("{{ name }}: {{ items | length }}", {"name": "Bibo", "items": [1, 2, 3]}, ".")
        self.assertEqual(first, "Ada: 2")
        self.assertEqual(second, "Bibo: 3")
        self.assertGreaterEqual(webtemplate._parse_inline.cache_info().hits, 1)
        for template, needle in (
            ("{{ 1 + }}", "not valid"),
            ("{{ missing }}", "no value for 'missing'"),
            ("{{ user.name }}", "no value for 'user'"),
            ("{% if x %}open", "endif"),
        ):
            with self.subTest(template=template):
                for _ in range(2):
                    with self.assertRaises(webtemplate.TemplateError) as caught:
                        webtemplate.render_string(template, {})
                    self.assertIn(needle, str(caught.exception))
        self.assertEqual(webtemplate._parse_inline.cache_info().maxsize, 256)
        self.assertEqual(webtemplate._compile_expression.cache_info().maxsize, 512)

    def test_template_caches_are_bounded_and_thread_safe(self):
        from bibo import webtemplate

        webtemplate._parse_inline.cache_clear()
        webtemplate._compile_expression.cache_clear()
        for index in range(300):
            self.assertEqual(
                webtemplate.render_string(f"{{{{ value + {index} }}}}", {"value": 1}, "."),
                str(1 + index),
            )
        self.assertLessEqual(webtemplate._parse_inline.cache_info().currsize, 256)
        self.assertLessEqual(webtemplate._compile_expression.cache_info().currsize, 512)
        import threading

        results = []

        def render(index):
            results.append(webtemplate.render_string("{{ a }}-{{ b }}", {"a": index, "b": index * 2}, "."))

        threads = [threading.Thread(target=render, args=(index,)) for index in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), [f"{i}-{i * 2}" for i in range(8)])

    def test_file_template_cache_detects_edits_in_child_and_parent(self):
        from bibo import webtemplate

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / "base.html"
            page = root / "page.html"
            base.write_text("<main>{% block body %}base{% endblock %}</main>", encoding="utf-8")
            page.write_text('{% extends "base.html" %}{% block body %}{{ title }}{% endblock %}', encoding="utf-8")
            self.assertEqual(webtemplate.render_file("page.html", {"title": "one"}, folder), "<main>one</main>")
            base.write_text("<main class='x'>{% block body %}base{% endblock %}</main>", encoding="utf-8")
            self.assertEqual(webtemplate.render_file("page.html", {"title": "one"}, folder), "<main class='x'>one</main>")
            page.write_text('{% extends "base.html" %}{% block body %}[{{ title }}]{% endblock %}', encoding="utf-8")
            self.assertEqual(webtemplate.render_file("page.html", {"title": "two"}, folder), "<main class='x'>[two]</main>")
            self.assertEqual(
                webtemplate.render_string("<ul>{% for item in items %}<li>{{ item.name }}{% if item.active %} *{% endif %}</li>{% endfor %}</ul>", {"items": [{"name": "a", "active": True}]}, folder),
                "<ul><li>a *</li></ul>",
            )

    def test_template_traversal_and_symlink_rules(self):
        from bibo import webtemplate

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            templates = root / "templates"
            templates.mkdir()
            (root / "secret.txt").write_text("secret", encoding="utf-8")
            (templates / "ok.html").write_text("ok", encoding="utf-8")
            with self.assertRaises(webtemplate.TemplateError) as caught:
                webtemplate.render_file("../secret.txt", {}, str(templates))
            self.assertIn("outside the templates folder", str(caught.exception))
            with self.assertRaises(webtemplate.TemplateError) as caught:
                webtemplate.render_string('{% include "../secret.txt" %}', {}, str(templates))
            self.assertIn("outside the templates folder", str(caught.exception))
            link = templates / "link.html"
            try:
                os.symlink(root / "secret.txt", link)
            except (OSError, NotImplementedError, AttributeError):
                return
            with self.assertRaises(webtemplate.TemplateError) as caught:
                webtemplate.render_file("link.html", {}, str(templates))
            self.assertIn("outside the templates folder", str(caught.exception))

    def test_path_expression_errors_match_expectations(self):
        from bibo import webtemplate

        with self.assertRaises(webtemplate.TemplateError) as caught:
            webtemplate.render_string("{{ data.user.name }}", {"data": {"user": {}}})
        self.assertIn("no value for 'data.user.name'", str(caught.exception))
        with self.assertRaises(webtemplate.TemplateError) as caught:
            webtemplate.render_string("{{ data.user.name }}", {"data": {"user": 5}})
        self.assertIn("cannot read 'name' from this value", str(caught.exception))
        self.assertEqual(webtemplate.render_string("{{ data.user.name | default('x') }}", {}, "."), "x")
        self.assertEqual(webtemplate.render_string("{{ a.b.c }}", {"a": {"b": {"c": 4}}}, "."), "4")


class SqliteFastPathTests(unittest.TestCase):
    def test_rows_types_duplicates_and_limits_both_engines(self):
        source = """
import sqlite

db = sqlite.open(":memory:")
sqlite.execute(db, "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, amount REAL, data BLOB, note TEXT)")
sqlite.execute(db, "INSERT INTO items (name, amount, data, note) VALUES (?, ?, X'0102', ?)", ["a", 1.5, null])
sqlite.execute(db, "INSERT INTO items (name, amount, data, note) VALUES (?, ?, ?, ?)", [true, 2, null, "x"])
rows = sqlite.query(db, "SELECT id, name, amount, data, note FROM items ORDER BY id")
print(rows)
print(sqlite.query(db, "SELECT id FROM items WHERE id > 99"))
print(len(sqlite.query(db, "SELECT id FROM items ORDER BY id", [], 1)))
print(sqlite.query(db, "SELECT 1 AS a, 2 AS a"))
print(sqlite.query(db, "SELECT 1 AS a, 2 AS a")[0]["a"])
sqlite.close(db)
"""
        output = both_output(self, source)
        self.assertIn('"name": "a"', output)
        self.assertIn("b'\\x01\\x02'", output)
        self.assertIn('"note": null', output)
        self.assertIn('"amount": 2', output)
        self.assertIn('[]\n1\n[{"a": 2}]\n2\n', output)


class ModuleCacheTests(unittest.TestCase):
    def make_module(self, folder: Path, return_expression: str = "n * 2") -> None:
        (folder / "helper.bibo").write_text(
            f"fn double(n) {{\n    return {return_expression}\n}}\n\nfn fail(n) {{\n    return missing + n\n}}\n",
            encoding="utf-8",
        )

    def test_module_cache_hit_edit_corruption_and_error_parity(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as cache:
            root = Path(folder)
            cache_root = Path(cache)
            self.make_module(root)
            source = (
                "import helper\n"
                "print(helper.double(21))\n"
                "try {\n"
                "    helper.fail(1)\n"
                "} catch err {\n"
                "    print(err.kind, err.line, err.col, err.message, len(err.trace))\n"
                "}\n"
            )
            with mock.patch.dict(os.environ, {"BIBO_CACHE_DIR": cache}):
                vm = result_of(source, "vm", root)
                fast_first = result_of(source, "python", root)
                files = list(cache_root.iterdir())
                self.assertEqual(len(files), 1)
                self.assertTrue(files[0].name.startswith("mod-"))
                fast_second = result_of(source, "python", root)
                self.assertEqual(vm, fast_first)
                self.assertEqual(vm, fast_second)
                self.assertEqual(vm[0], "ok")
                self.assertIn("42\n", vm[1])
                self.assertIn("RuntimeError 6 12", vm[1])

                for path in cache_root.iterdir():
                    path.write_bytes(b"not a valid module cache")
                self.assertEqual(result_of(source, "python", root), vm)

                self.make_module(root, "n * 3")
                fast_edited = result_of(source, "python", root)
                self.assertEqual(fast_edited[0], "ok")
                self.assertIn("63\n", fast_edited[1])
                self.assertEqual(fast_edited, result_of(source, "vm", root))

    def test_module_cache_edit_detection_without_old_cache(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as cache:
            root = Path(folder)
            self.make_module(root, "n + 1")
            source = "import helper\nprint(helper.double(10))\n"
            with mock.patch.dict(os.environ, {"BIBO_CACHE_DIR": cache}):
                self.assertEqual(result_of(source, "python", root), ("ok", "11\n"))
                self.make_module(root, "n + 2")
                self.assertEqual(result_of(source, "python", root), ("ok", "12\n"))
                self.assertEqual(len(list(Path(cache).iterdir())), 2)


class VmFusionTests(unittest.TestCase):
    def test_closure_index_errors_and_const_global_binop_match_fast_backend(self):
        source = """
fn make_reader() {
    state = [1, 2]
    fn read(index) {
        return state[index]
    }
    return read
}

fn make_writer() {
    state = [1, 2]
    fn write(index, value) {
        state[index] = value
        return state
    }
    return write
}

reader = make_reader()
writer = make_writer()
print(reader(1), writer(1, 9), reader(1))
try {
    print(reader(5))
} catch err {
    print(err.kind, err.line, err.col, err.message)
}
try {
    print(writer(9, 1))
} catch err {
    print(err.kind, err.line, err.col, err.message)
}
key = "value"
table = {"value": 4}
result = "k" + 7
print(result, "a" + key, 3 + "b", "x" + key)
"""
        output = both_output(self, source)
        self.assertIn("2 [1, 9] 2\n", output)
        self.assertIn("List index 5 is out of range for a list of length 2.", output)
        self.assertIn("List index 9 is out of range for a list of length 2.", output)
        self.assertIn("k7 avalue 3b xvalue\n", output)

    def test_undefined_global_in_fused_binop_keeps_position(self):
        source = 'print("prefix" + missing)\n'
        result = both_error(self, source)
        self.assertIn("missing", result[3])

    def test_closure_loop_and_local_index_remain_consistent(self):
        source = """
fn make_counter() {
    state = [0]
    fn next_value() {
        state[0] = state[0] + 1
        return state[0]
    }
    return next_value
}
next_value = make_counter()
total = 0
for i in range(5) {
    total = total + next_value()
}
print(total)
"""
        self.assertEqual(both_output(self, source), "15\n")


class BenchmarkCompareTests(unittest.TestCase):
    def load_tool(self):
        import importlib.util

        path = PROJECT_ROOT / "tools" / "benchmarks" / "compare_results.py"
        spec = importlib.util.spec_from_file_location("bibo_compare_results", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module

    def test_compare_compute_and_runtime_rows(self):
        tool = self.load_tool()
        baseline = {
            "results": [
                {"label": "fib", "bibo": {"best": 0.100, "median": 0.105}},
                {"label": "loop", "bibo": {"best": 0.050, "median": 0.052}},
            ]
        }
        candidate = {
            "results": [
                {"label": "fib", "bibo": {"best": 0.101, "median": 0.106}},
                {"label": "loop", "bibo": {"best": 0.051, "median": 0.053}},
            ]
        }
        report = tool.compare_data(baseline, candidate, 1.25)
        self.assertEqual(report["regressions"], 0)
        self.assertEqual(report["compared"], 4)
        candidate["results"][1]["bibo"]["median"] = 0.20
        report = tool.compare_data(baseline, candidate, 1.25)
        self.assertEqual(report["regressions"], 1)
        regression = next(row for row in report["rows"] if row["regression"])
        self.assertEqual(regression["metric"], "compute:loop:median")
        self.assertIn("REGRESSION", tool.format_report(report))

        runtime_base = {
            "memory": [{"label": "rss list", "bibo": {"seconds_median": 0.05, "peak_rss_mb": 22.0}}],
            "web": [{"label": "web json", "bibo": {"median": 12.0, "p95": 20.0}}],
            "template": [{"label": "inline", "bibo": {"median": 0.30}}],
            "sqlite": [{"label": "pages", "bibo": {"median": 0.20}}],
        }
        runtime_same = json.loads(json.dumps(runtime_base))
        runtime_same["memory"][0]["bibo"]["seconds_median"] = 0.052
        report = tool.compare_data(runtime_base, runtime_same, 1.25)
        self.assertEqual(report["regressions"], 0)
        runtime_slow = json.loads(json.dumps(runtime_base))
        runtime_slow["template"][0]["bibo"]["median"] = 0.60
        runtime_slow["memory"][0]["bibo"]["peak_rss_mb"] = 40.0
        report = tool.compare_data(runtime_base, runtime_slow, 1.25)
        self.assertEqual(report["regressions"], 2)

    def test_compare_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / "base.json"
            good = root / "good.json"
            bad = root / "bad.json"
            base.write_text(json.dumps({"results": [{"label": "fib", "bibo": {"best": 0.1, "median": 0.1}}]}), encoding="utf-8")
            good.write_text(json.dumps({"results": [{"label": "fib", "bibo": {"best": 0.1, "median": 0.1}}]}), encoding="utf-8")
            bad.write_text(json.dumps({"results": [{"label": "fib", "bibo": {"best": 0.1, "median": 0.3}}]}), encoding="utf-8")
            tool = PROJECT_ROOT / "tools" / "benchmarks" / "compare_results.py"
            ok = subprocess.run([sys.executable, str(tool), str(base), str(good)], capture_output=True, text=True, timeout=30)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            failed = subprocess.run([sys.executable, str(tool), str(base), str(bad)], capture_output=True, text=True, timeout=30)
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
            js = subprocess.run([sys.executable, str(tool), str(base), str(bad), "--json"], capture_output=True, text=True, timeout=30)
            self.assertEqual(js.returncode, 1)
            parsed = json.loads(js.stdout)
            self.assertEqual(parsed["regressions"], 1)
            missing = subprocess.run([sys.executable, str(tool), str(root / "nope.json"), str(good)], capture_output=True, text=True, timeout=30)
            self.assertEqual(missing.returncode, 2)
            bad_factor = subprocess.run([sys.executable, str(tool), str(base), str(good), "--max-regression", "0.5"], capture_output=True, text=True, timeout=30)
            self.assertEqual(bad_factor.returncode, 2)


class StartupLazyImportTests(unittest.TestCase):
    def run_python(self, *arguments: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        return subprocess.run(
            [sys.executable, "-S", *arguments],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=timeout,
        )

    def test_main_does_not_import_pathlib_eagerly(self):
        code = (
            "import sys; sys.path.insert(0, r'" + str(PROJECT_ROOT) + "'); "
            "import bibo.__main__; print('pathlib' in sys.modules)"
        )
        result = self.run_python("-c", code)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False", msg="pathlib must stay lazy in bibo.__main__")

    def test_launcher_version_and_help_without_site(self):
        version = self.run_python("bibo/launcher.py", "--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertTrue(version.stdout.startswith("Bibo 2.12.0"))
        helped = self.run_python("bibo/launcher.py", "--help")
        self.assertEqual(helped.returncode, 0, helped.stderr)
        self.assertIn("bibo new", helped.stdout)
        self.assertIn("bibo debug", helped.stdout)

    def test_web_import_stays_lazy(self):
        source = (
            "import sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(PROJECT_ROOT)!r})\n"
            "from bibo import run\n"
            "run('import web\\n')\n"
            "for name in ('urllib.request', 'email.parser', 'http.server', 'tempfile', 'ssl'):\n"
            "    print(name, name in sys.modules)\n"
        )
        result = self.run_python("-c", source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "urllib.request False",
                "email.parser False",
                "http.server False",
                "tempfile False",
                "ssl False",
            ],
        )


if __name__ == "__main__":
    unittest.main()
