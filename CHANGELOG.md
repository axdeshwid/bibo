# Changelog

Notable changes to Bibo are recorded in this file. Versions follow
[Semantic Versioning](https://semver.org/).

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
