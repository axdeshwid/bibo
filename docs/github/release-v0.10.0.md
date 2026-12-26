# GitHub release: v0.10.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.10.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.3.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v0.10.0 - a website built by Bibo itself, its own commands and a faster backend

---

## What's new

v0.10.0 is the release where Bibo starts using itself for its own website.
The site at https://axdeshwid.github.io/bibo/ is no longer produced by a
Python generator: a Bibo program reads the repository, fills the templates
and writes every page. The release also adds Bibo's own `run` / `serve` /
`test` commands, the helpers that were built for the website and the biggest
speed-up since the fast backend arrived.

### Added

- **Project website built by Bibo:** `docs/website/site.bibo` and the templates in
  `docs/website/templates/` replace the old Python site builder. The program uses
  the `files` and `web` modules to read the changelog, README, benchmark JSON
  files and showcase sources, then writes the static pages to `_site/`.
  GitHub Actions builds the site with Bibo and deploys it to GitHub Pages on
  every push to `main`.
- **New showcase entry `bibo-website`:** the website showcase now has a
  v0.10.0 entry that explains the build pipeline with real template and output
  samples, alongside the v0.8.0 first web module and the v0.9.0 Bibo Notes
  site. Its preview is `docs/website/templates/previews/bibo-website.html`; the code
  browser shows `docs/website/site.bibo` and the seven main HTML templates.
- **Bibo commands:** `bibo run <file.bibo> [arguments...]`,
  `bibo serve <file.bibo> [arguments...]` and `bibo test [target] [-v]`.
  Test groups are `bibo`, `v06`, `v07`, `v08`, `v09`, `v10`, `website`, `all`
  or a dotted test name. Plain `bibo <file.bibo>` and `python -m bibo` keep
  working.
- **Files helpers:** `files.make_dir`, `files.list_dir`, `files.copy` and
  `files.remove` (folders are removed with everything inside them).
- **Web helpers:** `web.json_parse(text)` reads JSON into Bibo values,
  `web.escape(value)` HTML-escapes a value for HTML built by hand and
  `web.today()` returns the local date as `YYYY-MM-DD`.
- **Release check:** `tools/release_check.py` verifies version consistency,
  required release files, README counts, benchmark tables, every documented
  example output and personal-data cleanliness. `--tests` also runs the full
  suite and `self_check`; `--installer` builds the installer and prints SHA-256
  hashes for the assets.
- **Refreshed examples docs:** `docs/examples.md` and `docs/tr/examples.md`
  were re-run on v0.10.0 and gained a web examples section for
  `hello_site.bibo`, `guestbook.bibo` and `notes_site.bibo`.

### Performance

- **Fast backend:** Bibo functions are plain Python functions called directly;
  top-level locals that no function reads are compiled as Python locals;
  static analysis tracks `int`, `str`, `list`, `dict` and fixed-size `intlist`
  locals; self-recursive and loop functions get pure-integer twins that keep
  the VM's recursion limit and error trace; list indexes, map lookups/stores
  and `+` have inline fast paths. The reference VM stays as the equivalence
  oracle.
- **Lighter startup:** smaller startup imports (no `enum`, `types`, `keyword`,
  `__future__`, `typing`, `pathlib`, `unicodedata` or bytecode module on the
  default path), source files read as bytes instead of loading the UTF-8 BOM
  codec, plain ASCII helper names, and a single-process `-S` `bibo.cmd`
  launcher on Windows.
- **Current numbers** (best times, Windows, Python 3.11.6, process startup
  included; `tools/benchmarks/results/v0.10.0-python.json` and `v0.10.0-vm.json`):

  | Benchmark | Bibo fast | CPython 3.11 | Ratio |
  |---|---:|---:|---:|
  | `fib(25)` | 0.119 s | 0.072 s | 1.7x slower |
  | `while` loop, 200,000 | 0.102 s | 0.081 s | 1.3x slower |
  | `while` inside a function | 0.104 s | 0.069 s | 1.5x slower |
  | `for` over `range(200000)` | 0.095 s | 0.070 s | 1.3x slower |
  | 100,000 closure calls | 0.119 s | 0.072 s | 1.6x slower |
  | String build, 4,000 steps | 0.086 s | 0.055 s | 1.6x slower |
  | Map fill and lookup, 50,000 keys | 0.126 s | 0.090 s | 1.4x slower |
  | Empty program (startup) | 0.085 s | 0.052 s | 1.6x slower |

  Across the eight benchmarks the fast backend is 1.3x to 1.7x slower than
  CPython (it was 1.9x-3.6x at the start of this work) and four benchmarks are
  at 1.5x or better; `fib(25)` is 13.8x faster than the v0.6.0 VM. The v1.0
  target is 1.5x or better on every benchmark, so speed work continues.

### Changed

- The static website is rendered by Bibo templates; CSS and JavaScript stay
  static assets. `tools/build_website.py` is removed.
- `tests/test_v10.py` grew to cover the files helpers, web helpers, commands,
  fast-backend optimizations and the release check. The suite has 609 tests
  and CI runs on Ubuntu Python 3.10-3.14 plus Windows Python 3.13 with the
  11 VS Code extension checks.
- The VS Code extension stays at 0.3.0, so `bibo-0.3.0.vsix` is unchanged.

### Fixed

- The website now names the actual best benchmark speedup (closure calls)
  instead of calling it the `fib(25)` speedup.
- Undefined-name hints no longer suggest the missing name itself.
- `CHANGELOG.md` now has a dated `0.9.0` section, so the timeline shows
  v0.9.0 as its own release.

### Install

- **Windows:** download `BiboSetup.exe` (needs Python 3.10 or newer) or the
  `bibo-0.3.0.vsix` VS Code extension. The installer includes the website
  sources, examples, docs and benchmarks.
- **From source:** `bibo run`, `bibo serve` and `bibo test` work from the
  project root; `python -m bibo` remains the fallback without installing.
- Try it: `bibo run examples/hello.bibo`, then
  `bibo serve examples/web/notes_site.bibo 8080` and open
  http://127.0.0.1:8080/.
