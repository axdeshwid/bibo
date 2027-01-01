"""Measure warm kernels and independent traced memory with validated outputs.

Run from a checkout root. Pass --legacy to use only APIs available in 2.10.
Use the same script, machine, interpreter and repeats on both checkouts.
"""

import argparse
import gc
import io
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    sys.path.insert(0, str(Path.cwd()))
    from bibo import __version__, run, webtemplate
    from bibo.lexer import Lexer
    from bibo.parser import Parser
    from bibo.pybackend import PyBackend, generate_python

    root = Path("tools/benchmarks")
    result = {"version": __version__, "python": platform.python_version(), "os": platform.system(),
              "repeats": args.repeats, "median_ms": {}, "peak_bytes": {}}

    result["samples_ms"] = {}

    def measure(label, task):
        expected = task()
        samples = []
        for _ in range(args.repeats):
            gc.collect()
            start = time.perf_counter()
            actual = task()
            samples.append((time.perf_counter() - start) * 1000)
            if expected != actual:
                raise RuntimeError(f"{label} produced inconsistent results")
        result["samples_ms"][label] = [round(x, 4) for x in samples]
        result["median_ms"][label] = round(statistics.median(samples), 3)

    def script(source, expected, engine="python"):
        def execute():
            out = io.StringIO()
            run(source, stdout=out, backend=engine)
            if out.getvalue().strip() != expected:
                raise RuntimeError(out.getvalue())
            return expected
        return execute

    measure("vm_leaf", script("fn inc(x) { return x + 1 }\ns = 0\nfor i in range(50000) "
                             "{ s = inc(s) }\nprint(s)", "50000", "vm"))
    measure("vm_fib", script((root / "fib.bibo").read_text(), "75025", "vm"))
    measure("vm_closure", script((root / "closures.bibo").read_text(), "5000050000", "vm"))
    source = (root / "sqlite_bench.bibo").read_text(encoding="utf8")
    expected = "2000 1999000 10000 item0 49 2000"
    measure("sqlite_pages", script(source, expected))
    if not args.legacy:
        batch = source[:source.index("fn insert_rows")] + (
            'batch = []\nfor i in range(2000) { append(batch, ["item" + i, i]) }\n'
            'sqlite.execute_many(db, "INSERT INTO items (name, value) VALUES (?, ?)", batch)\n'
        ) + source[source.index("page_total ="):]
        measure("sqlite_batch_pages", script(batch, expected))
    items = [{"name": f"item{i}", "active": i % 2 == 0} for i in range(50)]
    values = {"title": "bibo", "items": items}
    template = (root / "template_inline.bibo").read_text(encoding="utf8").split('"""')[1]
    directory = str(root / "templates")
    measure("inline_300", lambda: sum(len(webtemplate.render_string(template, values)) for _ in range(300)))
    measure("file_300", lambda: sum(len(webtemplate.render_file("page.html", values, directory)) for _ in range(300)))
    generated = generate_python(Parser(Lexer("x = 1 + 2").tokenize()).parse())
    measure("python_main_200", lambda: [PyBackend().run_generated(generated) for _ in range(200)])

    for func in (["range"] if args.legacy else ["range", "lazy_range"]):
        execute = script(f"xs = {func}(1000000)\nprint(len(xs), xs[-1])", "1000000 999999")
        gc.collect()
        tracemalloc.start()
        try:
            execute()
            result["peak_bytes"][func] = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    report = json.dumps(result, indent=2)
    print(report)
    if args.json:
        args.json.write_text(report + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
