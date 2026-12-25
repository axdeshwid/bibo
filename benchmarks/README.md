# Bibo benchmarks

Small, honest benchmarks that compare Bibo with CPython on the same programs.
They exist so every release can be measured the same way.

## How to run

From the project root:

```bash
python benchmarks/run_benchmarks.py
```

Each program is run 3 times and the best wall-clock time is reported. Process
startup is included on both sides, so the numbers show what a user actually
waits for when running a script.

## Results (Bibo v0.2.0)

Measured on Windows, Python 3.11.6, best of 3 runs:

| Benchmark | Bibo v0.2.0 | CPython 3.11 | Ratio |
|---|---|---|---|
| `fib(25)` recursive, 242,785 calls | 3.125 s | 0.076 s | ~41x slower |
| `while` loop, 200,000 iterations | 1.660 s | 0.089 s | ~19x slower |

## What the programs do

- `fib.bibo` / `fib.py`: naive recursive Fibonacci, prints `75025`.
- `loop.bibo` / `loop.py`: adds 1..200000 in a while loop, prints `20000100000`.

## Why is Bibo slower?

Bibo v0.2 is a tree-walking interpreter written in Python: every operator,
condition and function call is a Python method call that walks AST nodes.
CPython executes pre-compiled bytecode in C. Being 20-40x slower than CPython
on pure computation is normal for a first interpreter.

## Speed roadmap

- v0.2.x: small interpreter optimisations.
- v1.0.0: compile Bibo to its own bytecode and run it on a small stack VM.
  Target: 5-10x faster than the tree-walking interpreter. The numbers in this
  file will be re-measured and updated honestly when that happens.
- Later: an optional native/JIT backend if the project ever needs it.
