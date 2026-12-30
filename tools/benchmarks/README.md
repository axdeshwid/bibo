# Bibo benchmarks

Small programs run in both Bibo and CPython to compare speed. Bibo has two
engines: the fast Python backend (the default) and the reference stack VM
(`--vm`). The harness can measure either one.

## How to run

From the project root:

```bash
python tools/benchmarks/run_benchmarks.py --repeats 9 --warmups 2 --json tools/benchmarks/results/v1.0.0-python.json
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1 --json tools/benchmarks/results/v1.0.0-vm.json
python tools/benchmarks/run_benchmarks.py --filter fib --repeats 7
python tools/profile_bibo.py tools/benchmarks/loop.bibo
python tools/profile_bibo.py tools/benchmarks/fib.bibo --backend vm
python tools/benchmarks/compare_results.py baseline.json candidate.json
python tools/benchmarks/compare_results.py baseline.json candidate.json --max-regression 1.25 --json
```

`compare_results.py` compares two `run_benchmarks.py` or
`run_runtime_benchmarks.py` JSON files, prints every metric with its change and
fails (exit 1) only when a metric exceeds the baseline by more than the factor
and its absolute noise floor. The performance work and current slice results
are tracked in [`../../docs/performance-plan.md`](../../docs/performance-plan.md).

Each program runs in a fresh process. Every time includes process startup, so
the numbers show what a user waits for when running a script. The runner does
warm-up runs, reports the best time, median and MAD (median absolute
deviation, a robust spread measure), checks that the program prints the
expected output, and can save a JSON file.

Since v1.0.0 the regular benchmark rows run Bibo through
`python -S bibo/launcher.py` (the same entry point as `bibo.cmd`; it skips
the `site` module and Python's `runpy` import). The `startup (python -m)` row
is kept for comparison: it runs `python -m bibo` and shows the extra startup
cost of `runpy`. CPython runs the matching `.py` program directly with
`python`.

The saved results in `results/` are:

- `v0.6.0.json`: baseline from the start of the v0.7.0 work (reference VM,
  3 measured runs, 1 warm-up, 8 programs).
- `v0.7.0-python.json` and `v0.7.0-vm.json`: v0.7.0 fast backend and VM.
- `v0.10.0-baseline-python.json` and `v0.10.0-baseline-vm.json`: the first
  measurements of the v0.10.0 work before the optimization rounds.
- `v0.10.0-python.json` and `v0.10.0-vm.json`: v0.10.0 fast backend and VM,
  still measured through `python -m bibo` (left for history).
- `v1.0.0-python.json` and `v1.0.0-vm.json`: current v1.0.0 results with the
  launcher protocol, 9 measured runs and 2 warm-ups (fast backend) or 5 runs
  and 1 warm-up (VM).
- `v2.0.0-runtime-windows.json`: runtime benchmark baseline from Windows for
  memory, web, templates and SQLite.
- `v2.0.0-runtime-linux.json`: the same runtime benchmark baseline from Ubuntu
  CI (when present), used by the same-platform performance gate.
- `perf-2026-12-28-baseline-python.json`, `perf-2026-12-28-baseline-vm.json`,
  `perf-2026-12-28-baseline-runtime-windows.json`: pre-optimization baseline
  captured for the v2.10.0 performance program (see
  [`../../docs/performance-plan.md`](../../docs/performance-plan.md)).
- `perf-2026-12-28-python.json`, `perf-2026-12-28-vm.json`,
  `perf-2026-12-28-runtime-windows.json`: candidate results after the S1-S4
  performance slices on the same machine. The host was loaded during some runs;
  compare Bibo/CPython ratios from the same file.

## Results (v1.0.0, Windows, Python 3.11.6)

Best wall-clock time in seconds, process startup included. Fast backend rows
use the `bibo` launcher; the last row keeps `python -m bibo` for reference.

| Benchmark | v0.6.0 VM | current VM | current fast | CPython 3.11 | Fast vs CPython |
|---|---|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.644 | 1.205 | 0.086 | 0.077 | 1.1x slower |
| `while` loop, 200,000 iterations | 1.092 | 0.892 | 0.074 | 0.088 | 0.8x (faster) |
| `while` loop in a function, 200,000 iterations | 1.391 | 0.936 | 0.075 | 0.074 | 1.0x (about equal) |
| `for` over `range(200000)` | 1.244 | 0.827 | 0.065 | 0.076 | 0.9x (faster) |
| 100,000 closure calls | 3.831 | 2.869 | 0.081 | 0.080 | 1.0x (about equal) |
| Building an 8,000-character string, 4,000 steps | 0.243 | 0.157 | 0.058 | 0.058 | 1.0x (about equal) |
| Map fill and lookup, 50,000 keys | 1.886 | 1.180 | 0.103 | 0.102 | 1.0x (about equal) |
| Empty program (startup, launcher) | 0.187 | 0.139 | 0.055 | 0.057 | 1.0x (about equal) |
| Empty program (startup, `python -m bibo`) | 0.187 | 0.158 | 0.094 | 0.057 | 1.6x slower |

Median and MAD for the fast backend, from `v1.0.0-python.json`:

| Benchmark | Median | MAD |
|---|---|---|
| `fib(25)` | 0.089 | 0.003 |
| `while` loop, 200,000 | 0.075 | 0.001 |
| `while` loop in a function | 0.080 | 0.004 |
| `for` over `range(200000)` | 0.070 | 0.001 |
| 100,000 closure calls | 0.081 | 0.001 |
| String build 4,000 | 0.059 | 0.001 |
| Map ops 50,000 | 0.106 | 0.003 |
| Startup (launcher) | 0.058 | 0.002 |
| Startup (`python -m bibo`) | 0.098 | 0.002 |

The v1.0 speed targets are met under the launcher protocol: every compute
benchmark is at most 1.1x of CPython (target 1.5x) and launcher startup is
0.96x (target 1.3x). The `python -m bibo` fallback stays at 1.6x for startup
because Python's `runpy` loads `importlib.util`, `contextlib` and friends
before Bibo starts.

Compared with v0.6.0, the fast backend is 19.1x faster on `fib(25)`, 14.8x on
the global loop, 18.5x on the local loop, 19.1x on the `for`/`range` loop,
47.3x on closures, 4.2x on string building, 18.3x on map operations and 3.4x
at launcher startup. Against the first v0.10.0 measurements
(`v0.10.0-baseline-python.json`), `fib(25)` went from 0.242 s to 0.086 s, the
global loop from 0.209 s to 0.074 s, the local loop from 0.186 s to 0.075 s,
the `for`/`range` loop from 0.155 s to 0.065 s, closures from 0.330 s to
0.081 s, string building from 0.136 s to 0.058 s, map operations from 0.328 s
to 0.103 s and launcher startup from 0.125 s to 0.055 s.

The reference VM numbers in `v1.0.0-vm.json` are consistent with v0.10.0
(fib 1.205 s, closures 2.869 s, map operations 1.180 s, startup 0.139 s); the
VM is kept as the readable semantic reference, not as the fast engine.

### Earlier releases (`fib` and loop only)

| Version | `fib(25)` | loop 200,000 | How it ran |
|---|---|---|---|
| v0.2.0 | 3.125 s | 1.660 s | Tree-walking interpreter |
| v0.3.0 | 3.796 s | 2.012 s | Tree-walking interpreter with lists and `for` |
| v0.4.0 | 1.405 s | 0.768 s | Bytecode compiler and stack VM |
| v0.5.0 | 1.431 s | 0.758 s | Same compiler and VM, plus modules and a standard library |
| v0.6.0 | 1.644 s | 1.092 s | Reference VM; new language features, same fused instructions |
| v0.7.0 VM | 1.259 s | 0.942 s | Reference VM with compare-jump fusion and inlined integer paths |
| v0.7.0 fast | 0.217 s | 0.189 s | AST compiled to Python source, run by CPython |
| v0.10.0 fast | 0.119 s | 0.102 s | Typed locals, int twins, typed lists/maps, inline fast paths |
| v1.0.0 fast | 0.086 s | 0.074 s | Launcher, shared twin depth guard, leaf factory calls (launcher protocol) |

v0.8.0 to v0.12.0 added web features, language features and templates
without changing the compiler or the engines' core speed. The comparison hub at
[`../../docs/comparisons.md`](../../docs/comparisons.md) shows the speed tables next to ease
comparisons.

## The programs

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a top-level `while` loop, prints `20000100000`.
- `loop_local.bibo` / `loop_local.py`: the same sum inside a function (local variables).
- `for_range.bibo` / `for_range.py`: sums 1..200000 with `for i in range(...)`.
- `closures.bibo` / `closures.py`: calls a closure 100,000 times.
- `string_build.bibo` / `string_build.py`: builds an 8,000-character string in 4,000 steps.
- `map_ops.bibo` / `map_ops.py`: fills a 50,000-key map and looks every key up again.
- `startup_empty.bibo` / `startup_empty.py`: does no work; measures startup only.

## Runtime benchmarks (memory, web, templates, SQLite)

`run_runtime_benchmarks.py` covers the runtime areas that the compute programs
do not: peak memory, the local HTTP server, template rendering and SQLite.

```bash
python tools/benchmarks/run_runtime_benchmarks.py --repeats 3 --warmups 1 \
    --json tools/benchmarks/results/runtime-ci.json
python tools/benchmarks/check_regression.py \
    tools/benchmarks/results/runtime-ci.json \
    --json-out tools/benchmarks/results/runtime-gate.json
```

Each group can also be selected with `--groups memory,web,template,sqlite`:

- **Memory (`memory`)**: `memory_list.bibo` / `.py` build a 100,000-item list
  and sum it; `memory_map.bibo` / `.py` fill and read a 30,000-key map. A fresh
  `measure_memory.py` process reports peak RSS with the Windows process API or
  POSIX `resource.getrusage`, and the runner stores the median of 3 runs in MB
  with the Bibo/Python ratio.
- **Web (`web`)**: the Bibo comparison server
  (`docs/comparisons/bibo/hello_web.bibo`) and the Python standard-library
  baseline (`docs/comparisons/python/hello_web.py`) are started on localhost
  and measured with the same `http.client` loop: 20 warm-up and 200 measured
  requests for `GET /api/greet?name=Ada` (JSON) and `GET /?name=Ada` (HTML).
  Reports requests/second, median, MAD and p95 latency in milliseconds, plus
  Bibo/Python ratios.
- **Templates (`template`)**: 300 renders of an inline template and of a file
  template with `extends`, a loop, a condition and an `upper` filter, compared
  with direct Python HTML building. Each render runs in a fresh process, so
  values include startup and are best/median/MAD/p95 times in seconds.
- **SQLite (`sqlite`)**: one explicit transaction with 2,000 inserts and 200
  paged reads of 50 rows (10,000 row maps) in an in-memory database, compared
  with direct `sqlite3` doing the same work. Reports best/median/MAD/p95.

Local Windows result (`v2.0.0-runtime-windows.json`, Python 3.11.6):

| Case | Bibo | Python 3.11 | Ratio |
|---|---:|---:|---:|
| RSS list 100,000 | 22.1 MB | 20.0 MB | 1.11x |
| RSS map 30,000 | 21.2 MB | 18.7 MB | 1.13x |
| Web JSON GET | 73.9 req/s, p95 16.3 ms | 78.7 req/s, p95 16.1 ms | 0.94x throughput |
| Web HTML GET | 76.6 req/s, p95 16.2 ms | 80.7 req/s, p95 16.2 ms | 0.95x throughput |
| Template inline, 300 renders | 0.748 s | 0.088 s | 8.5x |
| Template file, 300 renders | 1.589 s | 0.090 s | 17.6x |
| SQLite 2,000 inserts + 200 pages | 0.176 s | 0.094 s | 1.9x |

Ubuntu CI result (`v2.0.0-runtime-linux.json`, Python 3.13.18, `Linux-x86_64`):

| Case | Bibo | Python 3.13 | Ratio |
|---|---:|---:|---:|
| RSS list 100,000 | 22.3 MB | 22.3 MB | 1.00x |
| RSS map 30,000 | 22.3 MB | 22.3 MB | 1.00x |
| Web JSON GET | 1493 req/s, p95 0.70 ms | 2644 req/s, p95 0.64 ms | 0.57x throughput |
| Web HTML GET | 1849 req/s, p95 0.57 ms | 2992 req/s, p95 0.52 ms | 0.62x throughput |
| Template inline, 300 renders | 0.553 s | 0.026 s | 21.4x |
| Template file, 300 renders | 0.606 s | 0.027 s | 22.1x |
| SQLite 2,000 inserts + 200 pages | 0.083 s | 0.028 s | 3.0x |

### Noise-robust performance gate

`check_regression.py` reads `performance_gate.json` and two layers of limits:

1. **Static thresholds** catch catastrophic problems on any machine: memory
   peak or Bibo/Python RSS ratio, web throughput floor and p95 cap plus
   relative throughput/p95 limits, template/SQLite median caps and
   Bibo/Python ratios.
2. **Same-platform baseline tolerance**: when `v2.0.0-runtime-*.json` matches
   the current `platform_key` (for example `Linux-x86_64`), a metric fails only
   when it is worse than the baseline by every tolerance at once: more than 2x
   the baseline, more than 8 baseline MADs away, and more than the absolute
   noise floor (0.05 s for time, 4 MB for RSS, 10 ms for latency, or a 20%
   throughput drop). Shared-runner noise therefore does not fail the build,
   while a real regression does. If no baseline exists for the platform, the
   static checks still run and the result is reported.

CI runs the benchmarks and the gate in the `Runtime benchmarks and performance
gate` job, writes `runtime-ci.json` and `runtime-gate.json`, and stores both as
a GitHub Actions artifact (`runtime-benchmarks-<run number>`, 14 days). To add
a baseline for a new platform, run the two commands above on that platform and
commit the result as `tools/benchmarks/results/v2.0.0-runtime-<platform>.json`.
`tests/test_runtime_benchmarks.py` checks the gate logic with synthetic
results: within-noise variation passes, real regressions fail, and baseline
selection uses the newest same-platform file.

## How the fast backend runs them

The fast backend (`bibo/pybackend.py`) compiles the AST to Python source and
runs it in CPython without leaving the process. Its main techniques:

- Bibo functions are plain Python functions with name/arity attributes, so
  generated calls go directly to them. Top-level variables that no function
  reads become Python locals.
- A static type analysis finds locals that always hold an `int`, a `str`, a
  `list`, a `dict` or a fixed-size int list. Their arithmetic, comparisons,
  string concatenation and constant list/map indexes use plain Python fast
  paths with helpers only on fallback.
- Self-recursive and loop functions get a pure-integer twin. Calls in the same
  statement share one recursion-depth check (for example
  `fib(n - 1) + fib(n - 2)`), and the depth error reports the exact failing
  call site and trace of the VM.
- A factory function whose returns are all the same local leaf function can be
  followed at top level: calls such as `next_value()` from `make_counter()`
  skip the generic type, arity and depth boilerplate. Wrong argument counts,
  reassignment and factories that return other functions still use the normal
  path and keep Bibo's messages.
- `bibo/launcher.py` runs the CLI with `python -S`, without Python's `site`
  or `runpy` startup work. `bibo.cmd` and the installer use the same launcher.
- The shared runtime helpers in `bibo/runtime.py` keep Bibo's errors, and the
  generator keeps a source map for every line so errors match the VM exactly.

The reference VM in `bibo/vm.py` stays as the oracle; the test suite runs both
engines on every feature, error case, random expression and finally flow.
