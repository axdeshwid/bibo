"""Compare Bibo with CPython on the same programs.

Run from the project root:

    python benchmarks/run_benchmarks.py

Each program is run 3 times and the best time is reported. Startup time of
the Python process is included for both sides, so the numbers reflect what a
user actually waits for when running a small script.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent

BENCHMARKS = [
    ("fib(25)", "fib.bibo", "fib.py"),
    ("loop 200000", "loop.bibo", "loop.py"),
]


def best_time(command: list[str], repeat: int = 3) -> float:
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, timeout=600)
        elapsed = time.perf_counter() - start
        if result.returncode != 0:
            raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stderr}")
        best = min(best, elapsed)
    return best


def main() -> int:
    print(f"{'Benchmark':<12}{'Bibo':>10}{'CPython':>10}{'ratio':>9}")
    print("-" * 41)
    for label, bibo_file, py_file in BENCHMARKS:
        bibo_time = best_time([sys.executable, "-m", "bibo", str(HERE / bibo_file)])
        py_time = best_time([sys.executable, str(HERE / py_file)])
        print(f"{label:<12}{bibo_time:>9.3f}s{py_time:>9.3f}s{bibo_time / py_time:>8.0f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
