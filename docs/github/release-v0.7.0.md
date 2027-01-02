# GitHub release: v0.7.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.7.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.3.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.7.0 - faster programs with the new default Bibo engine

---

## What's new

v0.7.0 is a performance release. There are no new language features; every
program from v0.6.0 keeps working. The big change is a second execution
backend that compiles Bibo to Python source and lets CPython run it. It is the
default for programs and `run()`, while the bytecode VM stays as the readable
semantic reference and the `--vm` fallback.

```text
Before:  source -> tokens -> AST -> bytecode -> stack VM in Python
Now:     source -> tokens -> AST -> Python source -> CPython      (default)
                                 -> bytecode -> stack VM          (--vm)
```

`fib(25)` dropped from 1.644 seconds to 0.217 seconds and the
200,000-iteration `while` loop from 1.092 seconds to 0.189 seconds on the same
Windows machine with Python 3.11.6. That is 7.6x and 5.8x faster, and within
2.8x and 2.1x of CPython 3.11 now. Startup dropped from 0.187 seconds to
0.106 seconds.

### Added

- Bibo engine that generates Python code (`bibo/pybackend.py`), the default for running programs
  and `run()`. Bibo functions, locals, loops and closures become CPython
  functions, locals, loops and closures. Plain integer arithmetic and
  comparisons use guarded inline fast paths; exact-arity Bibo function calls
  call the generated Python function directly.
- Shared runtime (`bibo/runtime.py`) for values, operators, built-ins, error
  messages and call helpers used by both engines.
- `bibo --emit-python file.bibo` prints the generated Python source.
- `bibo --vm file.bibo` and `bibo --python file.bibo` choose the engine;
  `run(..., backend="vm")` does the same from Python. The REPL keeps using
  the reference VM.
- Source maps and error translation: the fast backend reports the same
  message, line, column, call trace, module filename and module source as the
  VM, including `NameError`, `UnboundLocalError` and recursion errors.
- `tests/test_v07.py`: parity tests for both engines on every example,
  benchmark, error and module case, evaluation-order tests, echo mode,
  Python-keyword and Unicode identifiers, CLI option tests and 120
  deterministic random expression comparisons. The suite now has 546 tests.
- `tools/profile_bibo.py` supports both backends with phase timings and
  cProfile.

### Changed

- The reference VM is faster too: compare-and-jump fusion, inlined integer
  fast paths, precomputed function arity and no `Frame` allocation for leaf
  functions. `fib(25)` went from 1.644 seconds to 1.259 seconds on the VM.
- Startup paths use lazy imports and plain slot-based AST, token and bytecode
  classes; `pathlib`, `re`, `typing` and `difflib` stay off the default
  startup path.
- `tools/benchmarks/run_benchmarks.py` has seven programs plus a startup check,
  warm-ups, median and MAD, JSON output and `--backend python|vm`. Baseline
  and v0.7.0 results are in `tools/benchmarks/results/`.
- Documentation rewritten for the two engines, new CLI options and measured
  v0.7.0 numbers. Version bumped to 0.7.0; the VS Code extension stays at
  0.3.0 and the Windows installer embeds it.

### Benchmarks

Windows, Python 3.11.6, best wall-clock time in seconds, process startup
included. v0.6.0 baseline: 3 runs; v0.7.0 fast: 9 runs and 2 warm-ups; v0.7.0 VM: 5 runs and 1 warm-up.

| Benchmark | v0.6.0 VM | v0.7.0 VM | v0.7.0 fast | CPython 3.11 |
|---|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.644 s | 1.259 s | 0.217 s | 0.078 s |
| `while` loop, 200,000 iterations | 1.092 s | 0.942 s | 0.189 s | 0.090 s |
| `while` loop in a function, 200,000 | 1.391 s | 0.993 s | 0.171 s | 0.077 s |
| `for` over `range(200000)` | 1.244 s | 0.855 s | 0.139 s | 0.080 s |
| 100,000 closure calls | 3.831 s | 2.834 s | 0.340 s | 0.081 s |
| String build 4,000 steps | 0.243 s | 0.221 s | 0.118 s | 0.060 s |
| Map fill and lookup, 50,000 keys | 1.886 s | 1.632 s | 0.305 s | 0.104 s |
| Empty program (startup) | 0.187 s | 0.176 s | 0.106 s | 0.062 s |

The v0.6.0 numbers were measured with other programs open on the same
machine (CPython was slower too), so the ratios to CPython are the most
useful comparison. Full runs, medians and MAD are in `tools/benchmarks/results/`.

### Upgrading

Run the new `BiboSetup.exe` and install over the existing folder. All Bibo
programs from v0.6.0 keep working. If you find a difference between the fast
backend and the VM, run the program with `--vm` to compare and please open an
issue with the smallest program that shows it.

**Compare:** [v0.6.0...v0.7.0](https://github.com/axdeshwid/bibo/compare/v0.6.0...v0.7.0)
