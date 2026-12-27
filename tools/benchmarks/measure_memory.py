"""Run one benchmark in a fresh process and print its peak RSS as JSON.

This helper is used by tools/benchmarks/run_runtime_benchmarks.py so memory
numbers are measured the same way on Windows, Linux and macOS without any
third-party package. It reports the peak resident set size of this process,
which includes the Python interpreter, Bibo and the benchmark program itself.

Usage:

    python tools/benchmarks/measure_memory.py tools/benchmarks/memory_list.bibo --kind bibo
    python tools/benchmarks/measure_memory.py tools/benchmarks/memory_list.py --kind python
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import runpy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def peak_rss_kb() -> int:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(ProcessMemoryCounters)
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if not psapi.GetProcessMemoryInfo(
            kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
        ):
            raise OSError("GetProcessMemoryInfo failed")
        return int(counters.PeakWorkingSetSize // 1024)

    import resource

    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if sys.platform == "darwin":
        return value // 1024
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure peak RSS and time of one benchmark.")
    parser.add_argument("script", help="benchmark script (.bibo or .py)")
    parser.add_argument("--kind", choices=("bibo", "python"), required=True)
    parser.add_argument("--backend", choices=("python", "vm"), default="python")
    args = parser.parse_args(argv)
    script = Path(args.script)
    if not script.is_absolute():
        script = (ROOT / script).resolve()
    if not script.is_file():
        print(json.dumps({"error": f"benchmark script not found: {script}"}))
        return 2
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    captured = io.StringIO()
    started = time.perf_counter()
    try:
        if args.kind == "bibo":
            from bibo import run

            source = script.read_text(encoding="utf-8")
            run(source, stdout=captured, stdin=io.StringIO(""), base_dir=ROOT, backend=args.backend)
        else:
            with contextlib.redirect_stdout(captured):
                runpy.run_path(str(script), run_name="__main__")
    except Exception as error:  # noqa: BLE001 - report as JSON for the runner
        print(json.dumps({"error": f"{type(error).__name__}: {error}", "output": captured.getvalue()}))
        return 1
    elapsed = time.perf_counter() - started
    rss_kb = peak_rss_kb()
    print(
        json.dumps(
            {
                "kind": args.kind,
                "script": script.name,
                "peak_rss_kb": rss_kb,
                "peak_rss_mb": round(rss_kb / 1024.0, 3),
                "seconds": round(elapsed, 6),
                "output": captured.getvalue().strip(),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
