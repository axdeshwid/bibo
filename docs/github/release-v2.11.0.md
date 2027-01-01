# Bibo 2.11.0

[Download BiboSetup.exe for Windows](https://github.com/axdeshwid/bibo/releases/download/v2.11.0/BiboSetup.exe) · [Türkçe](https://github.com/axdeshwid/bibo/blob/v2.11.0/docs/github/release-v2.11.0-tr.md) · [Benchmarks and methodology](https://github.com/axdeshwid/bibo/blob/v2.11.0/docs/performance-plan.md)

## Measure both engines

Use `bibo profile --python --memory app.bibo` for the fast backend or `bibo profile --vm app.bibo` for the reference engine. The optional memory report measures Python-traced allocations. Process memory can differ.

- `lazy_range(1000000)` stores a progression without materializing its elements. Existing `range` calls still produce a mutable list.
- Stream UTF-8 files with `files.each_line` and release numeric arrays with `numeric.release`. Releasing a handle invalidates every alias.
- Batch parameterized writes with `sqlite.execute_many`. The VM optimizes small functions and templates reuse plans for repeated fields.
- Open `bibo ide` for split editing, the command palette (Ctrl+Shift+P), live diagnostics and Go to Definition (F12).

Requires Python 3.10 or newer and Tkinter for the IDE. The VS Code extension stays at 0.8.0. The suite contains 1227 tests.

## File verification

| File | SHA-256 |
| --- | --- |
| BiboSetup.exe | `718fcd746b8a0823cb8e12426f38b1d8653d8be86bc1754ffa590bbb013b809e` |
| bibo-0.8.0.vsix | `afc1c6bf4f541fdf919ac70f11ff8528387ed2426f467ced4901f566af84dcb4` |
| bibo_lang-2.11.0-py3-none-any.whl | `e704bbaaf16e6dbdec2288a8c84c187fb2050bbee213993504394bddfdd77405` |
| bibo_lang-2.11.0.tar.gz | `0bc4b818f56c68d3ab996f210655567eba2fa60071c2cfb7e5d54d7ba19a0b55` |
