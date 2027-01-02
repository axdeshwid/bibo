"""Compare Bibo with CPython on the same programs.

Usage (from the project root):

    python tools/benchmarks/run_benchmarks.py
    python tools/benchmarks/run_benchmarks.py --repeats 9 --json tools/benchmarks/results/latest.json
    python tools/benchmarks/run_benchmarks.py --filter fib --repeats 3 --warmups 0
    python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5 --json tools/benchmarks/results/vm.json

Each program is run in a fresh process: a number of warm-up runs, then the
requested number of measured runs. Process startup is included in every time,
so the numbers show what a user waits for when running a small script. The
runner reports the best and median times, the median absolute deviation (MAD,
a robust spread measure) and checks that the program prints the expected
output.
"""

from __future__ import annotations

import argparse
import datetime
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent

CASES = [
    {"label": "fib(25)", "bibo": "fib.bibo", "python": "fib.py", "expected": "75025"},
    {"label": "loop 200000", "bibo": "loop.bibo", "python": "loop.py", "expected": "20000100000"},
    {"label": "loop local 200000", "bibo": "loop_local.bibo", "python": "loop_local.py", "expected": "20000100000"},
    {"label": "for range 200000", "bibo": "for_range.bibo", "python": "for_range.py", "expected": "20000100000"},
    {"label": "closures 100000", "bibo": "closures.bibo", "python": "closures.py", "expected": "5000050000"},
    {"label": "string build 4000", "bibo": "string_build.bibo", "python": "string_build.py", "expected": "8000"},
    {"label": "map ops 50000", "bibo": "map_ops.bibo", "python": "map_ops.py", "expected": "1249975000"},
    {"label": "startup", "bibo": "startup_empty.bibo", "python": "startup_empty.py", "expected": ""},
    {
        "label": "startup (python -m)",
        "bibo": "startup_empty.bibo",
        "python": "startup_empty.py",
        "expected": "",
        "python_m": True,
    },
]


def run_once(command: list[str], expected: str) -> float:
    start = time.perf_counter()
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    elapsed = time.perf_counter() - start
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stderr}")
    got = result.stdout.strip()
    if got != expected.strip():
        raise RuntimeError(f"Unexpected output from {' '.join(command)}: {got!r}, expected {expected!r}")
    return elapsed


def measure(command: list[str], expected: str, repeats: int, warmups: int) -> dict:
    for _ in range(warmups):
        run_once(command, expected)
    times = [run_once(command, expected) for _ in range(repeats)]
    median = statistics.median(times)
    mad = statistics.median(abs(value - median) for value in times)
    return {
        "best": min(times),
        "median": median,
        "mad": mad,
        "times": [round(value, 4) for value in times],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare Bibo with CPython on the benchmark programs.")
    parser.add_argument("--repeats", type=int, default=7, help="measured runs per program (default: 7)")
    parser.add_argument("--warmups", type=int, default=1, help="warm-up runs per program (default: 1)")
    parser.add_argument("--filter", default="", help="only run cases whose label contains this text")
    parser.add_argument(
        "--backend", choices=("python", "vm"), default="python",
        help="Bibo engine to measure: the default Bibo engine or Bibo VM",
    )
    parser.add_argument("--json", dest="json_path", default="", help="also write the results to this JSON file")
    args = parser.parse_args(argv)
    if args.repeats < 1 or args.warmups < 0:
        parser.error("--repeats must be at least 1 and --warmups cannot be negative")

    cases = [case for case in CASES if args.filter.lower() in case["label"].lower()]
    if not cases:
        print("No benchmark matches --filter.", file=sys.stderr)
        return 2

    print(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}")
    print("Engine: Bibo VM" if args.backend == "vm" else "Engine: Bibo (default)")
    print("Bibo command: python -S bibo/launcher.py (launcher; the python -m row is kept for comparison)")
    print(f"Runs per program: {args.warmups} warm-up, {args.repeats} measured (fresh process each time)\n")
    header = (
        f"{'Benchmark':<22}{'Bibo best':>11}{'Bibo med':>11}{'MAD':>8}"
        f"{'CPython best':>13}{'CPython med':>13}{'ratio':>8}"
    )
    print(header)
    print("-" * len(header))
    results = []
    for case in cases:
        if case.get("python_m"):
            bibo_prefix = [sys.executable, "-m", "bibo"]
        else:
            bibo_prefix = [sys.executable, "-S", str(ROOT / "bibo" / "launcher.py")]
        if args.backend == "vm":
            bibo_prefix = bibo_prefix + ["--vm"]
        bibo_command = bibo_prefix + [str(HERE / case["bibo"])]
        python_command = [sys.executable, str(HERE / case["python"])]
        bibo = measure(bibo_command, case["expected"], args.repeats, args.warmups)
        cpython = measure(python_command, case["expected"], args.repeats, args.warmups)
        ratio = bibo["best"] / cpython["best"]
        print(
            f"{case['label']:<22}{bibo['best']:>10.3f}s{bibo['median']:>10.3f}s{bibo['mad']:>7.3f}s"
            f"{cpython['best']:>12.3f}s{cpython['median']:>12.3f}s{ratio:>7.1f}x"
        )
        results.append(
            {
                "label": case["label"],
                "bibo_file": case["bibo"],
                "python_file": case["python"],
                "bibo": bibo,
                "cpython": cpython,
                "bibo_runner": "python -m" if case.get("python_m") else "launcher",
                "ratio_best": round(ratio, 2),
                "ratio_median": round(bibo["median"] / cpython["median"], 2),
            }
        )

    sys.path.insert(0, str(ROOT))
    from bibo import __version__

    payload = {
        "version": __version__,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "backend": args.backend,
        "repeats": args.repeats,
        "warmups": args.warmups,
        "results": results,
    }
    if args.json_path:
        target = Path(args.json_path)
        if not target.is_absolute():
            target = ROOT / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"\nResults written to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
