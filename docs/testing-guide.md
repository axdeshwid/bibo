# Testing Bibo

Bibo's test suite runs with the Python standard library. No extra packages are needed for the main suite. Node.js is optional, except for the VS Code helper tests.

## Run everything

```bash
python -m unittest
python tools/self_check.py
```

`tools/self_check.py` runs the automated test suite, feature checks, example programs, a full website build and the REPL. It is the quickest way to see whether a checkout works.

You can also run the same checks through Bibo:

```bash
bibo test
bibo test v09 -v
```

## Run one area

```bash
python -m unittest tests.test_bibo
python -m unittest tests.test_v09
python -m unittest tests.test_v12
python -m unittest tests.test_hardening
python -m unittest tests.test_website
```

The test modules are:

| File | What it covers |
|---|---|
| `tests/test_bibo.py` | Core language, standard library, CLI, REPL and error messages |
| `tests/test_v06.py` | Maps, slicing, try/catch, unpacking, files and helpers |
| `tests/test_v07.py` | Fast backend versus reference VM, fuzz expressions and flags |
| `tests/test_v08.py` | Routes, responses, live HTTP servers, `web.fetch` and examples |
| `tests/test_v09.py` | Templates, static files, sessions, uploads, SQLite and Bibo Notes |
| `tests/test_v10.py` | Files helpers, CLI commands, fast-backend optimizations, launcher |
| `tests/test_v11.py` | Bitwise operations, sets, slicing steps, finally and json/time modules |
| `tests/test_v12.py` | Body limits, CSRF, password helpers, `for-else` and fuzz flows |
| `tests/test_v22.py` | Package folders and dotted imports, the linter, the Bibo project test runner, wheel/sdist packaging and the playground bundle |
| `tests/test_v21.py` | Structured errors and `raise`, binary files, formatter, REPL continuations, language server and fuzzer |
| `tests/test_hardening.py` | Session expiry and rotation, cookie flags, header injection, fetch limits, generic 500, SQLite transactions and BLOBs, template include loops and concurrency |
| `tests/test_website.py` | Builds the site with Bibo and checks pages, links, showcase, blog, feeds, social cards, previews, the site checker and the Pages/CI workflows |
| `tests/test_check_site.py` | Unit tests for the HTML/accessibility/link checker: valid pages, failures, fragments, own-site and external URL handling |
| `tests/test_runtime_benchmarks.py` | Unit tests for the performance gate: static thresholds, same-platform baseline noise tolerance, regression failures and baseline selection |

### Formatter, language server and fuzzing

```bash
bibo fmt examples/hello.bibo            # format in place
bibo fmt --check examples/hello.bibo    # exit 1 when formatting is needed
bibo fmt --stdin < examples/hello.bibo  # print formatted source
bibo lsp                                # language server over stdio
bibo lint examples/hello.bibo           # W001-W005 warnings; --json and --stdin supported
python tools/build_package.py           # pure-Python wheel and sdist in dist/
python tools/fuzz.py --iterations 100 --seed 1
```

VS Code extension 0.8.0 starts `bibo lsp` automatically (setting `bibo.lsp`). The language server offers diagnostics, completion, hover, symbols, definition and formatting. `tools/fuzz.py` runs the committed corpus in `tests/fuzz_corpus.json`, generated programs and mutations on both engines and compares output, error kind, message, line and call trace; CI seeds it with the run number so every run gets new cases. `ruff check .` and `mypy` are configured in `pyproject.toml` and run in the `lint` CI job.

## Other checks

```bash
python tools/quality_check.py          # syntax, JSON, pinned actions, conflict markers, JS syntax
ruff check .                           # static lint (pip install ruff)
mypy                                   # type check using pyproject.toml (pip install mypy)
python tools/fuzz.py --iterations 100 --seed 1   # differential fuzzing
node tools/test_vscode_extension.js    # VS Code helper checks
node tools/test_vscode_activation.js   # fake-vscode activation checks
python tools/release_check.py          # version, files, docs counts, benchmarks, examples, personal data
python tools/build_vscode_extension.py # dist/bibo-<version>.vsix
python tools/build_installer.py        # dist/BiboSetup.exe (Windows)
python tools/test_installer.py         # installer smoke test (Windows)
```

### Website HTML, accessibility and link checks

The website has a dedicated checker that runs on the built `_site/` folder:

```bash
python -m bibo run docs/website/site.bibo build _site
python tools/check_site.py _site --external
```

`tools/check_site.py` parses every generated HTML page except the copied
source templates under `code/`. It checks doctype, `lang`, charset, viewport,
title, description, one `<main id="main-content">` landmark, one `<h1>` on
content pages, skip links, canonical and `og:url` consistency, `noindex` on 404
pages, unique ids, image `alt`, iframe titles, accessible names for links and
buttons, `aria-controls`/`aria-labelledby`/`aria-describedby` targets, form
labels, positive tabindex and `target="_blank"` `rel=noopener`. It also checks
every local link, fragment and asset, maps own-site absolute URLs back to the
build, validates GitHub repository links against the local checkout, and
requests other external URLs with retries. `--all-external` requests every
external URL over the network. Without `--external` the checker is fully
offline.

CI runs this check on Ubuntu 3.13, and the Website workflow runs it before
uploading the Pages artifact.

### Runtime benchmarks and the performance gate

The compute comparisons in `tools/benchmarks/run_benchmarks.py` are joined by
runtime benchmarks for memory, the local web server, templates and SQLite:

```bash
python tools/benchmarks/run_runtime_benchmarks.py \
    --repeats 3 --warmups 1 \
    --json tools/benchmarks/results/runtime-ci.json
python tools/benchmarks/check_regression.py \
    tools/benchmarks/results/runtime-ci.json \
    --json-out tools/benchmarks/results/runtime-gate.json
```

- **Memory:** peak RSS and time in a fresh process for a 100,000-item list and
  a 30,000-key map, measured for Bibo and the matching Python program with
  `tools/benchmarks/measure_memory.py`.
- **Web:** local HTTP throughput and median/p95 latency for JSON and HTML
  routes, comparing the Bibo server with the Python standard-library baseline
  using the same client and 200 measured requests.
- **Templates:** 300 renders of an inline template and a file template with
  inheritance, loop, condition and filter, compared with direct Python HTML
  building.
- **SQLite:** one transaction with 2,000 inserts and 200 paged reads of 50
  rows, comparing Bibo's `sqlite` module with direct `sqlite3`.

`tools/benchmarks/check_regression.py` uses `performance_gate.json` for
static caps and same-platform baselines in
`tools/benchmarks/results/v2.0.0-runtime-*.json`. A metric fails a baseline
check only when it is worse than the baseline by every tolerance at once: a
2x relative factor, eight MADs of baseline spread and an absolute noise floor.
Noise on shared runners therefore does not fail the gate, while a real
regression does. CI runs the benchmarks on Ubuntu, applies the gate and stores
`runtime-ci.json` and `runtime-gate.json` as a build artifact. On a platform
with no saved baseline the static caps still run and the JSON artifact can be
added as that platform's baseline.

### Real VS Code Extension Host test

The pure helper tests and the fake-host activation test run without VS Code.
The real Extension Host test downloads a pinned VS Code build and activates
the extension inside it:

```bash
cd tools/vscode-test
npm ci
npm test                 # Windows/macOS
xvfb-run -a npm test     # Linux CI
```

The test opens `fixture/hello.bibo`, checks that the language id is `bibo`,
activates `axdeshwid.bibo`, runs `bibo.runFile` and `bibo.openRepl`, and waits
for the `Bibo: hello.bibo` and `Bibo REPL` terminals to appear. Set
`VSCODE_TEST_VERSION` to test another VS Code version. CI runs this job on
Linux under `xvfb-run`; `@vscode/test-electron` is only a test dependency and
is not part of the Bibo runtime or the `.vsix` package.

The installer test runs entirely in temporary folders with `/NOREG /NOPATH /NOSTARTMENU /NOVSCODE`, so it does not change your PATH, Start Menu, registry or VS Code installation. It checks file metadata, silent install, upgrade cleanup, rollback on an untracked file, manifest-based uninstall that keeps user files, and refusal to touch foreign folders.

The website tests build the site into a temporary folder and compare the copied showcase sources with the repository. To preview it yourself:

```bash
python -m bibo run docs/website/site.bibo build _site
```

Then serve `_site` with any static file server or open `_site/index.html`.

## Optional coverage and signing

On CI, Python 3.13 runs the suite under `coverage`:

```bash
python -m pip install coverage
python -m coverage run --source=bibo -m unittest
python -m coverage report --skip-covered
```

The installer is unsigned by default. If you have an Authenticode certificate, sign it locally or in CI with environment variables (never commit the certificate or password):

```bash
set BIBO_SIGN_CERT=C:\keys\bibo.pfx
set BIBO_SIGN_PASSWORD=...
python tools/sign_installer.py dist\BiboSetup.exe
```

In GitHub Actions, add repository secrets `BIBO_SIGN_CERT_B64` (the base64 of the `.pfx`) and `BIBO_SIGN_PASSWORD`; the Windows job signs the installer when the certificate secret is present.

## Adding a test

1. Put the test in the matching `tests/test_*.py` file, or add a new `tests/test_*.py` for a new area.
2. For language or standard library behaviour, run the source on both engines and compare outputs or errors with `both_engines`.
3. Keep temporary files inside `tempfile.TemporaryDirectory()` and use a free port for live servers.
4. Update documented test counts if the README or release notes mention them. `python tools/release_check.py` reports mismatches.

## Continuous integration

- `.github/workflows/ci.yml` runs Ubuntu Python 3.10 to 3.14, Windows Python 3.10, 3.13 and 3.14, macOS Python 3.13, a Linux VS Code Extension Host job and a Linux runtime-benchmark performance gate. The Windows 3.13 job also builds and tests the installer. Python 3.13 on Ubuntu measures coverage and runs the website HTML/accessibility/external-link check.
- `.github/workflows/pages.yml` runs the tests before building the website, then runs `tools/check_site.py _site --external` before deploying. A failed HTML, accessibility or link check blocks the deployment.
- `.github/workflows/codeql.yml` runs CodeQL, and `.github/dependabot.yml` keeps actions and pip tooling updated.
- Every action is pinned to a full commit SHA. `tools/quality_check.py` fails if a tag or branch is used instead.
