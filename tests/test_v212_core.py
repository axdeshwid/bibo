"""Scope resolution, embedding, VM call guards and large result regressions."""

import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bibo import bindings, compiler, embedded, pybackend, run
from bibo.lexer import Lexer
from bibo.linter import lint_source
from bibo.parser import Parser
from bibo.runtime import builtin_unique
from tools import fuzz


def statements(source):
    return Parser(Lexer(source).tokenize()).parse().statements


class AnalysisTests(unittest.TestCase):
    def test_first_sites_and_depth(self):
        tree = bindings.analyze(statements(
            "fn top(a) {\n  x = a\n  x += 2\n  fn middle() { fn inner() {\n"
            "    return x + a + g\n  }\nreturn inner }\nreturn middle }"
        ))
        root, top, middle, inner = tree.walk()
        self.assertEqual(top.params, ("a",))
        self.assertEqual(list(top.locals), ["a", "x", "middle"])
        self.assertEqual(top.writes["x"].line, 2)
        self.assertEqual(top.first_read_span("x"), (3, 3, 4))
        self.assertEqual(inner.first_read_span("x"), (5, 12, 13))
        self.assertEqual(inner.captures, {"x": 2, "a": 2})
        self.assertEqual(inner.globals, {"g"})
        self.assertIsNone(middle.first_read_span("x"))
        self.assertIn("g", root.used)

    def test_shadowing_is_not_a_read(self):
        source = "import math\nfn outer() { x = 4\nfn child(x, math) { return x + math }\nreturn child }"
        self.assertEqual([d.code for d in lint_source(source)], ["W001", "W002"])

    def test_defaults_and_nested_reads(self):
        source = "import math\nfn outer() { x = 4\nfn child(y = x) { return math.sqrt(y) }\nreturn child }"
        self.assertEqual(lint_source(source), [])

    def test_switch_back_independently(self):
        source = "fn f(x) { fn g() { return x + y }\ny = 5\nreturn g }\nprint(f(3)())"
        for engine, module in (("vm", compiler), ("python", pybackend)):
            for enabled in (False, True):
                embedded._plan.cache_clear()
                with patch.object(module, "USE_SHARED_BINDINGS", enabled):
                    self.assertEqual(fuzz.execute(source, engine), ("ok", "8\n"))

    def test_scan_only_literal_lists(self):
        source = "\n".join(f"x{i} = {i}" for i in range(400)) + "\na = [2]\nx = a[0]"
        block = statements(source)
        with patch.object(pybackend, "_ListUseScanner", wraps=pybackend._ListUseScanner) as scanner:
            result = pybackend.infer_scope_types(block, bindings.scope_names(block))
        scanner.assert_called_once_with("a")
        self.assertEqual(result["a"], "intlist")

    def test_index_escape_and_shadowing(self):
        for suffix, safe in (("a[0] = 2", True), ("i = 0\na[i] = 1", True),
                             ("i = 0\nx = a[i]", False),
                             ("b = a", False), ("fn inner(a) { return a }", True),
                             ("fn inner() { return a }", False), ("a[2] = 1", False)):
            with self.subTest(suffix=suffix):
                block = statements("a = [0]\n" + suffix)
                result = pybackend.infer_scope_types(block, bindings.scope_names(block))
                self.assertEqual(result.get("a") == "intlist", safe)


class EmbeddingTests(unittest.TestCase):
    def setUp(self):
        embedded._plan.cache_clear()
        self.addCleanup(embedded._plan.cache_clear)

    def test_fresh_state(self):
        source = "xs = []\nappend(xs, args[0])"
        first = run(source, argv=["one"])
        second = run(source, argv=["two"])
        self.assertEqual(first.globals["xs"], ["one"])
        self.assertEqual(second.globals["xs"], ["two"])
        self.assertEqual(embedded._plan.cache_info().hits, 1)

    def test_echo_and_edit(self):
        out = io.StringIO()
        for text, echo in (("2", False), ("2", True), ("3", True)):
            run(text, stdout=out, echo=echo)
        self.assertEqual(out.getvalue(), "2\n3\n")

    def test_module_is_resolved_each_time(self):
        for value in (12, 34):
            with tempfile.TemporaryDirectory() as folder:
                Path(folder, "localmod.bibo").write_text(f"x = {value}", encoding="utf8")
                out = io.StringIO()
                run("import localmod\nprint(localmod.x)", base_dir=folder, stdout=out)
                self.assertEqual(out.getvalue(), f"{value}\n")

    def test_bounded_plans_and_private_metadata(self):
        src = "x = 1"
        item = embedded.prepare(src, False)
        item.global_names.clear()
        item.line_map.clear()
        fresh = embedded.prepare(src, False)
        self.assertIn("x", fresh.global_names)
        self.assertTrue(fresh.line_map)
        for i in range(20):
            embedded.prepare(f"x = {i}", False)
        before = embedded._plan.cache_info()
        self.assertEqual(before.currsize, 16)
        embedded.prepare("#" * 17000, False)
        self.assertEqual(before, embedded._plan.cache_info())


DB = 'import sqlite\ndb = sqlite.open(":memory:")\n'
TABLE = 'sqlite.execute(db, "create table t as with recursive x(i) as (values(1) union all select i+1 from x where i<1025) select i from x")\n'


class BothEngines(unittest.TestCase):
    def both(self, source, expected):
        for engine in ("python", "vm"):
            with self.subTest(engine=engine, source=source):
                self.assertEqual(fuzz.execute(source, engine), ("ok", expected))

    def test_dynamic_bounds_checked(self):
        for statement in ("a[i] = 2", "a[i] += 2", "x = a[i]"):
            source = "a = [1]\ni = 3\n" + statement
            error = fuzz.execute(source, "vm")
            self.assertEqual(error[0], "error")
            self.assertEqual(error, fuzz.execute(source, "python"))

    def test_guards(self):
        self.both("fn f(n) { if n <= 1 { return n }\nreturn f(n - 1) + 2 }\nprint(f(0), f(12), f(2.5))",
                  "0 23 4.5\n")

    def test_guard_default_and_other_slot(self):
        self.both("fn f(n, x = 8) { if n < 1 { return x }\nreturn n }\nprint(f(0), f(3), f(-1, 91))",
                  "8 3 91\n")

    def test_rebound_recursive_name(self):
        self.both("fn f(n) { if n < 1 { return 0 }\nreturn f(n - 1) }\nold = f\n"
                  "fn f(n) { return n * 2 }\nprint(old(5))", "8\n")

    def test_guard_type_error(self):
        source = 'fn f(n) { if n < 1 { return 0 }\nreturn f(n - 1) }\nf("bad")'
        error = fuzz.execute(source, "vm")
        self.assertEqual(error[0], "error")
        self.assertEqual(error, fuzz.execute(source, "python"))

    def test_unique_equality(self):
        self.both("import lists\nx = [true, 1, 1.0, false, 0, [1], [true], [1], {\"a\": 1}, {\"a\": 1}]\n"
                  "print(lists.unique(x) == [true, 1, false, 0, [1], [true], {\"a\": 1}], len(x))", "true 10\n")

    def test_unique_nan_and_ranges(self):
        nan = float("nan")
        items = [None, None, nan, nan, range(2), range(2), -0.0, 0]
        result = builtin_unique(None, [items], 1, 1, "unique")
        self.assertEqual(result, [None, nan, nan, range(2), -0.0])

    def test_unique_large(self):
        self.both("import lists\nx = range(100000)\ny = lists.unique(x + x)\nprint(y == x)", "true\n")

    def test_query_boundaries(self):
        self.both(DB + TABLE + 'for n in [511, 512, 513, 1024, 1025, 1026, 0] {\n'
                  ' rows = sqlite.query(db, "select i from t order by i", [], n)\n'
                  ' print(len(rows), rows[-1]["i"]) }\nsqlite.close(db)',
                  "".join(f"{n} {n}\n" for n in (511, 512, 513, 1024, 1025, 1025, 1025)))

    def test_stream_stop_and_nested_read(self):
        self.both(DB + TABLE + 'fn visit(row) {\n n = row["i"]\n'
                  ' if n == 513 { print(sqlite.query(db, "select 7 as v")[0]["v"])\nreturn false }\n'
                  ' return 0 }\nprint(sqlite.each_row(db, "select i from t where i > ? order by i", visit, [1], 32))\n'
                  'sqlite.execute(db, "drop table t")\nsqlite.close(db)', "7\n512\n")

    def test_stream_columns_empty_builtin(self):
        self.both(DB + 'fn show(r) { print(r["a"]) }\n'
                  'print(sqlite.each_row(db, "select 1 as a, 2 as a", show))\n'
                  'print(sqlite.each_row(db, "select 1 where 0", show))\n'
                  'print(sqlite.each_row(db, "select 1,2,3,4,5", len, [], 4096))\nsqlite.close(db)',
                  "2\n1\n0\n1\n")

    def test_callback_error_releases_cursor(self):
        self.both(DB + TABLE + 'fn bad(r) { raise "oops" }\n'
                  'try { sqlite.each_row(db, "select i from t", bad, [], 1) } catch e { print(e) }\n'
                  'sqlite.execute(db, "drop table t")\nsqlite.close(db)', "oops\n")

    def test_stream_validation(self):
        for arguments in ('1, len', '"select 1", 5', '"select 1", len, false',
                          '"select ?", len, [2 ** 100]', '"select 1", len, [], true',
                          '"select 1", len, [], 0', '"select 1", len, [], 4097', '"invalid", len'):
            self.both(DB + 'try { sqlite.each_row(db, ' + arguments +
                      ') } catch e { print("error") }\nsqlite.close(db)', "error\n")

    def test_parameter_overflow(self):
        for command in ("query", "execute"):
            self.both(DB + f'try {{ sqlite.{command}(db, "select ?", [2 ** 100]) }} '
                      'catch e { print("error") }\nsqlite.close(db)', "error\n")
