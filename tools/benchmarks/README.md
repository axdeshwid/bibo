# Bibo benchmarks

The runner compares Bibo programs (`.bibo`) with equivalent Python programs (`.py`).
The default Bibo engine generates Python code for CPython. Bibo VM (`--vm`)
executes Bibo bytecode. Both engines accept the same Bibo source.

## How to run

From the project root:

```bash
python tools/benchmarks/run_benchmarks.py --repeats 5 --warmups 1 --json current-python.json
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1 --json current-vm.json
python tools/benchmarks/bench_libraries.py --json libraries.json
python tools/benchmarks/bench_libraries.py --checkout ../bibo-2.11.0 --json old-libraries.json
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
- `v1.0.0-python.json` and `v1.0.0-vm.json`: historical v1.0.0 results with the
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

## Results · v2.12.1

Windows x64, Python 3.11.6, 2 January 2027. Three checkouts ran identical scripts in fresh processes. The six possible orders ran three times each after two warm-ups. All outputs checked. Medians in milliseconds include startup.

| Program | 2.11.0 (ms) | 2.12.0 (ms) | 2.12.1 (ms) | Δ / 2.12.0 |
|---|---:|---:|---:|---:|
| fib(25) | 94.530 | 95.300 | 90.115 | -5.44% |
| loop 200000 | 83.662 | 86.374 | 73.163 | -15.30% |
| loop local 200000 | 90.112 | 93.213 | 79.008 | -15.24% |
| for range 200000 | 70.749 | 72.368 | 68.225 | -5.72% |
| closures 100000 | 88.921 | 89.374 | 81.558 | -8.75% |
| string build 4000 | 61.204 | 65.777 | 61.288 | -6.83% |
| map ops 50000 | 111.652 | 116.955 | 116.561 | -0.34% |
| startup | 57.697 | 60.492 | 56.475 | -6.64% |

All eight medians fell against 2.12.0. Compared with 2.11.0, map operations took 4.40% longer and string building took 0.14% longer. Small differences can reflect process variability. The independent five-run series below, in seconds with one warm-up, showed mixed results including slower global loops (+6.7%), closures (+18.0%) and VM loops (+15.7% and +4.3%).

A [12-run alternating VM check](https://github.com/axdeshwid/bibo/blob/v2.12.1/tools/benchmarks/results/v2.12.1-vm-paired.json) after two warm-ups showed shorter startup (112.07 to 60.94 ms) and shorter loops (928.87 to 865.44 ms and 933.61 to 895.37 ms).

Bibo columns use the default engine. Bibo VM columns use the virtual machine. Both run `.bibo` files. The Python column measures equivalent `.py` files run with CPython.

| Program | Bibo v2.12.0 | Bibo v2.12.1 | Bibo VM v2.12.0 | Bibo VM v2.12.1 | Python 3.11 |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0.100 | 0.097 | 0.471 | 0.387 | 0.077 |
| loop 200000 | 0.079 | 0.085 | 0.975 | 1.127 | 0.102 |
| loop local 200000 | 0.078 | 0.069 | 1.083 | 1.130 | 0.077 |
| for range 200000 | 0.071 | 0.068 | 0.754 | 0.643 | 0.080 |
| closures 100000 | 0.085 | 0.100 | 0.477 | 0.411 | 0.103 |
| string build 4000 | 0.063 | 0.061 | 0.151 | 0.076 | 0.064 |
| map ops 50000 | 0.115 | 0.107 | 1.063 | 0.977 | 0.116 |
| startup | 0.063 | 0.061 | 0.141 | 0.067 | 0.064 |
| startup (python -m) | 0.102 | 0.097 | 0.202 | 0.098 | 0.068 |

Library operations on Bibo’s default engine, one warm-up and seven measured runs. No network for local dispatch. GUI and matrix times rose by 7.1% and 1.8% in this series.

| Operation | 2.12.0 (ms) | 2.12.1 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 32.878 | 35.215 |
| `game.mat4_multiply` · 500 products | 8.953 | 9.113 |
| `web.handle` · 100 calls, 20 routes | 14.790 | 8.857 |
| `text.split` · 4,000 separators | 0.344 | 0.186 |

[Raw measurements](https://github.com/axdeshwid/bibo/tree/v2.12.1/tools/benchmarks/results) · [Test report](https://axdeshwid.github.io/bibo/comparisons.html#launch)

Run `python tools/benchmarks/compare_launch.py ../v211 ../v212 ../v2121 --json paired.json` with clean copies of the three tags. For the import breakdown, run `python -X importtime -S bibo/launcher.py tools/benchmarks/startup_empty.bibo` in each tree. The `no-future` control removes only `from __future__ import annotations` from the 2.12.0 bindings module. The profile uses two warm-ups and 21 rotating measurements. Self times exclude nested imports. Profile overhead means that the separate uninstrumented launch comparison above is the primary result.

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

## Iteration and sorting

Use the same `bench_core.py` from the development tree for both checkouts.
The selected directory must contain the Bibo package. Run the comparisons in
both orders on an idle machine. Each script checks its expected sum and each
sort verifies the full output and the original input.

```sh
python tools/benchmarks/bench_core.py --checkout ../bibo-211 --json baseline.json
python tools/benchmarks/bench_core.py --json candidate.json
```

See [the first measurements](../../docs/core-212.md) for scope and limitations.

## Scaling and repeatability

Run `python tools/benchmarks/bench_scale.py --json scale.json` to validate 1k, 10k
and 100k items with independent traced allocation and process memory measurements.
Use `bench_hot_paths.py` for repeated embedded calls and `run_runtime_benchmarks.py`
for new processes. The v2.12 source plan cache is cleared before timing scripts
in `bench_core.py`. [Protocol and results](../../docs/core-212.md).
