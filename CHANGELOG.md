# Changelog

Notable changes to Bibo are recorded in this file. Versions follow
[Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-25

### Added

- List literals: `[1, 2, 3]`, `[]`, nested lists, trailing commas and
  multiline lists.
- Indexing with `[...]` for lists and strings, including negative indices
  (`items[-1]`).
- Index assignment: `items[0] = 5` and nested targets such as
  `matrix[0][1] = 7`.
- `for name in list { ... }` loops over lists and strings, with `break` and
  `continue`.
- Built-in functions `append(list, value)`, `pop(list)` and `range(...)`.
- `len()` and `type()` now accept lists (`type([])` is `"list"`).
- `+` joins two lists into a new list; `==` compares lists item by item.
- Strings inside lists are printed in quotes: `print(["a", 1])` shows
  `["a", 1]`.
- New examples: `examples/lists.bibo`, `examples/for_loop.bibo`,
  `examples/times_table.bibo`, `examples/todo_list.bibo`,
  `examples/string_loop.bibo`.
- Turkish guides in `docs/tr/` (getting started, testing, posting) and a
  one-command check script `tools/self_check.py`.
- `first_program.bibo` starter file and `bibo.cmd` launcher for Windows.
- Tests for lists, indexing, list built-ins, string indexing and `for` loops.
  The suite now has 291 tests.

### Changed

- `for` and `in` are keywords and can no longer be used as variable names.
- The error for `break`/`continue` outside a loop now says "inside a loop".
- Calls, lists and parentheses can span multiple lines. The REPL keeps reading
  while `(`, `[` or `{` is unclosed.
- `+` and `len` error messages mention lists.
- The interpreter is slightly slower than v0.2 on the benchmarks; the numbers
  in README.md, README.tr.md and benchmarks/README.md were re-measured.

## [0.2.0] - 2026-12-25

### Added

- Function definitions with `fn name(params) { ... }` and `return`.
  A bare `return`, or reaching the end of a function, returns `null`.
- Functions as values: assigning them to variables, passing them as arguments
  and returning them from other functions.
- Nested functions and closures. An inner function keeps access to the
  variables of the function that created it.
- A local scope for every function call. Assignment inside a function creates
  or updates a local variable and does not change variables outside.
- `break` and `continue` for `while` loops.
- Readable `RuntimeError` when the maximum recursion depth is reached.
- New examples: `functions.bibo`, `recursion.bibo`, `closures.bibo`,
  `break_continue.bibo`.
- Benchmarks against CPython in `benchmarks/`.
- Tests for functions, scopes, closures, `break`/`continue`, and the new
  syntax errors. The suite now has 212 tests.

### Changed

- `fn`, `return`, `break` and `continue` are keywords and can no longer be
  used as variable names.
- README and README.tr.md rewritten for v0.2.0.
- Added `docs/github/` with repository settings, release notes and post drafts.

## [0.1.0] - 2026-12-25

### Added

- Initial release: lexer, parser, AST and tree-walking interpreter in
  Python 3.10+, with no dependencies.
- Variables, numbers, strings, booleans and `null`.
- Operators: `+ - * / %`, comparisons, `and`, `or`, `not`.
- `if` / `else if` / `else` and `while` with `{ ... }` blocks.
- Built-in functions: `print`, `input`, `len`, `type`, `str`, `num`.
- Interactive shell (REPL).
- Error messages with file, line, column, source line and a `^` pointer.
- Six example programs and 148 tests.
