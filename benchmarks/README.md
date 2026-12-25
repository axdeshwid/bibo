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

## Results (Bibo v0.4.0)

Windows, Python 3.11.6, best of 3 runs:

| Benchmark | Bibo v0.4.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 1.405 s | 0.078 s | ~18x slower |
| `while` loop, 200,000 iterations | 0.768 s | 0.088 s | ~9x slower |

The same programs in earlier releases:

| Version | `fib(25)` | loop 200,000 | How it ran |
|---|---|---|---|
| v0.2.0 | 3.125 s | 1.660 s | Tree-walking interpreter |
| v0.3.0 | 3.796 s | 2.012 s | Tree-walking interpreter with lists and `for` |
| v0.4.0 | 1.405 s | 0.768 s | Bytecode compiler and stack VM |

v0.4 is about 2.7x faster than v0.3 on `fib(25)` and about 2.6x faster on the
loop. Against CPython the gap dropped from roughly 48x and 22x to 18x and 9x.

## The programs

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a while loop, prints `20000100000`.

## What v0.4 does for speed

Bibo v0.4 compiles each program to its own bytecode (`bibo/compiler.py`,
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

In-process timings (without starting a new Python process) are lower for both
languages. The table above uses full process runs because that is what a user
waits for when running a small script.

## Why is Bibo still slower?

Every Bibo instruction is still dispatched by a loop written in Python, and
each operand check and function call is Python code. CPython runs bytecode
compiled to C and specialises hot instructions at runtime. On pure computation
like these benchmarks, Bibo remains 9 to 18 times slower than CPython.

## Roadmap

- v0.4.0: bytecode compiler and stack VM, with fused instructions. Done.
- Later: more fused patterns and cheaper call setup if the numbers justify the
  extra code. A native or JIT backend is only worth considering after the
  language itself is more complete.

The numbers in this file are re-measured after each release.
