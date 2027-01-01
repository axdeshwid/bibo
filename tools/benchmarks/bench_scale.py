"""Validate scaling in fresh workers. RSS and traced Python peaks use separate runs."""

import argparse
import gc
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from measure_memory import peak_rss_kb

ROOT = Path(__file__).resolve().parents[2]
CASES = ("unique", "query", "each_row", "each_line")


def fixture(case, size, folder):
    if case == "unique":
        return (f"import lists\nxs = range({size})\n"
                "fn work() { ys = lists.unique(xs)\nreturn [len(ys), ys[-1]] }",
                [size, size - 1])
    setup = "total = [0]\n"
    if case == "each_line":
        with (folder / "rows.txt").open("w", encoding="utf8") as output:
            output.writelines(f"{i}\n" for i in range(size))
        setup += 'import files\nfn add(line) { total[0] += num(line) }\n'
        count = f'files.each_line({json.dumps((folder / "rows.txt").as_posix(), ensure_ascii=False)}, add)'
    else:
        setup += ('import sqlite\ndb = sqlite.open(":memory:")\n'
                  'sqlite.execute(db, "create table t as with recursive x(i) as '
                  '(values(0) union all select i+1 from x where i+1 < ?) select i from x", '
                  f'[{size}])\n')
        setup += 'fn add(row) { total[0] += row["i"] }\n'
        count = 'sqlite.each_row(db, "select i from t", add)'
        if case == "query":
            setup += ('fn work() { total[0] = 0\nrows = sqlite.query(db, "select i from t")\n'
                      'for row in rows { add(row) }\nreturn [len(rows), total[0]] }')
            return setup, [size, size * (size - 1) // 2]
    setup += 'fn work() { total[0] = 0\nn = ' + count + '\nreturn [n, total[0]] }'
    return setup, [size, size * (size - 1) // 2]


def worker(case, size, trace, repeats):
    sys.path.insert(0, str(ROOT))
    from bibo import run

    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source, expected = fixture(case, size, folder)
        machine = run(source, backend="python", base_dir=folder)
        work = machine.globals["work"]
        times = []
        try:
            for _ in range(1 if trace else repeats):
                gc.collect()
                if trace:
                    tracemalloc.start()
                start = time.perf_counter_ns()
                result = machine.call_function(work, [], 1, 1)
                times.append(round((time.perf_counter_ns() - start) / 1e6, 4))
                if trace:
                    peak = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                if result != expected:
                    raise ValueError((case, size, result, expected))
            if trace:
                return {"traced_bytes": peak}
            return {"samples_ms": times, "median_ms": statistics.median(times), "peak_rss_kib": peak_rss_kb()}
        finally:
            if "db" in machine.globals:
                machine.globals["db"].connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", choices=CASES)
    parser.add_argument("--size", type=int, default=1000)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    if args.repeats < 1 or args.size < 1:
        parser.error("size and repeats must be positive")
    if args.worker:
        print(json.dumps(worker(args.worker, args.size, args.trace, args.repeats)))
        return
    sys.path.insert(0, str(ROOT))
    from bibo import __version__

    rows = []
    for case in CASES:
        for size in (1000, 10000, 100000):
            cmd = [sys.executable, "-B", __file__, "--worker", case, "--size", str(size),
                   "--repeats", str(args.repeats)]
            row = {"case": case, "size": size}
            for flags in ([], ["--trace"]):
                row.update(json.loads(subprocess.check_output(cmd + flags)))
            rows.append(row)
            print(row, flush=True)
    if args.json:
        report = {"version": __version__, "python": platform.python_version(), "platform": platform.system(),
                  "backend": "python", "results": rows}
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
