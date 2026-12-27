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
| `tests/test_hardening.py` | Session expiry and rotation, cookie flags, header injection, fetch limits, generic 500, SQLite transactions and BLOBs, template include loops and concurrency |
| `tests/test_website.py` | Builds the site with Bibo and checks pages, links, showcase, blog, feeds, social cards, previews and the Pages workflow |

## Other checks

```bash
python tools/quality_check.py          # syntax, JSON, pinned actions, conflict markers, JS syntax
node tools/test_vscode_extension.js    # VS Code helper checks
python tools/release_check.py          # version, files, docs counts, benchmarks, examples, personal data
python tools/build_vscode_extension.py # dist/bibo-<version>.vsix
python tools/build_installer.py        # dist/BiboSetup.exe (Windows)
python tools/test_installer.py         # installer smoke test (Windows)
```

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

- `.github/workflows/ci.yml` runs Ubuntu Python 3.10 to 3.14, Windows Python 3.10, 3.13 and 3.14, and macOS Python 3.13. The Windows 3.13 job also builds and tests the installer. Python 3.13 on Ubuntu measures coverage.
- `.github/workflows/pages.yml` runs the tests before building and deploying the website.
- `.github/workflows/codeql.yml` runs CodeQL, and `.github/dependabot.yml` keeps actions and pip tooling updated.
- Every action is pinned to a full commit SHA. `tools/quality_check.py` fails if a tag or branch is used instead.
