# Changelog

## [Unreleased]

## [2.12.2] - 2027-01-02

### Added

- Added csv and paths and updated the other 18 modules. Stream CSV and JSON Lines, select map keys, partition lists, update canvas objects and read exact socket lengths.
- Added 42 functions and a bilingual signature index. Both engines resolve all 364 public functions. CI checks duplicate declarations, editor visibility and index drift.

### Fixed

- Preserved integer precision in math.idiv and power. Reject non-finite JSON values and truncated PCM audio.
- Reduced the cost of trimming, splitting words, reversing lists and merging maps. Benchmarks also show longer times for text.split and game.mat4_multiply.
- The test suite now has 1324 tests. See tools/benchmarks/results for the raw measurements.

## [2.12.1] - 2027-01-02

### Fixed

- Removed unnecessary startup imports. Both compilers read declarations from the syntax tree. The VM resolves module directories on demand.
- The Python backend now lowers eligible integer loops to lazy ranges and reuses built-in name translations. The lexer skips comments, whitespace and identifiers in runs.
- Earlier arguments keep their error locations and are evaluated before a later call, even when a local is unbound.
- The test suite now has 1300 tests. See the three-version launch comparison, import profile and raw samples in tools/benchmarks/results.

## [2.12.0] - 2027-01-01

### Added

- Canvas shapes, event bindings, dropdowns, progress bars and batched lists in gui. Collision and movement helpers, frame limits and faster matrices in game.
- Web route inspection, query encoding, HEAD fallback, HTTP 204 and 405 Allow headers. Added WAV metadata, list grouping, map merging and faster text operations.
- Power assignment (`**=`) accepts names and indexed targets. Both engines now point to failing operands and operators more precisely.
- `sqlite.each_row(db, sql, callback, params = [], batch_size = 256)` delivers row maps in bounded pages and stops on an explicit `false`.

### Changed

- Faster loops, guarded recursive calls, stable adaptive sorting and scalar deduplication preserve input order for ties.
- Both compilers share local declaration order. Lint follows closure bindings and parameter shadowing. Python generation skips unrelated list scans and repeated embedded runs reuse bounded source plans.
- The test suite now has 1285 tests. See `docs/core-212.md` for measurements and limits.

## [2.11.0] - 2027-01-01

### Added

- `bibo profile --python` records generated Bibo calls. `--vm` selects the default reference engine. Add `--memory` to report current and peak traced allocations.
- `lazy_range` supports iteration, membership, indexing and slicing. `files.each_line` streams UTF-8 text, `numeric.release` frees array handles and `sqlite.execute_many` executes parameterized batches with savepoints.
- The IDE adds split editing, drag-and-drop tabs, saved layouts, a command palette, live diagnostics and navigation to definitions.

### Changed

- The VM reuses argument vectors and specializes small functions with guarded fallback. The compiler folds bounded integer expressions and removes unreachable instructions after scope analysis.
- The fast backend caches compiled main programs. Templates reuse loop plans and lexical paths, and SQLite builds narrow row maps directly.
- The test suite now has 1227 tests. See `docs/performance-plan.md` for measurements and limitations.

## [2.10.0] - 2026-12-30

### Added

- Open the Bibo IDE with `bibo ide`. Create a project, edit multiple files, search a folder and debug code with breakpoints, stepping and a variables view.
- Browse the offline manual with `bibo docs`, search it with `bibo docs --search` or inspect the Python API with `bibo docs api`. Both the Windows installer and Python packages include the guides.
- Start the interactive shell with `bibo repl`. Use `:help`, `:vars` and `:quit` to explore the session.

### Changed

- Windows Setup adds Start Menu shortcuts for the console, IDE, manual and API browser. The VS Code extension remains at 0.8.0.
- Startup loads fewer modules. The fast backend, template rendering, SQLite row conversion, web request handling and VM operations have new fast paths. Benchmark tooling compares runs against saved baselines.
- The bilingual website, playground, blog and web examples share a new design. The browser editor preserves code when a runtime download needs a retry.
- The test suite now has 873 tests.

### Fixed

- A missing global in an optimized comparison or arithmetic expression now points to the variable itself in the VM, including when a catch handler reads the error column.

## [2.9.0] - 2026-12-28

This release rolls up the platform milestones v2.3.0 to v2.9.0 into one
backward-compatible minor release. Existing Bibo programs keep working; all new
modules, commands and options are additive or opt-in.

### Added

- **Python bridge (`py`, v2.3.0):** `bibo/pymodule.py` and `bibo/lib/py.bibo`
  load Python modules and attributes, call functions and methods with positional
  or keyword arguments, read and write items and attributes, convert values
  automatically, pass Bibo functions as callbacks and manage opaque handles.
  Optional packages such as Tkinter, pygame, Pillow, NumPy and `ctypes` are
  usable from Bibo; the `python -S` launcher enables site-packages lazily.
- **Processes and networking (v2.4.0):** `process` runs external programs
  without a shell by default with arguments, captured output, timeouts, working
  directory and environment; `net` provides TCP and UDP sockets, TLS clients and
  servers, address helpers and socket timeouts.
- **Production web server options (v2.4.0):** `web.serve` accepts an options map
  for TLS certificates, parallel request threads, multi-process workers sharing
  one listening socket, HTTP/1.1 keep-alive, request timeouts, trusted proxy
  headers, structured access logs, graceful shutdown and startup warnings.
  `web.wsgi(app)` exposes a Bibo app as a WSGI callable and
  `tools/bench_web.py` measures throughput.
- **Native C libraries (`native`, v2.5.0):** `bibo/nativemodule.py` and
  `bibo/lib/native.bibo` load shared libraries and DLLs, declare typed functions
  and call them, and support structs, pointers, fixed arrays, byte buffers,
  Bibo callbacks, raw values, memory addresses and `errno`.
- **C shim and driver workflow (v2.5.0):** `examples/native/shim/` provides a
  copyable C shim template with build commands and a Bibo demo;
  `examples/native/driver/` contains a shared ioctl protocol, a Linux misc
  device kernel module skeleton, a user-space mock library and the
  `device_control.bibo` tool (ioctl on Linux, DeviceIoControl on Windows,
  `--mock` for development). The tests compile the shim and mock when a C
  compiler is available.
- **GUI, media and game helpers (v2.6.0):** `gui` wraps Tkinter windows, widgets,
  packing, events and dialogs; `media` reads and writes WAV files with the
  standard library and probes, converts and extracts audio/video through
  FFmpeg; `game` adds vec2, vec3, mat4, perspective projection, accumulation and
  a fixed-timestep loop; `math` gains `sin`, `cos`, `tan`, `asin`, `acos`,
  `atan`, `atan2`, `degrees` and `radians`.
- **Numeric arrays and small ML (`numeric`, v2.7.0):** `bibo/numericmodule.py`
  and `bibo/lib/numeric.bibo` provide `array`, `zeros`, `ones`, `shape`,
  `dtype`, `tolist`, `item`, `matmul`, `dot`, `add`, `subtract`, `multiply`,
  `scale`, `transpose`, `sum`, `mean`, `softmax` and `gradient_step` with
  `python` (1D/2D fallback), `numpy` (default when installed) and optional
  `torch` backends, `float64`/`float32`/`int64`/`int32` dtypes and clear shape,
  dtype and backend errors.
- **Project tools (v2.8.0):** `bibo new` creates `cli`, `web`, `api`, `gui`,
  `game2d`, `game3d`, `mobile` and `ml` projects; `bibo doctor` reports the
  Python version, optional packages and external tools with install hints and
  supports `--json` and `--strict`; `bibo build desktop` wraps PyInstaller and
  bundles the project's `.bibo` modules and `bibo/lib`, and
  `bibo build mobile` wraps Buildozer or Briefcase with `--dry-run` and
  `--release`.
- **Debugger, profiler and fuzzing (v2.9.0):** `bibo debug` runs programs on the
  reference VM with line breakpoints, `run`, `continue`, `step`, `next`,
  `print`, `locals`, `globals`, `bt`, `list`, `clear`, `breakpoints`, `help` and
  `quit`, including imported module functions; `bibo profile` reports calls,
  total time, self time and average time per Bibo function with `--sort`,
  `--limit` and `--json`; `tests/fuzz_corpus.json` grew from 20 to 38 seeds.
- **Documentation and examples:** bilingual guides for Python interop, process
  and net, native FFI, GUI/media/game, numeric/ML and project tools, plus
  runnable examples under `examples/interop/`, `examples/native/`,
  `examples/gui/`, `examples/media/`, `examples/game/` and `examples/numeric/`.

### Changed

- `bibo --help` lists the new `new`, `doctor`, `build`, `debug` and `profile`
  commands; new modules are documented by the language server and included in
  the standard library module list.
- `tools/fuzz.py` runs the extended corpus in the CI fuzz job; project templates
  are covered by tests that create, run and test every template.
- README, README.tr, testing guides, the platform roadmap and capability matrix
  now describe the platform workflows and their external prerequisites.

### Fixed

- The missing-PyInstaller message for `bibo build desktop` now matches the
  documented install hint.

### Tests

- 797 tests in total (84 new tests since 2.2.0: `tests/test_v23.py` to
  `tests/test_v29.py`), 33 Python files and about 19,700 lines of Python in
  `bibo/`. CI runs Ubuntu 3.10 to 3.14, Windows 3.10/3.13/3.14, macOS,
  differential fuzzing, lint and type checks, benchmarks, packaging and the VS
  Code Extension Host test.
- Assets for this release: `BiboSetup.exe`, `bibo-0.8.0.vsix`,
  `bibo_lang-2.9.0-py3-none-any.whl` and `bibo_lang-2.9.0.tar.gz`.

## [2.2.0] - 2026-12-27

### Added

- **Linter (`bibo lint`):** `bibo/linter.py` checks parsed programs for unused
  imports (W001), unused local variables (W002), unreachable code after
  return/break/continue/raise (W003), local variables and parameters that
  shadow built-ins (W004) and duplicate literal map keys (W005). The CLI
  supports files, folders, `--stdin` and `--json`; comma-separated diagnostics
  are printed as `file:line:col: warning CODE: message` and exit status is 1
  when anything is reported. The language server publishes the same warnings as
  diagnostics alongside syntax errors.
- **Project test runner:** in a folder with `tests/test_*.bibo` files and no
  Python tests, `bibo test` runs the Bibo test files with a project-root module
  search path. Test files use the new built-ins `test(name, fn)`, `assert`,
  `assert_true`, `assert_false`, `assert_equal`, `assert_not_equal` and
  `fail(message)`. Each registered test runs in its own try/except block; one
  failure is reported with source position and the remaining tests still run.
  A file without `test()` calls runs as one implicit script test. `bibo test
  path/to/test_x.bibo` and `bibo test <name>` also work, and the repository's
  Python unittest suite is unchanged.
- **Package folders and dotted imports:** `pkg/__init__.bibo` is a package
  module and `pkg/mod.bibo` or `pkg/mod/__init__.bibo` are submodules.
  `import pkg.mod`, `import pkg.mod as alias`, `from pkg.mod import name` and
  `from pkg.sub.deep import name` work on both engines. A plain dotted import
  binds the last segment; package modules keep private `_` names private, and
  circular imports and missing module errors remain friendly.
- **Browser playground:** `playground.html` and `tr/playground.html` provide a
  code editor, Run/Reset buttons and an output box on the website. The site
  builder writes `assets/playground-sources.json` from `bibo/*.py` and
  `bibo/lib/*.bibo`; `assets/playground.js` loads a pinned Pyodide 0.27.7 build
  from jsDelivr, writes the files into Pyodide's virtual file system and runs
  programs in the page. The page has no file system access and works without a
  server-side runtime.
- **Wheel and source packaging:** `tools/build_package.py` builds
  `bibo_lang-<version>-py3-none-any.whl` and
  `bibo_lang-<version>.tar.gz` using only the standard library, including the
  console script entry point, metadata, RECORD hashes and licenses. A `package`
  CI job builds both files, installs the wheel into a clean virtual environment
  and checks `bibo --version`, then uploads them as artifacts. The v2.2.0
  GitHub release also attaches the wheel and sdist next to the Windows
  installer and the VS Code extension (`bibo-0.8.0.vsix`).
- **VS Code extension 0.8.0 (unchanged):** the language client, `bibo.lsp`
  setting, 16 helper checks, 4 fake-host activation checks and the real
  Extension Host test continue to work with the new linter diagnostics.
- **Tests and docs:** `tests/test_v22.py` adds 14 tests for packages, the
  linter, project test files, packaging and the playground bundle; the suite
  now has 713 tests. Language guides, testing guides, README/README.tr, website
  docs, blog posts and release notes cover the new commands and pages.

## [2.1.0] - 2026-12-27

### Added

- **Structured errors and `raise`:** the variable in a `catch` block is now a
  string-compatible error value with `kind`, `message`, `line`, `col`,
  `filename` and `trace` fields. Existing code that prints or joins the catch
  variable keeps working. `raise "message"`, `raise err`, `raise("message")`
  and the `raise(value)` built-in stop or re-raise with a runtime error.
  `raise` is a soft keyword, so programs using `raise` as a variable or
  function name still work. Uncaught errors keep the same friendly output,
  call trace and exit code.
- **Binary file helpers:** `files.read_bytes(path)` returns a list of byte
  values (0-255), and `files.write_bytes(path, data)` and
  `files.append_bytes(path, data)` write validated byte lists. Text helpers
  still read and write UTF-8 text and report invalid UTF-8 clearly.
- **Formatter (`bibo fmt`):** canonical spacing and indentation for Bibo code,
  preserving comments and multi-line strings. Supports files, folders,
  `--check` (exit 1 when a file would change) and `--stdin`. Syntax-error
  files are reported and left untouched.
- **Language server (`bibo lsp`):** a standard-library LSP server over stdio
  with syntax diagnostics, completion (keywords, built-ins, standard library
  modules and module members after `.`), hover documentation, document
  symbols, go to definition (local and standard library members) and document
  formatting. VS Code extension 0.8.0 adds the matching client with the
  `bibo.lsp` setting and `.bibo` formatting/definition/completion providers.
- **REPL continuations and history:** a finished top-level `if` can be extended
  with `elif` or `else` on the next line, and a finished `try` can be followed
  by `catch` or `finally`. History is saved to `~/.bibo_history` when
  readline is available.
- **Continuous differential fuzzing:** `tools/fuzz.py` runs a committed corpus
  (`tests/fuzz_corpus.json`), generated programs and mutations on both engines
  and compares output, error kind, message, line and call trace. The `fuzz` CI
  job uses the CI run number as the seed on every run, and `--update-corpus`
  records failing programs.
- **Static lint and type check CI:** `pyproject.toml` configures mypy and ruff;
  a `lint` CI job runs `ruff check .` and `mypy` on Ubuntu 3.13.
- **Website development counter:** every page starts with a slim counter strip
  showing days, hours, minutes and seconds since 25 December 2026 (UTC+3).
  `docs/website/assets/dev-counter.js` updates it every second; `site.bibo`
  renders a build-time fallback and English/Turkish labels.
- **Tests and docs:** `tests/test_v21.py` covers structured errors, raise,
  binary files, the formatter, REPL continuations, the language server
  (including the stdio protocol) and the fuzzer. Language, testing and release
  docs cover the new commands and fields.

## [2.0.0] - 2026-12-27

### Breaking changes

This is a major release because some intentionally safer defaults and data
formats are not backward compatible with 1.1.0. Code that relied on the old
behaviour must be updated:

- **Sessions:** `web.sessions` no longer has a default secret; it requires a
  secret of at least 32 characters. Session files now store an expiry and old
  session files are rejected, so users sign in again after upgrading.
- **HTTP client:** `web.fetch`, `web.get` and `web.post` accept only `http://`
  and `https://` URLs, reject redirects to other schemes and raise an error when
  a response exceeds `max_bytes` (1 MB by default).
- **Default error page:** without a custom 500 handler, clients receive
  `500 - Internal server error` instead of the internal error message. Custom
  handlers still receive `req["error"]`.
- **SQLite BLOB values:** `sqlite.query` returns BLOB columns as raw byte
  values (type `"unknown"`) instead of lossy UTF-8 text.
- **Windows installer:** installation refuses a non-empty folder not created by
  Bibo. Folders from pre-manifest 1.1.x installs are upgraded in place while
  keeping unknown user files; uninstall removes only manifest entries.

Version note: this release was briefly published as `1.2.0` and was moved to
`2.0.0` because those changes break backward compatibility, which SemVer
requires to be a major release.

### Security

- **Session hardening:** `web.sessions` no longer has a default secret. It
  requires a secret of at least 32 characters, accepts `secure = true` and a
  server-side `max_age` (60 to 31536000 seconds, seven days by default),
  rejects and removes expired session files, cleans up old files on save and
  stores each session with an expiry. `web.random_secret()` makes a random
  secret and `web.regenerate_session(req)` rotates the session id and deletes
  the old file. An empty session removes both the cookie and its file.
  `examples/web/notes_site.bibo` reads an optional fourth argument as the
  secret and otherwise makes a random one at startup.
- **Cookies and headers:** `web.cookie` and `web.delete_cookie` accept
  `secure`; `SameSite=None` without `secure = true` is rejected. Cookie paths
  cannot contain `;` or line breaks. Response header names must be valid HTTP
  tokens and values cannot contain CR, LF or NUL, so headers and cookies cannot
  split a response.
- **Safer HTTP client and local server:** `web.fetch`, `web.get` and
  `web.post` accept only `http://` and `https://` URLs, reject redirects to
  other schemes and limit response bodies (`max_bytes`, 1 MB by default). The
  local server rejects invalid `Content-Length`, unsupported
  `Transfer-Encoding` and oversized bodies, uses a 15-second socket timeout,
  returns a generic `500 - Internal server error` page while logging the real
  error, and adds `X-Content-Type-Options: nosniff` and
  `Referrer-Policy: same-origin` when missing. `web.serve` gains optional
  `host` and `threaded` arguments (handler calls stay serialized).
- **Template limits:** circular `{% include %}` chains raise a friendly error
  and the template cache is bounded to 256 entries with a lock.

### Added

- **SQLite transactions and data safety:** `sqlite.begin`, `sqlite.commit`,
  `sqlite.rollback`, `sqlite.transaction(db, callback)`,
  `sqlite.busy_timeout`, `sqlite.open(path, timeout)` and a `limit` argument
  for `sqlite.query`. BLOB values are returned as raw bytes instead of being
  decoded as UTF-8, each handle has a lock and execute calls commit only
  outside an explicit transaction.
- **Safe manifest-based Windows installer:** the installer writes
  `.bibo-install` and `bibo-manifest.txt`, refuses non-empty folders not
  created by Bibo, upgrades transactionally with rollback, removes files from
  the old manifest and old PATH entries when the install folder changes, and
  uninstalls only tracked files while keeping user data. Folders from
  pre-manifest 1.1.x installations are recognised and upgraded in place without
  deleting unknown files. Generated Python
  caches are cleaned up. The uninstaller refuses to delete files in a foreign
  folder, and its self-delete command uses `rmdir` without `/s`.
- **Installer metadata and signing hook:** `BiboSetup.exe` now has
  `AssemblyTitle`, `AssemblyProduct`, `AssemblyVersion`, `FileVersion` and
  `ProductVersion` (`2.0.0`), a DPI-aware `asInvoker` application manifest, a
  Start Menu shortcut with the Bibo icon and asynchronous CLI pipe reads.
  `tools/sign_installer.py` signs the executable with `signtool` when
  `BIBO_SIGN_CERT` and `BIBO_SIGN_PASSWORD` are provided (or CI secrets
  `BIBO_SIGN_CERT_B64` / `BIBO_SIGN_PASSWORD`).
- **Tests for hardening:** `tests/test_hardening.py` adds 14 tests on both
  engines for session secrets, expiry, rotation and cleanup, cookie flags,
  header injection, generic 500 pages, `web.fetch` scheme and size limits,
  live server errors and threading, SQLite transactions, limits and BLOBs,
  template include loops and cache bounds, and concurrent `run()` calls. The
  suite gained 14 hardening tests.
- **Static checks and installer test:** `tools/quality_check.py` checks
  Python and JSON syntax, SHA-pinned workflow actions, conflict markers,
  hardcoded session secrets and JavaScript syntax. `tools/test_installer.py`
  checks file metadata, silent install, upgrade cleanup, rollback, safe
  uninstall and foreign-folder refusal in temporary folders.
- **VS Code extension 0.7.0:** Marketplace metadata (`repository`, `bugs`,
  `homepage`, `icon`), a 128x128 `icon.png`, and a Code Runner entry that uses
  the resolved launcher path (setting, project `bibo.cmd`, installer folder or
  `bibo` on PATH) with quoting for spaces. `tools/test_vscode_extension.js`
  now has 14 checks.
- **CI and repository automation:** GitHub Actions are pinned to full commit
  SHAs. CI adds coverage on Ubuntu 3.13, Windows 3.10/3.13/3.14, macOS,
  `quality_check`, installer build and smoke test, and optional signing. The
  Website workflow runs the tests before publishing. `.github/workflows/codeql.yml`
  and `.github/dependabot.yml` were added.
- **Data-driven blog and feeds:** blog posts are entries in
  `docs/website/site.bibo` `blog_posts()`. The index, post pages, RSS feeds
  (`feed.xml`, `tr/feed.xml`), sitemap and JSON-LD are generated from that
  list. The English and Turkish v2.0.0 posts and social card were added.
  `tools/make_social_card.py` documents how the 1200x630 cards are generated.
- **Documentation:** the README was shortened from about 1,400 lines to under
  500 by moving the complete language guide to `docs/language.md` and
  `docs/tr/dil-rehberi.md`. Added `ARCHITECTURE.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `docs/grammar.md`, `docs/getting-started.md`,
  `docs/testing-guide.md`, `docs/versioning.md` (Turkish:
  `docs/tr/surumlendirme.md`) and `docs/github/release-v2.0.0.md`. The README
  now correctly says nineteen core Python files.
- **Real VS Code Extension Host test in CI:** `tools/vscode-test/` downloads a
  pinned VS Code 1.96.0 build with `@vscode/test-electron` and runs the
  extension inside a real Extension Host. The test opens a `.bibo` fixture,
  checks the `bibo` language, activates the extension, executes `bibo.runFile`
  and `bibo.openRepl`, and confirms that both terminals appear. CI runs it
  under `xvfb-run` in a dedicated Linux job; the lightweight fake-`vscode`
  activation test remains for Windows and fast local runs.
- **Website HTML, accessibility and external link checker:**
  `tools/check_site.py` parses every generated page (except copied templates
  under `code/`) and checks document metadata, landmarks, headings, skip links,
  canonical URLs, 404 noindex, unique ids, image alt text, iframe titles,
  accessible names for buttons and links, ARIA id references, form labels,
  positive tabindex and `target=_blank` rel attributes. It verifies local
  links, fragments and assets, maps own-site absolute URLs back to the build,
  validates GitHub repository links against the local checkout, and requests
  other external URLs with retries (`--external`, `--all-external`). Both CI
  and the Website workflow run it; the blog and release templates gained skip
  links and content pages gained proper `<h1>` headings.
- **Runtime benchmarks and noise-robust performance gate:**
  `tools/benchmarks/run_runtime_benchmarks.py` adds peak RSS memory cases
  (100,000-item list and 30,000-key map via `measure_memory.py`), local HTTP
  throughput and median/p95 latency for JSON and HTML routes against the
  Python standard-library server, inline and inherited file template rendering
  (300 renders each), and SQLite transactions/paged reads (2,000 inserts and
  200 pages of 50 rows). It saves everything as JSON.
  `tools/benchmarks/check_regression.py` and `performance_gate.json` apply
  static caps plus same-platform baseline checks that tolerate noise by
  requiring a metric to exceed the baseline by every tolerance at once (2x
  factor, 8 MADs and an absolute floor). CI adds a
  `Runtime benchmarks and performance gate` job and stores `runtime-ci.json`
  and `runtime-gate.json` as a GitHub Actions artifact. Baselines:
  `v2.0.0-runtime-windows.json` (Windows, Python 3.11) and
  `v2.0.0-runtime-linux.json` (Ubuntu CI, Python 3.13) are committed so the
  same-platform gate works on both platforms.
- **`tests/test_check_site.py` and `tests/test_runtime_benchmarks.py`:**
  four unit tests cover the site checker (valid pages, HTML and accessibility
  failures, local/fragment/own-site/external links, network failure) and four
  cover the performance gate (static thresholds, noise tolerance, real
  regressions, baseline selection). The suite now has 670 tests.

### Changed

- **Website SEO and accessibility:** normal pages and blog pages now set the
  correct canonical URL and `og:url`; every page has a default social card
  (`assets/social-card.png`), `theme-color`, RSS discovery link and a noindex
  canonical-free 404 page. The theme menu has `aria-controls`, menu roles,
  `aria-checked`, arrow/Home/End/Escape keyboard navigation and focus return.
  Both stylesheets respect `prefers-reduced-motion`.
- **Shared runtime:** the fast backend raises Python's recursion limit once at
  import time instead of changing it around every run, so concurrent `run()`
  calls do not race on the process-wide limit. `tests/test_hardening.py`
  checks concurrent calls and template rendering.
- **Docs for the web and SQLite modules:** `docs/web.md` and
  `docs/tr/web.md` document the required session secret, expiry, rotation,
  secure cookies, header rules, generic 500 page, fetch limits and SSRF
  warning, SQLite transactions, BLOBs, limits and the no-sandbox warning for
  untrusted Bibo code.
- **Version:** Bibo and the installer report `2.0.0`; the VS Code extension is
  `0.7.0`.

### Fixed

- `web.sessions` no longer reuses a predictable default secret or leaves
  expired session files behind.
- `web.redirect` and custom response headers cannot inject extra headers or
  cookies.
- Internal 500 error messages are no longer sent to HTTP clients by default.
- The old installer could delete user files in a custom install folder; it now
  only removes manifest entries and refuses foreign folders.
- Template include cycles no longer end in a Python recursion error, and the
  template cache no longer grows without bound.

## [1.1.0] - 2026-12-27

### Added

- **Issue templates and security policy:** `.github/ISSUE_TEMPLATE/` adds a
  **Bug report** form, a **Feature request** form and a config that points
  readers to the documentation and to private vulnerability reporting.
  `SECURITY.md` explains the supported release line, how to report a
  vulnerability privately through GitHub Security Advisories and what is in
  scope. `tools/release_check.py` requires all four files.
- **Cleaner repository layout:** the root now keeps only `bibo/`, `docs/`,
  `examples/`, `tests/`, `tools/` and the essential project files. The
  website moved to `docs/website/`, comparison apps and the comparison hub
  to `docs/comparisons/` and `docs/comparisons.md`, benchmarks to
  `tools/benchmarks/`, the VS Code extension to `tools/vscode/`, the
  installer source to `tools/installer/`, and the fast launcher to
  `bibo/launcher.py`. All commands, workflows, tests, installer payload and
  documentation use the new paths.
- **Turkish website:** the Bibo-built project website now has a full Turkish
  edition under `tr/`: `tr/index.html`, `tr/timeline.html`,
  `tr/showcase.html`, `tr/comparisons.html`, `tr/learn.html` and
  `tr/404.html`. Every page has a language switch, Turkish navigation and
  footer, translated showcase titles, summaries, tags and highlights,
  Turkish benchmark labels and ratio notes, and translated CHANGELOG
  section headings (the release notes themselves stay from the English
  `CHANGELOG.md`). `docs/website/site.bibo` renders both languages from the
  same repository data, `site.js` localizes copy-button messages, and the
  sitemap lists both editions.
- **VS Code file icon:** the VS Code extension now sets `contributes.languages`
  `icon` for the `bibo` language with `tools/vscode/media/bibo-file-light.svg`
  and `bibo-file-dark.svg`, so `.bibo` files show the teal `[B]` Bibo logo in
  the Explorer alongside the Python icon for `.py` files when the active
  file icon theme has no specific `.bibo` icon. `tools/test_vscode_extension.js`
  checks the icon contribution and now has 12 checks. The extension version
  for this release is 0.6.0 (`bibo-0.6.0.vsix`).
- **Python-style installer wizard:** `BiboSetup.exe` now follows the Python
  installer layout: a white header with logo, **Install Now** and
  **Customize installation** on the first page, **Optional Features**
  (VS Code extension, uninstall entry, always-included items), **Advanced
  Options** (PATH, Start Menu shortcut, registry entry, custom install
  location with Browse), a progress page with a step log, and a green-check
  **Setup was successful** page. Silent install (`/S`, `/D=`, `/NOPATH`,
  `/NOSTARTMENU`, `/NOREG`, `/NOVSCODE`) keeps the same behavior.
- **Bibo logo in the installer and Installed apps:** the setup header now
  draws the real teal `[B]` Bibo logo instead of the old single letter with a
  yellow dot, with a green success badge on the finish page. `BiboSetup.exe`
  and `uninstall.exe` use the new multi-size `tools/installer/bibo.ico`, and
  the per-user uninstall entry is now **Bibo Language 1.1.0** under publisher
  **Bibo Language**, with install date, URL, help link, comments, contact,
  version fields and the Bibo icon, so searching for `bibo` in Windows
  Settings -> Installed apps finds it. The uninstaller still removes the
  entry cleanly.
- **Bibo's own site design across the whole website:** every main page
  (home, releases, showcase, comparisons, learn, 404) now extends the new
  `base.html` with `release.css` and `site.css`: a compact sticky header with
  the Bibo logo and rounded nav pills, circular Light/Dark/System theme switch,
  Manrope body text, Space Grotesk headlines, teal and mint accents, a teal
  gradient line under the home title, rounded cards, stats, tables, timeline,
  code browser, snippets, callouts and a dark teal footer. The theme choice is
  shared between the main site and the blog, and the Turkish pages use the same
  design.
- **Bibo Blog and release post:** the website has a separate blog section at
  `blog/index.html` and `tr/blog/index.html` with a `[ Bibo Blog ]` hero,
  pill links and a card-based **Latest posts** list. The v1.0.0 announcement
  lives at the date-based URL `blog/2026/12/26/Bibo-1.0.0/` (Turkish:
  `tr/blog/2026/12/26/Bibo-1.0.0/`) with a soft teal hero band, back link,
  Space Grotesk title, reading summary, Manrope article text, syntax-colored
  rounded code blocks and a dark teal footer. The fonts are self-hosted:
  Manrope and Space Grotesk woff2 subsets with their OFL license texts replace
  the earlier Alfa Slab One and Fira Sans files. The old
  `releases/v1.0.0.html` and `tr/releases/v1.0.0.html` pages redirect to the
  blog post while keeping the Open Graph `article` tags and Twitter
  `summary_large_image` card pointing at the 1200x630
  `docs/website/assets/release-v1.0.0-card.png` (dark teal gradient, the `[B]`
  logo, **Bibo 1.0.0** and the tagline). The main site navigation has a Blog
  link, the home page links to the post, the sitemap lists the blog index and
  both post URLs, and `tests/test_website.py` checks the blog index, post,
  redirects, tags, theme switch, fonts, icons, card dimensions and links.
- **Website tests and docs:** `tests/test_website.py` checks the Turkish
  pages, language switch, translated content, local links and sitemap.
  The suite now has 648 tests. `docs/website.md` documents the bilingual
  templates and files.
- Also includes the v1.0.0 README/tr `bibo/launcher.py` documentation and
  the English/Turkish `README` website link fixes.

### Changed

- **Version labels clarified:** README and README.tr now explain that version
  labels such as v0.10.0 and v0.12.0 in old release notes, showcase entries,
  benchmark files and test group names are historical and that v1.0.0 includes
  all of those features. The website timeline and showcase meta descriptions
  use the current version from `bibo/__init__.py`; the showcase intro lists
  all four web entries and says they are included in v1.0.0, and
  `tests/test_v10.py` now describes both the v0.10.0 and v1.0.0 tests it holds.
- **Version bumped to 1.1.0:** `bibo/__init__.py` and `pyproject.toml` report
  `1.1.0`. The VS Code extension moves to 0.6.0 (`bibo-0.6.0.vsix`) with the
  Bibo `[B]` file icon. The language, compiler, virtual machine and the v1.0.0
  benchmark numbers are unchanged from 1.0.0.
- **Footer link simplified:** the Rust Blog style "See a typo? Send a fix
  here!" line in the footer was replaced with a plain "Built with Bibo itself.
  Source code on GitHub." link in English and Turkish.
- **Release notes for 1.1.0:** `docs/github/release-v1.1.0.md` collects the new
  blog, website design, installer, extension and repository changes for the
  GitHub release. `README.md`, `README.tr.md` and the Turkish guides point to
  the new release and `bibo-0.6.0.vsix`.
- **Mobile hero overflow fixed:** grid children on the main pages get
  `min-width: 0`, and the code window is limited to the viewport width, so the
  home page no longer scrolls sideways on phone-sized screens. The blog landing
  page and the Bibo 1.0.0 release post were checked at 390 px width.

Notable changes to Bibo are recorded in this file. Versions follow
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-26

### Added

- **Fast launcher and Gate 3 benchmark protocol:** `bibo/launcher.py` runs
  the same command line as `python -m bibo` without Python's `runpy` or
  `site` (`python -S`), and `bibo.cmd` uses it. The benchmark harness now
  runs Bibo programs through this launcher and keeps a separate
  `startup (python -m)` row for reference. With the launcher every compute
  benchmark is 0.8x-1.1x of CPython 3.11 and launcher startup is 0.96x
  (targets: compute at most 1.5x, launcher startup at most 1.3x); the
  `python -m bibo` startup row stays at 1.6x because of `runpy`.
- **Final speed work:** pure-integer twins share one depth check across
  self-calls in the same statement (`fib(n - 1) + fib(n - 2)`); top-level
  calls to a leaf function returned by a known factory skip the generic
  type, arity and depth boilerplate; module top-level code keeps the
  depth check.
- **Tests:** `tests/test_v10.py` adds tests for leaf factory calls (arity
  errors, reassignment, branching factories), shared depth-check errors
  for two-call recursion and the fast launcher. The suite now has 646
  tests.
- Final release notes `docs/github/release-v1.0.0.md`, refreshed
  announcements (English and Turkish), repository description and final
  `v1.0.0` benchmark JSON files (`v1.0.0-python.json`, `v1.0.0-vm.json`).
- **Complete documentation:** README and README.tr summarize the whole
  v1.0 language, standard library, web toolkit, speed results and
  limitations; the website timeline, comparisons and previews show the
  v1.0.0 numbers.

### Changed

- Version bumped to 1.0.0. `tools/benchmarks/README.md`, `docs/comparisons.md`,
  `docs/tr/karsilastirma.md` and the website use the v1.0.0 benchmark
  results measured through the launcher.
- `bibo.cmd` runs `bibo/launcher.py` instead of `python -S -m bibo`; the
  installer payload includes `bibo/launcher.py`.
- Roadmap status: v1.0.0 is the first stable release; later ideas stay
  in the post-v1 parking area.

## [0.12.0] - 2026-12-26

### Added

- **Request body limits:** `web.max_body_size(app, bytes)` limits request
  bodies and uploads (default 2 MB; `0` or `null` turns the limit off).
  The local server checks `Content-Length` before reading the body and
  answers `413 Payload too large`; `web.handle` follows the same rule for
  in-process tests. `web.on_error(app, 413, handler)` customizes the
  response, and multipart uploads count against the same limit.
- **CSRF helpers:** `web.csrf_token(req)` stores a random token in the
  session, `web.csrf_field(req)` returns a ready hidden input and
  `web.check_csrf(req)` checks the token from a form field, a JSON body's
  `_csrf` or the `X-CSRF-Token` header with a constant-time comparison.
  All three need `web.sessions(app)` and give friendly errors without it.
  Bibo Notes adds the hidden field to its forms, protects every form POST
  and shows a 403 page for missing or wrong tokens.
- **Password helpers:** `web.password_hash(password, iterations = 200000)`
  returns `pbkdf2_sha256$iterations$salt$hash` with a random salt, and
  `web.verify_password(password, stored)` checks it in constant time.
  These are helpers for your own table, not a user account system.
- **Template `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}`
  renders the `else` branch only when the loop is empty (lists, strings,
  map keys, sets and pair loops). Existing `{% if %}` wrappers keep working.
- **Files helpers:** `files.is_file(path)` and `files.is_dir(path)` tell
  files and folders apart.
- **VS Code extension 0.5.0:** highlights the new web and files helper
  names alongside the v0.11.0 syntax.
- **Tests:** `tests/test_v12.py` adds 14 tests on both engines: body limits,
  live server 413 responses without reading the body, uploads, CSRF tokens
  in forms, JSON and headers, template for-else, password hashing, files
  helpers, 100 random language-pack expressions and 40 random finally
  flows. The suite now has 643 tests; `bibo test v12 -v` runs the group.
  The Bibo Notes end-to-end test sends a real CSRF token and checks 403.
- **Showcase:** a v0.12.0 `web-hardening` website showcase entry with a
  self-contained preview and the notes, web and files sources.
  `docs/github/release-v0.12.0.md` has the release notes and refreshed
  announcements (English and Turkish).

### Changed

- The standard library `web` module adds `max_body_size`, `csrf_token`,
  `csrf_field`, `check_csrf`, `password_hash` and `verify_password`;
  `files` adds `is_file` and `is_dir`.
- Bibo Notes form pages include the hidden CSRF field; write handlers
  return a 403 page when `check_csrf` is false. README, README.tr, the web
  guides, docs/website.md and the comparison pages document the helpers.
- Version bumped to 0.12.0. The VS Code extension is 0.5.0
  (`bibo-0.5.0.vsix`).

## [0.11.0] - 2026-12-26

### Added

- **Sets:** `{1, 2, 3}` literals (`{}` stays an empty map; `{1}` is a
  set; `set()` makes an empty set), `set(list, string or set)`, ordered
  output and iteration, `len`, `in` / `not in`, `for`, equality, truthiness,
  printing as `{1, 2}` or `set()`, `type(s) == "set"`, `add`, `remove`,
  `discard`, and `|` union, `&` intersection, `-` difference and `^`
  symmetric difference. Set items may be numbers, text, booleans and null;
  lists, maps and sets inside a set give a clear error. 1 and 1.0 are the
  same item while true and 1 are different. Template `for` loops, `in`
  and set operations work in `web.render`; JSON rejects sets with a clear
  message.
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<`, `>>` and the augmented
  forms `&=`, `|=`, `^=`, `<<=`, `>>=` on whole numbers only. Precedence
  follows Python (shifts, then `&`, `^`, `|`, below `+`/`-` and above
  comparisons), negatives use two's-complement rules, and booleans,
  decimals and negative shift counts give friendly errors. In templates and
  in expressions, `-`, `&`, `|` and `^` on two sets are set operations.
- **Slice steps:** `items[start:end:step]` for lists and strings, with
  omitted parts, negative steps such as `items[::-1]`, whole-number float
  steps, Python-style clamping and a clear error for a zero step.
- **`finally`:** `try { ... } catch err { ... } finally { ... }` and
  `try { ... } finally { ... }` (catch is optional). The finally block runs
  on normal completion, errors, `return`, `break`, `continue` and `exit()`;
  an error or return inside finally replaces the earlier outcome. Both
  engines produce the same error line, column and call trace, including
  nested finally blocks and errors inside called functions.
- **`json` module** (`bibo/lib/json.bibo` + `bibo/jsonmodule.py`):
  `json.parse(text)` with Bibo-friendly errors that include line and
  column, `json.stringify(value)`, `json.stringify(value, true)`,
  `json.pretty(value)`. Sets and functions cannot be stored in JSON.
  `web.json_parse` and `web.json` keep working; `docs/website/site.bibo` now
  reads benchmark JSON with `json.parse`.
- **`time` module** (`bibo/lib/time.bibo` + `bibo/timemodule.py`):
  `time.timestamp()`, `time.today()`, `time.now()` (a map with `date`,
  `time`, `year`, `month`, `day`, `hour`, `minute`, `second`),
  `time.clock()` and `time.sleep(seconds)`.
- **VS Code extension 0.4.0:** `finally`, bitwise operators and the set
  built-ins (`set`, `add`, `remove`, `discard`) are highlighted.
- `bibo test v11 -v` runs the new test group; `tests/test_v11.py` adds 20
  tests that compare both engines. The suite now has 629 tests.
- `docs/github/release-v0.11.0.md` release notes and refreshed
  announcements (English and Turkish).

### Changed

- `try` now accepts `finally` and `try ... finally` without `catch`; the
  REPL waits for `catch` or `finally` after a `try` block and continues
  lines after bitwise operators.
- The standard library has ten modules: `json` and `time` join `files`,
  `lists`, `maps`, `math`, `random`, `sqlite`, `text` and `web`. Existing
  error messages for `len`, `in` and `for` keep their wording.
- README, README.tr, the web guides and the comparison pages document sets,
  bitwise operators, slice steps, `finally`, `json` and `time`.
- Version bumped to 0.11.0. The VS Code extension is 0.4.0
  (`bibo-0.4.0.vsix`).

## [0.10.0] - 2026-12-26

### Added

- Project website at https://axdeshwid.github.io/bibo/, built by Bibo itself.
  `docs/website/site.bibo` is a Bibo program that reads the repository with the
  `files` module, reads benchmark JSON with `web.json_parse`, turns
  `CHANGELOG.md` into HTML and fills the templates in `docs/website/templates/`
  with `web.render_file` to write the static site into `_site/`. The Pages
  workflow runs it with Bibo and deploys the result. The site shows the
  release timeline, speed and ease comparisons, a language tour, and a web
  showcase with live browser previews and source code for the v0.8.0 first web
  module, the v0.9.0 Bibo Notes website and the v0.10.0 website that builds
  itself. Future releases are added to `showcase_entries()` in
  `docs/website/site.bibo`; see `docs/website.md`.
- New website showcase entry `bibo-website` (v0.10.0): a self-contained
  preview page in `docs/website/templates/previews/bibo-website.html` explains the
  build pipeline (repository -> `docs/website/site.bibo` -> templates -> `_site/`)
  with real template and output samples, and the code browser shows
  `docs/website/site.bibo` plus the seven main HTML templates.
- `files` module helpers for building things: `files.make_dir`,
  `files.list_dir`, `files.copy` and `files.remove` (folders are removed with
  everything inside them).
- `web` module helpers: `web.json_parse(text)` reads JSON into maps, lists,
  strings, numbers, booleans and null; `web.escape(value)` HTML-escapes a
  value for HTML built by hand; `web.today()` returns the local date as
  `YYYY-MM-DD`.
- Bibo's own commands in `bibo`: `bibo run <file.bibo> [arguments...]`,
  `bibo serve <file.bibo> [arguments...]` for web programs and
  `bibo test [target] [-v]` to run the test suite (`bibo`, `v06`, `v07`,
  `v08`, `v09`, `website`, `all` or a dotted test name). Plain
  `bibo <file.bibo>` and `python -m bibo` keep working.
- `tests/test_v10.py` (26 tests) covers the files helpers, the web helpers,
  the new commands, the fast-backend optimizations and `tools/release_check.py`;
  `tests/test_website.py` (8 tests) builds the site with `docs/website/site.bibo`
  and checks the pages, local links, showcase previews and copied sources,
  timeline and benchmark numbers, preview scripts, personal data and the Pages
  workflow. The suite now has 609 tests.
- `tools/release_check.py`: one pre-release command that checks version
  consistency across the source, packaging, tests and changelog; required
  release files; README test and line counts; benchmark tables against the
  saved JSON; every documented example output in `docs/examples.md` and
  `docs/tr/examples.md`; and personal data in tracked files. `--tests` also
  runs the full suite and `self_check`, and `--installer` builds the installer
  and prints SHA-256 hashes for the release assets.
- `docs/examples.md` and `docs/tr/examples.md` refreshed for v0.10.0: outputs
  re-verified with the current command line, `bibo run` examples and a new
  web examples section covering `hello_site.bibo`, `guestbook.bibo` and
  `notes_site.bibo` with run commands, features and sample responses.

### Performance

- Faster fast backend on the main branch: Bibo functions are plain Python
  functions called directly; top-level variables that no function reads are
  compiled as Python locals and published at the end; a small static analysis
  finds locals that always hold an `int` or a `str`, so their arithmetic,
  comparisons, `+` and `-` skip runtime type checks; constant list indexes and
  string/number joins have inline fast paths; self-recursive top-level function
  calls go straight to the generated function. A `while` condition caches the
  int type check of a loop-invariant local once before the loop. Helpers in
  `runtime.py` got fast paths for `+`, map keys and list/map indexes.
- Pure-integer twins: functions that call themselves or contain a loop with
  int parameters get a second generated body that uses plain Python ints and
  comparisons with no type guards. The general body checks that every argument
  is an exact int and hands the call over; self-calls in the twin pass the
  call depth as a parameter, so Bibo's recursion limit, error line and call
  trace stay identical to the VM (including `down(999)` versus `down(1000)`).
- Typed containers: the static analysis now also tracks `list`, `dict` and a
  fixed-size `intlist` (a list whose literals are long enough for every
  constant index used on it and that never escapes, resizes or stores
  non-ints). Reads and stores on an `intlist` need no type or bounds check;
  maps with known type and string keys store directly and look up with
  `dict.get` plus a private sentinel, falling back to the helper for missing
  or invalid keys. The list and map fast paths also cover `state[0] =
  state[0] + 1` in closures and `m["k" + i] = i` / `total + m["k" + i]` loops.
  `while` loop bounds and container types are propagated into nested
  functions, and known-type arithmetic works on compound pure expressions.
- Lighter startup: a small `TokenType` class replaces `enum.Enum`, the
  runtime gets the function type without importing `types`, `pybackend.py`
  uses a keyword set instead of importing `keyword`, `bibo/__init__.py`
  imports `importlib` lazily, and `bibo test v10` is available as a test group.
  Generated helper names now use an ASCII `__bibo_` prefix, so CPython's
  compiler no longer imports `unicodedata` to compile them; the CLI reads
  source files as bytes without loading the UTF-8 BOM codec; type-only names
  in `runtime.py` and `pybackend.py` are quoted strings instead of using
  `from __future__ import annotations`; the bytecode opcode tables moved to
  `vm.py`, so the fast backend no longer imports bytecode; and `bibo.cmd`
  finds Python with cmd's own PATH lookup and runs one `-S` process instead of
  an extra version-check process.
- Current benchmark numbers (best times, Windows, Python 3.11.6, startup
  included, `tools/benchmarks/results/v0.10.0-python.json` and `v0.10.0-vm.json`):
  `fib(25)` 0.119 s vs CPython 0.072 s (1.7x slower; 0.242 s / 3.0x at the
  start of this work), `while` loop 0.102 s vs 0.081 s (1.3x; 0.209 s / 2.4x),
  local loop 0.104 s vs 0.069 s (1.5x; 0.186 s / 2.6x), `for` over range
  0.095 s vs 0.070 s (1.3x; 0.155 s / 1.9x), closures 0.119 s vs 0.072 s
  (1.6x; 0.330 s / 3.6x), string build 0.086 s vs 0.055 s (1.6x; 0.136 s /
  2.4x), map ops 0.126 s vs 0.090 s (1.4x; 0.328 s / 2.9x), startup 0.085 s
  vs 0.052 s (1.6x; 0.125 s / 2.2x). The fast backend is now 1.3x to 1.7x
  slower than CPython across the eight benchmarks and four benchmarks are at
  1.5x or better (local loop is right on the line); the v1.0 target is 1.5x
  or better on every benchmark, so speed work continues. Baseline
  measurements are kept in `tools/benchmarks/results/v0.10.0-baseline-python.json`
  and `-vm.json`. All existing tests stay green and `tests/test_v10.py` adds
  10 regression tests that compare both engines.

### Changed

- The static website is no longer generated by Python: `docs/website/site.bibo`
  and the templates in `docs/website/templates/` replace `tools/build_website.py`.
  All HTML pages, including the preview shells, are rendered by Bibo
  templates; CSS and JavaScript stay static assets.
- `tools/self_check.py` checks the Bibo-built website and the new helpers; CI
  still checks the website scripts on Windows.

### Fixed

- The website no longer labels the best benchmark speedup (closure calls) as
  the fib(25) speedup; both the home page and the comparisons page now name
  the actual best benchmark.
- Undefined-name hints no longer suggest the missing name itself, matching the
  reference VM.

## [0.9.0] - 2026-12-26

### Added

- Template engine (`bibo/webtemplate.py`) behind `web.render` and the new
  `web.render_file`, configured with `web.set_templates(folder)`:
  - `{{ value }}` output with HTML escaping by default, dotted map access,
    indexing and `{{ value | raw }}`
  - filters: `raw` / `safe`, `escape`, `upper`, `lower`, `title`, `trim`,
    `length` / `len`, `default(value)`, `join(separator)`, `replace(old, new)`
  - `{% if %}` / `{% elif %}` / `{% else %}` / `{% endif %}` with
    comparisons, boolean logic and basic math
  - `{% for item in items %}` with `loop.index`, `index0`, `first`, `last`,
    `length`, plus `{% for key, value in map %}`
  - `{% include "partial.html" %}`, `{% extends "base.html" %}` and
    `{% block name %}...{% endblock %}` inheritance, and `{# comments #}`
  - safe expression evaluator: values, literals, comparisons, boolean logic
    and basic math only; function calls are rejected
  - template files are cached by modification time and includes/parents
    cannot escape the templates folder
- Static files: `web.static(app, "/static", "public")` registers a safe
  wildcard route that serves text and binary files, sets content types,
  handles index.html, blocks path traversal and routes missing files through
  custom 404 handlers.
- Routing upgrades: `{path...}` wildcard segments, `web.mount(app, prefix,
  routes)` route groups, and `HEAD` requests work for `GET` routes.
- Request map additions: `url`, `cookies`, `files`, `client`, `host`,
  `scheme`, `session` and `error`. Multipart form parsing fills `files` with
  filename, content_type, size and raw bytes.
- Responses: response maps now carry `set_cookies`; `web.cookie` and
  `web.delete_cookie` add or expire cookies; static binary responses preserve
  bytes.
- Cookies and sessions: `web.sessions(app, folder, secret, cookie_name)`
  stores JSON session files server side and gives the browser a signed
  HttpOnly SameSite=Lax session id cookie. `req["session"]` is loaded before
  `before` hooks and saved after `after` hooks. Tampered or unknown cookies
  are ignored.
- Flash messages: `web.flash(req, message)` and `web.flashes(req)` store and
  consume one-time session messages.
- Middleware and errors: `web.before(app, fn)` (return a response to stop
  early or null to continue), `web.after(app, fn)` (change every response),
  `web.on_error(app, status, fn)` custom error pages (including static 404s
  and handler 500s with `req["error"]`) and `web.log_requests(app, true)`.
- Uploads: `web.upload(req, name)`, `web.upload_text(file)` and
  `web.save_upload(file, path)`.
- SQLite standard library module (`bibo/lib/sqlite.bibo` plus
  `bibo/sqlitemodule.py`): `sqlite.open`, `sqlite.execute`,
  `sqlite.query`, `sqlite.last_id` and `sqlite.close`, with `?` parameters,
  row maps, `:memory:` support and Bibo-friendly SQL errors.
- Complete example website: `examples/web/notes_site.bibo` with templates
  (`examples/web/notes_templates/`), static CSS/JS
  (`examples/web/notes_static/`), SQLite storage, sessions, flash messages,
  search, create/edit/delete, a JSON API, security headers, request logging
  and a custom 404 page. Run from the project root with
  `python -m bibo examples/web/notes_site.bibo 8080`.
- Documentation: `docs/web.md` and `docs/tr/web.md` rewritten for the full
  toolkit; README and README.tr updated; comparisons mention the expanded
  web toolkit.
- `tests/test_v09.py` with 12 tests covering templates, loops, filters,
  inheritance, includes, static files, traversal blocking, cookies, signed
  sessions, flash messages, before/after hooks, custom 404/500 handlers,
  wildcard routes, mounts, uploads, SQLite and the notes website end to end
  on both engines. The suite now has 575 tests.

### Changed

- The standard library now has eight modules: `files`, `lists`, `maps`,
  `math`, `random`, `sqlite`, `text` and `web`.
- `web.render` now uses the new template engine while keeping the old
  friendly error messages for unclosed `{{`, empty placeholders and missing
  values.
- `.gitignore` ignores database, session and guestbook files created by the
  web examples.
- Version bumped to 0.9.0. The VS Code extension stays at 0.3.0. Performance
  numbers are unchanged from v0.7.0.

## [0.8.0] - 2026-12-26

### Added

- Built-in `web` standard library module (`bibo/lib/web.bibo` plus
  `bibo/websupport.py`) for local websites and JSON APIs using only Bibo
  and Python's standard library.
- Bibo-style routing: `web.app({"GET /": home, "GET /users/{name}": user})`
  takes a map from `"METHOD /path"` to ordinary Bibo functions. No classes
  or decorators. `web.route(app, method, path, handler)` adds routes.
- Request map with `method`, `path`, `query`, `params`, `headers`, `body`,
  `form` and `json`. `web.input(req, key, default)` reads from route params,
  query, form and JSON in one call.
- Safe HTML templates: `web.render(template, values)` replaces `{{ key }}`
  with HTML-escaped values; `web.page(title, body)` wraps a complete page.
- Responses: `web.html`, `web.text`, `web.json`, `web.redirect`; handlers can
  also return plain text or custom response maps. 404, 405 and handler
  errors (500) are handled automatically.
- `web.handle(app, method, path, body, headers)` handles one request without
  opening a port, for learning and tests.
- Local HTTP server: `web.serve(app, port)` listens on `127.0.0.1` (default
  port 8000), prints the address and stops with Ctrl+C.
- HTTP client helpers: `web.fetch`, `web.get`, `web.post`, with JSON parsing
  of responses and readable connection errors.
- Web examples: `examples/web/hello_site.bibo` and
  `examples/web/guestbook.bibo` (saves messages to a file and escapes them).
- Documentation: `docs/web.md` (English), `docs/tr/web.md` (Turkish) and a
  Web apps section in both READMEs.
- Comparison hub: root `docs/comparisons.md`, `docs/comparisons/ease.md`,
  `docs/comparisons/README.md`, runnable `docs/comparisons/bibo/hello_web.bibo` and
  `docs/comparisons/python/hello_web.py` (36 lines vs 63 lines for the same
  three-endpoint app), plus Turkish `docs/tr/karsilastirma.md`. README and
  README.tr now show speed and ease tables near the top.
- `tests/test_v08.py` with 17 tests for web handle/server behavior, escaping,
  JSON/form parsing, errors, both engines, real HTTP servers, the guestbook
  example, client fetch and the Python comparison app. The suite now has 563
  tests.

### Changed

- The standard library now has seven modules: `files`, `lists`, `maps`,
  `math`, `random`, `text` and `web`.
- Version bumped to 0.8.0. The VS Code extension stays at 0.3.0.
- Performance numbers are unchanged from v0.7.0; the comparison pages use
  the saved v0.7.0 benchmark results (`tools/benchmarks/results/`).

## [0.7.0] - 2026-12-26

### Added

- Fast Python backend (`bibo/pybackend.py`), now the default for running
  programs and `run()`: the AST is compiled to Python source and executed by
  CPython. Plain integer arithmetic and comparisons use guarded inline fast
  paths; exact-arity Bibo calls call the generated Python function directly
  with the same 1,000-call depth guard as the VM; everything else uses shared
  helpers so Bibo's rules and error messages stay the same.
- Shared runtime module (`bibo/runtime.py`) for values, operators, built-ins,
  error messages and call helpers used by both engines.
- `--emit-python <file>` prints the generated Python code and exits.
- `--vm` and `--python` command-line options (also `run(..., backend="vm")`)
  select the reference VM or the fast backend. The REPL continues to use the
  VM.
- Source maps and error translation in the fast backend: message, line,
  column, call trace, module filename and module source match the VM,
  including `NameError`, `UnboundLocalError` and recursion errors.
- Exact-order evaluation tests, module/error parity tests, CLI option tests
  and 120 deterministic random expression comparisons in `tests/test_v07.py`.
  The suite now has 546 tests.
- `tools/profile_bibo.py` now profiles either backend (phase timings and
  cProfile).

### Changed

- The reference VM is faster: fused compare-and-jump instructions, inlined
  integer fast paths for arithmetic and comparisons, precomputed function
  arity, fewer stack operations on calls and returns, and no `Frame`
  allocation for leaf functions.
- Startup is faster: lazy imports in `bibo/__init__.py`, plain slot-based AST
  and token classes instead of dataclasses, slot-based bytecode `Code`, and
  `pathlib`, `re`, `typing` and `difflib` stay off the default startup path.
- `tools/benchmarks/run_benchmarks.py` now has seven programs plus a startup check,
  warm-ups, median and MAD, JSON output and `--backend python|vm`. Baseline
  and v0.7.0 results live in `tools/benchmarks/results/`.
- Benchmarks on the same Windows machine with Python 3.11.6 (best times,
  process startup included): `fib(25)` went from 1.644 s to 0.217 s (7.6x
  faster, 2.8x slower than CPython 3.11), the 200,000-iteration loop from
  1.092 s to 0.189 s (5.8x faster, 2.1x slower than CPython), closures from
  3.831 s to 0.340 s, map operations from 1.886 s to 0.305 s and startup
  from 0.187 s to 0.106 s.
- Documentation, README.md, README.tr.md and tools/benchmarks/README.md updated for
  the two engines, new CLI options and measured v0.7.0 numbers.
- Version bumped to 0.7.0. The VS Code extension stays at 0.3.0.

## [0.6.0] - 2026-12-26

### Added

- Maps: `{"name": "Sam", "age": 18}` literals, `map[key]` read and write,
  `len`, `type(...)` -> `"map"`, `in`, `for key in map` (insertion order),
  equality (order does not matter), truthiness (an empty `{}` is false) and
  nested maps and lists. Keys must be strings. New `maps` module: `keys`,
  `values`, `items`, `get`, `remove`.
- Slicing for lists and strings: `items[1:3]`, `items[:2]`, `items[2:]`,
  negative positions and out-of-range clamping. Steps like `items[::2]` and
  slice assignment are rejected with clear messages.
- Operators: `+=`, `-=`, `*=`, `/=`, `%=` on variables and on list or map
  elements (the element and its index are evaluated once); `in` / `not in`
  for lists, strings and maps; `**` power (right-associative, negative
  exponents give decimals); chained comparisons such as `0 <= x < 10` with
  each operand evaluated once and short-circuit evaluation.
- `try { ... } catch err { ... }`: catches runtime errors and gives the
  message to `err` as a string. `exit()` and syntax errors in the main
  program are not caught. `break`, `continue` and `return` inside `try` work.
- Uncaught errors include call-site lines (`called from line 5, in run`) and
  typo hints (`Did you mean 'total'?`) for undefined variables, functions and
  module members.
- Default parameters (`fn greet(name, greeting = "Hello")`), evaluated once
  when the function is defined. Arity errors for functions with defaults say
  "at least" or "at most".
- Unpacking assignment: `a, b = [1, 2]`, for any list with matching length.
- f-strings (`f"Hello, {name}!"`, with `{{` / `}}` for literal braces and any
  expression inside `{ ... }`) and triple-quoted strings (`"""..."""`,
  `'''...'''`) that can span several lines.
- `for n in range(...)` uses a lazy iterator and builds no list. `range(...)`
  outside a `for` loop still returns a normal list; a user-defined `range`
  function is respected.
- `files` module: `read`, `write`, `append`, `exists` (UTF-8 text; missing
  files and invalid UTF-8 give clear errors).
- `args` (list of command-line arguments after the script name), `exit(code?)`
  and `is_number(value)`.
- Standard library: `lists.map/filter/reduce/zip`,
  `text.slice/count/title/pad_left/pad_right/lines`, `math.idiv`.
- Examples: `examples/maps.bibo`, `examples/word_frequency.bibo` and
  `examples/try_catch.bibo`.
- 123 new tests in `tests/test_v06.py` and 3 new example tests in
  `tests/test_bibo.py`; the suite now has 517 tests.
- VS Code extension 0.3.0 highlights `try`, `catch`, `is_number`, `exit`,
  `**` and the augmented assignment operators.

### Changed

- Error messages for `len`, indexing, index assignment, `for` loops and
  assignment targets now mention maps too (`You can only assign to a variable,
  a list element or a map entry.`).
- `tools/self_check.py` checks maps, slicing, the new operators, `try` /
  `catch`, f-strings, default parameters and unpacking, and covers all 23
  examples.
- Documentation rewritten for the new features (README.md, README.tr.md, the
  Turkish guides and tools/benchmarks/README.md).
- Benchmarks re-measured on v0.6.0: `fib(25)` takes 1.657 s against 0.081 s
  for CPython 3.11 (about 20 times slower), and the 200,000-iteration `while`
  loop takes 0.886 s against 0.094 s (about 9 times slower).
- Version bumped to 0.6.0; the installer embeds VS Code extension 0.3.0
  (`bibo-0.3.0.vsix`).

### Fixed

- A module can export a function whose name matches a built-in (for example
  `files.append`); built-ins that the module did not replace stay private to
  it.

## [0.5.2] - 2026-12-26

### Added

- VS Code extension 0.2.0: Code Runner support. When Code Runner is installed
  and a `.bibo` file is opened, the extension adds `".bibo": "bibo"` to
  `code-runner.executorMapByFileExtension` in the user's settings, so Code
  Runner's own **Run Code** button runs the file too. Code Runner's other
  defaults are kept, and an existing `.bibo` entry in user, workspace or
  folder settings is left alone. A one-time message explains that programs
  using `input()` should use the Bibo play button (or Code Runner's
  `code-runner.runInTerminal` setting).
- When Bibo is not installed at all (for example when only the VS Code
  extension was installed), the Bibo play button and **Bibo: Open Bibo REPL**
  now show a warning with the download link
  (`https://github.com/axdeshwid/bibo/releases/latest`) and an **Open download
  page** button, instead of opening a terminal that fails.

### Changed

- The VS Code extension is now version 0.2.0 and the installer embeds it as
  `bibo-0.2.0.vsix`.
- `tools/test_vscode_extension.js` has 11 checks (was 7): PATH lookup for
  `bibo`, detection of an existing Code Runner entry, and a check that the
  extension does not override Code Runner's default configuration.
- README, README.tr.md and the Turkish guides explain the Code Runner setup
  and the missing-Bibo warning. The Turkish guides use a generic `C:\Bibo`
  example folder instead of a machine-specific path.
- Version bumped to 0.5.2. The language, compiler, VM and standard library
  are unchanged from v0.5.0, the Python test suite still has 390 tests, and
  the v0.5.0 benchmark numbers still apply.

## [0.5.1] - 2026-12-25

### Added

- VS Code extension `axdeshwid.bibo` in `tools/vscode/`: language support and
  syntax highlighting for `.bibo` files (keywords, built-in functions,
  strings, numbers, comments `#` and `//`, operators). A play button in the
  editor title and a "Run Bibo File" entry in the Explorer context menu save
  the file and run it in a terminal. On Windows the terminal is PowerShell
  and stays open, so programs using `input()` work.
- **Bibo: Open Bibo REPL** command in the VS Code Command Palette.
- `bibo.executable` setting to choose a launcher. When it is empty, the
  extension uses `bibo.cmd` from the Bibo project that contains the file,
  then `bibo.cmd` from the BiboSetup.exe install folder, then `bibo` from
  PATH.
- `BiboSetup.exe` now embeds the extension and installs it into VS Code
  (stable or Insiders) when VS Code is found. The setup window has a tick box
  for it, silent installs accept `/NOVSCODE` to skip it, and the uninstaller
  removes the extension again.
- `tools/build_vscode_extension.py` builds `dist/bibo-0.1.0.vsix` without
  npm or vsce. `tools/build_installer.py` rebuilds the extension and embeds
  both the payload and the extension in `dist/BiboSetup.exe`.
- `tools/test_vscode_extension.js` with 7 Node.js checks for launcher
  detection and argument quoting.

### Changed

- Version bumped to 0.5.1. The language, compiler, VM and standard library
  are unchanged from v0.5.0, so the v0.5.0 benchmark results still apply and
  the Python test suite still has 390 tests.
- README, README.tr.md and the Turkish guides explain the extension and how
  to run `.bibo` files in VS Code.

## [0.5.0] - 2026-12-25

### Added

- Modules: `import name`, `import name as alias`, `import a, b`,
  `from name import member, member as alias` and `name.member` access.
  Importing the same module twice returns the same module and runs its file
  once per VM.
- Module rules: every name that does not start with `_` is public and `_`
  names are private. Modules keep their own globals, so module functions can
  read and change the module's state. Circular imports stop with
  `Circular import: a -> b -> a.`
- Module lookup: the standard library (`bibo/lib/`) is searched first, then
  `name.bibo` next to the program file. Standard library names (`lists`,
  `math`, `random`, `text`) are reserved and cannot be replaced by a local
  file.
- A standard library written in Bibo: `math` (`pi`, `e`, `abs`, `min`, `max`,
  `floor`, `ceil`, `round`, `sqrt`, `power`, `gcd`, `factorial`, `clamp`),
  `text` (`upper`, `lower`, `capitalize`, `trim_left`, `trim_right`, `trim`,
  `starts_with`, `ends_with`, `contains`, `index_of`, `replace`, `split`,
  `words`, `join`, `reverse`), `lists` (`sum`, `min`, `max`, `contains`,
  `index_of`, `reverse`, `slice`, `sort`, `unique`) and `random` (`seed`,
  `random`, `randint`, `choice`, `shuffle`; a small deterministic generator
  that is not meant for passwords).
- `error(message)` built-in: stops the program with a runtime error showing
  the message. The standard library uses it to report wrong argument types
  and values in plain words.
- `type()` returns `"module"` for modules, and modules print as
  `<module name>`.
- Calling the result of a call directly, for example `make_adder(5)(3)`.
- Windows installer `BiboSetup.exe`, built from `tools/installer/BiboSetup.cs` by
  `tools/build_installer.py`. It checks for Python 3.10+, extracts Bibo to
  `%LOCALAPPDATA%\Programs\Bibo`, adds that folder to the user PATH, creates
  a Start Menu shortcut and registers an uninstaller. Options: `/S`,
  `/D=<folder>`, `/NOPATH`, `/NOSTARTMENU`, `/NOREG` and `/UNINSTALL`.
- `pyproject.toml` for `pip install .`, which installs the `bibo-lang`
  package with its standard library and a `bibo` command.
- New examples: `examples/modules.bibo`, `examples/word_stats.bibo` and
  `examples/guess_number.bibo`.
- Tests for modules, the standard library, `error()`, calling call results
  and the new examples. The suite now has 390 tests.

### Changed

- `bibo.cmd` now sets `PYTHONPATH` from its own folder instead of changing
  the current directory, picks `py -3` or `python` after checking for Python
  3.10+, and works from any folder.
- `python -m bibo --help` shows `bibo` in its usage text and notes that
  `python -m bibo` works from the source folder without installing.
- The REPL banner suggests `import math`, and imports work in the REPL.
- Errors raised inside an imported module show that module's file, line,
  column and source line.
- The parser now accepts `.` member access and calls in any postfix position,
  and `import`, `from` and `as` are keywords.
- Benchmarks were re-measured on the same machine: `fib(25)` took 1.431 s
  (CPython 0.075 s, about 19x) and the 200,000-iteration loop 0.758 s
  (CPython 0.086 s, about 9x). Speed is about the same as v0.4.0; the small
  differences are run-to-run variation.

## [0.4.0] - 2026-12-25

### Added

- Flexible layout: indentation is free and `{ }` defines blocks. An expression
  can continue on the next line after any operator or `=`, after `and`, `or`,
  `not`, `else`, `elif` and `if`, and inside `( )` and `[ ]`.
- `#` comments in addition to `//`.
- `elif` as an alias for `else if`.
- `True`, `False` and `None` as aliases for `true`, `false` and `null`.
- Truthiness: `if`, `while`, `and`, `or` and `not` accept any value. `false`,
  `null`, `0`, `0.0`, `""` and `[]` are false; every other value is true.
- `and` and `or` return one of their operands and still short-circuit. `not`
  returns `true` or `false`.
- `+` joins values as text when either side is a string: `"age: " + 5` gives
  `"age: 5"`. Unsupported combinations give an error that says what works.
- `*` repeats strings and lists with a whole number on either side:
  `"ab" * 3`, `3 * "ab"`, `[0] * 4`, `2 * [1, 2]`. Zero or a negative count
  gives an empty string or list.
- The REPL continues on the next line after a trailing operator, `=`, `and`,
  `or`, `not`, `else` or `elif`.
- New examples: `examples/flexible_syntax.bibo` and
  `examples/repeat_and_join.bibo`.
- Tests for the new syntax, operators, truthiness, fused bytecode
  instructions, locals and REPL continuation. The suite now has 344 tests.

### Changed

- The tree-walking interpreter (`bibo/interpreter.py`) was replaced by a
  bytecode compiler (`bibo/compiler.py`), a stack virtual machine
  (`bibo/vm.py`) and bytecode definitions (`bibo/bytecode.py`). `Interpreter`
  is still available as an alias for `VM` in `bibo/__init__.py`.
- Function calls use an explicit call stack, so recursion is limited to 1,000
  nested Bibo calls instead of roughly 150-200 Python calls.
- A name assigned anywhere in a function is local to the whole call. Reading
  it before its assignment has run now gives `Variable 'x' is not defined yet.
  Assign it before reading it.`
- `elif`, `True`, `False` and `None` are keywords and cannot be used as
  variable names.
- Strict condition and logic errors are gone because conditions now use
  truthiness and `and`/`or` return operands. `+` no longer asks for `str()` on
  mixed text and numbers.
- Benchmarks (best of 3 runs, process startup included): `fib(25)` went from
  3.796 s to 1.405 s (about 2.7x faster) and the 200,000-iteration loop from
  2.012 s to 0.768 s (about 2.6x faster). Compared with CPython the ratios
  dropped from about 48x and 22x to 18x and 9x.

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
  in README.md, README.tr.md and tools/benchmarks/README.md were re-measured.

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
- Benchmarks against CPython in `tools/benchmarks/`.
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
