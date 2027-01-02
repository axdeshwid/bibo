# Bibo

[![CI](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml/badge.svg)](https://github.com/axdeshwid/bibo/actions/workflows/ci.yml)
[![Bibo 2.12.2](https://img.shields.io/badge/Bibo-2.12.2-0f766e)](https://axdeshwid.github.io/bibo/)

**English** | [Türkçe](README.tr.md)

Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. Write a `.bibo` file and run it with the default Bibo engine or Bibo VM. Both follow the same language rules.

> New to Bibo and speak Turkish? [`docs/tr/getting-started.md`](docs/tr/getting-started.md) is a step-by-step beginner guide (in Turkish), with a ready-to-edit `first_program.bibo` and a double-clickable `bibo.cmd` launcher.

**Website: [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/)** shows every web release with a live browser preview and its source code, the full release timeline, speed and ease comparisons and a short language tour. The site has a **[Bibo Blog](https://axdeshwid.github.io/bibo/blog/)** for release posts and uses Bibo's own teal and mint design with a Light/Dark/System theme switch. The website is built by Bibo itself: [`docs/website/site.bibo`](docs/website/site.bibo) and the templates in [`docs/website/templates/`](docs/website/templates/) produce it on every push to `main`. It is bilingual: English at the root and Turkish under `tr/`, with a language switch on every page.

Bibo’s runtime requires Python 3.10+ and uses the Python standard library. The default engine generates Python code for CPython. Bibo VM executes Bibo bytecode. The distribution includes `web` and `sqlite` standard library engines, a template engine, a language server, a formatter, a REPL, an offline manual and Python API docs browser, a Visual Studio Code-inspired Tkinter IDE and a module loader. The standard library has twelve core modules written in Bibo (`math`, `text`, `lists`, `random`, `maps`, `files`, `paths`, `csv`, `json`, `time`, `web`, `sqlite`) plus `py` for Python interoperability ([docs/python-interop.md](docs/python-interop.md)), `process` for external programs and `net` for sockets and TLS ([docs/process-net.md](docs/process-net.md)), `native` for calling C libraries ([docs/native-ffi.md](docs/native-ffi.md)), `gui`, `media` and `game` for desktop widgets, audio/video and game math ([docs/gui-media-game.md](docs/gui-media-game.md)), and `numeric` for arrays, linear algebra and small ML helpers ([docs/numeric-ml.md](docs/numeric-ml.md)). The test suite has 1324 tests. Runtime benchmarks cover memory, web, templates and SQLite with a noise-robust performance gate in CI. The VS Code extension in `tools/vscode/` has its own 16 Node.js checks, 4 fake-host activation checks and a real VS Code Extension Host test.

**Bibo v2.12.2** Read CSV and JSON Lines one record at a time, join file paths and update existing canvas shapes. The [standard library](docs/stdlib.md) now has 20 modules and 364 public functions. [Windows Setup](https://github.com/axdeshwid/bibo/releases/latest/download/BiboSetup.exe) · [Release notes](docs/github/release-v2.12.2.md)

[Try the bouncing ball](examples/libraries/court.bibo) · [Test routes offline](examples/libraries/routes.bibo) · [Measurements](#performance)

**Platform work included in v2.9.0:** the `py` module lets Bibo programs use Tkinter, pygame, Pillow, NumPy, `ctypes` and other installed packages; `process` runs external tools such as FFmpeg and Buildozer; `net` adds TCP, UDP and TLS sockets; `native` calls C libraries through structures, pointers, arrays, buffers, callbacks and raw memory; `gui` wraps Tkinter widgets, `media` handles WAV audio and FFmpeg processes, `game` provides vectors, matrices and a fixed-timestep loop, `math` gains trigonometric functions, `numeric` adds python/numpy/torch array backends with `matmul`, `softmax` and `gradient_step`; `bibo new` creates projects from eight templates (`cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile`, `ml`), `bibo doctor` reports optional packages and external tools with install hints, and `bibo build desktop|mobile` plans or runs PyInstaller, Buildozer and Briefcase packages ([docs/project-tools.md](docs/project-tools.md)); `bibo debug` steps through programs on the reference VM with breakpoints, `step`/`next`/`continue`, variable inspection and backtraces, `bibo profile` reports calls and time per Bibo function on the VM, and the differential fuzzer corpus grew to 38 seeds ([docs/debug-profile.md](docs/debug-profile.md)); and `web.serve` accepts an options map for a production mode with TLS, parallel request handling, multi-process workers, HTTP/1.1 keep-alive, request timeouts, proxy headers, graceful shutdown and a `web.wsgi` callable handle (`tools/bench_web.py` measures throughput). See [docs/python-interop.md](docs/python-interop.md), [docs/process-net.md](docs/process-net.md), [docs/native-ffi.md](docs/native-ffi.md), [docs/gui-media-game.md](docs/gui-media-game.md), [docs/numeric-ml.md](docs/numeric-ml.md), [docs/web.md](docs/web.md) and the [platform roadmap](docs/platform-roadmap.md).

**Performance improvements in v2.10.0** lazy CLI and `web` imports (launcher startup back to CPython parity), fast codegen paths for `append`, `pop`, `len`, `str` and `type` with direct string and integer comparisons, a bounded bytecode cache for imported Bibo modules, template parse/expression/merge caches with direct dotted-path lookups, fast SQLite row maps and thin library checks, fused VM opcodes for closure list indexing and constant-left binary expressions, and a benchmark comparison tool. See [docs/performance-plan.md](docs/performance-plan.md) for the plan, baseline, targets and slice results.

**Manual and IDE in v2.10.0** `bibo docs` serves the Markdown guides and READMEs offline on 127.0.0.1 with Turkish-aware search, tables of contents, responsive light/dark styling and a static HTML export (`bibo docs --build DIR`); `bibo docs --search QUERY` searches from a terminal and `bibo docs api [module]` opens local Python API pages for the `bibo` package modules on the same loopback server. `bibo ide [file.bibo] [--folder DIR]` is a dark, Visual Studio-inspired Tkinter workspace with the official Bibo logo in the window icon, top bar, Welcome page, Docs view and About dialog: custom menu bar and toolbar, activity bar, New Project that creates `Documents/Bibo/<name>/main.bibo` and opens it, Explorer with lazy folder tree, inline file/folder creation, rename and delete, and function Outline, project-wide search, Ctrl+P quick open, multi-tab editor with line numbers, minimap, bracket matching, auto-indent, find/replace, comment toggle and zoom, dark Problems table, Output panel, Debug Console, integrated Terminal (Bibo REPL), and a debugger that runs to the first breakpoint with a floating debug toolbar, gutter breakpoints and step/continue controls. `bibo repl` is the explicit REPL entry with `:help`, `:vars`, `:quit` and readline completion. See [docs/offline-docs.md](docs/offline-docs.md) and [docs/ide.md](docs/ide.md).

**IDE in this checkout** Search commands with `Ctrl+Shift+P` and edit two files side by side with `Ctrl+\`. Bibo language services provide suggestions, hover help and `F12` definition navigation. See the [IDE guide](docs/ide.md).

Older labels mark historical releases. Bibo and Setup report 2.12.2. The VS Code extension has its own version, 0.8.1.

GitHub's language bar currently reports this repository as Python because `.bibo` is not yet registered in `github/linguist`. The TextMate grammar lives in [axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar), and the usage counter, readiness checklist and ready-to-submit Linguist pull request are in [`docs/linguist-submission.md`](docs/linguist-submission.md).

## Bibo vs Python at a glance

Want to compare Bibo with Python quickly? Start here:

- **[COMPARISONS.md](docs/comparisons.md)**: speed and ease tables, what Bibo makes easier and where Python is still better.
- **[Benchmarks](tools/benchmarks/README.md)**: benchmark programs, methodology and raw results in `tools/benchmarks/results/`.
- **[Ease comparison](docs/comparisons/ease.md)**: the same small web app in Bibo and Python side by side, with line counts and real error output.

| Quick comparison | Bibo main branch | Python 3.11 | Source |
|---|---:|---:|---|
| Recursive `fib(25)` | 0.088 s | 0.080 s | [benchmarks](tools/benchmarks/README.md) |
| `while` loop, 200,000 iterations | 0.068 s | 0.092 s | [benchmarks](tools/benchmarks/README.md) |
| Launcher startup | 0.057 s | 0.064 s | [benchmarks](tools/benchmarks/README.md) |
| Small web app code size | 36 lines (22 code) | 63 lines (52 code) | [docs/comparisons/bibo/hello_web.bibo](docs/comparisons/bibo/hello_web.bibo) vs [docs/comparisons/python/hello_web.py](docs/comparisons/python/hello_web.py) |
| Dependencies for that web app | none, `web` is built in | standard library only in the compared file; Flask/FastAPI need pip | [docs/comparisons/ease.md](docs/comparisons/ease.md) |

The sample notebook uses templates, static files, SQLite, sessions and a JSON API together. [notes_site.bibo](examples/web/notes_site.bibo)

## About this project

Bibo programs use the same language tools as the standard library and this website.

- Bibo parses source files with its own lexer and parser.
- The [standard library](bibo/lib/) contains Bibo modules you can read and run. They use built-in functions to access system services.
- Blocks use `{ }` only, so indentation does not matter. A line can continue on the next line after an operator, inside `( )` / `[ ]` or inside a map literal.
- Bibo is less strict than Python in small ways: any value can be a condition (`0`, `""`, `[]`, `{}` and `null` count as false), `+` joins text with numbers, and `*` repeats text and lists.
- Errors show the file, line, column, the source line and the exact character. When the error is inside an imported module, the file shown is that module.
- Every release includes tests, examples and a benchmark, and the numbers in the docs are the ones that were measured.

The [performance section](#performance) covers both engines and reports slowdowns too.

## What is new in v2.11.0

Run `bibo profile --python --memory app.bibo` to measure function time and peak traced bytes on the fast engine. Use `--vm` for the reference engine. `lazy_range` creates a reusable progression, `files.each_line` reads one line at a time and `sqlite.execute_many` binds rows in a batch. The IDE adds a command palette (Ctrl+Shift+P), split editing and Go to Definition (F12). [Measurements and examples](docs/performance-plan.md)

## What is new in v2.10.0

Run `bibo ide`, select **New Project** and press F5 to run the starter. Set a breakpoint with F9 and start debugging with F8. From a terminal, use `bibo docs` for the manual and `bibo docs api` for Python modules. The IDE needs Tkinter.

## What is new in v2.9.0

- **Python bridge and systems programming:** `py` loads Python modules with automatic value conversion, handles and Bibo callbacks; `process` runs external programs without a shell by default; `net` provides TCP, UDP and TLS sockets; `native` calls C libraries through structs, pointers, arrays, buffers, callbacks and raw memory. A C shim template and a driver control tool example (Linux ioctl, Windows DeviceIoControl, user-space mock) are under `examples/native/`; see [docs/python-interop.md](docs/python-interop.md), [docs/process-net.md](docs/process-net.md) and [docs/native-ffi.md](docs/native-ffi.md)
- **Desktop, games, audio and video:** `gui` wraps Tkinter widgets, `media` reads and writes WAV and drives FFmpeg processes, `game` adds vectors, 4x4 matrices and a fixed-timestep loop, and `math` gains trigonometry; see [docs/gui-media-game.md](docs/gui-media-game.md)
- **Numeric arrays and small ML:** `numeric` supports `python`, `numpy` (default when installed) and `torch` backends with `array`, `zeros`, `ones`, `shape`, `dtype`, `tolist`, `item`, `matmul`, `dot`, `add`, `subtract`, `multiply`, `scale`, `transpose`, `sum`, `mean`, `softmax` and `gradient_step`, plus working linear regression and softmax examples; see [docs/numeric-ml.md](docs/numeric-ml.md)
- **Production web options:** `web.serve` accepts an options map for TLS, parallel threads, multi-process workers, HTTP/1.1 keep-alive, request timeouts, proxy headers, access logs, graceful shutdown and a `web.wsgi` callable; `tools/bench_web.py` measures throughput; see [docs/web.md](docs/web.md)
- **Project tools and packaging:** `bibo new` creates `cli`, `web`, `api`, `gui`, `game2d`, `game3d`, `mobile` and `ml` projects; `bibo doctor` reports optional packages and external tools; `bibo build desktop|mobile` wraps PyInstaller, Buildozer and Briefcase; see [docs/project-tools.md](docs/project-tools.md)
- **Debugging, profiling and fuzzing:** `bibo debug` adds VM breakpoints, stepping, variable inspection and backtraces; `bibo profile` reports calls and time per Bibo function; the differential fuzz corpus has 38 seeds; see [docs/debug-profile.md](docs/debug-profile.md)
- **Tests and docs:** 797 tests in total (including the C shim/driver mock compilation when a C compiler exists, both-engine numeric tests, debugger/profiler tests and tool tests), 33 Python files and bilingual guides for every module

## What was new in v2.2.0

- **Linter (`bibo lint`):** reports unused imports (W001), unused local variables (W002), unreachable code after return/break/continue/raise (W003), local or parameter names that shadow built-ins (W004) and duplicate literal map keys (W005); supports files, folders, `--stdin` and `--json`, and the language server publishes the same warnings as diagnostics
- **Project test runner:** in a Bibo project, `bibo test` discovers `tests/test_*.bibo` files and runs them with `test(name, fn)`, `assert`, `assert_true`, `assert_false`, `assert_equal`, `assert_not_equal` and `fail(message)`. Each test has its own try/except, so one failure does not hide the rest
- **Packages and dotted imports:** `pkg/__init__.bibo` is a package module, `import pkg.mod` loads `pkg/mod.bibo` (or `pkg/mod/__init__.bibo`) and binds the last segment unless `as` is used; `from pkg.mod import name` and circular-import checks work as before
- **Browser playground:** the website has a Playground page that runs small Bibo programs in the browser with a pinned Pyodide build and a static bundle of the Bibo sources generated by the site builder
- **Packaging and distribution:** `tools/build_package.py` builds a pure-Python wheel and source distribution with only the standard library; a `package` CI job builds them, installs the wheel into a clean virtual environment and checks `bibo --version`. The release notes list the wheel/sdist assets alongside the installer and VSIX; see the [v2.2.0 release notes](docs/github/release-v2.2.0.md)
- **Tests and docs:** `tests/test_v22.py` covers packages, the linter, the project test runner, packaging and the playground bundle; 713 tests in total

## What was new in v2.1.0

- **Structured errors and `raise`:** the catch variable is now a string-compatible error value with `kind`, `message`, `line`, `col`, `filename` and `trace` fields; `raise "message"`, `raise err` and `raise("message")` raise or re-raise runtime errors. Existing code that prints or joins the catch variable keeps working, and `raise` is a soft keyword so old variable and function names still work
- **Binary files:** `files.read_bytes`, `files.write_bytes` and `files.append_bytes` use lists of byte values 0-255, alongside the existing UTF-8 text helpers
- **Formatter and language server:** `bibo fmt` formats files, folders or stdin with `--check` mode; `bibo lsp` provides diagnostics, completion, hover, symbols, go to definition and formatting over stdio. VS Code extension 0.8.0 adds the matching client and the `bibo.lsp` setting; see the [v2.1.0 release notes](docs/github/release-v2.1.0.md)
- **REPL:** finished top-level `if` and `try` blocks can be extended with `elif`/`else` and `catch`/`finally` on the next line, and command history is saved when readline is available
- **Fuzzing, lint and tests:** `tools/fuzz.py` runs a committed corpus plus generated and mutated programs on both engines (seeded from the CI run number); `pyproject.toml` configures ruff and mypy with dedicated CI jobs; `tests/test_v21.py` covers the new features
- **Website:** every page starts with a live development counter showing days, hours, minutes and seconds since 25 December 2026 (UTC+3), with a build-time fallback and English/Turkish labels

## What was new in v2.0.0

- **Major version with breaking defaults:** sessions now require a secret of at least 32 characters and old session files are invalidated; `web.fetch` only accepts HTTP(S) URLs and limits responses; the default 500 page hides internal errors; SQLite BLOBs return raw bytes; the installer refuses non-empty folders not created by Bibo. Update existing apps as described in the [v2.0.0 release notes](docs/github/release-v2.0.0.md)
- **Safer web defaults:** `web.sessions` has no default secret; it requires at least 32 characters, supports server-side expiry (`max_age`), a `secure` cookie option and `web.regenerate_session(req)`. Cookies accept `secure` and require it with `SameSite=None`; response headers reject line breaks; default 500 responses are a generic `500 - Internal server error`; `web.fetch` allows only HTTP(S) URLs and limits response bodies to 1 MB by default
- **SQLite and template hardening:** `sqlite.begin` / `commit` / `rollback` / `transaction`, row limits, BLOB values returned as raw bytes, a per-handle lock and `busy_timeout`; template include loops are detected and the template cache is bounded
- **Manifest-based Windows installer:** install refuses foreign non-empty folders, upgrades remove files from the old manifest and roll back on failure, and uninstall deletes only Bibo files while keeping user files. Executables carry version metadata and a DPI manifest, the shortcut uses the Bibo icon, CLI pipes are read asynchronously and `tools/sign_installer.py` adds optional Authenticode signing
- **Testing and CI:** 671 tests (14 hardening, 4 site-checker, 4 performance-gate), `tools/quality_check.py`, `tools/test_installer.py`, real VS Code Extension Host test, HTML/accessibility/external-link site checker, coverage on Ubuntu 3.13, Windows 3.10/3.13/3.14, macOS, SHA-pinned GitHub Actions, test-gated website publishing, CodeQL and Dependabot
- **Runtime benchmarks and performance gate:** peak RSS memory, local web throughput/latency, inline and inherited template rendering, and SQLite transactions/paged reads; static caps plus same-platform baseline tolerances run in CI and save JSON results as an artifact
- **VS Code extension 0.7.0:** Marketplace metadata and icon, a Code Runner entry that uses the resolved launcher path, 14 helper checks, 4 fake-host activation checks and a real VS Code Extension Host test
- **Website, blog and docs:** the blog index, posts, RSS (`feed.xml`, `tr/feed.xml`), sitemap and JSON-LD are generated from one `blog_posts()` list; canonical URLs and a default social card, keyboard support in the theme menu, `prefers-reduced-motion`, and English/Turkish v2.0.0 posts. The README was shortened; the language guide moved to `docs/language.md` and `docs/tr/dil-rehberi.md`, and `ARCHITECTURE.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `docs/grammar.md`, plus English getting-started and testing guides were added

## What was new in v1.1.0

- **Bibo Blog:** the website has a separate blog section at [axdeshwid.github.io/bibo/blog](https://axdeshwid.github.io/bibo/blog/) with a card-based latest posts list. The Bibo 1.0.0 release post lives at [blog/2026/12/26/Bibo-1.0.0](https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/) and has Open Graph and Twitter cards with the Bibo 1.0.0 social image
- **New website design:** every main page and blog page uses Bibo's teal and mint palette, self-hosted Space Grotesk and Manrope fonts, rounded cards, a compact sticky header with pill navigation and a Light/Dark/System theme switch that is shared across the site
- **Python-style installer wizard:** `BiboSetup.exe` has Install Now and Customize installation pages, Optional Features, Advanced Options, a progress log and a Setup was successful finish page; the header uses the real Bibo `[B]` logo, and the installer and uninstaller use `tools/installer/bibo.ico`
- **Windows Installed apps:** the installer registers **Bibo Language 1.1.0** under publisher Bibo Language with install date, URLs, version fields and the Bibo icon, so searching for `bibo` in Windows Settings -> Installed apps finds it
- **VS Code extension 0.6.0:** adds the Bibo `[B]` file icon for `.bibo` files in the Explorer, along with syntax highlighting, the Run button, the REPL command and Code Runner support (12 Node.js checks); that release shipped `bibo-0.6.0.vsix`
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
- **Both engines:** every new web feature and the SQLite module are tested on the default Bibo engine and the reference VM in `tests/test_v08.py` and `tests/test_v09.py`. The suite now has 648 tests, including `tests/test_website.py` for the project website, `tests/test_v10.py` for helpers, commands and fast-backend optimizations, `tests/test_v11.py` for the language pack and `tests/test_v12.py` for the web hardening helpers
- **Guides:** [`docs/web.md`](docs/web.md) in English and [`docs/tr/web.md`](docs/tr/web.md) in Turkish cover every feature with examples
- **Comparison hub:** [`docs/comparisons.md`](docs/comparisons.md), [`docs/comparisons/ease.md`](docs/comparisons/ease.md) and runnable [`docs/comparisons/bibo/hello_web.bibo`](docs/comparisons/bibo/hello_web.bibo) vs [`docs/comparisons/python/hello_web.py`](docs/comparisons/python/hello_web.py) stay near the top of this README
- **Bibo-built project website:** [axdeshwid.github.io/bibo](https://axdeshwid.github.io/bibo/) is generated by Bibo itself: [`docs/website/site.bibo`](docs/website/site.bibo) reads the changelog, benchmarks, comparisons and examples, fills the templates in [`docs/website/templates/`](docs/website/templates/) and writes the static site; `.github/workflows/pages.yml` deploys it. English pages live at the root and a full Turkish edition lives under `tr/`, with a language switch on every page. Future web releases are added to `showcase_entries()` (and `showcase_translations()` for Turkish) in `docs/website/site.bibo`; see [`docs/website.md`](docs/website.md)

## Quick start

Requires Python 3.10 or newer.

### On Windows: the installer

Download `BiboSetup.exe` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and double-click it. The installer:

- checks whether Python 3.10 or newer is available (`py -3` or `python`) and offers a button to open python.org if it is missing;
- extracts Bibo to `%LOCALAPPDATA%\Programs\Bibo`, including the standard library, examples, Turkish guides and this README;
- adds that folder to your user PATH, so `bibo` works in a new terminal window;
- creates a "Bibo" folder in the Start Menu with shortcuts for the console (REPL), the IDE, the offline manual and the Python API docs, and registers **Bibo Language 2.12.1** in Windows Settings -> Installed apps (search for `bibo`), with the Bibo icon and a working uninstall entry;
- installs the Bibo extension into VS Code when VS Code is found (stable or Insiders), so `.bibo` files get syntax highlighting and a play button.

Open a **new** terminal after installing, then run:

```powershell
bibo --version
bibo examples\hello.bibo
bibo
bibo docs
bibo docs api
bibo ide examples\hello.bibo
```

The installer also takes `/S` (silent), `/D=<folder>` (install somewhere else), `/NOPATH`, `/NOSTARTMENU`, `/NOREG` and `/NOVSCODE` (skip PATH, shortcut, registry or the VS Code extension). To remove it silently, run `"%LOCALAPPDATA%\Programs\Bibo\uninstall.exe" /UNINSTALL /S`. If a silent install fails, it writes `%TEMP%\BiboSetup-error.log` and exits with code 1.

### In VS Code

When the installer finds VS Code, it adds the Bibo extension. Open VS Code again (or run **Developer: Reload Window** if it was already open), then open any `.bibo` file. `.bibo` files show the Bibo `[B]` file icon in the Explorer, alongside the Python icon for `.py` files. You get syntax highlighting and a play button in the editor title; it saves the file and runs it in a terminal, so programs using `input()` work. **Bibo: Open Bibo REPL** from the Command Palette opens the interactive shell.

If Code Runner is also installed, its **Run Code** button works with `.bibo` files too. When a `.bibo` file is opened, the Bibo extension adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension` in your user settings, unless you have already set a `.bibo` entry in user, workspace or folder settings. Code Runner's other defaults stay as they are. Code Runner runs the command in its Output panel by default, where `input()` does not work; for programs that read input, either set `code-runner.runInTerminal` to `true` or use the Bibo play button, which always opens a terminal.

If Bibo itself is not installed (for example when you installed only the extension), the Bibo play button and **Bibo: Open Bibo REPL** show a warning with the download link and an **Open download page** button.

If the installer did not find VS Code or you skipped the extension, download `bibo-0.8.1.vsix` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and install it with:

```bash
code --install-extension bibo-0.8.1.vsix
```

In VS Code you can also use **Extensions: Install from VSIX...** and pick the downloaded file. To remove the extension later, run `code --uninstall-extension axdeshwid.bibo`.

To build the extension from the source folder instead:

```bash
python tools/build_vscode_extension.py
code --install-extension dist/bibo-0.8.1.vsix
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

# Offline manual, terminal search and Python API docs
bibo.cmd docs
bibo.cmd docs --search "native ffi"
bibo.cmd docs api

# Tkinter editor, shell, runner and debugger
bibo.cmd ide examples\hello.bibo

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

This needs the C# compiler that comes with .NET Framework 4.x (`csc.exe` on Windows). It writes `dist/BiboSetup.exe` and rebuilds `dist/bibo-0.8.1.vsix` with `tools/build_vscode_extension.py`, then embeds both in the installer. Nothing extra is downloaded.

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

The complete language guide, standard library reference, web guide and current limitations live in [`docs/language.md`](docs/language.md). New to Bibo? Start with the short [getting-started guide](docs/getting-started.md) or try [`first_program.bibo`](first_program.bibo).

## Examples

[`records.bibo`](examples/libraries/records.bibo)

```bibo
import csv, maps, json
rows = csv.parse("city,count\nİzmir,2\nAnkara,4")
counts = maps.from_items([rows[1], rows[2]])
print(json.stringify(maps.pick(counts, ["Ankara"])))
```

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

Windows x64, Python 3.11.6, 2 January 2027. Three checkouts ran identical scripts in fresh processes. The six possible orders ran three times each after two warm-ups. All outputs checked. Medians in milliseconds include startup.

| Program | Bibo v2.12.0 (ms) | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) | Δ / 2.12.1 |
|---|---:|---:|---:|---:|
| fib(25) | 92.593 | 90.006 | 88.905 | -1.22% |
| loop 200000 | 81.785 | 69.946 | 70.247 | 0.43% |
| loop local 200000 | 83.282 | 71.617 | 71.341 | -0.39% |
| for range 200000 | 74.189 | 70.601 | 70.322 | -0.40% |
| closures 100000 | 87.221 | 84.486 | 84.884 | 0.47% |
| string build 4000 | 65.545 | 60.257 | 60.984 | 1.21% |
| map ops 50000 | 112.501 | 108.353 | 106.758 | -1.47% |
| startup | 63.387 | 60.105 | 60.222 | 0.20% |

Against 2.12.1, map operations took 1.47% less time and string building took 1.21% longer. Startup changed by +0.20%. Small differences can reflect system load. In a separate VM check we alternated versions 12 times after two warm-ups. Startup went from 62.58 to 62.56 ms, the global loop from 873.49 to 874.08 ms and the local loop from 913.11 to 927.62 ms.

Independent series in seconds, one warm-up and five runs.

| Program | Bibo v2.12.1 | Bibo v2.12.2 | Bibo VM v2.12.1 | Bibo VM v2.12.2 | Python 3.11 |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0.091 | 0.088 | 0.372 | 0.375 | 0.080 |
| loop 200000 | 0.070 | 0.068 | 0.882 | 0.874 | 0.092 |
| loop local 200000 | 0.072 | 0.071 | 0.931 | 0.902 | 0.077 |
| for range 200000 | 0.070 | 0.073 | 0.641 | 0.674 | 0.077 |
| closures 100000 | 0.083 | 0.082 | 0.401 | 0.401 | 0.080 |
| string build 4000 | 0.059 | 0.060 | 0.088 | 0.085 | 0.061 |
| map ops 50000 | 0.109 | 0.107 | 0.951 | 0.985 | 0.106 |
| startup | 0.059 | 0.057 | 0.062 | 0.063 | 0.064 |
| startup (python -m) | 0.104 | 0.104 | 0.102 | 0.097 | 0.060 |

Default engine, one warm-up and seven measured runs. Local dispatch excludes networking. On this machine text.words fell from 15.102 to 0.599 ms. Two operations took longer than in 2.12.1, text.split (+29.6%) and game.mat4_multiply (+8.3%). These results apply to the workloads below.

| Operation | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 25.194 | 25.149 |
| `game.mat4_multiply` · 500 products | 7.507 | 8.133 |
| `web.handle` · 100 calls, 20 routes | 9.714 | 9.036 |
| `text.split` · 4,000 separators | 0.205 | 0.266 |
| `text.trim` · 23,889 characters + 5 spaces | 94.302 | 0.035 |
| `text.words` · 3,000 words | 15.102 | 0.599 |
| `lists.reverse` · 10,000 items | 5.505 | 0.059 |
| `maps.merge` · 2 × 3,000 keys | 2.363 | 0.240 |

[Raw measurements](https://github.com/axdeshwid/bibo/tree/v2.12.2/tools/benchmarks/results) · [Test report](https://axdeshwid.github.io/bibo/comparisons.html#libraries)

## Project structure

```text
Bibo/
├── bibo/                # the language implementation
│   ├── launcher.py      # fast launcher used by bibo.cmd (python -S, no runpy)
│   ├── *.py             # lexer, parser, compiler, bytecode, VM, fast backend, web/sqlite helpers, REPL
│   └── lib/             # standard library written in Bibo (20 modules)
├── docs/
│   ├── web.md           # web module guide (English)
│   ├── offline-docs.md  # bibo docs, search, static export and bibo docs api
│   ├── ide.md           # Visual Studio Code-inspired Bibo IDE: editor, Explorer, search, terminal, linter, debugger
│   ├── website.md       # the Bibo-built website and how to add a release
│   ├── examples.md      # every example with its code and output
│   ├── comparisons.md   # speed and ease comparison hub (English)
│   ├── comparisons/     # runnable Bibo and Python comparison apps + ease.md
│   ├── website/         # the project website built by Bibo (site.bibo, templates/, assets/, previews/)
│   ├── github/          # drafts for repository settings, releases and posts
│   └── tr/              # Turkish guides (getting started, testing, examples, web, comparison)
├── examples/            # sample Bibo programs (examples/web/ for web apps)
├── tests/               # automated tests: test_bibo.py, test_v06.py ... test_v210.py, test_docs.py, test_ide.py, test_repl_tools.py, test_website.py
├── tools/
│   ├── benchmarks/      # speed comparisons, programs and JSON results
│   ├── installer/       # BiboSetup.cs (Windows installer source)
│   ├── vscode/          # VS Code extension source
│   ├── self_check.py    # one-command check
│   ├── profile_bibo.py  # phase timings and cProfile for either backend
│   ├── build_vscode_extension.py # builds dist/bibo-0.8.1.vsix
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

The runtime implementation in `bibo/*.py` spans 42 Python files and about 30,800 lines of Python. The standard library in `bibo/lib` contains 20 modules written in Bibo.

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
bibo test                                                  # all 1324 tests
bibo new --list                                            # project templates: cli, web, api, gui, game2d, game3d, mobile, ml
bibo doctor                                                # optional packages and external tools with install hints
bibo build desktop myapp --dry-run                         # show the PyInstaller command for a project
bibo debug examples/hello.bibo                             # interactive debugger on the reference VM
bibo profile examples/recursion.bibo                       # calls and time per Bibo function (reference VM)
bibo docs                                                  # serve the offline manual with search on 127.0.0.1
bibo docs --search debugger                                # search the manual from the terminal
bibo docs api                                              # Python API reference for the bibo package
bibo ide examples/hello.bibo                               # Tkinter editor, shell, runner and debugger
python -m unittest tests.test_docs tests.test_ide tests.test_repl_tools  # manual, IDE and REPL tool tests
bibo test v06 -v                                           # tests for maps, try/catch, f-strings, files ...
bibo test v07 -v                                           # fast backend, VM parity, eval order, fuzzing, CLI options
bibo test v08 -v                                           # web handle/server, templates, JSON, guestbook, fetch
bibo test v09 -v                                           # templates, static, sessions, uploads, sqlite, notes site
bibo test v10 -v                                           # helpers, commands and fast-backend regression tests
bibo test v11 -v                                           # bitwise, sets, slice steps, finally, json and time modules
bibo test v12 -v                                           # body limits, CSRF, for-else, password and files helpers, fuzz flows
bibo test website -v                                       # Bibo website build, previews, copied sources, Pages workflow
bibo fmt --check examples/hello.bibo                       # check formatting (bibo fmt writes changes)
bibo lint examples/hello.bibo                               # unused names, unreachable code and shadowing warnings
python tools/build_package.py                               # build wheel and sdist in dist/
bibo lsp                                                   # language server on stdio
python -m unittest tests.test_v21                          # structured errors, fmt, LSP, REPL and fuzz tests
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
python tools/fuzz.py --iterations 100 --seed 1                    # differential fuzzing (corpus + generated + mutations)
ruff check . && mypy                                              # static lint and type check
node tools/test_vscode_extension.js                        # 16 checks for the VS Code extension
python tools/build_vscode_extension.py                     # build dist/bibo-0.8.1.vsix
python tools/build_installer.py                            # build dist/BiboSetup.exe (and the vsix)
```

From a source checkout without installing, write `python -m bibo` (or `bibo.cmd` on Windows) in place of `bibo` above, for example `python -m bibo test v08 -v`. `bibo test` runs the same tests as `python -m unittest`.

The tests check arithmetic, strings, variables, logic, `if` / `else if`, `while`, functions, closures, scopes, `break` / `continue`, lists, indexing, `for` loops, list built-ins, syntax errors, runtime errors, the REPL, every example file, the benchmark outputs and the command line. The v0.6 tests in `tests/test_v06.py` cover maps and the `maps` module, slicing, augmented assignment, `in` / `not in`, `**`, chained comparisons, `try` / `catch` (including `break`, `continue` and `return` inside `try`), default parameters, unpacking, f-strings, triple-quoted strings, lazy `range` loops, `files`, `args`, `exit`, `is_number`, call-site trace lines, typo hints and the new standard library helpers. The v0.7 tests in `tests/test_v07.py` compare the fast backend and the VM on every example, benchmark, error, module error, echo mode and evaluation-order case, fuzz 120 deterministic random expressions in both engines, check Python-keyword and Unicode identifiers, repeated engine runs, `--emit-python`, `--vm`, `--python` and script arguments after flag-like options. The v0.8 tests in `tests/test_v08.py` cover route maps and `{name}` parameters, `web.input` precedence, HTML escaping, template errors, JSON/form/header responses, 404/405/500 behavior, real HTTP servers on both engines, the guestbook example with file storage, client `web.get`/`web.post`/`web.fetch`, and the Python comparison app. The v0.9 tests in `tests/test_v09.py` cover template loops/conditions/filters/inheritance/includes, template error messages and folder safety, static files and traversal blocking, cookies, signed sessions and tampering, flash messages, `before`/`after` hooks, custom 404/500 handlers, route groups and wildcard routes, multipart uploads and saving, SQLite queries/parameters/errors, and the complete notes website end to end on both engines. The VS Code extension has its own 16 checks in `tools/test_vscode_extension.js` (run with Node.js); they cover launcher detection, PATH lookup, argument quoting, the Code Runner setup and the `.bibo` file icon contributions. The Code Runner setup itself is also tested in VS Code with a temporary profile (a `.bibo` file gets the `.bibo` executor without replacing Code Runner's own mappings).

The v1.0 tests in `tests/test_v10.py` cover leaf factory calls (arity errors, reassignment, branching factories and factories that return functions with calls), shared depth-check errors for two-call recursion, and the fast launcher command on both engines. The v0.12 tests in `tests/test_v12.py` cover `web.max_body_size` in `web.handle` and on a live server (413 without reading the body), multipart uploads under the limit, CSRF tokens in forms, JSON and headers, template `for-else`, password hashing and checking, `files.is_file` / `is_dir`, 100 random language-pack expressions and 40 random finally flows on both engines. The v0.11 tests in `tests/test_v11.py` cover bitwise operators, sets (literals, set(), add/remove/discard, operations, loops, templates and errors), slice steps, finally blocks (normal flow, errors, return/break/continue, exit, nested and REPL lines), and the json and time modules. The v0.10 tests in `tests/test_v10.py` cover `files.make_dir` / `list_dir` / `copy` / `remove`, `web.escape` / `json_parse` / `today`, the `bibo run`, `bibo serve` and `bibo test` commands, and the fast-backend optimizations (published top-level locals, inferred int/str locals, direct and self-recursive calls, inline index and string fast paths, hoisted loop-condition type checks and their error parity). The website tests in `tests/test_website.py` run `docs/website/site.bibo`, check every page and local link, the showcase previews and copied sources, the timeline and benchmark numbers, the preview scripts, personal data and the Pages workflow. The same tests and self check run on GitHub Actions for every push to `main`: Python 3.10 to 3.14 on Ubuntu, and Python 3.13 on Windows together with the extension checks and the extension build (`.github/workflows/ci.yml`). The Website workflow (`.github/workflows/pages.yml`) runs `docs/website/site.bibo` and deploys `_site` to GitHub Pages on every push to `main`.

Turkish guides: [`docs/tr/getting-started.md`](docs/tr/getting-started.md) (step by step from zero), [`docs/tr/testing-guide.md`](docs/tr/testing-guide.md) (testing and small exercises), [`docs/tr/web.md`](docs/tr/web.md) (web module) and [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md) (Bibo vs Python).

## Roadmap

See the [v2.12.0 to v3.0.0 language roadmap](docs/language-roadmap.md) for the core audit, work in progress and release criteria.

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
| **v0.7.0** | Performance: default Bibo engine, optimized reference VM, `--vm` fallback, `--emit-python`, faster startup, parity tests and fuzzing, new benchmark harness | Done |
| **v0.8.0** | Web programming: built-in `web` module, route maps, safe HTML templates, local server and HTTP client, web examples, comparison hub (speed and ease) | Done |
| **v0.9.0** | Full web toolkit: template inheritance/loops/filters, static files, cookies, signed sessions and flash, middleware, custom errors, uploads, route groups/wildcards, logging, SQLite module and the complete Bibo Notes example website | Done |
| **v0.10.0** | Bibo-built website with a `bibo-website` showcase entry, `bibo run` / `serve` / `test` commands, files and JSON helpers, faster backend (1.3x-1.7x of CPython), release check tool and refreshed examples docs | Done |
| **v0.11.0** | Language pack: bitwise operators, sets, slice step, `finally`, `json` and `time` modules, VS Code extension 0.4.0 and refreshed docs | Done |
| **v0.12.0** | Web hardening: body and upload limits, CSRF helpers, password helpers, template `for-else`, `files.is_file` / `is_dir`, VS Code extension 0.5.0, `web-hardening` showcase entry and refreshed docs | Done |
| **v1.0.0** | First stable release: fast launcher, v1.0 speed targets met (0.8x-1.1x compute, 0.055 s launcher startup), full language/stdlib/web toolkit, 646 tests, VS Code extension 0.5.0, installer, Bibo-built website and complete English/Turkish docs | Done |
| **v1.1.0** | Bibo Blog, new teal and mint site design with shared theme switch, installer wizard with Bibo logo and Windows Installed apps entry, VS Code extension 0.6.0 with the `[B]` file icon, cleaner repository layout, issue templates and security policy, 648 tests | Done |
| **v2.0.0** | Major security and reliability hardening: required session secrets, expiry and rotation, secure cookies, header and fetch limits, SQLite transactions and BLOBs, manifest-based installer with rollback, 670 tests, real VS Code Extension Host test, site checker, runtime benchmarks and performance gate, data-driven blog with RSS and JSON-LD, VS Code extension 0.7.0 | Done |
| **v2.1.0** | Developer tools: structured error values and `raise`, binary `files` helpers, `bibo fmt`, `bibo lsp`, VS Code extension 0.8.0, REPL continuations and history, differential fuzzing, ruff and mypy CI, website development counter, 699 tests | Done |
| **v2.2.0** | Project tools: `bibo lint`, Bibo test files with built-in assertions, package folders and dotted imports, browser playground, wheel/sdist packaging and package CI, 713 tests | Done |
| **v2.9.0** | Platform release: `py`, `process`, `net`, production `web.serve`, `native` with C shim and driver example, `gui`, `media`, `game`, `numeric`, `bibo new`/`doctor`/`build`, `bibo debug`/`profile`, 38-seed fuzz corpus, 797 tests | Done |
| **v2.10.0** | Desktop IDE, offline docs, REPL commands, runtime improvements and website redesign | Done |
| **v2.11.0** | Dual-engine profiling, memory improvements, SQLite batches, split editor | Done |
| **v2.12.0** | Libraries, compiler consistency, streaming SQL, benchmark refresh | Done |
| **v2.12.1** | Faster startup and integer loops | Done |
| **v2.12.2** | CSV, paths and 42 new standard library functions | Done |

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
