# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)

**English** | [Türkçe](README.tr.md)

> New to Bibo and speak Turkish? [`docs/tr/getting-started.md`](docs/tr/getting-started.md) is a step-by-step beginner guide (in Turkish), with a ready-to-edit `first_program.bibo` and a double-clickable `bibo.cmd` launcher.

**Website: [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/)** shows every web release with a live browser preview and its source code, the full release timeline, speed and ease comparisons and a short language tour. The site has a **[Bibo Blog](https://axdeshwid.github.io/bibo/blog/)** for release posts and uses Bibo's own teal and mint design with a Light/Dark/System theme switch. The website is built by Bibo itself: [`docs/website/site.bibo`](docs/website/site.bibo) and the templates in [`docs/website/templates/`](docs/website/templates/) produce it on every push to `main`. It is bilingual: English at the root and Turkish under `tr/`, with a language switch on every page.

Bibo is a small programming language written from scratch in Python. I started it to learn how programming languages work, and I am growing it in public one version at a time.

The implementation is about 10,800 lines of Python 3.10+ with no dependencies: a lexer, a parser, a bytecode compiler, a reference stack VM, a fast Python backend, `web` and `sqlite` standard library engines, a template engine, a REPL and a module loader. The standard library is about 1,900 lines of Bibo in ten modules (`math`, `text`, `lists`, `random`, `maps`, `files`, `json`, `time`, `web`, `sqlite`), and the test suite has 648 tests. The VS Code extension in `tools/vscode/` has its own 12 Node.js checks.

**Current version: v1.1.0** is the latest release. The language, compiler, virtual machine, standard library and benchmark numbers are the same stable v1.0.0 runtime (fast `bibo/launcher.py`, 0.8x-1.1x of CPython on the compute benchmarks and 0.055 s launcher startup through the launcher; the `python -m bibo` startup row stays as a 1.6x reference). This release adds the Bibo Blog, the new teal and mint website design with a Light/Dark/System theme switch, the Python-style installer wizard with the real Bibo logo and Bibo Language 1.1.0 entry in Windows Installed apps, the VS Code extension 0.6.0 with the Bibo `[B]` file icon, a cleaner repository layout, issue templates and a security policy. Changes for each release are listed in [CHANGELOG.md](CHANGELOG.md).

Version labels such as v0.10.0 and v0.12.0 elsewhere in the repository are historical: they mark the release that introduced a web feature, the old release notes in `docs/github/` and the benchmark files kept for comparison. They are not the current version. v1.1.0 includes all of those features, and the latest benchmark results are in `tools/benchmarks/results/v1.0.0-python.json` and `v1.0.0-vm.json`. The VS Code extension is versioned separately (0.6.0); the language and installer report `1.1.0`.

## Bibo vs Python at a glance

Want to compare Bibo with Python quickly? Start here:

- **[COMPARISONS.md](docs/comparisons.md)**: speed and ease tables, what Bibo makes easier and where Python is still better.
- **[Benchmarks](tools/benchmarks/README.md)**: benchmark programs, methodology and raw results in `tools/benchmarks/results/`.
- **[Ease comparison](docs/comparisons/ease.md)**: the same small web app in Bibo and Python side by side, with line counts and real error output.

| Quick comparison | Bibo main branch | Python 3.11 | Source |
|---|---:|---:|---|
| Recursive `fib(25)` | 0.086 s | 0.077 s | [benchmarks](tools/benchmarks/README.md) |
| `while` loop, 200,000 iterations | 0.074 s | 0.088 s | [benchmarks](tools/benchmarks/README.md) |
| Launcher startup | 0.055 s | 0.057 s | [benchmarks](tools/benchmarks/README.md) |
| Small web app code size | 36 lines (22 code) | 63 lines (52 code) | [docs/comparisons/bibo/hello_web.bibo](docs/comparisons/bibo/hello_web.bibo) vs [docs/comparisons/python/hello_web.py](docs/comparisons/python/hello_web.py) |
| Dependencies for that web app | none, `web` is built in | standard library only in the compared file; Flask/FastAPI need pip | [docs/comparisons/ease.md](docs/comparisons/ease.md) |

Bibo does not have Python's ecosystem, but through its launcher the fast backend now runs the benchmark programs in 0.8x to 1.1x of CPython's time. It is a small, readable language built from scratch for learning, small scripts and web apps whose whole implementation you can study. The web route style is Bibo's own: routes are a map, handlers are functions, templates escape values by default, and a complete notebook website in [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo) shows templates, static files, SQLite, sessions and a JSON API working together.

## About this project

I am building Bibo to learn how languages are made, so the code is kept small enough to read from start to finish. A few choices follow from that goal:

- The implementation is eighteen small Python files with plain code and no parser generator.
- The standard library is written in Bibo itself (`bibo/lib/`), so it uses the same engines as your programs and doubles as reading material; only the low-level `web` and `sqlite` helpers use Python's standard library.
- Blocks use `{ }` only, so indentation does not matter. A line can continue on the next line after an operator, inside `( )` / `[ ]` or inside a map literal.
- Bibo is less strict than Python in small ways: any value can be a condition (`0`, `""`, `[]`, `{}` and `null` count as false), `+` joins text with numbers, and `*` repeats text and lists.
- Errors show the file, line, column, the source line and the exact character. When the error is inside an imported module, the file shown is that module.
- Every release includes tests, examples and a benchmark, and the numbers in the docs are the ones that were measured.

With the default fast backend and the v1.0 launcher, Bibo runs the benchmarks below in 0.8x to 1.1x of CPython's time (process startup included), down from about 3 to 40 times slower in v0.6.0. The `python -m bibo` fallback adds Python's `runpy` startup cost and is reported separately. It still does not introduce a new programming paradigm. If you need maximum speed or a large ecosystem today, Python, JavaScript or Rust are better tools. Bibo is meant for learning, small scripts and anyone curious about how a compiler, a virtual machine, a second execution backend and a tiny web framework work.

## What is new in v1.1.0

- **Bibo Blog:** the website has a separate blog section at [axdeshwid.github.io/bibo/blog](https://axdeshwid.github.io/bibo/blog/) with a card-based latest posts list. The Bibo 1.0.0 release post lives at [blog/2026/12/26/Bibo-1.0.0](https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/) and has Open Graph and Twitter cards with the Bibo 1.0.0 social image
- **New website design:** every main page and blog page uses Bibo's teal and mint palette, self-hosted Space Grotesk and Manrope fonts, rounded cards, a compact sticky header with pill navigation and a Light/Dark/System theme switch that is shared across the site
- **Python-style installer wizard:** `BiboSetup.exe` has Install Now and Customize installation pages, Optional Features, Advanced Options, a progress log and a Setup was successful finish page; the header uses the real Bibo `[B]` logo, and the installer and uninstaller use `tools/installer/bibo.ico`
- **Windows Installed apps:** the installer registers **Bibo Language 1.1.0** under publisher Bibo Language with install date, URLs, version fields and the Bibo icon, so searching for `bibo` in Windows Settings -> Installed apps finds it
- **VS Code extension 0.6.0:** adds the Bibo `[B]` file icon for `.bibo` files in the Explorer, along with syntax highlighting, the Run button, the REPL command and Code Runner support (12 Node.js checks); download `bibo-0.6.0.vsix`
- **Repository and project files:** the root now keeps only `bibo/`, `docs/`, `examples/`, `tests/`, `tools/` and the essential files; the website is in `docs/website/`, the launcher in `bibo/launcher.py`, the extension in `tools/vscode/` and the installer source in `tools/installer/`
- **Issues and security:** `.github/ISSUE_TEMPLATE/` has Bug report and Feature request forms, and [`SECURITY.md`](SECURITY.md) explains how to report security problems privately through GitHub Security Advisories
- **Tests:** the suite has 648 tests, including the bilingual website, blog, social card, redirects, theme switch and new site design checks

## What is in v1.0.0

- **Fast launcher (`bibo/launcher.py`):** `bibo.cmd` and the benchmark harness run the CLI with `python -S bibo/launcher.py`, skipping Python's `runpy` and `site` startup work. `python -m bibo` stays as a fallback
- **v1.0 speed results:** through the launcher every compute benchmark is 0.8x-1.1x of CPython 3.11 (`fib(25)` 0.086 s vs 0.077 s, loops 0.074-0.075 s, closures 0.081 s, string build 0.058 s, map ops 0.103 s) and launcher startup is 0.055 s vs 0.057 s; all v1.0 targets are met. The `python -m bibo` startup row (0.094 s, 1.6x) stays in the docs as a reference
- **Final speed work:** pure-integer twins share one depth check across self-calls in the same statement, and top-level calls to a leaf function returned by a known factory skip the generic call checks; error lines, columns, traces and recursion limits stay identical to the VM
- **Tests:** 648 tests on both engines; `tests/test_v10.py` adds cases for leaf factory calls, shared depth-check errors and the fast launcher
- **Request body limits:** `web.max_body_size(app, bytes)` caps request bodies and uploads with `413 Payload too large` (2 MB by default; `0` or `null` turns the limit off). The local server checks `Content-Length` before reading the body and `web.handle` follows the same rule; `web.on_error(app, 413, fn)` customizes the page
- **CSRF protection:** `web.csrf_token(req)`, `web.csrf_field(req)` and `web.check_csrf(req)` protect session forms; the token can come from a form `_csrf` field, a JSON body's `_csrf` or the `X-CSRF-Token` header. Bibo Notes now includes the hidden field in its forms, checks every form POST and shows a 403 page for missing or wrong tokens
- **Password helpers:** `web.password_hash(password, iterations = 200000)` and `web.verify_password(password, stored)` hash and check passwords with PBKDF2-HMAC-SHA256 and a random salt; they are small helpers for your own table, not a user account system
- **Template `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}` renders the `else` branch only when the loop is empty, for lists, strings, map keys, sets and pair loops
- **Files helpers:** `files.is_file(path)` and `files.is_dir(path)` tell files and folders apart
- **VS Code extension 0.5.0:** highlights the new web and files helper names along with the v0.11.0 syntax
- **Tests:** `tests/test_v12.py` adds 14 tests on both engines (body limits, live server 413, CSRF in forms/JSON/headers, for-else, passwords, files helpers, 100 random language-pack expressions and 40 random finally flows); the suite then had 643 tests and `bibo test v12 -v` runs the group
- **Showcase:** the website gains a v0.12.0 `web-hardening` entry with a self-contained preview and the notes, `web.bibo` and `files.bibo` sources
- **Sets:** ordered sets written as `{1, 2, 3}` (an empty `{}` stays a map; `set()` makes an empty set), with `|` union, `&` intersection, `-` difference and `^` symmetric difference, `add` / `remove` / `discard`, `len`, `in`, `for`, equality, printing as `{1, 2}` or `set()`, template support and clear errors for lists or maps inside a set
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<`, `>>` and their augmented forms on whole numbers, with Python-like precedence, two's-complement negatives and errors for booleans, decimals and negative shifts
- **Slice steps:** `items[start:end:step]` for lists and strings, including omitted parts, negative steps and a friendly error for a zero step
- **`finally`:** `try { ... } catch err { ... } finally { ... }` and `try { ... } finally { ... }`; the finally block runs on normal flow, errors, `return`, `break`, `continue` and `exit()`, and an error in finally replaces the earlier one. Both engines produce the same error line and call trace
- **`json` module:** `json.parse(text)`, `json.stringify(value)` and `json.stringify(value, true)` / `json.pretty(value)`; sets and functions give a clear error. The website now reads benchmark JSON with `json.parse`
- **`time` module:** `time.timestamp()`, `time.today()`, `time.now()` (a map of date and time parts), `time.clock()` for timing code and `time.sleep(seconds)`
- **VS Code extension 0.4.0 added:** highlighting for `finally`, the bitwise operators and the set built-ins
- **Language pack tests:** `tests/test_v11.py` adds 20 tests for the language pack on both engines; `bibo test v11 -v` runs the group on its own
- **Project website built by Bibo itself:** [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/) is produced by [`docs/website/site.bibo`](docs/website/site.bibo) and the templates in [`docs/website/templates/`](docs/website/templates/), not by a Python site generator. The same Bibo program reads the repository files, parses JSON, renders HTML and writes the static pages to `_site/`; `.github/workflows/pages.yml` deploys it. The showcase includes the v0.10.0 entry `bibo-website` that explains how this page is built, with the real sources
- **Bibo commands:** `bibo run file.bibo`, `bibo serve examples/web/notes_site.bibo 8080` and `bibo test v10 -v` work without typing `python -m ...`. On Windows the source-folder launcher does the same as `bibo.cmd run ...`, `bibo.cmd serve ...` and `bibo.cmd test ...` before installing anything; `python -m bibo` stays as a fallback
- **New helpers built for the website:** `files.make_dir`, `files.list_dir`, `files.copy`, `files.remove`, `web.json_parse`, `web.escape` and `web.today` are now part of the standard library
- **Faster fast backend:** typed locals, pure-integer twins for recursive and loop functions, shared depth checks, direct leaf factory calls, typed lists and maps with inline lookup/store paths, direct Python function calls and the fast launcher bring the eight compute benchmarks to 0.8x-1.1x of CPython and launcher startup to 0.055 s; all v1.0 speed targets are met. The reference VM stays as the oracle and the test suite compares both engines
- **Complete template engine:** `{{ value }}` with automatic HTML escaping, filters (`raw`, `upper`, `lower`, `trim`, `title`, `length`, `join`, `replace`, `default`), `{% if %}` / `{% elif %}` / `{% else %}`, `{% for %}` with `loop.index`, `first`, `last` and `length`, `{% include %}`, and `{% extends %}` / `{% block %}` inheritance. `web.set_templates(folder)` and `web.render_file(name, values)` load template files
- **Static files:** `web.static(app, "/static", "public")` serves CSS, JavaScript, images and other files with correct content types, safe path checks and 404 handling
- **Cookies, sessions and flash messages:** request `cookies` map, `web.cookie` / `web.delete_cookie`, signed server-side sessions with `web.sessions(app, folder, secret)`, `req["session"]`, and one-time messages with `web.flash` / `web.flashes`
- **Middleware and custom errors:** `web.before(app, fn)` can stop a request early, `web.after(app, fn)` can change every response, `web.on_error(app, status, fn)` makes custom 404/500 pages, and `web.log_requests(app, true)` logs requests
- **Better routing:** `{name}` parameters, `{path...}` wildcard segments, `web.mount(app, "/api", routes)` route groups and automatic 405 for wrong methods
- **File uploads:** `multipart/form-data` is parsed into `req["files"]`; `web.upload`, `web.upload_text` and `web.save_upload` save or read uploaded files
- **SQLite standard library module:** `sqlite.open`, `sqlite.execute`, `sqlite.query`, `sqlite.last_id` and `sqlite.close` wrap Python's built-in `sqlite3` with safe `?` parameters and Bibo-friendly errors
- **Bibo Notes example website:** [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo) with templates, static CSS/JS, SQLite storage, sessions, flash messages, search, edit/delete, a JSON API and a custom 404 page. Run `bibo serve examples/web/notes_site.bibo 8080`
- **Still simple and dependency-free:** routes remain a Bibo map and handlers remain ordinary functions. `web.app({...})`, `web.input`, `web.html`, `web.text`, `web.json`, `web.redirect`, `web.handle`, `web.serve`, `web.get`, `web.post` and `web.fetch` all keep working
- **Both engines:** every new web feature and the SQLite module are tested on the fast Python backend and the reference VM in `tests/test_v08.py` and `tests/test_v09.py`. The suite now has 648 tests, including `tests/test_website.py` for the project website, `tests/test_v10.py` for helpers, commands and fast-backend optimizations, `tests/test_v11.py` for the language pack and `tests/test_v12.py` for the web hardening helpers
- **Guides:** [`docs/web.md`](docs/web.md) in English and [`docs/tr/web.md`](docs/tr/web.md) in Turkish cover every feature with examples
- **Comparison hub:** [`docs/comparisons.md`](docs/comparisons.md), [`docs/comparisons/ease.md`](docs/comparisons/ease.md) and runnable [`docs/comparisons/bibo/hello_web.bibo`](docs/comparisons/bibo/hello_web.bibo) vs [`docs/comparisons/python/hello_web.py`](docs/comparisons/python/hello_web.py) stay near the top of this README
- **Bibo-built project website:** [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/) is generated by Bibo itself: [`docs/website/site.bibo`](docs/website/site.bibo) reads the changelog, benchmarks, comparisons and examples, fills the templates in [`docs/website/templates/`](docs/website/templates/) and writes the static site; `.github/workflows/pages.yml` deploys it. English pages live at the root and a full Turkish edition lives under `tr/`, with a language switch on every page. Future web releases are added to `showcase_entries()` (and `showcase_translations()` for Turkish) in `docs/website/site.bibo`; see [`docs/website.md`](docs/website.md)

### Performance (updated on the main branch)

- **Fast Python backend by default:** the AST is compiled to Python source and run by CPython (`bibo/pybackend.py`). Bibo functions are plain Python functions carrying their Bibo name and arity, so generated calls go straight to them; top-level variables that no function reads stay Python locals and are published at the end; a small static analysis finds locals that always hold an `int`, a `str`, a `list`, a `dict` or a fixed-size int list, so their arithmetic and comparisons skip runtime type guards. Self-recursive and loop functions get a pure-integer twin that runs with plain Python ints and still checks Bibo's call-depth limit, sharing one check across self-calls in the same statement; top-level calls to a leaf function returned by a known factory skip the generic call checks; constant list indexes and map lookups/stores have inline fast paths; a `while` condition caches the int type check of a loop-invariant local once before the loop. Everything else goes through the shared helpers in `bibo/runtime.py`, so error messages stay identical
- **Reference VM kept as the oracle:** `bibo --vm file.bibo`, `run(..., backend="vm")` and the test suite's parity checks run the stack VM. It got faster in v0.7.0 (fused compare-and-jump instructions, inlined integer paths, precomputed function arity, no frame allocation for leaf functions) and shares the improved runtime helpers
- **`bibo --emit-python file.bibo`** prints the Python code the fast backend generates, so you can read what the compiler produces
- **Faster startup:** lazy imports, plain slot-based AST and token classes, a lightweight token type instead of `enum.Enum`, no `types` or `keyword` import for function objects, no `__future__`, `typing`, `pathlib`, `dataclasses` or `unicodedata` work on the default startup path (type-only names in `runtime.py` and `pybackend.py` are quoted strings), the CLI reads source files as bytes instead of loading the UTF-8 BOM codec, and compiled helper names are plain ASCII. The v1.0 launcher (`bibo/launcher.py`) runs the CLI with `python -S` and without `runpy`; `bibo.cmd` uses it after cmd's own PATH lookup. Launcher startup is 0.055 s against 0.057 s for CPython, while the `python -m bibo` fallback stays at 0.094 s because Python's `runpy` loads extra modules first
- **Error parity:** the fast backend keeps a source map for every generated Python line, so runtime errors report the same message, line, column, call trace, module file and source line as the VM. Undefined-name hints also never suggest the missing name itself
- **Parity tests and fuzzing:** `tests/test_v07.py` compares both engines on every example, benchmark, error case, module case, evaluation-order case and 120 deterministic random expressions; `tests/test_v12.py` adds 100 random language-pack expressions (bitwise, sets, slice steps) and 40 random finally flows; `tests/test_v10.py` adds regression tests for the fast-backend optimizations on both engines, including shared depth-check errors, leaf factory calls and the fast launcher
- **Benchmark harness:** eight programs plus a launcher startup row and a `python -m bibo` startup reference row, warm-ups, median and MAD, process startup included, JSON output with `--json`, and `--backend python|vm`. Current v1.0.0 results are in `tools/benchmarks/results/v1.0.0-python.json` and `v1.0.0-vm.json`; the earlier v0.10.0 and baseline files stay for history
- **Benchmarks:** in v1.0.0 `fib(25)` is 0.086 s against 0.077 s for CPython (1.1x slower, 19.1x faster than the v0.6.0 VM) and the 200,000-iteration loop is 0.074 s against 0.088 s. Across the eight compute benchmarks the fast backend runs in 0.8x to 1.1x of CPython's time through the launcher (it was 1.3x to 1.7x slower in v0.10.0), and launcher startup is 0.055 s against 0.057 s. All v1.0 speed targets are met; the `python -m bibo` startup rows stay in the tables as a reference

Bibo v1.0.0 includes every language feature from v0.6.0:

- Maps: `{"name": "Sam", "age": 18}`, `user["name"]`, `user["age"] = 19`, `len(user)`, `"name" in user`, `for key in user`, equality and truthiness. Keys are strings. The `maps` module adds `keys`, `values`, `items`, `get` and `remove`
- Slicing: `items[1:3]`, `items[:2]`, `items[2:]`, `items[::2]`, negative steps like `items[::-1]`, on lists and strings
- Sets: `{1, 2, 3}`, `set()`, `set(list or string)`, `add`, `remove`, `discard`, `|`, `&`, `-`, `^`, `len`, `in`, `for`, equality and `type(s) == "set"`
- Operators: `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`, `in` / `not in`, `**`, bitwise `& | ^ ~ << >>` and chained comparisons such as `0 <= x < 10`. Bibo uses `//` for comments, so floor division is `math.idiv(a, b)`
- `try { ... } catch err { ... }` catches runtime errors and gives the message as a string to `err`; an optional `finally { ... }` block always runs (also without `catch`). Uncaught errors add `called from line N, in function` lines, and typo hints such as `Did you mean 'total'?`
- Default parameters (`fn greet(name, greeting = "Hello")`) and unpacking (`a, b = [1, 2]`). Default values are evaluated once, when the function is defined
- f-strings (`f"Hello, {name}!"`) and triple-quoted strings (`"""..."""`) that can span several lines
- `for` loops over `range(...)` use a lazy iterator and no longer build the whole list first; `range(...)` used as a value still returns a normal list
- Standard library: ten modules including the new `json` (`parse`, `stringify`, `pretty`) and `time` (`timestamp`, `today`, `now`, `clock`, `sleep`), plus `files`, `lists`, `maps`, `math`, `random`, `sqlite`, `text` and `web`
- Built-ins: `is_number(value)` and `exit(code?)`; `args` holds the command-line arguments after the script name
- VS Code extension 0.5.0 highlights `try`, `catch`, `finally`, `is_number`, `exit`, `**`, bitwise operators, set built-ins, the augmented assignment operators and the new web and files helper names
- Code Runner support in the VS Code extension: when Code Runner is installed and a `.bibo` file is opened, the extension adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension` in your user settings (only if you have not set a `.bibo` entry yourself), so Code Runner's **Run Code** button runs Bibo files too. Code Runner's other defaults stay as they are
- A warning with the download link when Bibo is not installed: the Bibo play button and **Bibo: Open Bibo REPL** show where to download `BiboSetup.exe` and offer an **Open download page** button
- VS Code extension `axdeshwid.bibo` 0.5.0 in `tools/vscode/`: syntax highlighting for `.bibo` files and a play button in the editor title that saves and runs the current file in a terminal
- **Bibo: Open Bibo REPL** command in the VS Code Command Palette and a `bibo.executable` setting for choosing a launcher
- `BiboSetup.exe` uses a Python-style setup wizard: **Install Now** on the first page, or **Customize installation** for Optional Features (including the VS Code extension when VS Code is found) and Advanced Options (PATH, Start Menu shortcut, install location). Silent installs keep `/S`, `/D=`, `/NOPATH`, `/NOSTARTMENU`, `/NOREG` and `/NOVSCODE`; the uninstaller removes the extension again
- `bibo-0.5.0.vsix` is attached to the release (built into `dist/` by `python tools/build_vscode_extension.py`) and can be installed by hand with `code --install-extension bibo-0.5.0.vsix` or **Extensions: Install from VSIX...** in VS Code
- Modules: `import math`, `import text as t`, `import lists, random`, `from math import sqrt, pi as circle`, and `module.member` access
- A standard library written in Bibo in `bibo/lib/`: `math`, `text`, `lists`, `random`, `maps` and `files`
- Module rules: a module runs once per program, keeps its own global names, and exports every name that does not start with `_`. The standard library is searched before the program folder
- `error("message")` stops the program with a readable message; errors inside a module show that module's file and line
- Calling the result of a call: `make_adder(5)(3)`
- Windows installer `BiboSetup.exe` (Start Menu shortcut, a `bibo` command on PATH, uninstall from Windows Settings) and `pip install .` for a `bibo` command
- `bibo.cmd` in the project folder now works from any folder and finds Python through `py -3` or `python`
- Variables; comments with `#` or `//`; numbers, strings, booleans (`true`, `false`, `True`, `False`) and null (`null`, `None`)
- Lists: `[1, 2, 3]`, indexing (`items[0]`, `items[-1]`), slicing, index assignment (`items[0] = 5`), unpacking and `+` for joining lists
- Strings with indexing and slicing, escape sequences, repetition (`"ab" * 3`), f-strings and triple-quoted strings
- Operators: `+ - * / % **`, comparisons (`== != < <= > >=`, chained), `in` / `not in`, augmented assignment, `and`, `or`, `not`
- Truthiness: `if`, `while`, `and`, `or` and `not` accept any value; `0`, `0.0`, `""`, `[]`, `{}`, `false` and `null` are false
- `+` joins values as text when either side is a string; `*` repeats strings and lists with a whole number on either side
- `if`, `elif`, `else if`, `else` with `{ ... }` blocks; indentation is free and expressions can span lines after an operator or inside brackets
- `while` loops and `for x in list { ... }` loops (lists, strings and maps), both with `break` and `continue`
- Functions: `fn name(a, b, c = 1) { ... return ... }`, default parameters, first-class values, recursion up to 1,000 nested calls, closures, local scopes
- A bytecode compiler and a reference stack virtual machine with fused instructions, plus the default fast Python backend
- Built-in functions: `print`, `input`, `len`, `type`, `str`, `num`, `is_number`, `append`, `pop`, `range`, `error`, `exit`; `args` holds the script arguments
- An interactive shell (REPL) that continues lines after a trailing operator or keyword and accepts imports
- Error messages with file, line, column and a `^` pointer

## Quick start

Requires Python 3.10 or newer.

### On Windows: the installer

Download `BiboSetup.exe` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and double-click it. The installer:

- checks whether Python 3.10 or newer is available (`py -3` or `python`) and offers a button to open python.org if it is missing;
- extracts Bibo to `%LOCALAPPDATA%\Programs\Bibo`, including the standard library, examples, Turkish guides and this README;
- adds that folder to your user PATH, so `bibo` works in a new terminal window;
- creates a "Bibo" shortcut in the Start Menu and registers **Bibo Language 1.0.0** in Windows Settings -> Installed apps (search for `bibo`), with the Bibo icon and a working uninstall entry;
- installs the Bibo extension into VS Code when VS Code is found (stable or Insiders), so `.bibo` files get syntax highlighting and a play button.

Open a **new** terminal after installing, then run:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
```

The installer also takes `/S` (silent), `/D=<folder>` (install somewhere else), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` and `/NOVSCODE` (skip PATH, shortcut, registry or the VS Code extension). To remove it silently, run `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S`. If a silent install fails, it writes `%TEMP%\BiboSetup-error.log` and exits with code 1.

### In VS Code

When the installer finds VS Code, it adds the Bibo extension. Open VS Code again (or run **Developer: Reload Window** if it was already open), then open any `.bibo` file. `.bibo` files show the Bibo `[B]` file icon in the Explorer, alongside the Python icon for `.py` files. You get syntax highlighting and a play button in the editor title; it saves the file and runs it in a terminal, so programs using `input()` work. **Bibo: Open Bibo REPL** from the Command Palette opens the interactive shell.

If Code Runner is also installed, its **Run Code** button works with `.bibo` files too. When a `.bibo` file is opened, the Bibo extension adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension` in your user settings, unless you have already set a `.bibo` entry in user, workspace or folder settings. Code Runner's other defaults stay as they are. Code Runner runs the command in its Output panel by default, where `input()` does not work; for programs that read input, either set `code-runner.runInTerminal` to `true` or use the Bibo play button, which always opens a terminal.

If Bibo itself is not installed (for example when you installed only the extension), the Bibo play button and **Bibo: Open Bibo REPL** show a warning with the download link and an **Open download page** button.

If the installer did not find VS Code or you skipped the extension, download `bibo-0.6.0.vsix` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and install it with:

```bash
code --install-extension bibo-0.6.0.vsix
```

In VS Code you can also use **Extensions: Install from VSIX...** and pick the downloaded file. To remove the extension later, run `code --uninstall-extension axdeshwid.bibo`.

To build the extension from the source folder instead:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.6.0.vsix
```

### From the source folder

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo

# Run a program and start the interactive shell (Windows launcher)
bibo.cmd run examples\hello.bibo
bibo.cmd

# Run the test suite with Bibo's own command
bibo.cmd test

# Print the Python code generated by the fast backend
bibo.cmd run --emit-python examples/hello.bibo

# Run with the reference stack VM instead
bibo.cmd run --vm examples/hello.bibo

# Compare speed with CPython
python tools/benchmarks/run_benchmarks.py
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5
```

On Windows, where `python` is not on your PATH, `bibo.cmd` runs Bibo for you, so `bibo.cmd run examples\hello.bibo` works even before installing anything. On Linux and macOS (or anywhere without the Windows launcher), write `python -m bibo` in place of `bibo.cmd`, or run `pip install .` once and use `bibo` everywhere: `bibo test v08 -v`, `bibo run examples/hello.bibo`, `bibo serve examples/web/notes_site.bibo 8080`.

### With pip

```bash
pip install .
bibo --version
bibo run examples/hello.bibo
bibo test v08 -v
```

This installs the `bibo-lang` package, the standard library files and a `bibo` command from a clone of this repository. Remove it with `pip uninstall bibo-lang`. The package is not published on PyPI.

### Building the installer yourself

```bash
python tools/build_installer.py
```

This needs the C# compiler that comes with .NET Framework 4.x (`csc.exe` on Windows). It writes `dist/BiboSetup.exe` and rebuilds `dist/bibo-0.6.0.vsix` with `tools/build_vscode_extension.py`, then embeds both in the installer. Nothing extra is downloaded.

### Hello, Bibo!

```bibo
# hello.bibo
print("Hello, Bibo!")

name = input("What is your name? ")
print("Hello, " + name + "!")

age = num(input("How old are you? "))

if age >= 18 {
    print("Welcome aboard!")
} else {
    print("Keep learning, you'll get there!")
}
```

Save it as `hello.bibo` and run `bibo run hello.bibo` (or `bibo hello.bibo`; in the Windows source folder without installing, `bibo.cmd run hello.bibo`).

### Functions

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

## Language guide

### Comments

Bibo has two comment styles. Both ignore everything from the comment marker to the end of the line:

```bibo
# This is a comment.
// This is also a comment.
print("Hello")  # comments can follow code
```

### Values and variables

| Type | Examples | `type(x)` returns |
|---|---|---|
| Number | `42`, `3.14`, `-7` | `"number"` |
| String | `"hello"`, `'hello'` | `"string"` |
| Boolean | `true`, `false` (also `True`, `False`) | `"bool"` |
| Null | `null` (also `None`) | `"null"` |
| List | `[1, 2, 3]`, `[]` | `"list"` |
| Map | `{"name": "Sam", "age": 18}`, `{}` | `"map"` |
| Set | `{1, 2, 3}`, `set()` | `"set"` |
| Function | `fn add(a, b) { ... }`, `print` | `"function"` |
| Module | `import math`, then `math` | `"module"` |

```bibo
name = "Bibo"
year = 2026
pi = 3.14
is_fun = true
nothing = null

year = year + 1       # variables can be reassigned
```

Variable names may contain letters, digits and underscores, and cannot start with a digit or be a keyword. Unicode letters work too: `café = 16` is a valid variable name.

Built-in functions and functions defined with `fn` are ordinary variables. Defining `fn len(x) { ... }` or assigning to `len` replaces the built-in. Avoid names like `print` or `len` for your own variables unless you mean to replace them.

### Operators

From highest precedence to lowest:

| Precedence | Operators | Meaning |
|---|---|---|
| 1 | `( ... )`, `name(...)`, `value[index]`, `value[start:end:step]`, `module.member` | grouping, function calls, indexing, slicing, member access |
| 2 | `**` | power (right-associative: `2 ** 3 ** 2` is `2 ** 9`) |
| 3 | `-x`, `~x` | unary minus, bitwise not |
| 4 | `*`, `/`, `%` | multiplication, division, modulo |
| 5 | `+`, `-` | addition, subtraction (`+` also joins text and lists) |
| 6 | `<<`, `>>` | bit shifts |
| 7 | `&` | bitwise and, or set intersection |
| 8 | `^` | bitwise xor, or set symmetric difference |
| 9 | `|` | bitwise or, or set union |
| 10 | `<`, `<=`, `>`, `>=`, `==`, `!=`, `in`, `not in` | comparisons, which can be chained |
| 11 | `not` | logical not |
| 12 | `and` | logical and (short-circuits) |
| 13 | `or` | logical or (short-circuits) |
| 14 | `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=` | assignment (a statement, not an expression) |

Notes:

- `not x == 5` means `not (x == 5)`, and `x + 1 == 6` means `(x + 1) == 6`.
- **Power:** `2 ** 10` is `1024`. `**` binds tighter than unary minus, so `-2 ** 2` is `-4` while `(-2) ** 2` is `4`. A negative exponent gives a decimal result (`2 ** -1` is `0.5`). `(-1) ** 0.5` is an error because the result is not a real number.
- `//` starts a comment in Bibo (`7 // 2` is just a comment line). For whole-number division rounded down, use `math.idiv(7, 2)`.
- **Chained comparisons:** `0 <= x < 10` means `0 <= x and x < 10`, but `x` is evaluated only once. Later operands are only evaluated while the comparisons so far are true. Any comparison can be chained, including `in` and `not in`: `0 < count in [1, 2, 3]`.
- **`in` and `not in`:** `2 in [1, 2, 3]` checks list items with the same equality rules as `==`; `"bi" in "bibo"` checks a piece of text (the left side must be a string); `"name" in user` checks map keys; `2 in {1, 2}` checks set items. The right side must be a list, a string, a map or a set; other values give an error.
- **Augmented assignment:** `total += 1` is short for `total = total + 1`. `-=`, `*=`, `/=`, `%=` and the bitwise forms `&=`, `|=`, `^=`, `<<=`, `>>=` work the same way, on variables and on list or map elements (`items[0] += 5`, `user["age"] += 1`). For an element, the list or map and the index are evaluated only once. `items += [4]` creates a new list (like `items = items + [4]`), so other variables that point to the old list do not change.
- `and` and `or` are short-circuiting and return one of their operands, like in Python: `print(0 or 5)` prints `5`, and `print("a" and 2)` prints `2`. The right side is only evaluated when it is needed. `not` always returns `true` or `false`.
- Any value can be used as a condition. `false`, `null`, `0`, `0.0`, `""`, `[]`, `{}` and `set()` are false; every other value is true. So `if items { ... }` runs when the list is not empty, and `if user { ... }` runs when the map has keys.
- `==` compares values. Values of different types are never equal (`1 == "1"` is `false`, `1 == true` is `false`). Lists are equal when they have the same items in the same order. Maps are equal when they have the same keys and equal values, in any order. Sets are equal when they hold the same items, in any order. Functions are equal only when they are the same function.
- `+` adds two numbers or joins two lists into a new list: `[1, 2] + [3]` is `[1, 2, 3]`. If either side is a string, `+` joins both sides as text: `"age: " + 5` is `"age: 5"`, and `[1, 2] + " end"` is `"[1, 2] end"`. Other combinations are errors that list what works. Maps do not have a `+` operator.
- `*` multiplies two numbers. It also repeats a string or a list with a whole number on either side: `"ab" * 3` and `3 * "ab"` are `"ababab"`, and `[0] * 3` is `[0, 0, 0]`. `1.5` or `0.5` repetitions are errors, but `2.0` works.
- `-`, `/` and `%` only work with numbers, except that `-` on two sets is set difference.
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<` and `>>` work on whole numbers only; booleans and decimals give an error. Negative numbers use two's-complement rules, so `-7 >> 1` is `-4` and `~x` is `-(x + 1)`. A shift by a negative number is an error. On two sets, `&`, `|` and `^` are intersection, union and symmetric difference.
- Lists and maps can be compared with `==` and `!=`, but not with `<`, `>`, `<=` or `>=`.
- `/` produces a decimal result when needed: `10 / 4` is `2.5`, and `6 / 2` is shown as `3`.

### Printing and input

```bibo
print("Hello", "Bibo", 3)      # Hello Bibo 3
print()                        # prints an empty line

name = "Sam"
print(f"Hello, {name}!")       # Hello, Sam!

name = input("Your name: ")    # asks, returns the answer as a string
age = num(input("Your age: ")) # converts the answer to a number
```

### Conditionals and layout

```bibo
score = 75

if score >= 90 {
    print("A")
} elif score >= 70 {
    print("B")
} elif score >= 50 {
    print("C")
} else {
    print("Keep going")
}
```

- `{ }` marks a block and indentation is only for readability. Spaces, tabs or no indentation at all all work.
- `elif` and `else if` mean the same thing. `elif` and `else` may start on the next line after `}`.
- A block can be written on one line: `if score > 50 { print("Passed") }`.
- A line that ends with an operator (`+ - * / % ** == != < <= > >= += -= *= /= %= in`) or with `and`, `or`, `not`, `else`, `elif` or `if` continues on the next line.
- Inside `( )`, `[ ]` and map literals (`{ ... }` with keys and colons), newlines are ignored, so calls, lists and maps can be split freely.
- An operator at the start of a new line (with no trailing operator on the line before) is a syntax error. Put the operator at the end of the previous line.

```bibo
total = 1 +
    2 * 3

if
score >= 70
{
    print("Passed")
}

print(
    "Total:",
    total
)
```

### Loops

```bibo
count = 1
while count <= 3 {
    print(count)
    count = count + 1
}
```

`break` leaves the innermost loop immediately. `continue` jumps to the next iteration:

```bibo
number = 0
while number < 10 {
    number = number + 1
    if number % 2 == 0 {
        continue        # skip even numbers
    }
    if number > 7 {
        break           # leave the loop before 9
    }
    print(number)       # 1, 3, 5, 7
}
```

`break` and `continue` also work in `for` loops (see below). Using either outside a loop is a syntax error. Both only affect the innermost loop that contains them.

`while` uses the same truthiness rules as `if`, so a list works as a condition until it is empty:

```bibo
items = [1, 2, 3]
while items {
    print(len(items))
    pop(items)
}
```

### Lists

A list is an ordered group of values. Write a list with square brackets:

```bibo
fruits = ["apple", "banana", "cherry"]
numbers = [1, 2, 3]
mixed = [1, "two", true, null, [3, 4]]
empty = []
```

Lists may span several lines and may end with a trailing comma.

Indexing starts at 0. Negative indices count from the end, so `items[-1]` is the last item:

```bibo
print(fruits[0])           # apple
print(fruits[-1])          # cherry
print(fruits[1])           # banana

fruits[1] = "blueberry"    # change an item
print(fruits)              # ["apple", "blueberry", "cherry"]
```

Trying to read or write past the end gives a `RuntimeError` with the index and the list length. The index must be a whole number; `items[1.0]` works, `items[0.5]` does not.

Lists have reference semantics: assigning a list to a variable, or passing it to a function, does not copy it.

```bibo
a = [1, 2]
b = a
b[0] = 99
print(a)      # [99, 2]
```

Use `+` to create a new list from two lists, `len` for the number of items, `append(list, value)` to add an item at the end and `pop(list)` to remove and return the last item:

```bibo
numbers = [1, 2]
numbers = numbers + [3]     # [1, 2, 3], a new list
append(numbers, 4)          # numbers is now [1, 2, 3, 4]
last = pop(numbers)         # last is 4, numbers is [1, 2, 3]
print(len(numbers))         # 3
```

`*` repeats a list: `[0] * 4` is `[0, 0, 0, 0]`, `2 * [1, 2]` is `[1, 2, 1, 2]`, and zero or a negative count gives `[]`.

`print` shows strings inside a list in quotes: `print(["a", 1])` prints `["a", 1]`. Nested lists are printed the same way: `[[1, 2], [3]]`.

Slices take a part of a list without changing the original:

```bibo
numbers = [10, 20, 30, 40, 50]
print(numbers[1:4])     # [20, 30, 40]
print(numbers[:2])      # [10, 20]
print(numbers[3:])      # [40, 50]
print(numbers[-2:])     # [40, 50]
print(numbers[:])       # a copy of the whole list
```

A slice is `start:end` or `start:end:step`; `start` is included and `end` is not. Negative positions count from the end, negative steps go backwards (`numbers[::-1]` is the reversed list) and positions outside the list are clamped instead of giving an error. A step of `0` is an error, and you cannot assign to a slice (`numbers[1:2] = [9]` is a syntax error). `lists.slice(numbers, start, end)` returns the same slice without a step as a function call.

`in` checks whether a list contains a value, using the same equality rules as `==`: `2 in [1, 2, 3]` is `true`. If both lengths match, `a, b = [1, 2]` unpacks a list into variables. `items[0] += 5` updates one item, and `items += [4]` is the same as `items = items + [4]`, which creates a new list.

### Maps

A map stores values under string keys. Write one with braces and colons:

```bibo
user = {"name": "Sam", "age": 18}
empty = {}
print(user["name"])           # Sam
print(len(user), type(user))  # 2 map

user["age"] = 19              # change a value
user["city"] = "Paris"        # add a new key
print(user)                   # {"name": "Sam", "age": 19, "city": "Paris"}
```

- Keys must be strings. `user[1]` and `{1: "one"}` give a runtime error: `Map keys must be strings, but got a number.`
- Reading a key that is not in the map gives `Key 'city' was not found in the map.` Use `maps.get(map, key, default)` when a missing key is normal.
- `in` checks keys: `"name" in user` is `true`.
- `for key in user { ... }` visits the keys in insertion order (the order in which they were first added). Changing a value keeps its position; adding a new key adds it at the end.
- `print` shows maps with quoted keys: `{"name": "Sam", "age": 19}`. Lists and maps can be nested freely: `user["tags"][0]` works when the value under `"tags"` is a list.
- Maps are shared by reference, like lists: assigning a map to another variable does not copy it. `==` compares maps by their keys and values, ignoring order; `1` and `true` are still different values.
- An empty map `{}` counts as false in conditions, just like `[]` and `""`.
- Map literals can span several lines (`{` then one `"key": value,` per line, then `}`), and a trailing comma is allowed.

The `maps` module has helpers for maps:

```bibo
import maps

user = {"name": "Sam", "age": 18}
print(maps.keys(user))                   # ["name", "age"]
print(maps.values(user))                 # ["Sam", 18]
print(maps.items(user))                  # [["name", "Sam"], ["age", 18]]
print(maps.get(user, "city", "unknown")) # unknown
print(maps.remove(user, "age"))          # 18
print(user)                              # {"name": "Sam"}
```

`maps.items` returns a list of `[key, value]` lists, because Bibo has no tuples. `maps.remove` changes the map and returns the removed value; removing a missing key is an error.

### Sets

A set is a collection with no duplicate values. Write it with braces and commas; `{}` stays an empty map, so use `set()` for an empty set. A set keeps the order in which values were first added when you print it or loop over it:

```bibo
s = {1, 2, 3, 2, 1}
print(s)                 # {1, 2, 3}
print(len(s), type(s))   # 3 set
print(2 in s, 5 in s)    # true false
empty = set()            # empty set
```

Sets hold numbers, text, booleans and null. Lists, maps and other sets cannot be items and give a clear error. `1` and `1.0` are the same item, while `true` and `1` are different, following Bibo's equality rules. `add(set, value)`, `remove(set, value)` (an error when the value is missing) and `discard(set, value)` change a set in place:

```bibo
s = {1, 2}
add(s, 3)                # {1, 2, 3}
remove(s, 1)             # {2, 3}
discard(s, 9)            # no error when it is missing

a = {1, 2}
b = {2, 3}
print(a | b, a & b, a - b, a ^ b)   # {1, 2, 3} {2} {1} {1, 3}
print(a == {2, 1}, a == [1, 2])     # true false
print(set([1, 2, 2, 3]), set("aba"))  # {1, 2, 3} {"a", "b"}
```

`|` is union, `&` is intersection, `-` is difference and `^` is symmetric difference; the same symbols work as bitwise operators on whole numbers. `for x in s { ... }`, `len(s)`, `x in s`, `set(s)` and equality all work as expected. An empty set is false in a condition. Sets are shown as `set()` when empty and as `{1, 2}` otherwise, with text quoted inside them. JSON cannot store sets: convert one to a list before calling `json.stringify`, or build a list with `for x in s { append(items, x) }`.

### for loops

`for` runs a block once for every item of a list, every character of a string, or every key of a map:

```bibo
for fruit in ["apple", "banana", "cherry"] {
    print(fruit)
}

for letter in "abc" {
    print(letter)
}

for n in range(1, 6) {      # 1, 2, 3, 4, 5
    print(n * n)
}

user = {"name": "Sam", "age": 18}
for key in user {
    print(key, user[key])   # name Sam / age 18
}
```

- `range(stop)` gives `0` up to but not including `stop`. `range(start, stop)` and `range(start, stop, step)` work like in Python.
- In a `for` loop, `range(...)` is lazy: `for n in range(10000000)` iterates over the numbers without building a list first. Used as a value (`numbers = range(3)`), `range` still returns a normal list. If you assign a function of your own to `range`, `for` uses yours.
- `break` and `continue` work the same way as in `while` loops, also inside `try` blocks.
- The loop variable is an ordinary variable in the current scope. After the loop it keeps the last value it had.
- `for` accepts a list, a string or a map. Other values give a `RuntimeError`.

### Strings

Strings can be written with double or single quotes. `+` joins strings or any value after a string, `*` repeats a string, `==` compares them, and `[...]` reads a single character:

```bibo
greeting = "Hello" + ", " + "Bibo!"
print(greeting)          # Hello, Bibo!
print(greeting[0])       # H
print(greeting[-1])      # !
print(len(greeting))     # 12
print("ab" * 3)          # ababab
print("Total: " + 12)    # Total: 12
```

Escape sequences inside strings: `\n` (newline), `\t` (tab), `\r`, `\\`, `\"` and `\'`. Strings can be indexed and sliced like lists: `"bibo"[0]` is `"b"` and `"bibo"[1:3]` is `"ib"`. `in` checks whether a piece of text appears in a string: `"bi" in "bibo"` is `true`. Index assignment does not work on strings.

A string can be written on several lines with triple quotes, `"""..."""` or `'''...'''`. Normal single-quoted and double-quoted strings cannot span lines.

```bibo
message = """Hello,
Bibo!"""
print(message)
```

An f-string starts with `f` before the quote. Anything inside `{ ... }` is evaluated and inserted as text; `{{` and `}}` produce literal braces:

```bibo
name = "Sam"
items = [1, 2, 3]
print(f"{name} has {len(items)} items: {items[0] + items[1]}")  # Sam has 3 items: 3
print(f"{{ {name} }}")                                         # { Sam }
```

The expression inside `{ ... }` can be any expression, including a map lookup: `f"{user['name']}"`. A plain string `"{name}"` without the `f` prefix is not changed. Triple-quoted f-strings (`f"""..."""`) work too.

### Functions

```bibo
fn greet(name) {
    return "Hello, " + name + "!"
}

fn add(a, b) {
    return a + b
}

print(greet("Bibo"))   # Hello, Bibo!
print(add(2, 3))       # 5
```

- `fn name(params) { ... }` defines a function. Parameters are separated by commas.
- `return value` returns a value and stops the function. A bare `return`, or reaching the end of the function, returns `null`.
- Functions are values. You can store them in variables, pass them to other functions and return them from functions:

```bibo
fn apply_twice(f, value) {
    return f(f(value))
}

fn double(n) {
    return n * 2
}

print(apply_twice(double, 5))   # 20

alias = double
print(alias(7))                 # 14
```

- A function can call itself:

```bibo
fn factorial(n) {
    if n <= 1 {
        return 1
    }
    return n * factorial(n - 1)
}

print(factorial(5))   # 120
```

- Parameters can have default values. Defaults must be at the end of the parameter list:

```bibo
fn greet(name, greeting = "Hello") {
    return greeting + ", " + name
}
print(greet("Sam"))          # Hello, Sam
print(greet("Sam", "Hi"))    # Hi, Sam
```

  The default expression is evaluated once, when the function is defined (not on every call). Too few or too many arguments give errors such as `Function 'greet' expects at least 1 argument, but got 0.` or `Function 'greet' expects at most 2 arguments, but got 3.`
- A function returns one value. To return several values, return a list and unpack it:

```bibo
import lists
fn min_max(items) {
    return [lists.min(items), lists.max(items)]
}
low, high = min_max([4, 9, 2])
print(low, high)   # 2 9
```

  `a, b = list` works with any list that has exactly as many items as there are variables (`a, b, c = [1, 2, 3]`). The right side can be any expression, and `a, b = [b, a]` swaps two variables. Unpacking something that is not a list, or a list of the wrong length, gives a runtime error.
- Calling a function with the wrong number of arguments is a runtime error: `Function 'add' expects 2 arguments, but got 1.`
- Recursion is limited to 1,000 nested Bibo calls. Deeper recursion gives `RuntimeError: Maximum recursion depth exceeded. Check that your function has a base case that stops the recursion.` instead of crashing.

### Scopes and closures

1. There is one global scope and one local scope per function call. Blocks (`if`, `while`) do not create new scopes.
2. A function can read variables from the scope where it was defined and from every scope outside it, up to the global scope.
3. Assignment (`x = ...`) inside a function creates or updates a local variable of that call. It never changes an outer variable. A name assigned anywhere in a function body is local to the whole call, even if the assignment is inside an `if` or comes after the line that reads it.

```bibo
x = 1

fn change() {
    x = 2        # a new local x
    print(x)     # 2
}

change()
print(x)         # 1
```

Because `x` is assigned inside `show`, it is local to `show` for the whole call. Reading it before the assignment has run is an error:

```bibo
x = 10

fn show() {
    print(x)     # RuntimeError: Variable 'x' is not defined yet...
    x = 1
}
```

To change a value outside the function, return the new value and assign it outside:

```bibo
count = 1

fn increased(n) {
    return n + 1
}

count = increased(count)
print(count)   # 2
```

A function defined inside another function keeps access to the outer function's variables after the outer call has finished. This is a closure:

```bibo
fn make_adder(amount) {
    fn add(number) {
        return number + amount
    }
    return add
}

add_five = make_adder(5)
add_ten = make_adder(10)

print(add_five(3))   # 8
print(add_ten(3))    # 13
```

Each call to `make_adder` creates its own `amount`, so `add_five` and `add_ten` stay independent. A closure can read an outer local after that local has been assigned; reading it before the assignment gives the same "not defined yet" error. There is no `global` or `nonlocal` keyword yet.

### Modules and the standard library

A module is a `.bibo` file with its own global names. Load one with `import`:

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))        # 12
print(math.power(2, 10))     # 1024
print(t.upper("bibo"))       # BIBO
print(sort([3, 1, 2]))       # [1, 2, 3]
print(math.pi)               # 3.141592653589793
```

- `import name` loads a module and binds it to `name`.
- `import name as alias` uses another name. `import a, b` loads several modules in one line.
- `from name import member` copies one public member into a variable. `from name import member as alias` renames it. `from name import *` is not supported.
- `module.member` reads a member, which can be a function or a value such as `math.pi`. Only modules have members: `x.y` on a number is a runtime error. Assigning to a member (`math.pi = 3`) is a syntax error.
- A module is a value with type `"module"`. `print(math)` shows `<module math>`. Importing the same module again returns the same module and does not run the file a second time, so names and lists inside the module keep their values.
- Names that start with `_` are private. `text._lowercase` and `from text import _lowercase` give an error. This applies to the standard library too.
- Bibo looks in the standard library (`bibo/lib/`) first, then for `name.bibo` in the same folder as the program you are running. Standard library names (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) are reserved, so a local `math.bibo` cannot replace the real `math`. If a module is missing, the error lists the standard library names.
- Modules can import other modules. Circular imports are not allowed: if `a` imports `b` and `b` imports `a`, the program stops with `Circular import: a -> b -> a.`
- An `import` inside a function is local to that function call, like any other assignment. The name is not visible outside, and reading it before the `import` line gives `Variable '...' is not defined yet.`
- When code inside a module fails, the error shows the module's own file, line and source line.
- Module names are plain names: there are no packages or dotted names like `import a.b` yet.
- A local module can define its own function with a built-in name; for example `files` defines `append(path, text)` and `read(path)`.

The standard library has ten modules (`web` and `sqlite` are covered in [Web apps](#web-apps) below):

| Module | What it has |
|---|---|
| `math` | `pi`, `e`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp`, `idiv` |
| `text` | `upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`, `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`, `words`, `join`, `reverse`, `slice`, `count`, `title`, `pad_left`, `pad_right`, `lines` |
| `lists` | `sum`, `min`, `max`, `contains`, `index_of`, `reverse`, `slice`, `sort`, `unique`, `map`, `filter`, `reduce`, `zip` |
| `random` | `seed`, `random`, `randint`, `choice`, `shuffle` |
| `maps` | `keys`, `values`, `items`, `get`, `remove` |
| `files` | `read`, `write`, `append`, `exists`, `make_dir`, `list_dir`, `copy`, `remove` |
| `json` | `parse`, `stringify`, `pretty` |
| `time` | `timestamp`, `today`, `now`, `clock`, `sleep` |

`json.parse(text)` reads JSON into maps, lists, numbers, strings, booleans and null; `json.stringify(value)` turns Bibo values into JSON text; `json.stringify(value, true)` and `json.pretty(value)` indent it with two spaces. Sets and functions cannot be stored in JSON. `time.timestamp()` is seconds since 1970 as a decimal number, `time.today()` is `YYYY-MM-DD`, `time.now()` is a map with `date`, `time`, `year`, `month`, `day`, `hour`, `minute` and `second`, `time.clock()` is a monotonic timer in seconds and `time.sleep(seconds)` pauses the program.

#### math

| Member | What it does |
|---|---|
| `pi`, `e` | Constants: 3.141592653589793 and 2.718281828459045 |
| `abs(x)` | Absolute value |
| `min(a, b)`, `max(a, b)` | Smaller or larger of two numbers, or of two strings |
| `floor(x)`, `ceil(x)` | Round down or up to a whole number |
| `round(x)` | Nearest whole number; halves go away from zero (`2.5` -> `3`, `-2.5` -> `-3`) |
| `sqrt(x)` | Square root of a number that is 0 or more |
| `power(base, exp)` | `base` to a whole-number power; a negative exponent gives `1 / ...` |
| `gcd(a, b)` | Greatest common divisor of two whole numbers |
| `factorial(n)` | `n!` for a whole number `n` that is 0 or more (`factorial(0)` is 1) |
| `clamp(x, low, high)` | `x` limited to the range `low` to `high` |
| `idiv(a, b)` | Whole-number division rounded down: `idiv(7, 2)` is `3`, `idiv(-7, 2)` is `-4`. Use this for floor division because `//` starts a comment |

```bibo
import math
print(math.sqrt(2))          # 1.414213563373095
print(math.round(2.5))       # 3
print(math.factorial(5))     # 120
print(math.clamp(15, 0, 10)) # 10
```

#### text

All functions take strings unless noted, and return a new string (or a list) without changing the input.

| Function | What it does |
|---|---|
| `upper(s)`, `lower(s)` | Change ASCII letters (`a-z`, `A-Z`); other characters stay as they are |
| `capitalize(s)` | First letter to upper case, the rest stays as it is |
| `trim_left(s)`, `trim_right(s)`, `trim(s)` | Remove spaces, tabs and newlines from the left, the right or both ends |
| `starts_with(s, prefix)`, `ends_with(s, suffix)`, `contains(s, part)` | `true` or `false` |
| `index_of(s, part)` | Position of the first `part` inside `s`, or `-1` when it is not there |
| `replace(s, old, new)` | Replace every `old` with `new`; `old` cannot be empty |
| `split(s, sep)` | List of pieces between separators: `split("a,b,c", ",")` -> `["a", "b", "c"]`; `sep` cannot be empty |
| `words(s)` | List of words, split at spaces, tabs and newlines; empty pieces are skipped |
| `join(items, sep)` | Join list items with `sep` between them: `join(["a", "b"], "-")` -> `"a-b"` |
| `reverse(s)` | The string backwards |
| `slice(s, start, end)` | The part of `s` from `start` up to (not including) `end`; negative positions count from the end |
| `count(s, part)` | How many times `part` appears in `s` without overlapping (`count("aaaa", "aa")` is `2`); `part` cannot be empty |
| `title(s)` | Uppercase the first ASCII letter of every word and lowercase the other ASCII letters; digits stay inside a word |
| `pad_left(s, width, fill)`, `pad_right(s, width, fill)` | Add `fill` characters (one character) on the left or right until `s` is `width` characters long |
| `lines(s)` | Split `s` at newlines into a list without the newline characters; a trailing newline does not add an empty last line, and a `\r` before a newline is removed |

```bibo
import text
print(text.upper("Bibo"))                # BIBO
print(text.trim("  hi  "))               # hi
print(text.split("a,b,c", ","))          # ["a", "b", "c"]
print(text.join(["a", "b", "c"], " | ")) # a | b | c
print(text.count("banana", "an"))         # 2
print(text.title("hello world"))          # Hello World
print("[" + text.pad_left("7", 3, "0") + "]")  # [007]
print(text.lines("a\nb\n"))              # ["a", "b"]
```

#### lists

| Function | What it does |
|---|---|
| `sum(items)` | Add all items; an empty list gives `0` |
| `min(items)`, `max(items)` | Smallest or largest item; an empty list gives an error |
| `contains(items, value)` | `true` when `value` is in the list |
| `index_of(items, value)` | Position of the first `value`, or `-1` when it is not in the list |
| `reverse(items)` | A new list with the items in the opposite order |
| `slice(items, start, end)` | A new list from `start` up to (not including) `end`; negative positions count from the end |
| `sort(items)` | A new list in ascending order; the original list is not changed. Works on all numbers or all strings |
| `unique(items)` | A new list with each value once, in the order of first appearance |
| `map(items, func)` | A new list with `func(item)` for every item |
| `filter(items, func)` | A new list with the items for which `func(item)` is true |
| `reduce(items, func, start)` | Combine the items from left to right with `func(acc, item)`, beginning with `start` |
| `zip(a, b)` | Pairs from two lists as `[a_item, b_item]` lists, up to the shorter length |

```bibo
import lists
numbers = [7, 2, 9, 2, 4]
print(lists.sum(numbers))          # 24
print(lists.sort(numbers))         # [2, 2, 4, 7, 9]
print(lists.unique(numbers))       # [7, 2, 9, 4]
print(lists.slice(numbers, 1, 3))  # [2, 9]
print(lists.slice(numbers, -2, len(numbers)))  # [2, 4]
print(numbers)                     # [7, 2, 9, 2, 4]

fn double(x) { return x * 2 }
fn add(a, b) { return a + b }
fn is_even(x) { return x % 2 == 0 }
print(lists.map([1, 2, 3], double))    # [2, 4, 6]
print(lists.filter(numbers, is_even))  # [2, 2, 4]
print(lists.reduce(numbers, add, 0))   # 24
print(lists.zip([1, 2], ["a", "b"]))   # [[1, "a"], [2, "b"]]
```

#### maps

| Function | What it does |
|---|---|
| `keys(map)` | A list of the keys, in insertion order |
| `values(map)` | A list of the values, in insertion order |
| `items(map)` | A list of `[key, value]` lists, in insertion order |
| `get(map, key, default)` | The value for `key`, or `default` when the key is not in the map |
| `remove(map, key)` | Remove `key` from the map and return its value; a missing key gives an error |

#### files

`files` reads and writes UTF-8 text. Relative paths are relative to the folder where you started the program.

| Function | What it does |
|---|---|
| `read(path)` | The whole file as a string. A missing file gives `File 'notes.txt' was not found.` |
| `write(path, text)` | Create the file or replace its contents with `text` |
| `append(path, text)` | Add `text` to the end of the file, creating it when it does not exist |
| `exists(path)` | `true` when the path exists |
| `is_file(path)` | `true` when the path is an existing file (not a folder) |
| `is_dir(path)` | `true` when the path is an existing folder (not a file) |

```bibo
import files

files.write("notes.txt", "hello\n")
files.append("notes.txt", "world\n")
print(files.read("notes.txt"))   # hello / world
print(files.exists("notes.txt")) # true
print(files.is_file("notes.txt"), files.is_dir("notes.txt")) # true false
```

#### random

`random` is a small pseudo-random number generator for games and tests. It starts from the same fixed state every time a program runs, and `seed(n)` sets that state again, so calling `seed` with the same whole number gives the same sequence. The numbers are not safe for passwords or anything that needs real randomness.

| Function | What it does |
|---|---|
| `seed(n)` | Reset the generator with a whole number `n` |
| `random()` | A number from 0 up to (but not including) 1 |
| `randint(low, high)` | A whole number from `low` to `high`, including both ends |
| `choice(items)` | One item from a list, picked by chance; an empty list gives an error |
| `shuffle(items)` | Mix a list in place and return it |

```bibo
import random
random.seed(99)
print(random.randint(1, 6))                     # 4
print(random.choice(["math", "text", "lists"])) # lists
```

The standard library checks its arguments and uses the `error()` built-in to explain mistakes in plain words: `math.sqrt("x")` gives `math.sqrt needs a number, but got string.`

### Web apps

`web` is a full standard library module for local websites and JSON APIs, using only Bibo and Python's standard library. There is nothing to install. The complete guide is in [`docs/web.md`](docs/web.md).

The best example is [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo), a complete notebook website with templates, static CSS/JavaScript, SQLite storage, sessions, CSRF-protected forms, a body limit, flash messages, search, edit/delete, a JSON API and custom 404 and 403 pages:

```bash
bibo serve examples/web/notes_site.bibo 8080
```

Open `http://127.0.0.1:8080/`. Smaller examples are `examples/web/hello_site.bibo` and `examples/web/guestbook.bibo`.

A minimal app still looks like this:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn greet(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /greet": greet,
    "GET /users/{name}": home
})

web.serve(app, 8080)
```

| Area | Functions |
|---|---|
| Routing | `web.app`, `web.route`, `web.mount`, `web.static`, `{name}` params, `{path...}` wildcard |
| Requests | `web.input`, `web.upload`, `web.upload_text`, `web.save_upload`; `req` has `method`, `path`, `url`, `query`, `params`, `headers`, `cookies`, `body`, `form`, `json`, `files`, `client`, `session` |
| Responses | `web.html`, `web.text`, `web.json`, `web.redirect`, `web.cookie`, `web.delete_cookie` |
| Templates | `web.set_templates`, `web.render`, `web.render_file`, `web.page`; `{% if %}`, `{% for %}` with `{% else %}`, `{% include %}`, `{% extends %}` / `{% block %}`, filters |
| Sessions | `web.sessions`, `web.flash`, `web.flashes`; signed cookie id, JSON session files |
| Security | `web.max_body_size`, `web.csrf_token`, `web.csrf_field`, `web.check_csrf`, `web.password_hash`, `web.verify_password` |
| Middleware and errors | `web.before`, `web.after`, `web.on_error`, `web.log_requests` |
| Server and tests | `web.serve`, `web.handle` |
| Client | `web.fetch`, `web.get`, `web.post` |

Templates are Bibo's own safe style: `{{ value }}` is HTML-escaped by default, `{{ value | raw }}` opts out, and layouts use `{% extends %}` and `{% block %}` like this:

```html
{% extends "base.html" %}
{% block content %}
<h1>{{ title }}</h1>
{% for note in notes %}
    <article><a href="/notes/{{ note.id }}">{{ note.title }}</a></article>
{% else %}
    <p>No notes yet.</p>
{% endfor %}
{% endblock %}
```

Security helpers are small and opt-in. `web.max_body_size(app, 100000)` caps bodies and uploads (2 MB by default; `0` or `null` turns the limit off) and returns a `413` response for bigger requests. `web.csrf_field(req)` adds a hidden token to a form and `web.check_csrf(req)` checks the token from a form, a JSON body or the `X-CSRF-Token` header; both need `web.sessions(app)`. `web.password_hash(password)` and `web.verify_password(password, stored)` store and check passwords with PBKDF2-HMAC-SHA256 and a random salt.

```bibo
fn save(req) {
    if not web.check_csrf(req) {
        return web.text("That form expired.", 403)
    }
    return web.redirect("/")
}
```

The `sqlite` module gives web apps real storage without dependencies:

```bibo
import sqlite
db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT)")
sqlite.execute(db, "INSERT INTO notes (title) VALUES (?)", ["Hello"])
print(sqlite.query(db, "SELECT id, title FROM notes"))   # [{"id": 1, "title": "Hello"}]
sqlite.close(db)
```

Bibo's web style is intentionally different from Python frameworks: no classes and no decorators, only route maps and ordinary functions. Errors inside a handler become a `500` response instead of stopping the server. The server is single-threaded and meant for learning, local tools and prototypes, not production. See [`docs/comparisons.md`](docs/comparisons.md) and [`docs/comparisons/ease.md`](docs/comparisons/ease.md) for side-by-side Python comparisons.

### Built-in functions

| Function | What it does | Example |
|---|---|---|
| `print(...)` | Prints values separated by spaces, then a newline | `print("x =", 5)` |
| `input(prompt?)` | Reads one line from the user and returns it as a string | `name = input("Name: ")` |
| `len(text_list_map_or_set)` | Number of characters in a string, items in a list, keys in a map or items in a set | `len("Bibo")` -> `4`, `len([1, 2])` -> `2`, `len({1, 2, 2})` -> `2` |
| `type(value)` | Type name: `"number"`, `"string"`, `"bool"`, `"null"`, `"list"`, `"map"`, `"set"`, `"function"`, `"module"` | `type(3)` -> `"number"`, `type(set())` -> `"set"` |
| `str(value)` | Converts a value to a string | `str(42)` -> `"42"` |
| `num(value)` | Converts a string (or number) to a number | `num("3.14")` -> `3.14` |
| `is_number(value)` | `true` when the value is a number or a string that `num` accepts | `is_number("3.5")` -> `true`, `is_number("abc")` -> `false` |
| `append(list, value)` | Adds a value to the end of a list (changes the list) | `append(items, 4)` |
| `pop(list)` | Removes and returns the last item of a list | `last = pop(items)` |
| `set()` / `set(list_or_string_or_set)` | An empty set or a new set of the given values | `set()`, `set([1, 2, 2])` |
| `add(set, value)` | Adds a value to a set (changes the set) | `add(tags, "new")` |
| `remove(set, value)` / `discard(set, value)` | Removes a value; `remove` errors when it is missing, `discard` does not | `remove(tags, "old")` |
| `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | Returns a list of numbers. Inside a `for` loop, `range(...)` is iterated lazily | `range(1, 4)` -> `[1, 2, 3]` |
| `error(message)` | Stops the program and shows `message` as a runtime error | `error("Not allowed")` |
| `exit(code?)` | Stops the program at once with the given exit code (0 by default). `try` / `catch` does not catch it | `exit(1)` |

`error(message)` is how the standard library reports bad arguments. You can call it in your own functions too; for example `if age < 0 { error("Age cannot be negative.") }` stops the program with that sentence, the file, the line and a `^` pointer.

`args` is a list of strings with the command-line arguments that follow the script name. `bibo greet.bibo Sam 18` gives `args == ["Sam", "18"]`. It is empty when no arguments are passed and in the REPL.

### The interactive shell (REPL)

Run `bibo` (or `python -m bibo` in the source folder) with no arguments to open the REPL. It runs each line as you type it and prints expression results:

```text
Bibo 1.1.0 - interactive shell
Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.
Try: print("Hello!")   or   2 + 3 * 4   or   import math
Tip: blocks use { }, indentation is free, and a line ending in an
     operator such as + or = continues on the next line.
bibo> numbers = [3, 1, 2]
bibo> append(numbers, 5)
bibo> numbers[0]
3
bibo> 1 +
  ... 2 * 3
7
bibo> x =
  ... 0
bibo> if x { print("full") } elif [] { print("empty") } else { print("other") }
other
bibo> for n in [1, 2] {
  ...     print(n * 10)
  ... }
10
20
bibo> fn add(a, b) {
  ...     return a + b
  ... }
bibo> add(3, "!")   # + joins text when either side is a string
"3!"
bibo> import math
bibo> math.floor(2.9)
2
bibo>
```

The REPL keeps reading with the `... ` prompt while `(`, `[` or `{` is unclosed, and when a line ends with an operator (`+`, `**`, `+=` and so on), `and`, `or`, `not`, `in`, `else` or `elif`. A line ending in `elif` can be followed by its condition on the next line. The one thing the REPL cannot do is add `elif` or `else` on a new line after an `if` block has already finished running, or start a `catch` on a new line after a finished `try` block. Put `} else {` or `} catch err {` on the closing-brace line or keep the braces open while typing. `exit()` in the REPL closes the shell and returns its exit code.

### Error messages

```text
SyntaxError: Single '=' is for assignment. Use '==' to compare values. (example.bibo, line 3, column 8)
  3 | if age = 18 {
    |        ^
```

```text
RuntimeError: Division by zero is not allowed. (example.bibo, line 2, column 10)
  2 | print(10 / 0)
    |          ^
```

```text
RuntimeError: Function 'add' expects 2 arguments, but got 1. (example.bibo, line 9, column 1)
  9 | add(1)
    | ^
```

```text
RuntimeError: List index 5 is out of range for a list of length 2. (example.bibo, line 4, column 14)
  4 | print(numbers[5])
    |              ^
```

```text
RuntimeError: '+' cannot combine a list and a number. Use two numbers, two lists, or a string to join values as text. (example.bibo, line 1, column 11)
  1 | print([1] + 1)
    |           ^
```

```text
RuntimeError: Module 'nope' was not found. Use a standard library module (files, lists, maps, math, random, text) or put nope.bibo in the program folder. (example.bibo, line 1, column 1)
  1 | import nope
    | ^
```

When the error happens inside an imported module, the file, line and source line are the module's own:

```text
RuntimeError: math.sqrt needs a number that is 0 or more, but got -1. (...\bibo\lib\math.bibo, line 90, column 9)
  90 |         error("math.sqrt needs a number that is 0 or more, but got " + x + ".")
     |         ^
```

When the error happens inside a function, the error also lists the calls that led to it:

```text
RuntimeError: Division by zero is not allowed. (demo.bibo, line 2, column 12)
  2 |     return x / 0
    |            ^
  called from line 5, in run
  called from line 7, in main
```

For a typo in a variable, function or module member name, the message suggests the closest name: `Variable 'totl' is not defined. Create it first with 'totl = ...'. Did you mean 'total'?`

`try` / `catch` catches runtime errors and gives the message to the catch variable as a string:

```bibo
try {
    print(10 / 0)
} catch err {
    print(err)        # Division by zero is not allowed.
}
```

### Limitations (v1.0.0)

- Editor support is a VS Code extension only. Other editors show `.bibo` files as plain text.
- No tuples. Sets exist (`{1, 2}`, `set()`); maps always use string keys and `maps.items` returns `[key, value]` lists.
- No list or string methods (`"abc".upper()` does not work). Use the standard library functions and modules instead.
- Slices support `start:end:step`; slice assignment (`items[1:2] = [9]`) and slicing maps are not supported.
- Bibo uses `//` for comments, so `7 // 2` is a comment, not floor division. Use `math.idiv(7, 2)`.
- `**` gives a runtime error for a negative number to a fractional power (`(-1) ** 0.5`).
- `try` / `catch` catches runtime errors only, gives the error as a message string (no error objects or fields) and has `finally` (with or without `catch`) but no `raise` (use `error()` to raise a new error). Syntax errors in the program itself are not caught; a syntax error in an imported module is.
- `range` is lazy only directly inside a `for` loop. `numbers = range(1000000)` still creates a real list, so very large ranges use memory when stored.
- No keyword arguments, anonymous functions (`fn(x) { ... }`) or lambdas.
- Default parameter values are evaluated once at definition time. A list or map used as a default is shared by all calls, like in Python.
- No `global` or `nonlocal`: a function cannot assign to an outer variable. Return the new value instead. A name assigned inside a function is local for the whole call, so read a local only after assigning it.
- No classes or objects. Modules are the only values with members, and only lists, strings and maps can be indexed.
- No packages, dotted module names (`import a.b`) or `from x import *`. Circular imports are not allowed.
- Standard library names (`files`, `json`, `lists`, `maps`, `math`, `random`, `sqlite`, `text`, `time`, `web`) are reserved and cannot be replaced by a local file with the same name.
- Imported module files are searched only in the standard library and in the folder of the program being run.
- `files` reads and writes UTF-8 text only, not binary data. Relative paths are relative to the folder where you started the program, not the folder of the script.
- The REPL cannot add `elif` or `else` on a new line after a finished block; after a `try` block it does wait for `catch` or `finally` on the next line.
- Assignment is a statement, so `x = y = 1` does not work and `=` cannot appear inside an expression.
- Numbers use a dot as the decimal separator: `3.14`, not `3,14`.
- Recursion is guarded so infinite recursion gives a clean error. Both engines stop at 1,000 nested calls and report the same Bibo error.
- The `python -m bibo` fallback adds Python's `runpy` startup cost; use `bibo` / `bibo.cmd` or `python -S bibo/launcher.py` for the fastest start.
- The fast backend is the default only for running programs and `run()`. The interactive REPL still uses the reference VM.
- The `web` module is a single-threaded local development server. It has no HTTPS, WSGI/ASGI, reverse proxy support or process manager. For a public website, use a production framework and server.
- Web sessions exist, and `web.password_hash` / `web.verify_password` plus the CSRF helpers cover storing passwords and protecting forms, but there is no user account system, rate limiting or admin panel. Sessions use JSON files in a folder; change the default secret and keep the folder private.
- Templates are deliberately small: no custom filters, macros, `super` in blocks or arbitrary function calls. `{% for %}` supports an `{% else %}` branch for empty loops.
- Uploaded files are read into memory; `web.max_body_size` caps bodies and uploads (2 MB by default; set it to `0` or `null` to turn the limit off), and there is no virus scanning. SQLite is the only database module, with no ORM or migration system.
- `web.fetch` follows redirects and returns the final response; it does not support cookies, proxies or streaming. It is for simple HTTP requests and learning, not a full HTTP client.
- `files` reads and writes UTF-8 text only, not binary data. Use uploads for uploaded bytes and SQLite for structured data.

## Examples

Every example is shown with its full code and real output in [`docs/examples.md`](docs/examples.md).

| File | What it shows |
|---|---|
| [`examples/hello.bibo`](examples/hello.bibo) | Variables, strings and `print` |
| [`examples/factorial.bibo`](examples/factorial.bibo) | A `while` loop that computes 5! = 120 |
| [`examples/even_or_odd.bibo`](examples/even_or_odd.bibo) | `input`, `num`, `%` and `if` / `else` |
| [`examples/star_triangle.bibo`](examples/star_triangle.bibo) | Nested loops and building a string |
| [`examples/sum_1_to_10.bibo`](examples/sum_1_to_10.bibo) | Accumulator pattern, sums 1..10 |
| [`examples/fizzbuzz.bibo`](examples/fizzbuzz.bibo) | `else if` chains with FizzBuzz |
| [`examples/functions.bibo`](examples/functions.bibo) | Defining functions, `return`, passing functions as arguments |
| [`examples/recursion.bibo`](examples/recursion.bibo) | Recursive factorial and Fibonacci |
| [`examples/closures.bibo`](examples/closures.bibo) | A function that returns a closure |
| [`examples/break_continue.bibo`](examples/break_continue.bibo) | `break` and `continue` in a loop |
| [`examples/lists.bibo`](examples/lists.bibo) | Creating lists, indexing, `append` and `pop` |
| [`examples/for_loop.bibo`](examples/for_loop.bibo) | A `for` loop with `break` and `continue` |
| [`examples/times_table.bibo`](examples/times_table.bibo) | `for` and `range`: prints the 7 times table |
| [`examples/todo_list.bibo`](examples/todo_list.bibo) | An interactive to-do list with `input`, lists and `for` |
| [`examples/string_loop.bibo`](examples/string_loop.bibo) | Looping over a string and string indexing |
| [`examples/flexible_syntax.bibo`](examples/flexible_syntax.bibo) | `#` comments, free indentation, `elif`, line continuation and truthiness |
| [`examples/repeat_and_join.bibo`](examples/repeat_and_join.bibo) | Repeating text and lists with `*`, joining values with `+` |
| [`examples/modules.bibo`](examples/modules.bibo) | Using the standard library modules `math`, `text`, `lists` and `random` |
| [`examples/word_stats.bibo`](examples/word_stats.bibo) | Counting words, the longest word and reversed text with `text` |
| [`examples/guess_number.bibo`](examples/guess_number.bibo) | A number guessing game with `random`, `input` and `while` |
| [`examples/maps.bibo`](examples/maps.bibo) | Maps, `maps.keys/values`, f-strings and sorting keys |
| [`examples/word_frequency.bibo`](examples/word_frequency.bibo) | Counting words in a map and printing the keys in order |
| [`examples/try_catch.bibo`](examples/try_catch.bibo) | Catching a division-by-zero error with `try` / `catch` |

Web examples live in `examples/web/` and have their own templates, static files and database setup:

- [`examples/web/notes_site.bibo`](examples/web/notes_site.bibo): complete notes website with templates, static CSS/JS, SQLite, sessions, flash messages, search, edit/delete, JSON API and custom 404
- [`examples/web/hello_site.bibo`](examples/web/hello_site.bibo): small HTML page plus JSON API
- [`examples/web/guestbook.bibo`](examples/web/guestbook.bibo): file-backed guestbook

```bash
bibo serve examples/web/notes_site.bibo 8080
```

## Performance

The script [`tools/benchmarks/run_benchmarks.py`](tools/benchmarks/run_benchmarks.py) runs the same programs in Bibo and in CPython in fresh processes. Results below are the v1.0.0 measurements on one Windows machine with Python 3.11.6: best times, process startup included. The fast backend used 9 measured runs with 2 warm-ups and the reference VM used 5 runs with 1 warm-up; medians and MAD are in [`tools/benchmarks/results/`](tools/benchmarks/results/) (`v1.0.0-python.json` and `v1.0.0-vm.json`; the earlier v0.10.0 and baseline files stay for history). Fast-backend rows use the `bibo` launcher (`python -S bibo/launcher.py`, the same entry point as `bibo.cmd`); the `python -m bibo` startup row is a reference for the fallback command. The v0.6.0 column is the reference VM before v0.7.0.

| Benchmark | v0.6.0 VM | current VM | current fast backend | CPython 3.11 | Fast vs CPython |
|---|---|---|---|---|---|
| Recursive `fib(25)` (242,785 calls) | 1.644 s | 1.205 s | 0.086 s | 0.077 s | 1.1x slower |
| `while` loop, 200,000 iterations | 1.092 s | 0.892 s | 0.074 s | 0.088 s | 0.8x (faster) |
| `while` loop in a function (locals) | 1.391 s | 0.936 s | 0.075 s | 0.074 s | 1.0x (about equal) |
| `for` over `range(200000)` | 1.244 s | 0.827 s | 0.065 s | 0.076 s | 0.9x (faster) |
| 100,000 closure calls | 3.831 s | 2.869 s | 0.081 s | 0.080 s | 1.0x (about equal) |
| Building an 8,000-character string | 0.243 s | 0.157 s | 0.058 s | 0.058 s | 1.0x (about equal) |
| Map fill and lookup, 50,000 keys | 1.886 s | 1.180 s | 0.103 s | 0.102 s | 1.0x (about equal) |
| Empty program (startup, launcher) | 0.187 s | 0.139 s | 0.055 s | 0.057 s | 1.0x (about equal) |
| Empty program (startup, `python -m bibo`, reference) | 0.187 s | 0.158 s | 0.094 s | 0.057 s | 1.6x slower |

Compared with v0.6.0, the fast backend is 19.1x faster on `fib(25)`, 14.8x on the global loop, 18.5x on the local loop, 19.1x on the `for`/`range` loop, 47.3x on closures, 4.2x on string building, 18.3x on map operations and 3.4x at launcher startup. Against the first measurements of the v0.10.0 work (`v0.10.0-baseline-python.json`), `fib(25)` went from 0.242 s to 0.086 s, the global loop from 0.209 s to 0.074 s, the local loop from 0.186 s to 0.075 s, the `for`/`range` loop from 0.155 s to 0.065 s, closures from 0.330 s to 0.081 s, string building from 0.136 s to 0.058 s, map operations from 0.328 s to 0.103 s and launcher startup from 0.125 s to 0.055 s. Through the launcher the gap to CPython is now 0.8x to 1.1x (it was 1.9x to 3.6x at the start of the v0.10.0 work and 1.3x to 1.7x in v0.10.0). All v1.0 targets are met: every compute benchmark is at most 1.5x and launcher startup is at most 1.3x. The `python -m bibo` fallback pays Python's `runpy` cost first and stays at 0.094 s (1.6x) for startup; it is reported as a separate reference row and keeps working.

How the speed is achieved:

- The fast backend compiles the AST to readable Python source (`--emit-python` shows it). Bibo functions are plain Python functions that carry their Bibo name, parameters and arity as attributes, so generated calls go straight to them; a `TypeError` from wrong argument counts falls back to the shared call helper for Bibo's error message. Top-level variables that no nested function reads are compiled as Python locals (much faster than globals) and published back to the module namespace at the end. A small static analysis infers local variables that always hold an `int`, a `str`, a `list`, a `dict` or a fixed-size int list, so their `+`, `-`, `*` and comparisons use plain Python operations; everything else keeps the guarded `type(x) is int` fast path and the shared runtime helper.
- Calls to self-recursive top-level functions go directly to the generated function with only the recursion-depth guard; a call to any other Bibo function checks that it is a Python function and calls it directly, falling back to the helper for built-ins, non-functions and wrong argument counts. Functions that call themselves or contain a loop get a pure-integer twin: the general body checks that every argument is an exact int and hands the call to the twin, which uses plain Python arithmetic and passes the call depth as a parameter so the limit and error trace still match the VM. Calls in the same statement share one depth check (for example `fib(n - 1) + fib(n - 2)`), and a top-level variable that receives the local leaf function returned by a known factory calls it directly; conditional paths, reassignment and wrong argument counts keep the generic checks and the exact error line, column and trace.
- A `while` loop condition that reads a local variable not assigned in the loop body (and has no `and`/`or`/`not`) checks `type(x) is int` once before the loop and reuses that boolean every iteration.
- Constant list indexes (`state[0]`) have an inline fast path. A list whose literal is long enough and that never escapes or resizes keeps int items with no bounds check at all (`state[0] = state[0] + 1` in a closure counter). Maps with a known type and string keys store directly and look up with `dict.get` plus a private sentinel, falling back to the shared helper for missing or invalid keys. `+` has fast paths for `int` + `int`, `str` + `str`, `str` + `int` and `int` + `str`; the helpers in `bibo/runtime.py` were also given fast paths for map keys and indexes.
- The reference VM in `bibo/vm.py` keeps its v0.7.0 work (fused compare-and-jump instructions, inlined integer paths, precomputed function arity, no `Frame` for leaf functions) and uses the improved shared helpers; the bytecode opcode tables now live only in the VM, so the fast backend does not import the bytecode module.
- Startup was reduced with lazy imports in `bibo/__init__.py`, plain slot-based AST and token classes, a lightweight `TokenType` instead of `enum.Enum`, no `types` or `keyword` import on the default path, keeping `pathlib`, `re`, `typing`, `difflib` and `__future__` off the default startup path, quoted annotations in `runtime.py` and `pybackend.py` instead of a `__future__` import, a plain ASCII prefix for generated names so CPython does not load `unicodedata` while compiling, reading source files as bytes so the CLI does not load the UTF-8 BOM codec, and moving the CLI's `pathlib` import into the test command only. The v1.0 launcher (`bibo/launcher.py`) runs the CLI with `python -S` and without `runpy`, so `bibo.cmd` starts in 0.055 s against CPython's 0.057 s; the `python -m bibo` fallback stays at 0.094 s because Python's `runpy` loads `importlib.util`, `contextlib` and friends first.

The numbers in [`tools/benchmarks/README.md`](tools/benchmarks/README.md) are re-measured when the compiler, a backend or the standard library changes.

## Project structure

```text
Bibo/
├── bibo/                # the language implementation
│   ├── launcher.py      # fast launcher used by bibo.cmd (python -S, no runpy)
│   ├── *.py             # lexer, parser, compiler, bytecode, VM, fast backend, web/sqlite helpers, REPL
│   └── lib/             # standard library written in Bibo (10 modules)
├── docs/
│   ├── web.md           # web module guide (English)
│   ├── website.md       # the Bibo-built website and how to add a release
│   ├── examples.md      # every example with its code and output
│   ├── comparisons.md   # speed and ease comparison hub (English)
│   ├── comparisons/     # runnable Bibo and Python comparison apps + ease.md
│   ├── website/         # the project website built by Bibo (site.bibo, templates/, assets/, previews/)
│   ├── github/          # drafts for repository settings, releases and posts
│   └── tr/              # Turkish guides (getting started, testing, examples, web, comparison)
├── examples/            # sample Bibo programs (examples/web/ for web apps)
├── tests/               # automated tests: test_bibo.py, test_v06.py to test_v12.py, test_website.py
├── tools/
│   ├── benchmarks/      # speed comparisons, programs and JSON results
│   ├── installer/       # BiboSetup.cs (Windows installer source)
│   ├── vscode/          # VS Code extension source
│   ├── self_check.py    # one-command check
│   ├── profile_bibo.py  # phase timings and cProfile for either backend
│   ├── build_vscode_extension.py # builds dist/bibo-0.6.0.vsix
│   ├── build_installer.py # builds dist/BiboSetup.exe (and the vsix)
│   └── test_vscode_extension.js # checks for the extension helpers (Node.js)
├── first_program.bibo   # starter file for new learners
├── bibo.cmd             # Windows launcher (works from any folder)
├── pyproject.toml       # pip packaging and the bibo command
├── CHANGELOG.md         # what changed in each version
├── README.md            # this file (English)
├── README.tr.md         # Turkish translation
├── LICENSE              # MIT
└── .github/
    └── workflows/
        ├── ci.yml       # GitHub Actions: tests and extension checks
        └── pages.yml    # builds the website with Bibo and deploys GitHub Pages
```

## How Bibo works

Source code passes through these stages:

```text
file.bibo -> [Lexer] -> tokens -> [Parser] -> AST
    AST -> [Compiler] -> bytecode -> [VM] -> output              (reference, --vm)
    AST -> [PythonCodeGen] -> Python source -> [CPython] -> output (fast, default)
```

1. The lexer (`lexer.py`) splits the text into tokens: numbers, strings, names, operators, keywords and newlines. `age = 18` becomes `IDENT("age")`, `OP("=")`, `NUMBER(18)`, `NEWLINE`. It treats `#` and `//` as comments and skips newlines inside `( )` and `[ ]`.
2. The parser (`parser.py`) builds a tree called the AST from the tokens, using the grammar at the top of the file. Each node represents one action, such as assigning a value, defining a function, running a loop, importing a module or reading a member with `.`.
3. `runtime.py` holds the values and rules both engines share: Bibo functions, built-ins, Bibo's friendly operators (adding a number to a string joins them as text, `==` never treats `true` and `1` as equal), indexing, slicing, maps, error messages and call helpers.
4. The reference path compiles the AST to `Code` objects (`compiler.py`, `bytecode.py`): a flat list of `(opcode, argument)` instructions with a source line and column for each one. It decides at compile time which names are local, gives locals slot numbers and stores captured outer locals in frames. A peephole pass fuses common patterns such as `total = total + i` and compare-and-jump into superinstructions. The VM (`vm.py`) runs the bytecode with an operand stack, keeps Bibo's call stack in a Python list and enforces `try` / `catch` and recursion limits. It is the semantic reference and the `--vm` fallback.
5. The fast path (`pybackend.py`) walks the same AST and writes Python source. Bibo functions become Python functions, Bibo locals become Python locals, closures become Python closures and globals stay module globals. Each generated line has a source-map record. Bibo operations call helpers in `runtime.py`; plain integer operations and exact-arity Bibo calls use guarded inline fast paths. When Python raises `NameError`, `UnboundLocalError` or `RecursionError`, the engine translates it with the source map into the same `BiboRuntimeError` (message, line, column, call trace, module source) the VM would produce.
6. Modules are loaded on the first `import` by whichever engine is active. Both look in `bibo/lib/` first and then next to the program file, compile the module, run it once in its own globals and cache a `Module` object. Module functions keep a link to the module's globals, which is how `random` remembers its state between calls. `bibo/lib/` is written in Bibo and runs on the same engines as your programs.
7. The `web` standard library module (`bibo/lib/web.bibo`) uses the same module system. Routing, static registration, `web.input`, sessions wiring, flash messages, middleware, responses, error handling and dispatch are written in Bibo. The low-level HTTP parsing, multipart uploads, cookies, signed session files, static file reading, local server and client helpers live in `bibo/websupport.py`; the safe template parser and evaluator live in `bibo/webtemplate.py`. Both are loaded only when a program imports `web`. The `sqlite` module (`bibo/lib/sqlite.bibo` plus `bibo/sqlitemodule.py`) wraps Python's built-in `sqlite3` the same way.

When something goes wrong, the lexer, parser or engine raises a `BiboSyntaxError` or `BiboRuntimeError`. `errors.py` formats it with the file, line, column, source line and a `^` under the offending character. Errors raised while running an imported module carry that module's file name and source text, so the message points at the module line that failed.

## Testing

From the project root:

```bash
bibo test                                                  # all 648 tests, about a minute
bibo test v06 -v                                           # tests for maps, try/catch, f-strings, files ...
bibo test v07 -v                                           # fast backend, VM parity, eval order, fuzzing, CLI options
bibo test v08 -v                                           # web handle/server, templates, JSON, guestbook, fetch
bibo test v09 -v                                           # templates, static, sessions, uploads, sqlite, notes site
bibo test v10 -v                                           # helpers, commands and fast-backend regression tests
bibo test v11 -v                                           # bitwise, sets, slice steps, finally, json and time modules
bibo test v12 -v                                           # body limits, CSRF, for-else, password and files helpers, fuzz flows
bibo test website -v                                       # Bibo website build, previews, copied sources, Pages workflow
bibo test tests.test_bibo.TestModules -v                   # modules and import tests (dotted names work too)
bibo run examples/maps.bibo                                # run one example
bibo serve examples/web/hello_site.bibo 8080               # start a small web example
bibo serve examples/web/notes_site.bibo 8080               # start the complete notes website
bibo serve docs/comparisons/bibo/hello_web.bibo 8080            # run the Bibo comparison app
bibo run docs/website/site.bibo build _site                     # build the website with Bibo
python tools/self_check.py                                 # one-command check (runs the tests too)
python tools/benchmarks/run_benchmarks.py                        # compare speed with CPython (fast backend)
python tools/benchmarks/run_benchmarks.py --backend vm           # the same with the reference VM
python tools/profile_bibo.py tools/benchmarks/fib.bibo           # phase timings and cProfile
node tools/test_vscode_extension.js                        # 12 checks for the VS Code extension
python tools/build_vscode_extension.py                     # build dist/bibo-0.6.0.vsix
python tools/build_installer.py                            # build dist/BiboSetup.exe (and the vsix)
```

From a source checkout without installing, write `python -m bibo` (or `bibo.cmd` on Windows) in place of `bibo` above, for example `python -m bibo test v08 -v`. `bibo test` runs the same tests as `python -m unittest`.

The tests check arithmetic, strings, variables, logic, `if` / `else if`, `while`, functions, closures, scopes, `break` / `continue`, lists, indexing, `for` loops, list built-ins, syntax errors, runtime errors, the REPL, every example file, the benchmark outputs and the command line. The v0.6 tests in `tests/test_v06.py` cover maps and the `maps` module, slicing, augmented assignment, `in` / `not in`, `**`, chained comparisons, `try` / `catch` (including `break`, `continue` and `return` inside `try`), default parameters, unpacking, f-strings, triple-quoted strings, lazy `range` loops, `files`, `args`, `exit`, `is_number`, call-site trace lines, typo hints and the new standard library helpers. The v0.7 tests in `tests/test_v07.py` compare the fast backend and the VM on every example, benchmark, error, module error, echo mode and evaluation-order case, fuzz 120 deterministic random expressions in both engines, check Python-keyword and Unicode identifiers, repeated engine runs, `--emit-python`, `--vm`, `--python` and script arguments after flag-like options. The v0.8 tests in `tests/test_v08.py` cover route maps and `{name}` parameters, `web.input` precedence, HTML escaping, template errors, JSON/form/header responses, 404/405/500 behavior, real HTTP servers on both engines, the guestbook example with file storage, client `web.get`/`web.post`/`web.fetch`, and the Python comparison app. The v0.9 tests in `tests/test_v09.py` cover template loops/conditions/filters/inheritance/includes, template error messages and folder safety, static files and traversal blocking, cookies, signed sessions and tampering, flash messages, `before`/`after` hooks, custom 404/500 handlers, route groups and wildcard routes, multipart uploads and saving, SQLite queries/parameters/errors, and the complete notes website end to end on both engines. The VS Code extension has its own 12 checks in `tools/test_vscode_extension.js` (run with Node.js); they cover launcher detection, PATH lookup, argument quoting, the Code Runner setup and the `.bibo` file icon contributions. The Code Runner setup itself is also tested in VS Code with a temporary profile (a `.bibo` file gets the `.bibo` executor without replacing Code Runner's own mappings).

The v1.0 tests in `tests/test_v10.py` cover leaf factory calls (arity errors, reassignment, branching factories and factories that return functions with calls), shared depth-check errors for two-call recursion, and the fast launcher command on both engines. The v0.12 tests in `tests/test_v12.py` cover `web.max_body_size` in `web.handle` and on a live server (413 without reading the body), multipart uploads under the limit, CSRF tokens in forms, JSON and headers, template `for-else`, password hashing and checking, `files.is_file` / `is_dir`, 100 random language-pack expressions and 40 random finally flows on both engines. The v0.11 tests in `tests/test_v11.py` cover bitwise operators, sets (literals, set(), add/remove/discard, operations, loops, templates and errors), slice steps, finally blocks (normal flow, errors, return/break/continue, exit, nested and REPL lines), and the json and time modules. The v0.10 tests in `tests/test_v10.py` cover `files.make_dir` / `list_dir` / `copy` / `remove`, `web.escape` / `json_parse` / `today`, the `bibo run`, `bibo serve` and `bibo test` commands, and the fast-backend optimizations (published top-level locals, inferred int/str locals, direct and self-recursive calls, inline index and string fast paths, hoisted loop-condition type checks and their error parity). The website tests in `tests/test_website.py` run `docs/website/site.bibo`, check every page and local link, the showcase previews and copied sources, the timeline and benchmark numbers, the preview scripts, personal data and the Pages workflow. The same tests and self check run on GitHub Actions for every push to `main`: Python 3.10 to 3.14 on Ubuntu, and Python 3.13 on Windows together with the extension checks and the extension build (`.github/workflows/ci.yml`). The Website workflow (`.github/workflows/pages.yml`) runs `docs/website/site.bibo` and deploys `_site` to GitHub Pages on every push to `main`.

Turkish guides: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (step by step from zero), [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (testing and small exercises), [`docs/tr/web.md`](docs/tr/web.md) (web module) and [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md) (Bibo vs Python).

## Roadmap

| Version | Goal | Status |
|---|---|---|
| **v0.1.0** | Core language: variables, expressions, `if` / `else if` / `else`, `while`, built-ins, REPL, tests, docs | Done |
| **v0.2.0** | Functions and control flow: `fn`, `return`, local scopes, closures, recursion, `break`, `continue` | Done |
| **v0.3.0** | Lists and iteration: `[1, 2, 3]`, indexing, `for x in list { ... }`, `append`, `pop`, `range`, string indexing | Done |
| **v0.4.0** | Flexible syntax, friendlier operators, bytecode compiler and stack VM | Done |
| **v0.5.0** | Modules (`import`), standard library written in Bibo (`math`, `text`, `lists`, `random`), `bibo` command and Windows installer | Done |
| **v0.5.1** | VS Code extension (syntax highlighting, Run button, REPL command); the Windows installer sets it up automatically | Done |
| **v0.5.2** | VS Code extension 0.2.0: Code Runner support and a download hint when Bibo is missing | Done |
| **v0.6.0** | Maps, slicing, `+=` / `in` / `**`, chained comparisons, `try` / `catch` with call-site traces, default parameters, unpacking, f-strings, triple-quoted strings, lazy `range` loops, `files`, `args`, `exit`, `is_number`, more list and string helpers, VS Code extension 0.3.0 | Done |
| **v0.7.0** | Performance: fast Python backend (default), optimized reference VM, `--vm` fallback, `--emit-python`, faster startup, parity tests and fuzzing, new benchmark harness | Done |
| **v0.8.0** | Web programming: built-in `web` module, route maps, safe HTML templates, local server and HTTP client, web examples, comparison hub (speed and ease) | Done |
| **v0.9.0** | Full web toolkit: template inheritance/loops/filters, static files, cookies, signed sessions and flash, middleware, custom errors, uploads, route groups/wildcards, logging, SQLite module and the complete Bibo Notes example website | Done |
| **v0.10.0** | Bibo-built website with a `bibo-website` showcase entry, `bibo run` / `serve` / `test` commands, files and JSON helpers, faster backend (1.3x-1.7x of CPython), release check tool and refreshed examples docs | Done |
| **v0.11.0** | Language pack: bitwise operators, sets, slice step, `finally`, `json` and `time` modules, VS Code extension 0.4.0 and refreshed docs | Done |
| **v0.12.0** | Web hardening: body and upload limits, CSRF helpers, password helpers, template `for-else`, `files.is_file` / `is_dir`, VS Code extension 0.5.0, `web-hardening` showcase entry and refreshed docs | Done |
| **v1.0.0** | First stable release: fast launcher, v1.0 speed targets met (0.8x-1.1x compute, 0.055 s launcher startup), full language/stdlib/web toolkit, 646 tests, VS Code extension 0.5.0, installer, Bibo-built website and complete English/Turkish docs | Done |
| **v1.1.0** | Bibo Blog, new teal and mint site design with shared theme switch, installer wizard with Bibo logo and Windows Installed apps entry, VS Code extension 0.6.0 with the `[B]` file icon, cleaner repository layout, issue templates and security policy, 648 tests | Done |

## Contributing

Bug reports, questions and pull requests are welcome. Use the **Bug report** or **Feature request** form on the [issue tracker](https://github.com/axdeshwid/bibo/issues), and report security problems privately as described in [`SECURITY.md`](SECURITY.md). If you want to send a change:

- Run `bibo test` first, and add a test for new behavior.
- Keep the code simple. The files in `bibo/` are meant to be readable from top to bottom.
- Describe what you changed and how you tested it in your own words.

### Publishing your own copy on GitHub

```bash
git remote add origin https://github.com/axdeshwid/bibo.git
git push -u origin main
```

## License

MIT. See [LICENSE](LICENSE).
