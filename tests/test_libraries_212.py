"""Library contracts on both backends, including a real Tk display when available."""

import io
import json
import tempfile
import unittest
import wave
from pathlib import Path

from bibo import run
from tools.fuzz import execute


class Libraries212(unittest.TestCase):
    def both(self, source, output):
        for backend in ("vm", "python"):
            with self.subTest(backend=backend):
                self.assertEqual(execute(source, backend), ("ok", output))

    def test_mixed_text(self):
        self.both(r'''import text
print(text.join([0, true, null, "İ"], "/"))
print(text.split("ab::cd::", "::"))
print(text.upper("aıiğ"), text.lower("İZ"), text.index_of("🐈abc", "a"))
print(text.count("aaaaa", "aa"), text.replace("aaa", "aa", "B"))''',
                  '0/true/null/İ\n["ab", "cd", ""]\nAıIğ İz 1\n2 Ba\n')

    def test_invalid_text(self):
        self.both('''import text
try { text.split("a", "") } catch e { print("split") }
try { text.replace("a", "", "b") } catch e { print("replace") }
try { text.count("a", "") } catch e { print("count") }''', 'split\nreplace\ncount\n')

    def test_collections(self):
        self.both('''import lists
import maps
fn size(s) { return str(len(s)) }
groups = lists.group_by(["one", "a", "two"], size)
print(groups["3"], lists.chunks([1, 2, 3], 2), lists.chunks([], 3))
m = {"v": 1}
print(maps.merge(m, {"v": 2})["v"], m["v"])''', '["one", "two"] [[1, 2], [3]] []\n2 1\n')

    def test_collection_validation(self):
        self.both('''import lists
for v in [0, -1, true, 1.5] {
    try { lists.chunks([1], v) } catch e { print("bad") }
}
try { lists.group_by(["a"], len) } catch e { print("key") }''', "bad\n" * 4 + "key\n")

    def test_collisions(self):
        self.both('''import game
a = game.rect(0, 0, 5, 5)
print(game.contains_point(a, [0, 0]), game.contains_point(a, [5, 2]))
print(game.overlaps(a, [4, 4, 2, 2]), game.overlaps(a, [5, 0, 2, 2]), game.overlaps(a, [1, 1, 0, 1]))
print(game.circles_touch([0, 0], 2, [3, 4], 3), game.circles_touch([0, 0], 1, [3, 4], 3))''',
                  "true false\ntrue false false\ntrue false\n")

    def test_motion(self):
        self.both('''import game
print(game.move_towards([0, 0], [6, 8], 5) == [3, 4])
print(game.move_towards([1, 0], [1, 0], 0))
print(game.reflect([3, 5], [0, 2]) == [3, -5])
try { game.reflect([3, 5], [0, 0]) } catch e { print("normal") }''', "true\n[1, 0]\ntrue\nnormal\n")

    def test_decimal_tick(self):
        self.both('''import game
r = game.accumulate(0, 0.3, 0.1, 1)
print(r["steps"], r["accumulator"] == 0)
fn step(dt) { return null }
fn draw(alpha) { return false }
print(game.loop(step, draw, {"fps": 0, "max_frames": 5, "max_steps": 2}))
try { game.loop(step, draw, {"max_steps": 0}) } catch e { print("limit") }''', "3 true\n1\nlimit\n")

    def test_matrix_product(self):
        self.both('''import game
a = range(16)
b = game.mat4_multiply(a, a)
print(b[0], b[6], b[15], a[0])
try { game.mat4_multiply([1], a) } catch e { print("shape") }''', "56 196 506 0\nshape\n")

    def test_dispatch_order_and_allow(self):
        self.both('''import web
fn param(req) { return req["params"]["x"] }
fn fixed(req) { return "fixed" }
a = web.app()
web.route(a, "GET", "/p/{x}", param)
web.route(a, "GET", "/p/1", fixed)
web.route(a, "POST", "/p/1", fixed)
print(web.handle(a, "GET", "/p/1")["body"])
print(web.resolve(a, "head", "/p/2")["params"]["x"])
r = web.handle(a, "DELETE", "/p/1")
print(r["status"], r["headers"]["Allow"])
print(web.handle(a, "GET", "/no")["status"])''', "1\n2\n405 GET, HEAD, POST\n404\n")

    def test_wildcard_and_mutable_routes(self):
        self.both('''import web
fn show(req) { return req["params"]["tail"] }
app = web.app({"GET /x/{tail...}": show})
print(web.handle(app, "GET", "/x/a/b")["body"])
print(web.resolve(app, "GET", "/x")["params"]["tail"] == "")
app["routes"][0]["pattern"] = "/new/{tail}"
print(web.handle(app, "GET", "/x/b")["status"], web.handle(app, "GET", "/new/z")["body"])''',
                  "a/b\ntrue\n404 z\n")

    def test_query_and_empty_response(self):
        self.both('''import web
print(web.query_string({"q": "a b&c", "v": [1, true, null], "n": "ş"}))
fn remove(req) { return web.no_content() }
r = web.handle(web.app({"DELETE /": remove}), "DELETE", "/")
print(r["status"], len(r["body"]))
try { web.query_string({"v": [{}]}) } catch e { print("bad") }''',
                  "q=a+b%26c&v=1&v=true&v=&n=%C5%9F\n204 0\nbad\n")

    def test_wav_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "header.wav"
            with wave.open(str(path), "wb") as out:
                out.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
                out.writeframes(bytes(160))
            self.both('import media\nr = media.wav_info(' + json.dumps(path.as_posix()) +
                      ')\nprint(r["frames"], r["sample_rate"], r["channels"], "samples" in r)', "40 8000 2 false\n")

    def test_tk_widgets(self):
        try:
            import tkinter
            root = tkinter.Tk()
        except (ImportError, RuntimeError) as error:
            self.skipTest(str(error))
        except Exception as error:
            if "display" in str(error):
                self.skipTest(str(error))
            raise
        root.withdraw()
        root.update()
        root.destroy()
        source = '''import gui
import py
w = gui.window()
gui.hide(w)
try {
    select = gui.dropdown(w, ["a", "b"], 1)
    gui.enabled(select, false)
    gui.enabled(select, true)
    print(gui.get_text(select))
    progress = gui.progress(w, 100, 20)
    gui.configure(progress, {"value": 55})
    gui.grid_weights(w, 0, 0)
    box = gui.listbox(w, range(520))
    gui.append_items(box, ["last"])
    py.call(box, "selection_set", [520])
    print(gui.selected_items(box))
    c = gui.canvas(w, 100, 100)
    gui.grid(c, 0, 0)
    id = gui.rectangle(c, 1, 2, 10, 20)
    gui.circle(c, 5, 5, 3)
    gui.line(c, 0, 0, 5, 5)
    gui.style(c, id, {"fill": "red"})
    gui.move(c, id, 2, 3)
    print(gui.coords(c, id) == [3, 5, 13, 25])
    gui.clear(c)
    print(len(py.call(c, "find_all")))
    fn bad() { print("timer fired") }
    gui.cancel_after(w, gui.after(w, 0, bad))
    gui.update(w)
    fn event(e) { print("event") }
    token = gui.bind(w, "<<Refresh>>", event)
    py.call(w, "event_generate", ["<<Refresh>>"])
    gui.unbind(w, "<<Refresh>>", token)
    py.call(w, "event_generate", ["<<Refresh>>"])
    gui.update(w)
} finally { gui.destroy(w) }'''
        for backend in ("vm", "python"):
            with self.subTest(backend=backend):
                stream = io.StringIO()
                run(source, stdout=stream, backend=backend)
                self.assertEqual(stream.getvalue(), 'b\n["last"]\ntrue\n0\nevent\n')
