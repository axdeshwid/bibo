"""Interleave fresh Bibo processes for three checkouts, verifying each result."""

import argparse
import itertools
import json
import platform
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

from run_benchmarks import CASES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs=3, help="oldest, previous and candidate source trees")
    parser.add_argument("--json", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=18)
    args = parser.parse_args()
    if args.repeats <= 0 or args.repeats % 6:
        parser.error("use a positive multiple of six for balanced order")
    roots = {}
    for root in args.checkouts:
        init = (root / "bibo/__init__.py").read_text(encoding="utf8")
        version = re.search(r'^__version__ = "([^"]+)"', init, re.M)
        if not version or version[1] in roots:
            parser.error("three distinct Bibo versions required")
        roots[version[1]] = root.resolve()
    orders = list(itertools.permutations(roots))
    report = {
        "versions": list(roots), "python": platform.python_version(), "platform": platform.platform(),
        "warmups": 2, "repeats": args.repeats, "unit": "ms",
        "method": "Fresh python -S bibo/launcher.py processes, six rotating orders, stdout verified",
        "results": [],
    }
    for case in CASES:
        if case.get("python_m"):
            continue
        program = Path("tools/benchmarks") / case["bibo"]
        if len({(root / program).read_text(encoding="utf8") for root in roots.values()}) != 1:
            raise ValueError(f"Workloads differ for {program}")
        samples = {version: [] for version in roots}
        for iteration in range(-2, args.repeats):
            for version in orders[iteration % len(orders)]:
                start = time.perf_counter_ns()
                completed = subprocess.run(
                    [sys.executable, "-S", "bibo/launcher.py", str(program)],
                    cwd=roots[version], check=True, capture_output=True, text=True, timeout=60,
                )
                ms = (time.perf_counter_ns() - start) / 1e6
                if completed.stdout.strip() != case["expected"]:
                    raise ValueError((version, program, completed.stdout))
                if iteration >= 0:
                    samples[version].append(round(ms, 5))
        medians = [round(statistics.median(times), 5) for times in samples.values()]
        print(case["label"], medians, flush=True)
        report["results"].append({"label": case["label"], "samples_ms": samples, "median_ms": medians})
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
