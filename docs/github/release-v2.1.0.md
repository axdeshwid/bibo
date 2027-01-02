# GitHub release: v2.1.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v2.1.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.8.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v2.1.0 - formatter, language server and structured errors

---

## Bibo 2.1.0

Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. The runtime uses Python’s standard library. v2.1.0 is a backward-compatible minor release
focused on developer tools: existing programs written for 2.0.0 keep working.

### Highlights

- **Structured errors and `raise`:** the variable in a `catch` block is now a
  string-compatible error value with `kind`, `message`, `line`, `col`,
  `filename` and `trace` fields. Existing code that prints or joins the catch
  variable keeps working. `raise "message"`, `raise err` and
  `raise("message")` stop or re-raise runtime errors; `raise` is a soft
  keyword, so old variable and function names still work.
- **Binary files:** `files.read_bytes(path)` returns a list of byte values
  (0-255), and `files.write_bytes(path, data)` and
  `files.append_bytes(path, data)` write validated byte lists. Text helpers
  remain UTF-8 and report invalid UTF-8 clearly.
- **Formatter `bibo fmt`:** canonical spacing and indentation while preserving
  comments and multi-line strings. Supports files, folders, `--check` and
  `--stdin`; syntax-error files are reported and left unchanged.
- **Language server `bibo lsp`:** a standard-library LSP server over stdio with
  syntax diagnostics, completion, hover documentation, document symbols, go to
  definition and document formatting. VS Code extension 0.8.0 adds the client
  and the `bibo.lsp` setting.
- **REPL continuations and history:** a finished top-level `if` can be extended
  with `elif` or `else` on the next line, and a finished `try` can be followed
  by `catch` or `finally`. History is saved to `~/.bibo_history` when
  `readline` is available.
- **Continuous differential fuzzing:** `tools/fuzz.py` runs the committed corpus
  in `tests/fuzz_corpus.json`, generated programs and mutations on both engines
  and compares output, error kind, message, line and call trace. CI seeds it
  with the run number every time.
- **Lint and type check CI:** `pyproject.toml` configures `ruff` and `mypy`;
  the new `lint` CI job runs `ruff check .` and `mypy` on Ubuntu 3.13.
- **Website development counter:** every page starts with a slim live counter
  showing days, hours, minutes and seconds since 25 December 2026 (UTC+3), with
  a build-time fallback and English/Turkish labels.
- **Tests and docs:** 699 tests (28 new tests in `tests/test_v21.py`), VS Code
  extension 0.8.0 with 16 helper checks and the real Extension Host test,
  updated language guides, testing guides, blog posts and release notes.

### Upgrading from 2.0.0

No existing program needs to change. Existing `catch` code that treats the
variable as a string keeps working, and `raise` can still be used as a variable
or function name. New projects can opt in to the formatter, language server,
structured error fields and binary file helpers at their own pace.

### Checksums and assets

`BiboSetup.exe` and `bibo-0.8.0.vsix` are built by
`python tools/build_installer.py`. SHA-256 hashes are printed by
`python tools/release_check.py --installer`.
