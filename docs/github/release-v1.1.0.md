# GitHub release: v1.1.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v1.1.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.6.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v1.1.0 - Bibo Blog, a new website design, installer updates and issue templates

---

## Bibo 1.1.0

Bibo is a small, beginner-friendly programming language written from scratch in
Python with no dependencies. v1.1.0 keeps the stable v1.0.0 language runtime
and focuses on the website, Windows installer, VS Code extension and project
files.

### Highlights

- **Bibo Blog:** a separate blog at https://axdeshwid.github.io/bibo/blog/ with
  a card-based latest posts list and a full release post at
  https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/ (Turkish under
  `tr/blog/`). The post has Open Graph `article` metadata, Twitter
  `summary_large_image` tags and a 1200x630 Bibo 1.0.0 social card. The old
  `/releases/v1.0.0.html` links redirect to the blog post.
- **New Bibo website design:** all main pages and the blog use Bibo's teal and
  mint palette, self-hosted Space Grotesk and Manrope fonts, rounded cards,
  pill navigation in a compact sticky header, syntax-colored code blocks and a
  dark teal footer. The Light/Dark/System theme switch is shared across the
  main site and the blog, and the website remains fully bilingual (English and
  Turkish). The site is still built by Bibo itself with
  `docs/website/site.bibo`.
- **Python-style installer wizard:** `BiboSetup.exe` now follows the familiar
  Install Now / Customize installation flow with Optional Features, Advanced
  Options, a progress page with a step log and a Setup was successful finish
  page. The header shows the real Bibo `[B]` logo, and `BiboSetup.exe` and
  `uninstall.exe` use the new multi-size `tools/installer/bibo.ico`.
- **Windows Installed apps:** the installer registers **Bibo Language 1.1.0**
  under publisher **Bibo Language** with install date, URL, help link,
  comments, contact, version fields and the Bibo icon. Searching for `bibo` in
  Windows Settings -> Installed apps finds it, and the uninstaller removes the
  entry cleanly.
- **VS Code extension 0.6.0:** `.bibo` files now show the teal Bibo `[B]` file
  icon in the Explorer, alongside syntax highlighting, the Run button, the
  Bibo: Open Bibo REPL command and Code Runner support. The extension has 12
  Node.js checks.
- **Cleaner repository layout:** the root keeps `bibo/`, `docs/`, `examples/`,
  `tests/`, `tools/` and only the essential files. The website moved to
  `docs/website/`, the fast launcher to `bibo/launcher.py`, the VS Code
  extension to `tools/vscode/`, and the installer source to `tools/installer/`.
- **Issues and security:** `.github/ISSUE_TEMPLATE/` adds Bug report and
  Feature request forms plus a config linking to documentation and private
  vulnerability reporting. `SECURITY.md` explains the supported release line
  and how to report security problems through GitHub Security Advisories.
- **Tests and docs:** 648 tests, including the bilingual website, blog, social
  card, redirects, theme switch and new design checks. The Turkish guides,
  README, README.tr and `docs/website.md` are updated for v1.1.0.

### Unchanged from 1.0.0

The lexer, parser, compiler, reference VM, fast backend, standard library,
web toolkit and benchmarks are unchanged from v1.0.0. The v1.0.0 measurements
still apply: the fast backend runs every compute benchmark in 0.8x-1.1x of
CPython 3.11 and launcher startup is 0.055 s vs 0.057 s. See
`tools/benchmarks/results/v1.0.0-python.json` and `v1.0.0-vm.json`.

### Install

- **Windows:** download `BiboSetup.exe` (needs Python 3.10 or newer) or
  `bibo-0.6.0.vsix` for VS Code from the release page. The installer adds the
  `bibo` command to PATH, creates a Start Menu shortcut, adds the VS Code
  extension when VS Code is found and registers Bibo Language 1.1.0 in
  Installed apps.
- **Upgrading from 1.0.0:** run the new `BiboSetup.exe` with Install Now. Open
  a new terminal and check `bibo --version`; it should print `Bibo 1.1.0`.
- **From source:** `python -S bibo/launcher.py`, `bibo.cmd`, or the fallback
  `python -m bibo` run the CLI; `bibo test` runs all 648 tests.
- Try it: `bibo run examples/hello.bibo`, or
  `bibo serve examples/web/notes_site.bibo 8080`.

### Thank you

Thanks to everyone who tried Bibo, read the code or sent feedback. The
language is still small enough to read from top to bottom, and the new site
and blog make the project easier to follow.

**Compare:** [v1.0.0...v1.1.0](https://github.com/axdeshwid/bibo/compare/v1.0.0...v1.1.0)
