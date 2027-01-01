"""Measure Bibo iteration and list sorting in an explicitly selected checkout."""

import argparse
import gc
import io
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    root = args.checkout.resolve()
    if not (root / "bibo" / "__init__.py").is_file():
        parser.error("checkout must contain bibo/")
    sys.path.insert(0, str(root))
    from bibo import __version__, run

    clear_plan = None
    if (root / "bibo/embedded.py").is_file():
        from bibo.embedded import _plan
        clear_plan = _plan.cache_clear
    samples = {}

    def measure(label, task, expected):
        times = []
        for iteration in range(args.repeats + 1):
            if clear_plan is not None:
                clear_plan()
            gc.collect()
            start = time.perf_counter_ns()
            result = task()
            elapsed = (time.perf_counter_ns() - start) / 1_000_000
            if result != expected:
                raise RuntimeError(f"incorrect result for {label}")
            if iteration:
                times.append(elapsed)
        samples[label] = {"median_ms": round(statistics.median(times), 4),
                          "samples_ms": [round(t, 4) for t in times]}

    # Include parsing and compilation for scripts. The while loop is a control.
    scripts = {
        "global": "s = 0\nfor n in range(80000) { s += n }\nprint(s)",
        "local": "fn total(xs) { s = 0\nfor n in xs { s += n }\nreturn s }\nprint(total(lazy_range(80000)))",
        "while": "s = 0\nn = 0\nwhile n < 80000 { s += n\nn += 1 }\nprint(s)",
    }
    values = list(range(384))
    shuffled = values[:]
    random.Random(212).shuffle(shuffled)
    for engine in ("vm", "python"):
        # Warm up interpreter specialisation before collecting any loop timings.
        for _ in range(10):
            run("for x in range(50) { y = x + 1 }", backend=engine)
        for label, source in scripts.items():
            def script(source=source, engine=engine):
                output = io.StringIO()
                run(source, backend=engine, stdout=output)
                return output.getvalue().strip()

            measure(f"{engine}_{label}", script, str(sum(range(80000))))

        # Import once. Check all elements and the input after every timed call.
        machine = run("from lists import sort", backend=engine, base_dir=root)
        sort = machine.globals["sort"]
        for label, items in (("ordered", values), ("reverse", values[::-1]), ("shuffled", shuffled)):
            original = items[:]

            def sort_once(items=items):
                return machine.call_function(sort, [items], 1, 1), items

            measure(f"{engine}_sort_{label}", sort_once, (values, original))
    report = {"warmups": 1, "version": __version__, "python": platform.python_version(), "os": platform.system(),
              "repeats": args.repeats, "results": samples}
    print(json.dumps({k: v["median_ms"] for k, v in samples.items()}, indent=2))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
