"""Tests for the runtime benchmark regression gate (tools/benchmarks/check_regression.py)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = PROJECT_ROOT / "tools" / "benchmarks"
if str(BENCH_DIR) not in sys.path:
    sys.path.insert(0, str(BENCH_DIR))

import check_regression  # noqa: E402

CONFIG = json.loads((BENCH_DIR / "performance_gate.json").read_text(encoding="utf-8"))


def sample_current() -> dict:
    return {
        "platform_key": "Test-CPU",
        "generated_at": "2026-12-27T00:00:00+00:00",
        "memory": [
            {
                "label": "rss list 100000",
                "bibo": {"peak_rss_mb": 20.0, "seconds_median": 0.10, "mad_rss_mb": 0.5, "runs": [{"seconds": 0.10}]},
                "cpython": {"peak_rss_mb": 18.0, "seconds_median": 0.08, "mad_rss_mb": 0.4, "runs": [{"seconds": 0.08}]},
                "ratio_rss": 1.11,
                "ratio_seconds": 1.25,
            }
        ],
        "web": [
            {
                "label": "web json GET",
                "bibo": {"throughput_rps": 100.0, "median_ms": 8.0, "mad_ms": 1.0, "p95_ms": 12.0},
                "cpython": {"throughput_rps": 110.0, "median_ms": 7.0, "mad_ms": 0.8, "p95_ms": 10.0},
                "ratio_throughput": 0.91,
                "ratio_median_ms": 1.14,
                "ratio_p95_ms": 1.2,
            }
        ],
        "template": [
            {
                "label": "template inline 300",
                "bibo": {"median": 0.50, "mad": 0.01, "p95": 0.52, "best": 0.49},
                "cpython": {"median": 0.05, "mad": 0.002, "p95": 0.06, "best": 0.05},
                "ratio_median": 10.0,
            }
        ],
        "sqlite": [
            {
                "label": "sqlite page reads 200",
                "bibo": {"median": 0.20, "mad": 0.01, "p95": 0.22, "best": 0.19},
                "cpython": {"median": 0.10, "mad": 0.005, "p95": 0.12, "best": 0.10},
                "ratio_median": 2.0,
            }
        ],
    }


class PerformanceGateTests(unittest.TestCase):
    def run_gate(self, current: dict, baseline: dict | None = None):
        gate = check_regression.Gate(CONFIG, None, baseline)
        with contextlib.redirect_stdout(io.StringIO()):
            gate.static_checks(current)
            if baseline is not None:
                gate.baseline_checks(current)
        return gate

    def test_static_thresholds_accept_reasonable_results_and_skip_missing_baseline(self):
        gate = self.run_gate(sample_current(), baseline=None)
        self.assertEqual(gate.failures, [])
        self.assertEqual(len(gate.checks), 11)

    def test_static_thresholds_reject_catastrophic_regressions(self):
        current = sample_current()
        current["memory"][0]["bibo"]["peak_rss_mb"] = 250.0
        current["memory"][0]["ratio_rss"] = 10.0
        current["web"][0]["bibo"]["throughput_rps"] = 2.0
        current["web"][0]["ratio_throughput"] = 0.01
        current["template"][0]["bibo"]["median"] = 9.0
        current["sqlite"][0]["ratio_median"] = 30.0
        gate = self.run_gate(current, baseline=None)
        text = "\n".join(gate.failures)
        for expected in (
            "memory/rss list 100000/peak_rss_mb",
            "memory/rss list 100000/ratio_to_python",
            "web/web json GET/throughput_rps",
            "web/web json GET/relative_throughput",
            "template/template inline 300/median_s",
            "sqlite/sqlite page reads 200/ratio_to_python",
        ):
            self.assertIn(expected, text)

    def test_same_platform_baseline_tolerates_noise_and_fails_real_regressions(self):
        baseline = sample_current()
        noisy = sample_current()
        # Noise: 1.6x template time (inside 2x/MAD/floor band), 0.6x throughput
        # (inside the 2x floor), and a slightly higher web p95.
        noisy["template"][0]["bibo"]["median"] = 0.80
        noisy["template"][0]["bibo"]["p95"] = 0.84
        noisy["web"][0]["bibo"]["throughput_rps"] = 60.0
        noisy["web"][0]["bibo"]["p95_ms"] = 16.0
        gate = self.run_gate(noisy, baseline=baseline)
        self.assertEqual(gate.failures, [])

        regressed = sample_current()
        regressed["template"][0]["bibo"]["median"] = 1.50
        regressed["template"][0]["bibo"]["p95"] = 1.55
        regressed["web"][0]["bibo"]["throughput_rps"] = 40.0
        regressed["web"][0]["bibo"]["p95_ms"] = 40.0
        regressed["sqlite"][0]["bibo"]["median"] = 0.50
        gate = self.run_gate(regressed, baseline=baseline)
        text = "\n".join(gate.failures)
        for expected in (
            "template/template inline 300/median_s",
            "template/template inline 300/p95_s",
            "web/web json GET/throughput_rps",
            "web/web json GET/p95_ms",
            "sqlite/sqlite page reads 200/median_s",
        ):
            self.assertIn(expected, text)

    def test_baseline_selection_uses_same_platform_and_newest_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            results = root / "results"
            results.mkdir()
            older = sample_current()
            older["platform_key"] = "Linux-x86_64"
            older["generated_at"] = "2026-12-26T00:00:00+00:00"
            newer = sample_current()
            newer["platform_key"] = "Linux-x86_64"
            newer["generated_at"] = "2026-12-27T00:00:00+00:00"
            other = sample_current()
            other["platform_key"] = "Windows-AMD64"
            other["generated_at"] = "2026-12-28T00:00:00+00:00"
            (results / "v2.0.0-runtime-old.json").write_text(json.dumps(older), encoding="utf-8")
            (results / "v2.0.0-runtime-new.json").write_text(json.dumps(newer), encoding="utf-8")
            (results / "v2.0.0-runtime-windows.json").write_text(json.dumps(other), encoding="utf-8")
            config_path = root / "gate.json"
            config = dict(CONFIG)
            config["baseline_glob"] = "results/v2.0.0-runtime-*.json"
            path, payload = check_regression.load_baseline(config, config_path, "Linux-x86_64")
            self.assertEqual(path.name, "v2.0.0-runtime-new.json")
            self.assertEqual(payload["generated_at"], "2026-12-27T00:00:00+00:00")
            path, payload = check_regression.load_baseline(config, config_path, "Darwin-arm64")
            self.assertIsNone(path)
            self.assertIsNone(payload)


if __name__ == "__main__":
    unittest.main()
