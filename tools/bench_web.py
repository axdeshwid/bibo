"""Small HTTP load benchmark for Bibo's production web server.

Starts a temporary Bibo app with the requested number of worker processes,
sends keep-alive GET requests from several client threads and reports
throughput, latency percentiles and errors. Uses only the standard library.

Examples:
    python tools/bench_web.py --quick
    python tools/bench_web.py --workers 4 --requests 1000 --concurrency 20 --json
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SERVER_SCRIPT = """
import web

port = num(args[0])
workers = num(args[1])

fn home(req) {
    return web.text("ok")
}

app = web.app({"GET /": home})
web.serve(app, port, "127.0.0.1", false, {"workers": workers, "access_log": false})
"""


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def percentile(values: "list[float]", percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round((percent / 100.0) * len(ordered) + 0.5)) - 1))
    return ordered[index]


def wait_ready(port: int, process: subprocess.Popen, timeout: float = 25.0) -> None:
    end = time.time() + timeout
    last_error = None
    while time.time() < end:
        if process.poll() is not None:
            raise RuntimeError(f"server exited early with code {process.returncode}")
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            connection.request("GET", "/")
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status == 200:
                return
        except Exception as error:  # noqa: BLE001 - server may still be starting
            last_error = error
            time.sleep(0.05)
    raise RuntimeError(f"server did not become ready on port {port}: {last_error!r}")


def stop_server(process: subprocess.Popen) -> None:
    if process.poll() is None:
        try:
            if os.name == "nt":
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.send_signal(signal.SIGTERM)
        except Exception:  # noqa: BLE001
            pass
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
    elif os.name == "nt":
        # Worker children may still be shutting down after a master exit.
        time.sleep(0.2)


def run_load(port: int, requests: int, concurrency: int) -> dict:
    counts = [requests // concurrency + (1 if index < requests % concurrency else 0) for index in range(concurrency)]
    counts = [count for count in counts if count > 0]
    lock = threading.Lock()
    latencies: "list[float]" = []
    errors = [0]

    def client(count: int) -> None:
        local: "list[float]" = []
        local_errors = 0
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        for _ in range(count):
            started = time.perf_counter()
            try:
                connection.request("GET", "/")
                response = connection.getresponse()
                body = response.read()
                if response.status != 200 or body != b"ok":
                    local_errors += 1
            except Exception:  # noqa: BLE001 - reconnect and count an error
                local_errors += 1
                try:
                    connection.close()
                except Exception:  # noqa: BLE001
                    pass
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            local.append((time.perf_counter() - started) * 1000.0)
        try:
            connection.close()
        except Exception:  # noqa: BLE001
            pass
        with lock:
            latencies.extend(local)
            errors[0] += local_errors

    threads = [threading.Thread(target=client, args=(count,)) for count in counts]
    started = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    elapsed = time.perf_counter() - started
    total = sum(counts)
    return {
        "requests": total,
        "errors": errors[0],
        "wall_seconds": round(elapsed, 4),
        "requests_per_second": round(total / elapsed, 1) if elapsed > 0 else 0.0,
        "latency_ms": {
            "avg": round(statistics.mean(latencies), 3) if latencies else 0.0,
            "p50": round(percentile(latencies, 50), 3),
            "p95": round(percentile(latencies, 95), 3),
            "p99": round(percentile(latencies, 99), 3),
            "max": round(max(latencies), 3) if latencies else 0.0,
        },
    }


def benchmark(requests: int, concurrency: int, workers: int, backend: str = "python") -> dict:
    port = free_port()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "bench_app.bibo"
        script.write_text(SERVER_SCRIPT, encoding="utf-8")
        command = [sys.executable, "-m", "bibo"]
        if backend == "vm":
            command.append("--vm")
        command += [str(script), str(port), str(workers)]
        stdout_path = Path(folder) / "server.out"
        stderr_path = Path(folder) / "server.err"
        with stdout_path.open("w", encoding="utf-8") as stdout_handle, stderr_path.open("w", encoding="utf-8") as stderr_handle:
            process = subprocess.Popen(
                command,
                cwd=str(PROJECT_ROOT),
                stdout=stdout_handle,
                stderr=stderr_handle,
                env=env,
                creationflags=creationflags,
            )
            try:
                wait_ready(port, process)
                result = run_load(port, requests, concurrency)
            finally:
                stop_server(process)
            if process.poll() not in (0, None):
                error_text = stderr_path.read_text(encoding="utf-8", errors="replace")
                result["server_exit_code"] = process.returncode
                result["server_stderr"] = error_text[-500:]
    result.update({"workers": workers, "concurrency": concurrency, "backend": backend})
    return result


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark Bibo's production web server")
    parser.add_argument("--requests", type=int, default=400, help="total requests (default 400)")
    parser.add_argument("--concurrency", type=int, default=8, help="client threads (default 8)")
    parser.add_argument("--workers", type=int, default=2, help="server worker processes (default 2)")
    parser.add_argument("--backend", choices=("python", "vm"), default="python", help="Bibo engine (default python)")
    parser.add_argument("--quick", action="store_true", help="small run: 40 requests, 4 clients, 2 workers")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    args = parser.parse_args(argv)
    requests = 40 if args.quick else args.requests
    concurrency = 4 if args.quick else args.concurrency
    workers = 2 if args.quick else args.workers
    if requests < 1 or concurrency < 1 or workers < 1:
        parser.error("requests, concurrency and workers must be positive")
    result = benchmark(requests, concurrency, workers, args.backend)
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        latency = result["latency_ms"]
        print(f"workers: {result['workers']}  backend: {result['backend']}  clients: {result['concurrency']}")
        print(f"requests: {result['requests']}  errors: {result['errors']}  wall: {result['wall_seconds']} s")
        print(f"throughput: {result['requests_per_second']} req/s")
        print(f"latency ms: avg {latency['avg']}  p50 {latency['p50']}  p95 {latency['p95']}  p99 {latency['p99']}  max {latency['max']}")
    return 0 if result["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
