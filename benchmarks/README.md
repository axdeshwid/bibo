# Bibo benchmarks

Small programs run in both Bibo and CPython to compare speed. Bibo has two
engines: the fast Python backend (the default) and the reference stack VM
(`--vm`). The harness can measure either one.

## How to run

From the project root:

```bash
python benchmarks/run_benchmarks.py
python benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1
python benchmarks/run_benchmarks.py --filter fib --repeats 7 --json benchmarks/results/latest.json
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
- `v0.7.0-python.json`: v0.7.0 fast backend, 7 measured runs, 1 warm-up.
- `v0.7.0-vm.json`: v0.7.0 reference VM, 5 measured runs, 1 warm-up.

## Results (Bibo v0.7.0)

Windows, Python 3.11.6, best wall-clock time in seconds, process startup
included:

| Benchmark | v0.6.0 VM | v0.7.0 VM | v0.7.0 fast | CPython 3.11 | Fast vs CPython |
|---|---|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.644 | 1.185 | 0.177 | 0.074 | 2.4x slower |
| `while` loop, 200,000 iterations | 1.092 | 0.930 | 0.172 | 0.084 | 2.0x slower |
| `while` loop in a function, 200,000 iterations | 1.391 | 0.937 | 0.158 | 0.072 | 2.2x slower |
| `for` over `range(200000)` | 1.244 | 0.794 | 0.129 | 0.077 | 1.7x slower |
| 100,000 closure calls | 3.831 | 2.604 | 0.307 | 0.078 | 3.9x slower |
| Building an 8,000-character string, 4,000 steps | 0.243 | 0.181 | 0.109 | 0.060 | 1.8x slower |
| Map fill and lookup, 50,000 keys | 1.886 | 1.283 | 0.303 | 0.102 | 3.0x slower |
| Empty program (startup) | 0.187 | 0.161 | 0.104 | 0.061 | 1.7x slower |

Median and MAD for the fast backend, from `v0.7.0-python.json`:

| Benchmark | Median | MAD |
|---|---|---|
| `fib(25)` | 0.181 | 0.003 |
| `while` loop, 200,000 | 0.182 | 0.008 |
| `while` loop in a function | 0.160 | 0.002 |
| `for` over `range(200000)` | 0.131 | 0.002 |
| 100,000 closure calls | 0.328 | 0.007 |
| String build 4,000 | 0.116 | 0.002 |
| Map ops 50,000 | 0.314 | 0.003 |
| Startup | 0.108 | 0.002 |

Compared with the v0.6.0 baseline on the same machine, the default backend is
9.3x faster on `fib(25)`, 6.4x on the global loop, 8.8x on the local loop,
9.6x on the `for`/`range` loop, 12.5x on closures, 6.2x on map operations and
1.8x faster at startup. The v0.6.0 baseline was measured with other programs
open (CPython was slower too), so the ratios to CPython are more meaningful
than small differences between the absolute numbers.

The reference VM also improved: `fib(25)` is 1.4x faster, closures 1.5x,
the local loop 1.5x, `for`/`range` 1.6x and map operations 1.5x faster than
v0.6.0. The fast backend is 6.7x faster than the v0.7.0 VM on `fib(25)` and
5.4x on the global loop.

### Earlier releases (`fib` and loop only)

| Version | `fib(25)` | loop 200,000 | How it ran |
|---|---|---|---|
| v0.2.0 | 3.125 s | 1.660 s | Tree-walking interpreter |
| v0.3.0 | 3.796 s | 2.012 s | Tree-walking interpreter with lists and `for` |
| v0.4.0 | 1.405 s | 0.768 s | Bytecode compiler and stack VM |
| v0.5.0 | 1.431 s | 0.758 s | Same compiler and VM, plus modules and a standard library |
| v0.6.0 | 1.644 s | 1.092 s | Reference VM; new language features, same fused instructions |
| v0.7.0 VM | 1.185 s | 0.930 s | Reference VM with compare-jump fusion and inlined integer paths |
| v0.7.0 fast | 0.177 s | 0.172 s | AST compiled to Python source, run by CPython |

v0.5.1 and v0.5.2 only changed the VS Code extension, installer and docs, so
the v0.5.0 numbers applied for those releases.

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

- Bibo locals, loops, closures and functions become Python locals, loops,
  closures and functions.
- Simple integer arithmetic and comparisons use an inline guarded fast path:
  `total + i if type(total) is int and type(i) is int else helper(...)`.
  Other types (text joining, lists, floats, booleans, errors) use the shared
  helpers in `bibo/runtime.py`, so the language rules stay identical.
- A call to a Bibo function with the exact parameter count calls the
  generated Python function directly; built-ins, default parameters, wrong
  argument counts and non-functions go through the shared call helper.
- Every generated line has a source-map record. Python `NameError`,
  `UnboundLocalError` and recursion errors are translated back into the same
  Bibo error message, line, column, call trace and module source that the VM
  produces.

Lexing, parsing, code generation and Python compilation for these programs
together take less than 1.5 ms, so the measured time is almost entirely
startup and execution. A persistent disk cache was not added because it would
save less than a millisecond here and would need a private cache location.

## How the reference VM runs them

The reference VM (`bibo/vm.py`) executes `Code` objects from
`bibo/compiler.py`:

- Local variables live in numbered slots instead of a name-to-value dict.
- A peephole pass fuses common patterns into superinstructions. For example
  `i <= 200000` with a following jump becomes one compare-and-jump
  instruction, and `total = total + i` becomes one update instruction.
- Integer fast paths are inlined in the dispatch loop; other types call the
  shared runtime helpers.
- Function arity limits are precomputed on the function object, and leaf
  functions skip `Frame` allocation.
- Bibo calls keep their caller state on an explicit Python list instead of
  recursing in Python, which enforces the 1,000-call limit.

In-process timings (without starting a new Python process) are lower for both
languages. `tools/profile_bibo.py` prints the phase timings and a cProfile
table for either backend.

## Why is Bibo still slower than CPython?

The fast backend still checks types for dynamic operations and calls helpers
for non-integer values, text joining, indexing and map access. CPython runs
its own bytecode with C-level specialisation and no Bibo type guards, so on
pure computation Bibo's fast backend stays about 2 to 4 times slower. The
reference VM executes every Bibo instruction in a Python dispatch loop and is
roughly 10 to 15 times slower than CPython on these programs; it exists as the
readable semantic reference and fallback, not as the fastest path.

## Roadmap

- v0.4.0: bytecode compiler and stack VM, with fused instructions. Done.
- v0.5.0: modules and a standard library written in Bibo. Done.
- v0.5.1 and v0.5.2: VS Code extension and installer changes only. Done.
- v0.6.0: maps, slicing, `try` / `catch`, files and other language features. Done.
- v0.7.0: fast Python backend (default), optimized reference VM, faster startup,
  parity tests and the new benchmark harness. Done.
- Later: only consider a native or JIT backend if real programs need it; the
  fast backend already covers the pure-Python target and keeps the VM as the
  reference. More inline fast paths for text/map operations are possible if
  benchmarks justify the extra generated code.

The numbers in this file are re-measured when the compiler, an engine or the
standard library changes.
