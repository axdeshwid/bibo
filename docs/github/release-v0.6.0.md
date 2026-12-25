# GitHub release: v0.6.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.6.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.3.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.6.0 - maps, slicing, try/catch and more

---

## What's new

This is the largest language update since the bytecode VM. The language now
has maps, slicing, error handling, default parameters, unpacking, f-strings,
a lazy `range` loop, files and command-line arguments. The Windows installer
includes VS Code extension 0.3.0 with highlighting for the new keywords.

```bibo
import lists
import maps

scores = {"Ada": 90, "Sam": 75, "Lee": 84}
scores["Sam"] = 80
scores["Kai"] = 88

for name in scores {
    print(f"{name}: {scores[name]}")
}
print("average:", lists.sum(maps.values(scores)) / len(scores))
```

### Added

- Maps: `{"name": "Sam", "age": 18}` literals, `map[key]` read and write,
  `len`, `type(...)` -> `"map"`, `in`, `for key in map` (insertion order),
  equality and truthiness. Keys must be strings. New `maps` module: `keys`,
  `values`, `items`, `get`, `remove`.
- Slicing for lists and strings: `items[1:3]`, `items[:2]`, `items[2:]`,
  negative positions and out-of-range clamping. Steps like `items[::2]` are
  not supported yet.
- Operators: `+=`, `-=`, `*=`, `/=`, `%=`, `in` / `not in`, `**` and chained
  comparisons such as `0 <= x < 10`. Bibo uses `//` for comments, so floor
  division is `math.idiv(a, b)`.
- `try { ... } catch err { ... }` catches runtime errors and gives the message
  to `err` as a string. `break`, `continue` and `return` inside `try` work.
- Uncaught errors list the calls that led to them (`called from line 5, in
  run`) and suggest close names for typos (`Did you mean 'total'?`).
- Default parameters (`fn greet(name, greeting = "Hello")`) and unpacking
  (`a, b = [1, 2]`).
- f-strings (`f"Hello, {name}!"`) and triple-quoted strings that can span
  several lines.
- `for` loops over `range(...)` use a lazy iterator and build no list.
- Standard library: `maps` and `files` modules, `files.read/write/append/exists`,
  `lists.map/filter/reduce/zip`, `text.slice/count/title/pad_left/pad_right/lines`,
  `math.idiv`.
- Built-ins: `is_number(value)` and `exit(code?)`; `args` holds the
  command-line arguments after the script name.
- VS Code extension 0.3.0 highlights `try`, `catch`, `is_number`, `exit`, `**`
  and the augmented assignment operators.
- Three new examples: `examples/maps.bibo`, `examples/word_frequency.bibo` and
  `examples/try_catch.bibo`.

### Tests and benchmarks

- 516 Python tests pass: the 390 from v0.5 (plus 3 new example tests) and 123
  new tests in `tests/test_v06.py`.
- `tools/self_check.py` checks the new features and covers all 23 examples.
- Benchmarks on Windows with Python 3.11.6, best of 3 runs, process startup
  included:

  | Benchmark | Bibo v0.6.0 | CPython 3.11 | Ratio |
  |---|---|---|---|
  | `fib(25)` recursive, 242,785 calls | 1.657 s | 0.081 s | ~20x slower |
  | `while` loop, 200,000 iterations | 0.886 s | 0.094 s | ~9x slower |

  The v0.6.0 run happened while other programs were open on the same machine.
  The benchmark programs use only `while`, functions and arithmetic, and the
  fused instructions are unchanged from v0.4.0.

### Upgrading

Run the new `BiboSetup.exe` and install over the existing folder. It replaces
the VS Code extension with version 0.3.0. Existing programs keep working:
all new syntax is additive, except that `try` and `catch` are now keywords
and cannot be used as variable names.

**Compare:** [v0.5.2...v0.6.0](https://github.com/axdeshwid/bibo/compare/v0.5.2...v0.6.0)
