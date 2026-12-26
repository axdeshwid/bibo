"""Profile a Bibo program: phase timings and the slowest Python functions.

Usage (from the project root):

    python tools/profile_bibo.py tools/benchmarks/loop.bibo
    python tools/profile_bibo.py tools/benchmarks/fib.bibo --backend vm --top 20
    python tools/profile_bibo.py tools/benchmarks/loop.bibo --no-cprofile

The phase table shows how long lexing, parsing, compiling and running take
(inside this process, so Python startup is not included). The cProfile table
shows which Python functions spend the time. Absolute times under cProfile
are higher than normal runs; use the phase table for real numbers and the
profile for finding hot spots.
"""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo.lexer import Lexer  # noqa: E402
from bibo.parser import Parser  # noqa: E402


def run_once(path: Path, backend: str = "python") -> tuple[str, list[tuple[str, float]]]:
    source = path.read_text(encoding="utf-8-sig")
    phases: list[tuple[str, float]] = []

    start = time.perf_counter()
    tokens = Lexer(source).tokenize()
    phases.append(("lex", time.perf_counter() - start))

    start = time.perf_counter()
    program = Parser(tokens).parse()
    phases.append(("parse", time.perf_counter() - start))

    stdout = io.StringIO()
    if backend == "vm":
        from bibo.compiler import compile_program
        from bibo.vm import VM

        start = time.perf_counter()
        code = compile_program(program)
        phases.append(("compile", time.perf_counter() - start))
        start = time.perf_counter()
        VM(stdout=stdout, stdin=io.StringIO(""), base_dir=path.parent).run_code(code, None)
        phases.append(("run", time.perf_counter() - start))
    else:
        from bibo.pybackend import PyBackend, generate_python

        start = time.perf_counter()
        generated = generate_python(program, echo=False)
        phases.append(("codegen", time.perf_counter() - start))
        start = time.perf_counter()
        engine = PyBackend(stdout=stdout, stdin=io.StringIO(""), base_dir=path.parent)
        engine.run_generated(generated, source)
        phases.append(("run", time.perf_counter() - start))
    return stdout.getvalue(), phases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Profile one Bibo program.")
    parser.add_argument("file", help="path to a .bibo file")
    parser.add_argument("--backend", choices=("python", "vm"), default="python")
    parser.add_argument("--top", type=int, default=15, help="number of functions in the cProfile table")
    parser.add_argument("--no-cprofile", action="store_true", help="only print the phase timings")
    args = parser.parse_args(argv)
    path = Path(args.file)
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    output, phases = run_once(path, args.backend)
    total = sum(seconds for _, seconds in phases)
    print(f"File: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    print(f"Backend: {args.backend}")
    print(f"Output: {output.strip()[:120]!r}")
    print("\nPhase timings (inside this process):")
    for name, seconds in phases:
        print(f"  {name:<8}{seconds:>9.4f}s  {seconds / total * 100:5.1f}%")
    print(f"  {'total':<8}{total:>9.4f}s")

    if not args.no_cprofile:
        profiler = cProfile.Profile()
        profiler.enable()
        run_once(path, args.backend)
        profiler.disable()
        print("\nSlowest functions (cProfile, sorted by self time):")
        stats = pstats.Stats(profiler, stream=sys.stdout)
        stats.sort_stats("tottime").print_stats(args.top)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
