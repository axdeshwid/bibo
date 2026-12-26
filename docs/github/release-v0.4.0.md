# GitHub release: v0.4.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the existing tag `v0.4.0`, paste the title and the notes below.

**Title:** Bibo v0.4.0 - flexible syntax, friendlier operators and a bytecode VM

---

## What's new

Bibo v0.4 focuses on writing code more easily and running it faster. Indentation
is free, lines continue after an operator, conditions accept any value, `+`
joins text with numbers, and the tree-walking interpreter is gone. Programs are
now compiled to bytecode and run on a small stack VM.

```bibo
# Free layout, text join and truthiness
name = "Bibo"
age =
    3 +
    4
print("Hello, " + name + "! Age: " + age)

if "ready" and [1, 2] {
    print("ready: " + "ok" * 2)
} elif
    false
{
    print("never")
} else {
    print("not ready")
}
```

Output:

```text
Hello, Bibo! Age: 7
ready: okok
```

### Added

- Flexible layout: indentation is free and `{ }` defines blocks. An expression
  can continue on the next line after any operator or `=`, after `and`, `or`,
  `not`, `else`, `elif` and `if`, and inside `( )` and `[ ]`.
- `#` comments in addition to `//`.
- `elif` as an alias for `else if`.
- `True`, `False` and `None` as aliases for `true`, `false` and `null`.
- Truthiness: `if`, `while`, `and`, `or` and `not` accept any value. `false`,
  `null`, `0`, `0.0`, `""` and `[]` are false; every other value is true.
- `and` and `or` return one of their operands and still short-circuit. `not`
  returns `true` or `false`.
- `+` joins values as text when either side is a string: `"age: " + 5` gives
  `"age: 5"`. Unsupported combinations give an error that says what works.
- `*` repeats strings and lists with a whole number on either side:
  `"ab" * 3`, `3 * "ab"`, `[0] * 4`, `2 * [1, 2]`.
- The REPL continues on the next line after a trailing operator, `=`, `and`,
  `or`, `not`, `else` or `elif`.
- New examples: `examples/flexible_syntax.bibo` and
  `examples/repeat_and_join.bibo`.

### Changed

- `bibo/interpreter.py` was replaced by `bibo/compiler.py`, `bibo/vm.py` and
  `bibo/bytecode.py`. `Interpreter` is still available as an alias for `VM` in
  `bibo/__init__.py`.
- Function calls use an explicit call stack, so recursion is limited to 1,000
  nested Bibo calls instead of roughly 150-200 calls.
- A name assigned anywhere in a function is local to the whole call. Reading it
  before the assignment has run gives `Variable 'x' is not defined yet. Assign
  it before reading it.`
- `elif`, `True`, `False` and `None` are keywords and cannot be used as
  variable names.
- Strict condition and logic errors are gone because conditions use truthiness
  and `and`/`or` return operands. `+` no longer asks for `str()` when joining
  text and numbers.

### Speed

Windows, Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.3.0 | Bibo v0.4.0 | CPython 3.11 | Ratio (v0.4.0) |
|---|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 3.796 s | 1.405 s | 0.078 s | ~18x slower |
| `while` loop, 200,000 iterations | 2.012 s | 0.768 s | 0.088 s | ~9x slower |

Both programs are about 2.7x and 2.6x faster than in v0.3.0. The compiler
fuses common instruction patterns (`total = total + i`, `i = i + 1`, calls to
global functions with zero or one argument) into single superinstructions, and
local variables live in numbered slots. Each instruction is still executed by
Python code, so CPython remains faster on pure computation. See
`tools/benchmarks/README.md` for details.

### Tests

`python -m unittest` runs 344 tests and all pass (`Ran 344 tests in 3.087s` on
the machine used for the release). `python tools/self_check.py` runs the same
checks with a short summary. `python tools/benchmarks/run_benchmarks.py` reproduces
the table above.

### Upgrading from v0.3.0

- Programs that used `elif`, `True`, `False` or `None` as variable names need a
  different name, because these are keywords now.
- Programs that relied on the old strict errors (for example `if 5 { ... }` or
  `"age: " + 5`) now run, using truthiness and text joining.
- Code inside a function that reads a variable before assigning to it in the
  same function now gets `Variable 'x' is not defined yet` instead of reading
  the outer variable. Assign the local first.
- Functions can now recurse up to 1,000 calls deep instead of about 150-200.

**Full changelog:** [CHANGELOG.md](https://github.com/axdeshwid/bibo/blob/main/CHANGELOG.md)

**Compare:** [v0.3.0...v0.4.0](https://github.com/axdeshwid/bibo/compare/v0.3.0...v0.4.0)
