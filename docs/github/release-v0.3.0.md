# GitHub release: v0.3.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the existing tag `v0.3.0`, paste the title and the notes below.

**Title:** Bibo v0.3.0 - lists, for loops and indexing

---

## What's new

Bibo now has lists and `for` loops:

```bibo
fruits = ["apple", "banana", "cherry"]

append(fruits, "date")
print(fruits[0], fruits[-1])   // apple date

for fruit in fruits {
    print(fruit)
}
```

### Added

- List literals: `[1, 2, 3]`, `[]`, nested lists, trailing commas and
  multiline lists.
- Indexing with `[...]` for lists and strings, including negative indices
  (`items[-1]`).
- Index assignment: `items[0] = 5`, including nested lists such as
  `matrix[0][1] = 7`.
- `for name in list { ... }` loops over lists and strings, with `break` and
  `continue`.
- Built-ins `append(list, value)`, `pop(list)` and `range(stop)`,
  `range(start, stop)`, `range(start, stop, step)`.
- `len()` and `type()` now work with lists (`type([])` returns `"list"`).
- `+` joins two lists into a new list; `==` compares lists item by item.
- New examples: `lists.bibo`, `for_loop.bibo`, `times_table.bibo`,
  `todo_list.bibo`, `string_loop.bibo`.
- A Turkish testing guide (`docs/tr/test-rehberi.md`) and
  `tools/kendin_test_et.py` for a one-command check.

### Changed

- `for` and `in` are keywords now and cannot be used as variable names.
- Calls, lists and parentheses can span multiple lines. The REPL keeps reading
  while `(`, `[` or `{` is unclosed.
- The error for `break`/`continue` outside a loop now says "inside a loop".

### Speed

Windows, Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.3.0 | CPython 3.11 |
|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 3.796 s | 0.079 s |
| `while` loop, 200,000 iterations | 2.012 s | 0.090 s |

Both programs are slower than in v0.2 (3.125 s and 1.660 s), because the
interpreter now handles more node types. Compared with CPython, Bibo is about
22 to 48 times slower on these benchmarks. See `benchmarks/README.md` for
details.

### Tests

`python -m unittest` runs 291 tests and all pass.
`python tools/kendin_test_et.py` runs the same suite with a short Turkish
summary. `python benchmarks/run_benchmarks.py` reproduces the table above.

### Upgrading from v0.2.0

Existing programs should run without changes unless they used `for` or `in`
as variable names (both are keywords now).

**Full changelog:** [CHANGELOG.md](https://github.com/axdeshwid/bibo/blob/main/CHANGELOG.md)

**Compare:** [v0.2.0...v0.3.0](https://github.com/axdeshwid/bibo/compare/v0.2.0...v0.3.0)
