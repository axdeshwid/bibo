"""Public library contracts. Exercise actual .bibo calls in both engines."""

import io
import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from bibo import run
from bibo.lsp import STDLIB_MODULE_DOCS, _module_symbols

ROOT = Path(__file__).resolve().parents[1]


def quote(path):
    return json.dumps(str(path), ensure_ascii=False)


class LibraryContracts(unittest.TestCase):
    def both(self, program, expected):
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                out = io.StringIO()
                run(program, stdout=out, backend=backend)
                self.assertEqual(out.getvalue(), expected)

    def test_library_index(self):
        from tools.check_stdlib import inventory
        modules = inventory()
        self.assertEqual(set(modules), set(STDLIB_MODULE_DOCS))
        for module, functions in modules.items():
            path = ROOT / "bibo" / "lib" / (module + ".bibo")
            symbols = _module_symbols(path)
            self.assertIsNotNone(symbols, module)
            self.assertTrue(set(functions) <= set(symbols.members), module)
            source = [f"import {module}"]
            source.extend(f"print(type({module}.{name}))" for name in functions)
            self.both("\n".join(source), "function\n" * len(functions))

    def test_records_example(self):
        source = (ROOT / "examples/libraries/records.bibo").read_text(encoding="utf8")
        self.both(source, '{"Ankara": "4"}\n')

    def test_csv_roundtrip(self):
        self.both(r"""import csv
data = [["a;b", "a\"b", "one\r\ntwo", ""], [], ["İ"]]
print(csv.parse(csv.stringify(data, ";"), ";") == data)
print(csv.parse(csv.stringify([[null, true, 4]])))
print(csv.parse(""))""", 'true\n[["", "true", "4"]]\n[]\n')

    def test_csv_validation(self):
        self.both(r"""import csv
for sep in ["", "aa", "\"", "\n"] {
    try { csv.parse("", sep) } catch e { print("bad") }
}
try { csv.parse("\"open") } catch e { print("bad") }
try { csv.stringify([[[1]]]) } catch e { print("bad") }""", "bad\n" * 6)

    def test_streaming(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "rows.csv"
            path.write_bytes(b'\xef\xbb\xbf"a\r\nb",2\r\n"open')
            records = Path(d) / "rows.jsonl"
            records.write_bytes(b'\xef\xbb\xbf{"id":2}\nnot-json\n')
            self.both(f"""import csv, json
fn first(row) {{ print(row[1])
return false }}
fn one(data) {{ print(data["id"])
return false }}
fn bad(row) {{ error("callback") }}
print(csv.each_row({quote(path)}, first))
print(json.each_line({quote(records)}, one))
try {{ csv.each_row({quote(path)}, bad) }} catch e {{ print("caught") }}
try {{ json.each_line({quote(records)}, print) }} catch e {{ print("invalid") }}
try {{ csv.each_row({quote(path)}, one) }} catch e {{ print("caught") }}""",
                      '2\n1\n2\n1\ncaught\n{"id": 2}\ninvalid\ncaught\n')

    def test_json_rejects_nonfinite(self):
        self.both("""import json, web
for s in ["NaN", "Infinity", "-Infinity", "1e900", "[NaN]"] {
    try { json.parse(s) } catch e { print("bad") }
    try { web.json_parse(s) } catch e { print("bad") }
}
print(json.parse("0.1"))""", "bad\n" * 10 + "0.1\n")

    def test_paths(self):
        self.both("""import paths
p = paths.join("a", "b.tar.gz")
print(paths.parent(p), paths.name(p), paths.extension(p), paths.stem(p))
print(paths.normalize(paths.join("a", "..")), paths.is_absolute("a"))
print(paths.extension(".env") == "", paths.parent("a"))
try { paths.join(4, "") } catch e { print("bad") }""",
                  "a b.tar.gz .gz b.tar\n. false\ntrue .\nbad\n")

    def test_files_json(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "data.txt"
            self.both(f"""import json, files, paths
p = {quote(f)}
print(paths.is_absolute(p))
files.write(p, "İ\\nB\\n")
print(files.read_lines(p))
data = {{"a": [1, true, null]}}
print(json.read(json.write(p, data, true)) == data)
print(files.size(p) == len(files.read_bytes(p)))""", 'true\n["İ", "B"]\ntrue\ntrue\n')

    def test_math(self):
        self.both("""import math
print(math.idiv(9007199254740993, 1), math.idiv(-9007199254740993, 2))
print(math.idiv(1, 0.1), math.power(-1, 9007199254740993))
print(math.hypot(3, 4), math.is_close(0.1 + 0.2, 0.3), math.is_close(0, 0.5, 0, 1))
try { math.is_close(0, 0, -1) } catch e { print("bad") }""",
                  "9007199254740993 -4503599627370497\n10 -1\n5 true true\nbad\n")

    def test_time(self):
        self.both("""import time
print(time.utc_iso(0), time.parse_iso("1970-01-01T03:00:00+03:00"))
print(time.parse_iso("1970-01-01T00:00:00.1Z"))
print(time.parse_iso(time.utc_iso(-1.125)))
for value in ["2001-02-29T00:00:00Z", "2000-01-01", "2000-01-01T00:00:00+10:60"] {
    try { time.parse_iso(value) } catch e { print("bad") }
}""", "1970-01-01T00:00:00Z 0\n0.1\n-1.125\nbad\nbad\nbad\n")

    def test_text(self):
        self.both(r"""import text
print(text.casefold("Straße"), text.normalize("é") == "é", text.upper("ıi"))
print(text.title("abc42DEF a-b"), text.reverse("🐈a"), text.words("x y  z"))
print(text.lines("x\r\n\r\nz\r"), text.lines(""))
print(text.trim("  a  "), text.starts_with("", ""), text.ends_with("ab", "abc"))
try { text.normalize("a", "other") } catch e { print("bad") }""",
                  'strasse true ıI\nAbc42def A-B a🐈 ["x y", "z"]\n["x", "", "z"] []\na true false\nbad\n')

    def test_lists(self):
        self.both("""import lists
fn positive(n) { return n > 0 }
fn first(n) { if n == 2 { error("too far") }
return n == 1 }
a = [1, 2]
print(lists.any(a, first), lists.find(a, first), lists.all([0, 2], first))
print(lists.find([], positive, "none"), lists.any([], positive), lists.all([], positive))
print(lists.partition([2, -1, 3, 0], positive), lists.reverse(a), a)""",
                  "true 1 false\nnone false true\n[[2, 3], [-1, 0]] [2, 1] [1, 2]\n")

    def test_maps(self):
        self.both("""import maps
m = maps.from_items([["a", 1], ["b", null], ["a", 2]])
print(maps.keys(m), maps.values(maps.pick(m, ["b", "missing", "a"])))
print(maps.merge(m, {"a": 9})["a"], m["a"])
try { maps.from_items([[2, "a"]]) } catch e { print("bad") }""",
                  '["a", "b"] [null, 2]\n9 2\nbad\n')

    def test_random(self):
        self.both("""import random, lists
a = range(20)
random.seed(7)
s = random.sample(a, 8)
random.seed(7)
print(random.sample(a, 8) == s, len(lists.unique(s)), a == range(20))
print(random.sample([], 0), random.uniform(5, 5))
try { random.sample(a, 21) } catch e { print("bad") }""", "true 8 true\n[] 5\nbad\n")

    def test_game(self):
        self.both("""import game, math
print(game.intersection([0,0,5,5],[2,3,6,8]), game.intersection([0,0,1,1],[1,1,2,2]))
v = game.vec2_rotate([4,0], 90)
print(math.is_close(v[0], 0, 0, 0.0001), math.is_close(v[1], 4))""",
                  "[2, 3, 3, 2] null\ntrue true\n")

    def test_web(self):
        self.both("""import web, json
fn lost(req) { return web.problem(404, "Not Found", "No such item") }
app = web.app()
web.route(app, "GET", "/missing", lost)
r = web.handle(app, "GET", "/missing")
print(r["status"], r["headers"]["Content-Type"], json.parse(r["body"])["detail"])
try { web.problem(200, "ok") } catch e { print("bad") }""",
                  "404 application/problem+json No such item\nbad\n")

    def test_sqlite(self):
        self.both("""import sqlite
db = sqlite.open(":memory:")
try {
    print(sqlite.query_one(db, "select ? as a union all select 3", [2])["a"])
    print(sqlite.query_one(db, "select 1 where 0"))
} finally { sqlite.close(db) }""", "2\nnull\n")

    def test_net(self):
        self.both("""import net
server = net.tcp_listen("127.0.0.1", 0)
a = net.tcp_connect("127.0.0.1", net.local_port(server), 3)
b = net.tcp_accept(server, 3)
net.set_timeout(b, 3)
net.send(a, [1, 2])
net.send(a, [3, 4])
net.close(a)
try {
    print(net.recv_exact(b, 0), net.recv_exact(b, 3))
    try { net.recv_exact(b, 2) } catch e { print("short") }
    print(net.recv_exact(b, 1))
} finally {
    net.close(b)
    net.close(server)
}""", "[] [1, 2, 3]\nshort\nnull\n")

    def test_process(self):
        self.both(f"""import process
exe = {quote(sys.executable)}
print(process.checked([exe, "-c", "pass"])["ok"])
try {{ process.checked([exe, "-c", "raise SystemExit(3)"]) }} catch e {{ print("bad") }}""", "true\nbad\n")

    def test_native(self):
        self.both("""import native
saved = []
fn get(b) { append(saved, b)
return native.bytes(b, 2) }
fn fail(b) { append(saved, b)
error("stop") }
print(native.with_buffer([65, 66], get))
try { native.with_buffer(2, fail) } catch e { print("failed") }
for h in saved { try { native.bytes(h) } catch e { print("released") } }""",
                  "[65, 66]\nfailed\nreleased\nreleased\n")

    def test_py(self):
        self.both("""import py
print(py.call_module("math", "sqrt", [81]))
try { py.call_module("math", "missing") } catch e { print("bad") }""", "9\nbad\n")

    def test_numeric(self):
        self.both("""import numeric
a = numeric.array([0, 0], {"backend": "python"})
b = numeric.array([3, 4], {"backend": "python"})
try { print(numeric.squared_distance(a, b), numeric.tolist(a)) }
finally { numeric.release(a)
numeric.release(b) }""", "25 [0, 0]\n")

    def test_media(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "stereo.wav"
            with wave.open(str(path), "wb") as handle:
                handle.setnchannels(2)
                handle.setsampwidth(1)
                handle.setframerate(8000)
                handle.writeframes(bytes([0, 128, 255, 64]))
            self.both(f'import media\nprint(media.wav_channel({quote(path)}, 1))', "[0, -0.5]\n")
            path.write_bytes(path.read_bytes()[:-1])
            self.both(f'import media\ntry {{ media.wav_read({quote(path)}) }} catch e {{ print("bad") }}', "bad\n")

    def test_gui(self):
        try:
            import tkinter
        except ImportError:
            self.skipTest("Tk is unavailable")
        try:
            root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        root.destroy()
        self.both("""import gui
root = gui.window()
gui.hide(root)
try {
    box = gui.listbox(root, ["obsolete"])
    gui.set_items(box, ["one", "two"])
    gui.select_item(box, 1)
    try { gui.select_item(box, 2) } catch e { print("bad") }
    print(gui.selected_items(box))
    c = gui.canvas(root, 40, 40)
    item = gui.rectangle(c, 0, 0, 1, 1)
    gui.set_coords(c, item, [1,2,3,4])
    print(gui.coords(c, item))
} finally { gui.destroy(root) }""", 'bad\n["two"]\n[1, 2, 3, 4]\n')
