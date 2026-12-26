# GitHub release: v0.2.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the existing tag `v0.2.0`, paste the title and the notes below.

**Title:** Bibo v0.2.0 - functions, closures and recursion

---

## What's new

Bibo now has functions. Define one with `fn`, return a value with `return`,
and call it by name:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   // 120
```

### Added

- `fn name(a, b) { ... }` function definitions and `return`. A bare `return`
  or reaching the end of a function returns `null`.
- Functions as values: assign them to variables, pass them as arguments and
  return them from other functions.
- Closures. A function defined inside another function keeps access to the
  outer function's variables after the outer call returns.
- A local scope for every function call. Assignment inside a function creates
  or updates a local variable and does not change variables outside.
- `break` and `continue` for `while` loops.
- New syntax errors: `return` outside a function, `break` or `continue`
  outside a loop, duplicate parameter names, keyword used as a function or
  parameter name.
- Four new examples: `examples/functions.bibo`, `examples/recursion.bibo`,
  `examples/closures.bibo`, `examples/break_continue.bibo`.
- `tools/benchmarks/` with two comparisons against CPython and `run_benchmarks.py`.
- Readable `RuntimeError` when the maximum recursion depth is reached.

### Speed

Windows, Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.2.0 | CPython 3.11 |
|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 3.125 s | 0.076 s |
| `while` loop, 200,000 iterations | 1.660 s | 0.089 s |

Bibo v0.2 still uses a tree-walking interpreter written in Python, so these
programs run about 19 to 41 times slower than in CPython. A bytecode compiler
and stack VM are planned for v1.0.0. See `tools/benchmarks/README.md` for the
speed roadmap.

### Tests

`python -m unittest` runs 212 tests and all pass.
`python tools/benchmarks/run_benchmarks.py` reproduces the table above.

### Upgrading from v0.1.0

Programs written for v0.1.0 should run without changes, with one exception:
`fn`, `return`, `break` and `continue` are now keywords, so they can no longer
be used as variable names.

**Full changelog:** [CHANGELOG.md](https://github.com/axdeshwid/bibo/blob/main/CHANGELOG.md)

**Compare:** [v0.1.0...v0.2.0](https://github.com/axdeshwid/bibo/compare/v0.1.0...v0.2.0)
