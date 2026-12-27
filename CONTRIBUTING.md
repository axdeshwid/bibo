# Contributing to Bibo

Thanks for taking a look at Bibo. Bug reports, documentation fixes, examples, tests and small implementation changes are all welcome.

## Before you start

- Read [`README.md`](README.md), [`ARCHITECTURE.md`](ARCHITECTURE.md) and, for language details, [`docs/language.md`](docs/language.md).
- For a security problem, do not open a public issue. Follow [`SECURITY.md`](SECURITY.md) and use a private GitHub Security Advisory.
- For a larger language or standard library change, open a feature request first so the scope and compatibility can be discussed.

## Development setup

Bibo needs Python 3.10 or newer and has no runtime dependencies. Node.js 22 is only needed for the VS Code extension checks and JavaScript syntax checks.

```bash
git clone https://github.com/axdeshwid/bibo.git
cd bibo
python -m unittest
python tools/self_check.py
```

To use Bibo from the checkout on Windows, run `bibo.cmd`; on other systems run `python -m bibo` or `python -S bibo/launcher.py`.

## What to run before opening a pull request

```bash
python tools/quality_check.py
python -m unittest
node tools/test_vscode_extension.js
python -m bibo run docs/website/site.bibo build _site
python tools/check_site.py _site --external
```

For the real VS Code Extension Host test:

```bash
cd tools/vscode-test
npm ci
npm test                 # Windows/macOS
xvfb-run -a npm test     # Linux
```

On Windows, if you changed the installer or anything it packages:

```bash
python tools/build_vscode_extension.py
python tools/build_installer.py
python tools/test_installer.py
```

CI runs the full suite on Ubuntu (Python 3.10 to 3.14), Windows (3.10, 3.13 and 3.14) and macOS, plus the real VS Code Extension Host job, the website check and the runtime benchmark performance gate. Pull requests should keep all of those jobs green. Version numbers follow [`docs/versioning.md`](docs/versioning.md): PATCH for backward-compatible fixes, MINOR for backward-compatible features and MAJOR for breaking changes.

## Code and documentation style

- The runtime is pure Python standard library. Do not add a runtime dependency.
- Keep the two engines equivalent. A language change belongs in both `bibo/pybackend.py` and `bibo/vm.py` unless it is explicitly backend-only. Add a test that runs on both engines.
- Standard library modules in `bibo/lib/*.bibo` are written in Bibo. Low-level platform work lives in a small Python helper module.
- Errors should be friendly and name the file, line and column when the engine reports them. Avoid leaking internal details to HTTP clients.
- Source files are UTF-8. Use clear names and small functions.
- English documentation lives at the repository root and under `docs/`; Turkish editions live under `docs/tr/`. Keep both sides in sync when behaviour changes, and do not use emoji or em dashes in docs.
- If you add a test, check whether the README, README.tr, test counts or `tools/release_check.py` need updating.

## Adding an example or website post

- Examples go in `examples/` (language examples) or `examples/web/` (web examples). Every example needs a documented output in `docs/examples.md` and `docs/tr/examples.md`.
- Website posts are data: add the post metadata to `blog_posts()` in `docs/website/site.bibo`, add its two templates under `docs/website/templates/` and `docs/website/templates/tr/`, and add a 1200x630 card under `docs/website/assets/`. The blog index, feeds, sitemap and JSON-LD are generated automatically.

## Commits and releases

- Keep commits focused. Write commit messages in the imperative mood, for example `Harden session cookies`.
- Do not commit personal data, tokens, generated `dist/` or `build/` files, or local database/session files.
- Releases follow [`docs/versioning.md`](docs/versioning.md) and are cut from `main` after `python tools/release_check.py --tests --installer` passes. Tags are not moved once a release is published; a mis-numbered release may only be corrected before wide announcement, with a note in the changelog and release notes, and otherwise gets a new version.

## License

By contributing, you agree that your contribution is licensed under the MIT License in [`LICENSE`](LICENSE).
