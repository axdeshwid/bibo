"""Runtime benchmarks beyond the compute suite: memory, web, templates, SQLite.

Usage (from the project root):

    python tools/benchmarks/run_runtime_benchmarks.py
    python tools/benchmarks/run_runtime_benchmarks.py --repeats 3 \
        --json tools/benchmarks/results/runtime-current.json

Groups:
  memory    peak RSS and time in a fresh process for list and map workloads,
            measured for Bibo and the matching CPython program.
  web       local HTTP throughput and latency for JSON and HTML routes. The
            Bibo server (docs/comparisons/bibo/hello_web.bibo) and the CPython
            standard-library baseline (docs/comparisons/python/hello_web.py)
            are measured with the same client and request count.
  template  inline and inherited file template rendering with a loop,
            condition and filter, compared with direct CPython HTML building.
  sqlite    a transaction with 2,000 inserts and 200 paged reads (50 rows
            each), measured for Bibo's sqlite module and direct sqlite3.

Every case is repeated in fresh processes, reports best/median/MAD/p95, and is
saved as JSON for tools/benchmarks/check_regression.py and the CI artifact.
"""

from __future__ import annotations

import argparse
import datetime
import http.client
import json
import math
import platform
import socket
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent
LAUNCHER = ROOT / "bibo" / "launcher.py"

MEMORY_CASES = [
    {"label": "rss list 100000", "bibo": "memory_list.bibo", "python": "memory_list.py", "expected": "100000 4999950000 99999"},
    {"label": "rss map 30000", "bibo": "memory_map.bibo", "python": "memory_map.py", "expected": "30000 449985000 29999"},
]

WEB_CASES = [
    {"label": "web json GET", "path": "/api/greet?name=Ada", "kind": "json", "expected_message": "Hello, Ada!"},
    {"label": "web html GET", "path": "/?name=Ada", "kind": "html", "expected_html": "<h1>Hello, Ada!</h1>"},
]

TEMPLATE_CASES = [
    {"label": "template inline 300", "bibo": "template_inline.bibo", "python": "template_inline.py", "expected": "813 243900"},
    {"label": "template file 300", "bibo": "template_file.bibo", "python": "template_file.py", "expected": "906 271800"},
]

SQLITE_CASES = [
    {"label": "sqlite page reads 200", "bibo": "sqlite_bench.bibo", "python": "sqlite_bench.py", "expected": "2000 1999000 10000 item0 49 2000"},
]


def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[index]


def summary(times: list[float], digits: int = 6) -> dict:
    median = statistics.median(times)
    mad = statistics.median(abs(value - median) for value in times)
    return {
        "best": round(min(times), digits),
        "median": round(median, digits),
        "mad": round(mad, digits),
        "p95": round(p95(times), digits),
        "max": round(max(times), digits),
        "times": [round(value, digits) for value in times],
    }


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def bibo_command(script_name: str, extra: list[str] | None = None) -> list[str]:
    return [sys.executable, "-S", str(LAUNCHER), str(HERE / script_name), *(extra or [])]


def python_command(script_name: str, extra: list[str] | None = None) -> list[str]:
    return [sys.executable, str(HERE / script_name), *(extra or [])]


def run_process_once(command: list[str], expected: str) -> tuple[float, str]:
    started = time.perf_counter()
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    elapsed = time.perf_counter() - started
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{result.stderr}")
    output = result.stdout.strip()
    if output != expected:
        raise RuntimeError(f"Unexpected output from {' '.join(command)}: {output!r}, expected {expected!r}")
    return elapsed, output


def measure_template_like(command: list[str], expected: str, repeats: int, warmups: int) -> dict:
    for _ in range(warmups):
        run_process_once(command, expected)
    times = []
    for _ in range(repeats):
        elapsed, _output = run_process_once(command, expected)
        times.append(elapsed)
    metrics = summary(times)
    metrics["repeats"] = repeats
    metrics["warmups"] = warmups
    return metrics


def measure_memory_once(script_name: str, kind: str, expected: str) -> dict:
    command = [
        sys.executable,
        str(HERE / "measure_memory.py"),
        str(HERE / script_name),
        "--kind",
        kind,
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise RuntimeError(f"Memory command failed: {' '.join(command)}\n{result.stdout}\n{result.stderr}")
    try:
        payload = json.loads(result.stdout.strip())
    except ValueError:
        raise RuntimeError(f"Memory helper returned invalid JSON: {result.stdout!r}") from None
    if payload.get("error"):
        raise RuntimeError(f"Memory helper error: {payload['error']}")
    if payload.get("output") != expected:
        raise RuntimeError(f"Unexpected memory benchmark output: {payload.get('output')!r}, expected {expected!r}")
    return payload


def measure_memory_case(case: dict, repeats: int) -> dict:
    runs = {"bibo": [], "cpython": []}
    for _ in range(repeats):
        runs["bibo"].append(measure_memory_once(case["bibo"], "bibo", case["expected"]))
        runs["cpython"].append(measure_memory_once(case["python"], "python", case["expected"]))
    bibo_rss = [run["peak_rss_kb"] for run in runs["bibo"]]
    python_rss = [run["peak_rss_kb"] for run in runs["cpython"]]
    bibo_seconds = [run["seconds"] for run in runs["bibo"]]
    python_seconds = [run["seconds"] for run in runs["cpython"]]

    def memory_run(rss_values: list[int], seconds: list[float], raw: list[dict]) -> dict:
        median = statistics.median(rss_values)
        return {
            "peak_rss_kb": round(median, 1),
            "peak_rss_mb": round(median / 1024.0, 3),
            "mad_rss_mb": round(statistics.median(abs(value - median) for value in rss_values) / 1024.0, 3),
            "seconds_median": round(statistics.median(seconds), 6),
            "runs": [
                {"peak_rss_mb": item["peak_rss_mb"], "seconds": item["seconds"]} for item in raw
            ],
        }

    bibo = memory_run(bibo_rss, bibo_seconds, runs["bibo"])
    cpython = memory_run(python_rss, python_seconds, runs["cpython"])
    return {
        "label": case["label"],
        "bibo_file": case["bibo"],
        "python_file": case["python"],
        "expected_output": case["expected"],
        "bibo": bibo,
        "cpython": cpython,
        "ratio_rss": round(bibo["peak_rss_kb"] / cpython["peak_rss_kb"], 3),
        "ratio_seconds": round(bibo["seconds_median"] / cpython["seconds_median"], 3),
    }


def web_client_request(port: int, path: str) -> tuple[float, int, bytes]:
    started = time.perf_counter()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path, headers={"Connection": "close"})
        response = connection.getresponse()
        body = response.read()
        status = response.status
    finally:
        connection.close()
    return (time.perf_counter() - started) * 1000.0, status, body


def validate_web_response(case: dict, status: int, body: bytes) -> None:
    if status != 200:
        raise RuntimeError(f"Unexpected HTTP status {status} for {case['path']}")
    if case["kind"] == "json":
        data = json.loads(body.decode("utf-8"))
        if data.get("message") != case["expected_message"]:
            raise RuntimeError(f"Unexpected JSON response for {case['path']}: {data!r}")
    else:
        text = body.decode("utf-8", errors="replace")
        if case["expected_html"] not in text:
            raise RuntimeError(f"Unexpected HTML response for {case['path']}: {text[:200]!r}")


def start_web_server(command: list[str], port: int) -> subprocess.Popen:
    process = subprocess.Popen(
        command,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.time() + 15
    last_error = ""
    while time.time() < deadline:
        if process.poll() is not None:
            out, err = process.communicate()
            raise RuntimeError(
                f"Web server exited with code {process.returncode}: stdout={out!r} stderr={err!r}"
            )
        try:
            probe = socket.create_connection(("127.0.0.1", port), timeout=0.5)
            probe.close()
            # A TCP connection proves the listener exists; send one HTTP request
            # to make sure the handler loop is ready for measurement.
            _elapsed, status, body = web_client_request(port, "/api/greet?name=ready")
            if status == 200 and b"Hello, ready!" in body:
                return process
        except Exception as error:  # server still starting
            last_error = f"{type(error).__name__}: {error}"
            time.sleep(0.05)
    process.terminate()
    try:
        out, err = process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        out, err = process.communicate()
    raise RuntimeError(
        f"Web server did not start on port {port}: {last_error}; stdout={out!r} stderr={err!r}"
    )


def stop_web_server(process: subprocess.Popen) -> None:
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)
    try:
        process.communicate(timeout=5)
    except Exception:
        pass


def python_web_command(port: int) -> list[str]:
    script = ROOT / "docs" / "comparisons" / "python" / "hello_web.py"
    if sys.platform == "darwin":
        # Python's HTTPServer calls socket.getfqdn("127.0.0.1") while binding,
        # which can hang on macOS runners; keep the baseline identical otherwise.
        wrapper = (
            "import runpy, socket, sys; "
            "socket.getfqdn = lambda *a, **k: '127.0.0.1'; "
            "script, port = sys.argv[1], sys.argv[2]; "
            "sys.argv = [script, port]; "
            "runpy.run_path(script, run_name='__main__')"
        )
        return [sys.executable, "-c", wrapper, str(script), str(port)]
    return [sys.executable, str(script), str(port)]


def measure_web_case(case: dict, requests: int, warmups: int) -> dict:
    servers = {
        "bibo": [sys.executable, "-S", str(LAUNCHER), str(ROOT / "docs" / "comparisons" / "bibo" / "hello_web.bibo")],
        "cpython": None,
    }
    results: dict[str, dict] = {}
    for name in ("bibo", "cpython"):
        port = free_port()
        command = servers[name] if name == "bibo" else python_web_command(port)
        if name == "bibo":
            command = [*command, str(port)]
        process = None
        try:
            process = start_web_server(command, port)
            for _ in range(warmups):
                _elapsed, status, body = web_client_request(port, case["path"])
                validate_web_response(case, status, body)
            latencies = []
            for _ in range(requests):
                elapsed_ms, status, body = web_client_request(port, case["path"])
                validate_web_response(case, status, body)
                latencies.append(elapsed_ms)
        finally:
            if process is not None:
                stop_web_server(process)
        total_seconds = sum(latencies) / 1000.0
        metrics = summary(latencies, digits=3)
        metrics.update(
            {
                "requests": requests,
                "warmups": warmups,
                "total_seconds": round(total_seconds, 4),
                "throughput_rps": round(requests / total_seconds, 2) if total_seconds > 0 else 0.0,
                "median_ms": metrics["median"],
                "mad_ms": metrics["mad"],
                "p95_ms": metrics["p95"],
                "max_ms": metrics["max"],
            }
        )
        results[name] = metrics
    return {
        "label": case["label"],
        "path": case["path"],
        "requests": requests,
        "warmups": warmups,
        "bibo": results["bibo"],
        "cpython": results["cpython"],
        "ratio_throughput": round(
            results["bibo"]["throughput_rps"] / results["cpython"]["throughput_rps"], 3
        ),
        "ratio_median_ms": round(
            results["bibo"]["median_ms"] / results["cpython"]["median_ms"], 3
        ),
        "ratio_p95_ms": round(results["bibo"]["p95_ms"] / results["cpython"]["p95_ms"], 3),
    }


def print_case_line(group: str, case: dict) -> None:
    if group == "memory":
        print(
            f"  {case['label']:<24} Bibo {case['bibo']['peak_rss_mb']:>6.1f} MB"
            f"  Python {case['cpython']['peak_rss_mb']:>6.1f} MB"
            f"  RSS {case['ratio_rss']:>5.2f}x"
            f"  time {case['ratio_seconds']:>5.2f}x"
        )
    elif group == "web":
        print(
            f"  {case['label']:<24} Bibo {case['bibo']['throughput_rps']:>7.1f} req/s"
            f"  p95 {case['bibo']['p95_ms']:>6.2f} ms"
            f"  Python {case['cpython']['throughput_rps']:>7.1f} req/s"
            f"  p95 {case['cpython']['p95_ms']:>6.2f} ms"
            f"  thr {case['ratio_throughput']:>5.2f}x"
        )
    else:
        print(
            f"  {case['label']:<24} Bibo median {case['bibo']['median']:>8.4f}s"
            f"  Python {case['cpython']['median']:>8.4f}s"
            f"  ratio {case['ratio_median']:>6.2f}x"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Bibo runtime benchmarks (memory, web, templates, SQLite).")
    parser.add_argument("--repeats", type=int, default=3, help="measured runs per case (default: 3)")
    parser.add_argument("--warmups", type=int, default=1, help="warm-up runs per case (default: 1)")
    parser.add_argument("--web-requests", type=int, default=200, help="measured HTTP requests per web case (default: 200)")
    parser.add_argument("--web-warmups", type=int, default=20, help="warm-up HTTP requests per web case (default: 20)")
    parser.add_argument("--groups", default="memory,web,template,sqlite", help="comma-separated benchmark groups")
    parser.add_argument("--json", dest="json_path", default="", help="write the results to this JSON file")
    args = parser.parse_args(argv)
    if args.repeats < 1 or args.warmups < 0 or args.web_requests < 1 or args.web_warmups < 0:
        parser.error("repeats and web-requests must be at least 1; warmups cannot be negative")
    groups = [group.strip().lower() for group in args.groups.split(",") if group.strip()]
    valid_groups = {"memory", "web", "template", "sqlite"}
    unknown = [group for group in groups if group not in valid_groups]
    if unknown:
        parser.error(f"unknown benchmark group(s): {', '.join(unknown)}")
    groups = [group for group in ("memory", "web", "template", "sqlite") if group in groups]

    payload: dict = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "platform_key": f"{platform.system()}-{platform.machine()}",
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "backend": "python",
        "repeats": args.repeats,
        "warmups": args.warmups,
        "web_requests": args.web_requests,
        "web_warmups": args.web_warmups,
    }
    print(f"Runtime benchmarks | Python {platform.python_version()} | {payload['platform_key']}")
    print(f"Repeats: {args.repeats}, warm-ups: {args.warmups}, web requests: {args.web_requests}\n")

    for group in groups:
        print(f"[{group}]")
        cases_out = []
        if group == "memory":
            for case in MEMORY_CASES:
                result = measure_memory_case(case, args.repeats)
                cases_out.append(result)
                print_case_line("memory", result)
        elif group == "web":
            for case in WEB_CASES:
                result = measure_web_case(case, args.web_requests, args.web_warmups)
                cases_out.append(result)
                print_case_line("web", result)
        elif group == "template":
            for case in TEMPLATE_CASES:
                bibo = measure_template_like(bibo_command(case["bibo"]), case["expected"], args.repeats, args.warmups)
                cpython = measure_template_like(python_command(case["python"]), case["expected"], args.repeats, args.warmups)
                result = {
                    "label": case["label"],
                    "bibo_file": case["bibo"],
                    "python_file": case["python"],
                    "expected_output": case["expected"],
                    "bibo": bibo,
                    "cpython": cpython,
                    "ratio_median": round(bibo["median"] / cpython["median"], 3),
                }
                cases_out.append(result)
                print_case_line("template", result)
        elif group == "sqlite":
            for case in SQLITE_CASES:
                bibo = measure_template_like(bibo_command(case["bibo"]), case["expected"], args.repeats, args.warmups)
                cpython = measure_template_like(python_command(case["python"]), case["expected"], args.repeats, args.warmups)
                result = {
                    "label": case["label"],
                    "bibo_file": case["bibo"],
                    "python_file": case["python"],
                    "expected_output": case["expected"],
                    "bibo": bibo,
                    "cpython": cpython,
                    "ratio_median": round(bibo["median"] / cpython["median"], 3),
                }
                cases_out.append(result)
                print_case_line("sqlite", result)
        payload[group] = cases_out
        print()

    if args.json_path:
        target = Path(args.json_path)
        if not target.is_absolute():
            target = ROOT / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Results written to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
