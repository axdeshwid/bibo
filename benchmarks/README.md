# Bibo benchmarks

Small programs run in both Bibo and CPython to compare speed. Bibo has two
engines: the fast Python backend (the default) and the reference stack VM
(`--vm`). The harness can measure either one.

## How to run

From the project root:

```bash
python benchmarks/run_benchmarks.py --repeats 9 --warmups 2 --json benchmarks/results/v0.10.0-python.json
python benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1 --json benchmarks/results/v0.10.0-vm.json
python benchmarks/run_benchmarks.py --filter fib --repeats 7
python tools/profile_bibo.py benchmarks/loop.bibo
python tools/profile_bibo.py benchmarks/fib.bibo --backend vm
```

Each program runs in a fresh process. Every time includes process startup, so
the numbers show what a user waits for when running a script. The runner does
warm-up runs, reports the best time, median and MAD (median absolute
deviation, a robust spread measure), checks that the program prints the
expected output, and can save a JSON file.

The saved results in `results/` are:

- `v0.6.0.json`: baseline from the start of the v0.7.0 work (reference VM,
  3 measured runs, 1 warm-up, 8 programs).
- `v0.7.0-python.json`: v0.7.0 fast backend, 9 measured runs, 2 warm-ups.
- `v0.7.0-vm.json`: v0.7.0 reference VM, 5 measured runs, 1 warm-up.
- `v0.10.0-baseline-python.json` and `v0.10.0-baseline-vm.json`: the first
  measurements of the v0.10.0 work on the main branch, before any of the
  optimization work below (same run counts).
- `v0.10.0-python.json` and `v0.10.0-vm.json`: current main-branch results
  after the first optimization pass (9 measured runs, 2 warm-ups for the fast
  backend; 5 runs, 1 warm-up for the VM).

## Results (current main branch, v0.10.0 development)

v0.10.0 speed work is still in progress. These numbers are from the current
main branch (still version 0.9.0 until the next release), Windows, Python
3.11.6, best wall-clock time in seconds, process startup included:

| Benchmark | v0.6.0 VM | current VM | current fast | CPython 3.11 | Fast vs CPython |
|---|---|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.644 | 1.180 | 0.175 | 0.074 | 2.4x slower |
| `while` loop, 200,000 iterations | 1.092 | 0.870 | 0.119 | 0.086 | 1.4x slower |
| `while` loop in a function, 200,000 iterations | 1.391 | 0.913 | 0.125 | 0.071 | 1.8x slower |
| `for` over `range(200000)` | 1.244 | 0.797 | 0.109 | 0.072 | 1.5x slower |
| 100,000 closure calls | 3.831 | 2.519 | 0.180 | 0.075 | 2.4x slower |
| Building an 8,000-character string, 4,000 steps | 0.243 | 0.178 | 0.102 | 0.056 | 1.8x slower |
| Map fill and lookup, 50,000 keys | 1.886 | 1.154 | 0.154 | 0.096 | 1.6x slower |
| Empty program (startup) | 0.187 | 0.156 | 0.102 | 0.056 | 1.8x slower |

Median and MAD for the fast backend, from `v0.10.0-python.json`:

| Benchmark | Median | MAD |
|---|---|---|
| `fib(25)` | 0.178 | 0.002 |
| `while` loop, 200,000 | 0.121 | 0.001 |
| `while` loop in a function | 0.128 | 0.002 |
| `for` over `range(200000)` | 0.112 | 0.002 |
| 100,000 closure calls | 0.183 | 0.002 |
| String build 4,000 | 0.106 | 0.003 |
| Map ops 50,000 | 0.161 | 0.002 |
| Startup | 0.103 | 0.001 |

Compared with v0.6.0, the current fast backend is 9.4x faster on `fib(25)`,
9.2x on the global loop, 11.1x on the local loop, 11.4x on the `for`/`range`
loop, 21.2x on closures, 2.4x on string building, 12.3x on map operations and
1.8x at startup. The v0.6.0 baseline was measured with other programs open
(CPython was slower too), so the ratios to CPython are more meaningful than
small differences between the absolute numbers.

First pass of the v0.10.0 work (`baseline -> current`): `fib(25)` 0.242 s ->
0.175 s, global loop 0.209 s -> 0.119 s, local loop 0.186 s -> 0.125 s,
`for`/`range` 0.155 s -> 0.109 s, closures 0.330 s -> 0.180 s, string build
0.136 s -> 0.102 s, map ops 0.328 s -> 0.154 s and startup 0.125 s -> 0.102 s.
The gap to CPython went from 1.9x-3.6x to 1.4x-2.4x across the suite. The
v1.0 target is 1.5x or better on every benchmark, so more optimization work
is planned (closures and `fib(25)` are the largest remaining gaps).

The reference VM numbers in `v0.10.0-vm.json` also improved slightly because
the shared runtime helpers got faster: `fib(25)` 1.259 s -> 1.180 s,
closures 2.834 s -> 2.519 s, map operations 1.632 s -> 1.154 s, startup
0.176 s -> 0.156 s.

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
| v0.10.0 dev fast | 0.175 s | 0.119 s | Typed locals, direct Python calls, inline fast paths |

v0.8.0 and v0.9.0 added web features, templates and SQLite without changing
the compiler or the engines, so the v0.7.0 numbers applied to them. The
comparison hub at [`../COMPARISONS.md`](../COMPARISONS.md) shows the current
speed tables next to ease comparisons.

## The programs

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a top-level `while` loop, prints `20000100000`.
- `loop_local.bibo` / `loop_local.py`: the same sum inside a function (local variables).
- `for_range.bibo` / `for_range.py`: sums 1..200000 with `for i in range(...)`.
- `closures.bibo` / `closures.py`: calls a closure 100,000 times.
- `string_build.bibo` / `string_build.py`: builds an 8,000-character string in 4,000 steps.
- `map_ops.bibo` / `map_ops.py`: fills a 50,000-key map and looks every key up again.
- `startup_empty.bibo` / `startup_empty.py`: does no work; measures startup only.

## How the fast backend runs them

The fast backend (`bibo/pybackend.py`) compiles the AST to Python source and
runs it with CPython's `compile`/`exec`:

- Bibo functions are plain Python functions with their Bibo name, parameter
  list and arity stored as attributes. Generated calls check that the callee
  is a Python function and call it directly; wrong argument counts, built-ins
  and non-functions go through the shared call helper for Bibo's error
  messages.
- A call from a function to itself (when the top-level name is defined once
  and never reassigned) goes straight to the generated Python function with
  only the recursion-depth check.
- Top-level variables that no nested function reads are compiled as Python
  locals in the generated main function and published back to the module
  namespace at the end. Variables that a function reads stay module globals.
- A small static analysis infers local variables that always hold an `int` or
  always hold a `str`. Their `+`, `-`, `*` and comparisons use plain Python
  operations; unknown or mixed types keep the guarded
  `type(x) is int` fast path and the shared helper fallback.
- Constant list indexes (`state[0]`), string/number joins and self-recursive
  calls have inline fast paths. The shared helpers in `bibo/runtime.py` also
  check the common exact types first.
- Every generated line has a source-map record. Python `NameError`,
  `UnboundLocalError` and recursion errors are translated back into the same
  Bibo error message, line, column, call trace and module source that the VM
  produces.

Lexing, parsing and code generation take well under 1.5 ms for these
programs; most of the startup time is Python itself and importing the engine
modules, so a persistent compiled-code cache is not worth the complexity or
privacy cost yet.
