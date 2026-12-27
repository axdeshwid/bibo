"""Gate runtime benchmark results against noise-robust thresholds and baselines.

Usage (from the project root):

    python tools/benchmarks/check_regression.py tools/benchmarks/results/runtime-current.json
    python tools/benchmarks/check_regression.py current.json --json-out gate.json

The gate has two layers:

1. Static thresholds in tools/benchmarks/performance_gate.json catch
   catastrophic regressions on any machine or operating system (for example a
   template render that becomes 10x slower, a memory blow-up or a web server
   that stops serving requests).
2. Same-platform baselines in tools/benchmarks/results/v1.2.0-runtime-*.json
   add a tighter regression check. A measured metric fails only when it is
   worse than the baseline by every tolerance at once: relative factor (2x),
   eight MADs from the baseline spread, and an absolute noise floor. This
   avoids false failures from shared-runner noise while still catching real
   slowdowns. On a platform without a saved baseline the static checks still
   run and the result is reported; CI uploads the JSON artifact so a platform
   baseline can be added when needed.
"""

from __future__ import annotations

import argparse
import datetime
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "performance_gate.json"


class Gate:
    def __init__(self, config: dict, baseline_path: Path | None, baseline: dict | None):
        self.config = config
        self.baseline_path = baseline_path
        self.baseline = baseline
        self.checks: list[dict] = []
        self.failures: list[str] = []

    def record(self, name: str, value: float, limit: float, ok: bool, detail: str, kind: str) -> None:
        check = {
            "name": name,
            "kind": kind,
            "value": round(value, 4),
            "limit": round(limit, 4),
            "ok": bool(ok),
            "detail": detail,
        }
        self.checks.append(check)
        if not ok:
            self.failures.append(f"{name}: {detail}")
        print(f"  {'ok  ' if ok else 'FAIL'} {name:<48} {value:>9.3f}  limit {limit:>9.3f}  ({detail})")

    # --- static checks ----------------------------------------------------
    def static_checks(self, current: dict) -> None:
        static = self.config.get("static_thresholds", {})
        for case in current.get("memory", []):
            limits = static.get("memory", {})
            label = case["label"]
            bibo = case["bibo"]
            self.record(
                f"memory/{label}/peak_rss_mb", bibo["peak_rss_mb"], limits["max_rss_mb"],
                bibo["peak_rss_mb"] <= limits["max_rss_mb"],
                "static cap", "static-lower",
            )
            ratio = case["ratio_rss"]
            self.record(
                f"memory/{label}/ratio_to_python", ratio, limits["max_ratio_to_python"],
                ratio <= limits["max_ratio_to_python"],
                "static relative cap", "static-lower",
            )
            seconds = bibo["seconds_median"]
            self.record(
                f"memory/{label}/seconds", seconds, limits["max_seconds"],
                seconds <= limits["max_seconds"],
                "static cap", "static-lower",
            )
        for case in current.get("web", []):
            limits = static.get("web", {})
            label = case["label"]
            bibo = case["bibo"]
            cpython = case["cpython"]
            self.record(
                f"web/{label}/throughput_rps", bibo["throughput_rps"], limits["min_throughput_rps"],
                bibo["throughput_rps"] >= limits["min_throughput_rps"],
                "static floor", "static-higher",
            )
            self.record(
                f"web/{label}/p95_ms", bibo["p95_ms"], limits["max_p95_ms"],
                bibo["p95_ms"] <= limits["max_p95_ms"],
                "static cap", "static-lower",
            )
            relative_throughput = case["ratio_throughput"]
            self.record(
                f"web/{label}/relative_throughput", relative_throughput, limits["min_relative_throughput"],
                relative_throughput >= limits["min_relative_throughput"],
                "vs Python baseline", "static-higher",
            )
            relative_limit = cpython["p95_ms"] * limits["max_relative_p95"] + limits["p95_slack_ms"]
            self.record(
                f"web/{label}/p95_vs_python_ms", bibo["p95_ms"], relative_limit,
                bibo["p95_ms"] <= relative_limit,
                f"Python p95 {cpython['p95_ms']:.2f} ms", "static-lower",
            )
        for group in ("template", "sqlite"):
            limits = static.get(group, {})
            for case in current.get(group, []):
                label = case["label"]
                bibo = case["bibo"]
                median = bibo["median"]
                self.record(
                    f"{group}/{label}/median_s", median, limits["max_median_seconds"],
                    median <= limits["max_median_seconds"],
                    "static cap", "static-lower",
                )
                ratio = case["ratio_median"]
                self.record(
                    f"{group}/{label}/ratio_to_python", ratio, limits["max_relative_median"],
                    ratio <= limits["max_relative_median"],
                    "static relative cap", "static-lower",
                )

    # --- same-platform baseline checks ------------------------------------
    def baseline_checks(self, current: dict) -> None:
        if self.baseline is None:
            print("  (no same-platform baseline; baseline comparison skipped)")
            return
        tolerance = self.config["baseline_tolerance"]
        factor = float(tolerance["max_factor"])
        mad_factor = float(tolerance["mad_factor"])

        for case in current.get("memory", []):
            previous = self._find(self.baseline.get("memory", []), case["label"])
            if previous is None:
                continue
            label = case["label"]
            self._lower_check(
                f"memory/{label}/peak_rss_mb", case["bibo"]["peak_rss_mb"],
                previous["bibo"]["peak_rss_mb"], self._mad(previous["bibo"], "peak_rss_mb"),
                factor, mad_factor, float(tolerance["rss_mb_floor"]), "baseline",
            )
            self._lower_check(
                f"memory/{label}/seconds", case["bibo"]["seconds_median"],
                previous["bibo"]["seconds_median"], self._mad(previous["bibo"], "seconds"),
                factor, mad_factor, float(tolerance["seconds_floor"]), "baseline",
            )
        for case in current.get("web", []):
            previous = self._find(self.baseline.get("web", []), case["label"])
            if previous is None:
                continue
            label = case["label"]
            self._higher_check(
                f"web/{label}/throughput_rps", case["bibo"]["throughput_rps"],
                previous["bibo"]["throughput_rps"], 0.0,
                factor, mad_factor, float(tolerance["throughput_fraction_floor"]), "baseline",
            )
            self._lower_check(
                f"web/{label}/p95_ms", case["bibo"]["p95_ms"],
                previous["bibo"]["p95_ms"], self._mad(previous["bibo"], "p95_ms"),
                factor, mad_factor, float(tolerance["latency_ms_floor"]), "baseline",
            )
        for group in ("template", "sqlite"):
            for case in current.get(group, []):
                previous = self._find(self.baseline.get(group, []), case["label"])
                if previous is None:
                    continue
                label = case["label"]
                self._lower_check(
                    f"{group}/{label}/median_s", case["bibo"]["median"],
                    previous["bibo"]["median"], self._mad(previous["bibo"], "median"),
                    factor, mad_factor, float(tolerance["seconds_floor"]), "baseline",
                )
                self._lower_check(
                    f"{group}/{label}/p95_s", case["bibo"]["p95"],
                    previous["bibo"]["p95"], self._mad(previous["bibo"], "p95"),
                    factor, mad_factor, float(tolerance["seconds_floor"]), "baseline",
                )

    def _lower_check(self, name, value, baseline, mad, factor, mad_factor, floor, kind):
        allowed = max(baseline * factor, baseline + mad_factor * mad, baseline + floor)
        detail = f"baseline {baseline:.3f}, {factor:.1f}x / +{mad_factor:.0f} MAD / +{floor:.2f} floor"
        self.record(name, value, allowed, value <= allowed, detail, kind)

    def _higher_check(self, name, value, baseline, mad, factor, mad_factor, fraction_floor, kind):
        allowed_min = min(
            baseline / factor,
            baseline - mad_factor * mad if mad else baseline / factor,
            baseline - fraction_floor * baseline,
        )
        allowed_min = max(0.0, allowed_min)
        detail = f"baseline {baseline:.3f}, allow down to {allowed_min:.3f} ({factor:.1f}x / {fraction_floor:.0%} floor)"
        self.record(name, value, allowed_min, value >= allowed_min, detail, kind)

    @staticmethod
    def _find(cases: list[dict], label: str) -> dict | None:
        for case in cases:
            if case.get("label") == label:
                return case
        return None

    @staticmethod
    def _mad(run: dict, metric: str) -> float:
        if metric == "peak_rss_mb":
            return float(run.get("mad_rss_mb", 0.0))
        if metric == "seconds":
            runs = run.get("runs", [])
            values = [item["seconds"] for item in runs if isinstance(item.get("seconds"), (int, float))]
            if len(values) >= 2:
                median = statistics.median(values)
                return statistics.median(abs(value - median) for value in values)
            return 0.0
        if "mad" in run and isinstance(run["mad"], (int, float)):
            return float(run["mad"])
        if "mad_ms" in run and isinstance(run["mad_ms"], (int, float)):
            return float(run["mad_ms"])
        return 0.0


def load_baseline(config: dict, config_path: Path, platform_key: str) -> tuple[Path | None, dict | None]:
    pattern = config.get("baseline_glob", "results/v1.2.0-runtime-*.json")
    paths = sorted(config_path.parent.glob(pattern))
    candidates = []
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if payload.get("platform_key") == platform_key:
            candidates.append((payload.get("generated_at", ""), path))
    if not candidates:
        return None, None
    _generated, path = sorted(candidates)[-1]
    return path, json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check runtime benchmark results for regressions.")
    parser.add_argument("results", help="JSON file from run_runtime_benchmarks.py")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="gate configuration JSON")
    parser.add_argument("--json-out", default="", help="also write the gate report to this JSON file")
    args = parser.parse_args(argv)

    results_path = Path(args.results)
    if not results_path.is_absolute():
        results_path = HERE.parent.parent / results_path
    if not results_path.is_file():
        print(f"Results file not found: {results_path}", file=sys.stderr)
        return 2
    current = json.loads(results_path.read_text(encoding="utf-8"))
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = HERE.parent.parent / config_path
    config = json.loads(config_path.read_text(encoding="utf-8"))
    platform_key = current.get("platform_key") or f"{current.get('platform', '?')}"
    baseline_path, baseline = load_baseline(config, config_path, platform_key)

    print(f"Performance gate for {platform_key}")
    print(f"Current:  {results_path}")
    print(f"Baseline: {baseline_path if baseline_path else 'none for this platform'}\n")
    gate = Gate(config, baseline_path, baseline)
    print("[static thresholds]")
    gate.static_checks(current)
    print("\n[same-platform baseline]")
    gate.baseline_checks(current)
    passed = not gate.failures
    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "platform_key": platform_key,
        "current_file": str(results_path),
        "baseline_file": str(baseline_path) if baseline_path else None,
        "passed": passed,
        "checks": gate.checks,
        "failures": gate.failures,
    }
    if args.json_out:
        target = Path(args.json_out)
        if not target.is_absolute():
            target = HERE.parent.parent / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nGate report written to {target}")
    print()
    if passed:
        print(f"Performance gate passed: {len(gate.checks)} checks.")
        return 0
    print(f"Performance gate FAILED: {len(gate.failures)} of {len(gate.checks)} checks failed.")
    for failure in gate.failures:
        print("  -", failure)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
