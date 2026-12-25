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

## Results (Bibo v0.3.0)

Windows, Python 3.11.6, best of 3 runs:

| Benchmark | Bibo v0.3.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 3.796 s | 0.079 s | ~48x slower |
| `while` loop, 200,000 iterations | 2.012 s | 0.090 s | ~22x slower |

In v0.2 the same programs took 3.125 s and 1.660 s. The interpreter got a
little slower as lists and `for` loops were added.

## The programs

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a while loop, prints `20000100000`.

## Why is Bibo slower?

Bibo v0.3 is a tree-walking interpreter written in Python: each operator,
condition and function call is a Python method call that walks AST nodes.
CPython runs pre-compiled bytecode in C. On pure computation, this makes Bibo
22 to 48 times slower than CPython.

## Speed roadmap

- v0.2.x: small interpreter optimisations.
- v1.0.0: compile Bibo to its own bytecode and run it on a small stack VM.
  Target: 5-10x faster than the tree-walking interpreter. The table above will
  be re-measured and updated after each release.
- Later: a native or JIT backend if the project needs it.
