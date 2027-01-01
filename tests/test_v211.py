"""Differential tests for optimized exits, streaming and bounded allocations."""

import html
import io
import json
import operator
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path

from bibo import BiboError, run
from bibo.debugger import profile_program
from bibo.lexer import Lexer
from bibo.parser import Parser
from bibo.webtemplate import TemplateError, render_string
from tests.test_v29 import FIB_SOURCE


def execute(source, backend):
    out = io.StringIO()
    run(source, backend=backend, stdout=out)
    return out.getvalue().strip()


class EngineParity(unittest.TestCase):
    def both(self, source, expected):
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                self.assertEqual(execute(source, backend), expected)

    def test_mutable_range_unchanged(self):
        self.both("r = range(3)\nappend(r, 7)\nprint(type(r), r)", "list [0, 1, 2, 7]")

    def test_lazy_index_and_membership(self):
        self.both("r = lazy_range(1, 1000000000, 2)\nprint(type(r), len(r), r[-1], r[3], "
                  "1.0 in r, true in r, 2 not in r)", "range 500000000 999999999 7 true false true")

    def test_range_errors(self):
        for expr in ("lazy_range(1, 4, 0)", "lazy_range(true)", "lazy_range()", "lazy_range(1)[2]",
                     "lazy_range(10 ** 30)", "lazy_range(5)[::0]", "append(lazy_range(2), 3)"):
            for backend in ("vm", "python"):
                with self.subTest(expr=expr, backend=backend), self.assertRaises(BiboError):
                    execute(expr, backend)

    def test_closure_aliases(self):
        self.both("""fn build(box) {
            fn change() { box[0] = box[0] + 2
                          return box[0] }
            return change
        }
        state = [1]
        f = build(state)
        print(f(), state[0])
        state[0] = "x"
        print(f(), state[0])
        """, "3 3\nx2 x2")

    def test_default_and_shadowing(self):
        self.both("""fn add(x, y = 3) { return x + y }
        other = add
        add = 1
        print(other(5), other("a", 2), other(3.5))""", "8 a2 6.5")

    def test_unreachable_local_is_still_local(self):
        for backend in ("python", "vm"):
            with self.assertRaises(BiboError):
                execute("x = 8\nfn f() { return x\nx = 1 }\nprint(f())", backend)

    def test_finally_on_return(self):
        self.both('fn f(x) { try { return x + 1 } finally { print("done") } }\nprint(f(5))',
                  "done\n6")

    def test_isolated_modules(self):
        self.both("x = [0]\nappend(x, 4)\nprint(x)", "[0, 4]")
        self.both("x = [0]\nappend(x, 4)\nprint(x)", "[0, 4]")

    def test_numeric_handles(self):
        self.both("""import numeric
        a = numeric.array(range(100), {"backend": "python", "dtype": "int64"})
        b = numeric.add(a, a)
        print(numeric.sum(a), numeric.tolist(b)[99])
        alias = a
        numeric.release(a)
        try { numeric.sum(alias) } catch err { print("released") }
        numeric.release(b)""", "4950 198\nreleased")

    def test_large_integer_buffer(self):
        self.both("""import numeric
        data = range(80)
        data[0] = 9007199254740993
        a = numeric.array(data, {"backend": "python", "dtype": "int64"})
        print(numeric.tolist(a)[0])
        numeric.release(a)""", "9007199254740993")

    def test_file_streaming(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "input.txt")
            path.write_bytes("ç\r\n\nstop\nmore".encode())
            self.both("""import files
            saved = []
            fn consume(line) {
                append(saved, line)
                return line != "stop"
            }
            print(files.each_line(%s, consume), saved)""" % json.dumps(path.as_posix(), ensure_ascii=False),
                      '3 ["ç", "", "stop"]')
            path.rename(path.with_suffix(".done"))

    def test_sqlite_atomicity(self):
        self.both("""import sqlite
        db = sqlite.open(":memory:")
        sqlite.execute(db, "create table t(x integer unique)")
        print(sqlite.execute_many(db, "insert into t values (?)", [[1], [2]]), sqlite.last_id(db))
        sqlite.begin(db)
        sqlite.execute(db, "insert into t values (3)")
        try { sqlite.execute_many(db, "insert into t values (?)", [[4], [1]]) }
        catch err { print(sqlite.query(db, "select count(*) n from t")[0]["n"]) }
        sqlite.rollback(db)
        print(sqlite.query(db, "select count(*) n from t")[0]["n"])
        try { sqlite.execute_many(db, "insert into t values (?)", [[9], []]) }
        catch err { print(sqlite.query(db, "select count(*) n from t")[0]["n"]) }
        print(sqlite.execute_many(db, "insert into t values (?)", []))
        sqlite.close(db)""", "2 2\n3\n2\n2\n0")

    def test_duplicate_sql_columns(self):
        for count in range(1, 7):
            select = ", ".join(f"{i} as x" for i in range(count))
            self.both('import sqlite\ndb = sqlite.open(":memory:")\n'
                      f'print(sqlite.query(db, "select {select}")[0]["x"])\nsqlite.close(db)', str(count - 1))


def operator_case(engine, op, fn, form, x, y):
    def test(self):
        body = {"pair": f"return a {op} b", "literal": f"return a {op} {y}",
                "default": f"return a {op} b", "folded": f"return {x} {op} {y}"}[form]
        params = f"a, b = {y}" if form == "default" else "a, b"
        call = str(x) if form == "default" else f"{x}, {y}"
        expected = str(fn(x, y)).lower()
        self.assertEqual(execute(f"fn check({params}) {{ {body} }}\nprint(check({call}))", engine), expected)
    return test


def range_case(engine, start, stop, step, stride):
    def test(self):
        numbers = list(range(start, stop, step))
        source = f"""r = lazy_range({start}, {stop}, {step})
        a = []
        for x in r {{ append(a, x) }}
        b = []
        for x in r[::{stride}] {{ append(b, x) }}
        print(len(r), a, b)"""
        self.assertEqual(execute(source, engine), f"{len(numbers)} {numbers} {numbers[::stride]}")
    return test


# Test each generated-code shape against independent Python arithmetic.
for engine in ("python", "vm"):
    for symbol, fn in (("+", operator.add), ("-", operator.sub), ("*", operator.mul),
                       ("<", operator.lt), ("<=", operator.le), (">", operator.gt),
                       (">=", operator.ge), ("==", operator.eq), ("!=", operator.ne)):
        for form in ("pair", "literal", "default", "folded"):
            for index, (x, y) in enumerate(((0, 0), (-7, 3), (2**63, 2), (5.5, 7))):
                setattr(EngineParity, f"test_{engine}_{fn.__name__}_{form}_{index}",
                        operator_case(engine, symbol, fn, form, x, y))
    for index, (start, stop, step) in enumerate(((0, 0, 1), (0, 11, 3), (10, -6, -3), (-5, 2, 2), (4, 1, 1))):
        for stride in (1, 2, -1, -3):
            setattr(EngineParity, f"test_{engine}_slice_{index}_{stride}".replace("-", "neg"),
                    range_case(engine, start, stop, step, stride))


class ProfileAndTemplateTests(unittest.TestCase):
    def profile(self, source, backend):
        out = io.StringIO()
        program = Parser(Lexer(source).tokenize()).parse()
        profile_program(program, source, Path("demo.bibo"), ".", [], io.StringIO(), out,
                        as_json=True, backend=backend, memory=True)
        return json.loads(out.getvalue().split("\n", 1)[1])

    def test_specialized_recursion_count(self):
        for backend in ("python", "vm"):
            report = self.profile(FIB_SOURCE, backend)
            self.assertEqual(report["backend"], backend)
            self.assertGreater(report["memory"]["peak_bytes"], 0)
            self.assertEqual({r["name"]: r["calls"] for r in report["functions"]}, {"fib": 531, "workload": 1})

    def test_restores_shared_tracing_after_error(self):
        previous = sys.getprofile()
        owned = not tracemalloc.is_tracing()
        if owned:
            tracemalloc.start()
        try:
            def hook(*unused):
                pass
            sys.setprofile(hook)
            with self.assertRaises(BiboError):
                self.profile("fn fail_now() { return 1 / 0 }\nfail_now()", "python")
            self.assertIs(sys.getprofile(), hook)
            self.assertTrue(tracemalloc.is_tracing())
        finally:
            sys.setprofile(previous)
            if owned:
                tracemalloc.stop()

    def test_row_escaping_and_fallback(self):
        template = "{% for x in rows %}{{ x.title }}{% if x.show %}!{% endif %}{% endfor %}"
        unsafe = """<a href="x">&'"""
        rows = [{"title": unsafe, "show": True}, {"title": False}, {"title": None}, {"title": 42.0}]
        self.assertEqual(render_string(template, {"rows": rows}), html.escape(unsafe) + "!false42")
        with self.assertRaisesRegex(TemplateError, "line 1"):
            render_string(template, {"rows": rows + [{}]})
        self.assertEqual(render_string(template, {"rows": []}), "")

    def test_nested_loop_scope(self):
        template = ("{% for row in rows %}{{loop.index}}{% for value in row %}{{value}}"
                    "{% endfor %}{{loop.index}}{% endfor %}")
        self.assertEqual(render_string(template, {"rows": [["a"], ["b", "c"]]}), "1a12bc2")
