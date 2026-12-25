# GitHub release: v0.1.0

Create it at: Releases -> "Draft a new release". Choose the existing tag
`v0.1.0`.

**Title:** Bibo v0.1.0 - first working release

---

The first working version of Bibo: a small tree-walking interpreter written
in Python with no dependencies.

Included:

- Variables, numbers, strings, booleans and `null`
- Operators: `+ - * / %`, comparisons, `and`, `or`, `not`
- `if`, `else if`, `else` and `while` with `{ ... }` blocks
- Built-in functions: `print`, `input`, `len`, `type`, `str`, `num`
- An interactive shell (REPL)
- Error messages with file, line, column, source line and a `^` pointer
- Six example programs
- 148 tests

Run it with Python 3.10 or newer:

```bash
python -m bibo examples/hello.bibo
python -m unittest
```
