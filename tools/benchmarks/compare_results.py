"""Compare two benchmark JSON files and report regressions.

Works with the JSON written by ``run_benchmarks.py`` (compute rows) and by
``run_runtime_benchmarks.py`` (memory, web, template and sqlite rows).

Usage:
    python tools/benchmarks/compare_results.py baseline.json candidate.json
    python tools/benchmarks/compare_results.py baseline.json candidate.json --max-regression 1.25 --json

A metric is a regression only when it exceeds the baseline by more than
``max_regression`` AND by more than the metric's absolute noise floor. This
keeps tiny millisecond noise from producing false alarms while still catching
real slowdowns. Exit code is 1 when any regression is found, 2 for bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _number(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def extract_metrics(data: dict) -> dict[str, dict]:
    """Return metric key -> {value, unit, floor, group} from a benchmark file."""
    metrics: dict[str, dict] = {}
    results = data.get("results")
    if isinstance(results, list):
        for item in results:
            bibo = item.get("bibo") if isinstance(item, dict) else None
            if not isinstance(bibo, dict):
                continue
            label = str(item.get("label", "?"))
            for field in ("best", "median"):
                value = _number(bibo.get(field))
                if value is not None:
                    metrics[f"compute:{label}:{field}"] = {
                        "value": value,
                        "unit": "s",
                        "floor": 0.005,
                        "group": "compute",
                    }
        return metrics
    for group in ("memory", "web", "template", "sqlite"):
        rows = data.get(group)
        if not isinstance(rows, list):
            continue
        for item in rows:
            bibo = item.get("bibo") if isinstance(item, dict) else None
            if not isinstance(bibo, dict):
                continue
            label = str(item.get("label", "?"))
            if group == "memory":
                for field, unit, floor in (
                    ("seconds_median", "s", 0.005),
                    ("peak_rss_mb", "MB", 4.0),
                ):
                    value = _number(bibo.get(field))
                    if value is not None:
                        metrics[f"memory:{label}:{field}"] = {
                            "value": value, "unit": unit, "floor": floor, "group": group,
                        }
            elif group == "web":
                for field, unit, floor in (("median", "ms", 2.0), ("p95", "ms", 5.0)):
                    value = _number(bibo.get(field))
                    if value is not None:
                        metrics[f"web:{label}:{field}"] = {
                            "value": value, "unit": unit, "floor": floor, "group": group,
                        }
            else:
                value = _number(bibo.get("median"))
                if value is not None:
                    metrics[f"{group}:{label}:median"] = {
                        "value": value, "unit": "s", "floor": 0.005, "group": group,
                    }
    return metrics


def compare_data(
    baseline: dict,
    candidate: dict,
    max_regression: float = 1.25,
) -> dict:
    """Compare two parsed benchmark JSON objects."""
    base_metrics = extract_metrics(baseline)
    cand_metrics = extract_metrics(candidate)
    rows = []
    regressions = []
    for key, base in base_metrics.items():
        cand = cand_metrics.get(key)
        if cand is None:
            continue
        base_value = base["value"]
        cand_value = cand["value"]
        change = (cand_value - base_value) / base_value if base_value > 0 else 0.0
        limit = base_value * max_regression
        regression = cand_value > limit and (cand_value - base_value) > base["floor"]
        row = {
            "metric": key,
            "group": base["group"],
            "baseline": round(base_value, 6),
            "candidate": round(cand_value, 6),
            "change_percent": round(change * 100.0, 2),
            "unit": base["unit"],
            "max_regression": max_regression,
            "floor": base["floor"],
            "regression": regression,
        }
        rows.append(row)
        if regression:
            regressions.append(row)
    return {
        "max_regression": max_regression,
        "compared": len(rows),
        "regressions": len(regressions),
        "rows": rows,
        "missing_in_candidate": sorted(set(base_metrics) - set(cand_metrics)),
    }


def format_report(report: dict) -> str:
    lines = [
        f"Benchmark comparison: {report['compared']} metrics, "
        f"{report['regressions']} regressions (max factor {report['max_regression']}x)"
    ]
    if report["missing_in_candidate"]:
        lines.append("Missing in candidate: " + ", ".join(report["missing_in_candidate"]))
    lines.append("")
    lines.append(f"{'Metric':<48} {'Baseline':>12} {'Candidate':>12} {'Change':>9} {'Unit':<4} Result")
    lines.append("-" * 100)
    for row in report["rows"]:
        result = "REGRESSION" if row["regression"] else "ok"
        lines.append(
            f"{row['metric']:<48} {row['baseline']:>12.4f} {row['candidate']:>12.4f} "
            f"{row['change_percent']:>8.2f}% {row['unit']:<4} {result}"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare two benchmark JSON files.")
    parser.add_argument("baseline", help="baseline JSON file")
    parser.add_argument("candidate", help="candidate JSON file")
    parser.add_argument("--max-regression", type=float, default=1.25, help="allowed factor over baseline (default 1.25)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)
    if args.max_regression < 1.0:
        print("Error: --max-regression must be 1.0 or greater.", file=sys.stderr)
        return 2
    try:
        baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Error: could not read benchmark JSON: {error}", file=sys.stderr)
        return 2
    if not isinstance(baseline, dict) or not isinstance(candidate, dict):
        print("Error: benchmark files must contain JSON objects.", file=sys.stderr)
        return 2
    report = compare_data(baseline, candidate, args.max_regression)
    if args.json:
        sys.stdout.write(json.dumps(report, indent=2, sort_keys=False) + "\n")
    else:
        sys.stdout.write(format_report(report))
    return 1 if report["regressions"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
