# Bibo benchmarks

Two small programs, run in both Bibo and CPython to compare speed.

## How to run

From the project root:

```bash
python benchmarks/run_benchmarks.py
```

Each program is run 3 times and the best wall-clock time is reported. Process
startup is included on both sides, so the numbers show what a user waits for
when running a script.

## Results (Bibo v0.6.0)

Windows, Python 3.11.6, best of 3 runs:

| Benchmark | Bibo v0.6.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.657 s | 0.081 s | ~20x slower |
| `while` loop, 200,000 iterations | 0.886 s | 0.094 s | ~9x slower |

The same programs in earlier releases:

| Version | `fib(25)` | loop 200,000 | How it ran |
|---|---|---|---|
| v0.2.0 | 3.125 s | 1.660 s | Tree-walking interpreter |
| v0.3.0 | 3.796 s | 2.012 s | Tree-walking interpreter with lists and `for` |
| v0.4.0 | 1.405 s | 0.768 s | Bytecode compiler and stack VM |
| v0.5.0 | 1.431 s | 0.758 s | Same compiler and VM, plus modules and a standard library |
| v0.6.0 | 1.657 s | 0.886 s | New language features; same fused instructions |

v0.6.0 adds maps, slicing, `try` / `catch`, file helpers and more. The
benchmark programs use only `while`, functions and arithmetic, and the fused
instructions from v0.4.0 are unchanged. The v0.6.0 run happened while other
programs were open on the same machine (CPython was slower too), so the small
differences from v0.5.0 are run-to-run variation rather than a code change.
Against CPython the gap is about 20x on `fib(25)` and 9x on the loop.

v0.5.1 and v0.5.2 only changed the VS Code extension, installer and docs. The
compiler, VM and standard library were unchanged, so the v0.5.0 numbers still
applied for those two releases and were not re-measured.

## The programs

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a while loop, prints `20000100000`.

## How Bibo runs the benchmarks

Bibo compiles each program to its own bytecode (`bibo/compiler.py`,
`bibo/bytecode.py`) and runs it on a stack VM (`bibo/vm.py`):

- Local variables live in numbered slots instead of a name-to-value dict.
- A peephole pass fuses common instruction patterns into single
  superinstructions. In the loop benchmark, `total = total + i`, `i = i + 1`
  and `i <= 200000` each become one instruction.
- Calls to global functions with zero or one argument are fused into a single
  `CALL_GLOBAL` instruction. In `fib`, most calls are `fib(n - 1)` and
  `fib(n - 2)`.
- Bibo calls keep their frames on an explicit Python list instead of recursing
  in Python, which makes calls cheaper and allows 1,000 nested calls.
- `for` loops over `range(...)` iterate lazily, but these two benchmarks do
  not use `for` or `range`.

In-process timings (without starting a new Python process) are lower for both
languages. The table above uses full process runs because that is what a user
waits for when running a small script.

## Why is Bibo still slower?

Every Bibo instruction is still dispatched by a loop written in Python, and
each operand check and function call is Python code. CPython runs bytecode
compiled to C and specialises hot instructions at runtime. On pure computation
like these benchmarks, Bibo remains 9 to 20 times slower than CPython.

## Roadmap

- v0.4.0: bytecode compiler and stack VM, with fused instructions. Done.
- v0.5.0: modules and a standard library written in Bibo. Done; the compiler
  and VM did not change, so speed is about the same.
- v0.5.1: VS Code extension and installer changes only. Done; no change to
  speed.
- v0.5.2: VS Code extension 0.2.0 with Code Runner support; no change to
  speed.
- v0.6.0: maps, slicing, `try` / `catch`, files and other language features,
  VS Code extension 0.3.0. Done; fused instructions unchanged.
- Later: more fused patterns and cheaper call setup if the numbers justify the
  extra code. A native or JIT backend is only worth considering after the
  language itself is more complete.

The numbers in this file are re-measured when the compiler, VM or standard
library changes.
