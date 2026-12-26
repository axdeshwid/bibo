# GitHub release: v0.5.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.5.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` as a release asset (built with `python tools/build_installer.py`).

**Title:** Bibo v0.5.0 - modules, a standard library written in Bibo and a Windows installer

---

## What's new

Bibo v0.5 can use code from other files. `import` loads a module,
`name.member` reads its public names, and the standard library (`math`,
`text`, `lists`, `random`) is written in Bibo itself. On Windows,
`BiboSetup.exe` installs a `bibo` command in one double-click.

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))          # 12
print(t.upper("bibo"))         # BIBO
print(sort([3, 1, 2]))         # [1, 2, 3]

random.seed(99)
print(random.randint(1, 6))    # 4
```

Output:

```text
12
BIBO
[1, 2, 3]
4
```

### Added

- Modules: `import name`, `import name as alias`, `import a, b`,
  `from name import member, member as alias` and `name.member` access.
- Module rules: each module runs once per program, keeps its own global names
  and exports every name that does not start with `_`. Importing the same
  module again returns the same module.
- Lookup order: the standard library (`bibo/lib/`) first, then `name.bibo`
  next to the program file. Standard library names (`lists`, `math`, `random`,
  `text`) are reserved.
- Circular imports stop with `Circular import: a -> b -> a.`
- A standard library written in Bibo:
  - `math`: `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`,
    `power`, `gcd`, `factorial`, `clamp`
  - `text`: `upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`,
    `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`,
    `words`, `join`, `reverse`
  - `lists`: `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`,
    `sort`, `unique`
  - `random`: `seed`, `random`, `randint`, `choice`, `shuffle` (a small
    deterministic generator for games and tests, not for passwords)
- `error(message)` built-in. It stops the program with a runtime error, and
  the standard library uses it for wrong argument types and values.
- Calling the result of a call directly: `make_adder(5)(3)`.
- Windows installer `BiboSetup.exe` (asset below). It checks for Python 3.10+,
  extracts Bibo to `%LOCALAPPDATA%\Programs\Bibo`, adds that folder to the user
  PATH, creates a Start Menu shortcut and registers an uninstaller in Windows
  Settings. Silent options: `/S`, `/D=<folder>`, `/NOPATH`, `/NOSTARTMENU`,
  `/NOREG`; `uninstall.exe /UNINSTALL /S` removes it.
- `pyproject.toml` so `pip install .` installs the `bibo-lang` package with the
  standard library and a `bibo` command. It is not published on PyPI.
- New examples: `examples/modules.bibo`, `examples/word_stats.bibo`,
  `examples/guess_number.bibo`.

### Changed

- `bibo.cmd` sets `PYTHONPATH` from its own folder instead of changing the
  current directory, finds Python through `py -3` or `python` and checks for
  3.10+, and works from any folder.
- `python -m bibo --help` shows `bibo` in its usage and notes the
  `python -m bibo` fallback for the source folder.
- The REPL banner suggests `import math`, and imports work in the REPL.
- Errors inside an imported module show that module's file, line, column and
  source line.
- `import`, `from` and `as` are keywords and cannot be used as variable names.
- Benchmark numbers were re-measured; speed is about the same as v0.4.0.

### Installer

For this release the installer is the main new way to try Bibo on Windows:

1. Download `BiboSetup.exe` from the assets below and run it.
2. If Python 3.10+ is missing, use the "Get Python" button, install Python
   with "Add python.exe to PATH", then run the installer again.
3. Open a new terminal and run `bibo --version`, `bibo examples\hello.bibo`
   or `bibo`.

The installer installs in `%LOCALAPPDATA%\Programs\Bibo` and does not download
anything itself. To remove it, use Windows Settings -> Apps -> Bibo ->
Uninstall, or run `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S`.

### Speed

Windows, Python 3.11.6, best of 3 runs, process startup included:

| Benchmark | Bibo v0.4.0 | Bibo v0.5.0 | CPython 3.11 | Ratio (v0.5.0) |
|---|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 1.405 s | 1.431 s | 0.075 s | ~19x slower |
| `while` loop, 200,000 iterations | 0.768 s | 0.758 s | 0.086 s | ~9x slower |

v0.5.0 keeps the v0.4.0 bytecode compiler and stack VM, so the times are about
the same. Each instruction is still executed by Python code, so CPython
remains faster on pure computation. See `tools/benchmarks/README.md` for details.

### Tests

`python -m unittest` runs 390 tests and all pass. `python tools/self_check.py`
runs the same checks with a short summary, and
`python tools/benchmarks/run_benchmarks.py` reproduces the table above.

### Upgrading from v0.4.0

- `import`, `from` and `as` are keywords now; programs that used them as
  variable names need another name.
- Local files named `lists.bibo`, `math.bibo`, `random.bibo` or `text.bibo`
  are not imported as modules, because standard library names are reserved.
  Rename the local file if you want to import it.
- `python -m bibo --help` now prints `bibo` in the usage lines; scripts that
  matched the old `python -m bibo <file.bibo>` text need updating.
- Everything else in v0.4.0 works as before, and calling the result of a call
  now works too.

**Full changelog:** [CHANGELOG.md](https://github.com/axdeshwid/bibo/blob/main/CHANGELOG.md)

**Compare:** [v0.4.0...v0.5.0](https://github.com/axdeshwid/bibo/compare/v0.4.0...v0.5.0)
