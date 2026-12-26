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
  after the optimization rounds (9 measured runs, 2 warm-ups for the fast
  backend; 5 runs, 1 warm-up for the VM).

## Results (current main branch, v0.10.0 development)

v0.10.0 speed work is still in progress. These numbers are from the current
main branch (still version 0.9.0 until the next release), Windows, Python
3.11.6, best wall-clock time in seconds, process startup included:

| Benchmark | v0.6.0 VM | current VM | current fast | CPython 3.11 | Fast vs CPython |
|---|---|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.644 | 1.191 | 0.119 | 0.072 | 1.7x slower |
| `while` loop, 200,000 iterations | 1.092 | 0.959 | 0.102 | 0.081 | 1.3x slower |
| `while` loop in a function, 200,000 iterations | 1.391 | 1.048 | 0.104 | 0.069 | 1.5x slower |
| `for` over `range(200000)` | 1.244 | 0.783 | 0.095 | 0.070 | 1.3x slower |
| 100,000 closure calls | 3.831 | 2.552 | 0.119 | 0.072 | 1.6x slower |
| Building an 8,000-character string, 4,000 steps | 0.243 | 0.162 | 0.086 | 0.055 | 1.6x slower |
| Map fill and lookup, 50,000 keys | 1.886 | 1.108 | 0.126 | 0.090 | 1.4x slower |
| Empty program (startup) | 0.187 | 0.146 | 0.085 | 0.052 | 1.6x slower |

Median and MAD for the fast backend, from `v0.10.0-python.json`:

| Benchmark | Median | MAD |
|---|---|---|
| `fib(25)` | 0.120 | 0.001 |
| `while` loop, 200,000 | 0.104 | 0.001 |
| `while` loop in a function | 0.106 | 0.001 |
| `for` over `range(200000)` | 0.097 | 0.001 |
| 100,000 closure calls | 0.121 | 0.000 |
| String build 4,000 | 0.093 | 0.005 |
| Map ops 50,000 | 0.129 | 0.002 |
| Startup | 0.086 | 0.001 |

Compared with v0.6.0, the current fast backend is 13.8x faster on `fib(25)`,
10.7x on the global loop, 13.4x on the local loop, 13.2x on the `for`/`range`
loop, 32.3x on closures, 2.8x on string building, 14.9x on map operations and
2.2x at startup. The v0.6.0 baseline was measured with other programs open
(CPython was slower too), so the ratios to CPython are more meaningful than
small differences between the absolute numbers.

v0.10.0 work so far (`baseline -> current`): `fib(25)` 0.242 s -> 0.119 s,
global loop 0.209 s -> 0.102 s, local loop 0.186 s -> 0.104 s, `for`/`range`
0.155 s -> 0.095 s, closures 0.330 s -> 0.119 s, string build 0.136 s ->
0.086 s, map ops 0.328 s -> 0.126 s and startup 0.125 s -> 0.085 s. The gap
to CPython went from 1.9x-3.6x to 1.3x-1.7x across the suite. Four benchmarks
are at 1.5x or better (local loop is right on the line), and the v1.0 target
is 1.5x or better on every benchmark; closures and `fib(25)` (about 1.6x-1.7x)
are the largest remaining gaps.

The reference VM numbers in `v0.10.0-vm.json` also improved slightly because
the shared runtime helpers got faster: `fib(25)` 1.259 s -> 1.191 s,
closures 2.834 s -> 2.552 s, map operations 1.632 s -> 1.108 s, startup
0.176 s -> 0.146 s.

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
| v0.10.0 dev fast | 0.119 s | 0.102 s | Typed locals, int twins, typed lists/maps, inline fast paths |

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
- Functions that call themselves or contain a loop get a pure-integer twin.
  The general body checks that every parameter is an exact int and hands the
  call over; the twin uses plain Python arithmetic and passes the call depth
  as a parameter (for self-calls), raising the same recursion error, line and
  trace as the VM at the limit.
- Top-level variables that no nested function reads are compiled as Python
  locals in the generated main function and published back to the module
  namespace at the end. Variables that a function reads stay module globals.
- A small static analysis infers local variables that always hold an `int`, a
  `str` (or a container): `list`, `dict`, and a fixed-size `intlist` (a list
  whose literals are long enough for every constant index used on it and that
  never escapes, is never resized and only stores ints). Their `+`, `-`, `*`
  and comparisons use plain Python operations; unknown or mixed types keep
  the guarded `type(x) is int` fast path and the shared helper fallback.
- Constant list indexes (`state[0]`) have an inline fast path; on an `intlist`
  the bounds check is dropped too. Maps with a known type and string keys
  store directly and look up with `dict.get` plus a private sentinel instead
  of a helper call; missing keys, non-string keys and changing lists keep the
  helper's checks and error messages. A loop-invariant local's int type check
  in a `while` condition is evaluated once before the loop. The shared helpers
  in `bibo/runtime.py` also check the common exact types first.
- Generated helper names use an ASCII `__bibo_` prefix (user names starting
  with `__` are always renamed), so CPython's compiler does not import
  `unicodedata`. Type-only names in `runtime.py` and `pybackend.py` are quoted
  strings, so the fast path does not import `__future__` or `typing`; the CLI
  reads source files as bytes without loading the UTF-8 BOM codec; and the
  bytecode opcode tables live in `vm.py`, so the fast backend does not import
  the bytecode module. The startup path also uses a lightweight token type
  without importing `enum`, `types` or `keyword`.
- On Windows, `bibo.cmd` finds Python with cmd's own PATH lookup and runs one
  `-S` process instead of starting a separate version-check process.
- Every generated line has a source-map record. Python `NameError`,
  `UnboundLocalError` and recursion errors are translated back into the same
  Bibo error message, line, column, call trace and module source that the VM
  produces.

Lexing, parsing and code generation take well under 1.5 ms for these
programs; most of the startup time is Python itself and importing the engine
modules, so a persistent compiled-code cache is not worth the complexity or
privacy cost yet.
