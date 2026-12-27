# Release post for v1.1.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v1.1.0 is here: Bibo Blog, a new website design and installer updates

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. Today Bibo reaches **v1.1.0**.

The language runtime is the same stable 1.0 runtime; this release is about the
website, the Windows installer, the VS Code extension and the project files.

What is new in 1.1:

- **Bibo Blog:** release posts now live in their own blog section at
  https://axdeshwid.github.io/bibo/blog/. The first post, Announcing Bibo
  1.0.0, is at https://axdeshwid.github.io/bibo/blog/2026/12/26/Bibo-1.0.0/
  with English and Turkish versions and a large social card.
- **New website design:** the site uses Bibo's teal and mint palette,
  self-hosted Space Grotesk and Manrope fonts, rounded cards, pill navigation,
  a compact sticky header and a dark teal footer. A Light/Dark/System theme
  switch is shared across the main site and the blog.
- **Installer updates:** `BiboSetup.exe` has the Python-style wizard with
  Install Now and Customize installation, the real Bibo `[B]` logo in the
  header and a Bibo icon for the executable. It registers **Bibo Language
  1.1.0** in Windows Installed apps, so searching for `bibo` finds it.
- **VS Code extension 0.6.0:** `.bibo` files now get the Bibo `[B]` file icon
  in the Explorer. Syntax highlighting, the Run button, the REPL command and
  Code Runner support are still included.
- **Project files:** the repository root is cleaner (`bibo/`, `docs/`,
  `examples/`, `tests/`, `tools/`), the website is bilingual, and
  `.github/ISSUE_TEMPLATE/` plus `SECURITY.md` make bug reports, feature
  requests and private security reports easier.
- **Tests:** 648 tests, including the website, blog, social card, redirects,
  theme switch and new design checks.

The benchmark numbers are still the v1.0.0 results: through the launcher the
fast backend runs the compute benchmarks in 0.8x to 1.1x of CPython 3.11 and
launcher startup is 0.055 s vs 0.057 s.

### Get it

- Windows installer: `BiboSetup.exe` (needs Python 3.10 or newer) and the
  `bibo-0.6.0.vsix` VS Code extension from the release page.
- Upgrading from 1.0.0: run the new installer with Install Now and check
  `bibo --version` in a new terminal; it prints `Bibo 1.1.0`.
- From source: `python -S bibo/launcher.py run examples/hello.bibo`, or the
  fallback `python -m bibo`.
- Run everything: `bibo test` runs all 648 tests; the website and blog are
  rebuilt with `bibo run docs/website/site.bibo build _site`.

Full notes: https://github.com/axdeshwid/bibo/releases/tag/v1.1.0

Thank you to everyone who followed along, tried the language, read the code
or pointed out mistakes.
