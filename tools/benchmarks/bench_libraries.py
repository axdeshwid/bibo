"""Compare validated library calls across checkouts on one host with a Tk display."""

import argparse
import gc
import json
import platform
import statistics
import sys
import time
from pathlib import Path

CASES = {
    "gui.listbox": ('''import gui
import py
root = gui.window()
gui.hide(root)
items = range(2000)
fn work() {
    box = gui.listbox(root, items)
    count = py.call(box, "size")
    last = py.call(box, "get", ["end"])
    gui.destroy(box)
    py.release(box)
    return [count, str(last)]
}
fn close() { gui.update(root)
gui.destroy(root)
py.release(root) }''', [2000, "1999"]),
    "game.mat4_multiply": ('''import game
a = game.mat4_translate(1, 2, 3)
b = game.mat4_scale(2, 3, 4)
fn work() {
    m = []
    for i in range(500) { m = game.mat4_multiply(a, b) }
    return m
}''', [2, 0, 0, 1, 0, 3, 0, 2, 0, 0, 4, 3, 0, 0, 0, 1]),
    "web.handle": ('''import web
fn show(req) { return req["params"]["id"] }
app = web.app()
for i in range(20) { web.route(app, "GET", "/items" + i + "/{id}", show) }
fn work() {
    count = 0
    for i in range(100) {
        r = web.handle(app, "GET", "/items19/42")
        if r["status"] == 200 and r["body"] == "42" { count += 1 }
    }
    return count
}''', 100),
    "text.split": ('''import text
s = ""
for i in range(4000) { s += "ab," }
fn work() { parts = text.split(s, ",")
return [len(parts), parts[3999], parts[4000]] }''', [4001, "ab", ""]),
    "text.trim": ('''import text
s = "   " + text.join(range(5000), ",") + "  "
fn work() { return len(text.trim(s)) }''', 23889),
    "text.words": ('''import text
s = text.join(range(3000), " ")
fn work() { return len(text.words(s)) }''', 3000),
    "lists.reverse": ('''import lists
items = range(10000)
fn work() { return lists.reverse(items)[9999] }''', 0),
    "maps.merge": ('''import maps
a = {}
b = {}
for i in range(3000) { a[str(i)] = i
b[str(i + 2000)] = i }
fn work() { c = maps.merge(a, b)
return [len(c), c["2000"], a["2000"]] }''', [5000, 0, 2000]),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    root = args.checkout.resolve()
    if args.repeats < 1 or not (root / "bibo/__init__.py").is_file():
        parser.error("Supply a checkout and a positive repeat count.")
    sys.path.insert(0, str(root))
    from bibo import __version__, run

    results = {}
    for key, (source, expected) in CASES.items():
        engine = run(source, base_dir=root, backend="python")
        samples = []
        try:
            for attempt in range(args.repeats + 1):
                gc.collect()
                start = time.perf_counter_ns()
                actual = engine.call_function(engine.globals["work"], [], 1, 1)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if actual != expected:
                    raise RuntimeError((key, actual, expected))
                if attempt:
                    samples.append(round(elapsed, 5))
        finally:
            if key == "gui.listbox":
                engine.call_function(engine.globals["close"], [], 1, 1)
        results[key] = {"samples_ms": samples, "median_ms": statistics.median(samples)}
        print(key, results[key]["median_ms"], flush=True)
    report = {"version": __version__, "python": platform.python_version(), "platform": platform.system(),
              "backend": "python", "warmups": 1, "repeats": args.repeats, "results": results}
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
