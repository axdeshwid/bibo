# GitHub posting kit

Drafts for repository settings, releases and posts. The repository's About
description and topics come from `repo-about.md`. Everything else here is a
draft: read it and rewrite anything that does not sound like you before
posting.

Turkish guides and the Turkish announcement are in [`docs/tr/`](../tr/).

| File | What it is for |
|---|---|
| `repo-about.md` | Repository "About" description and topics |
| `release-v2.12.2.md` | [CSV, paths and the standard library](release-v2.12.2.md) · [Türkçe](release-v2.12.2-tr.md) |
| `release-v2.12.1.md` | [Startup and loop performance](release-v2.12.1.md) · [Türkçe](release-v2.12.1-tr.md) |
| `release-v2.12.0.md` | [Release notes](release-v2.12.0.md) · [Türkçe](release-v2.12.0-tr.md) · BiboSetup.exe, VSIX 0.8.1, wheel, source and SHA-256 on GitHub Releases |
| `release-v2.11.0.md` | Dual-engine profiling, memory, SQLite and IDE. Turkish edition in `release-v2.11.0-tr.md`. |
| `release-v2.10.0.md` | Bibo IDE, offline docs, REPL and runtime updates. Turkish edition in `release-v2.10.0-tr.md`. |
| `release-v2.9.0.md` | Release notes for v2.9.0 (also upload `dist/BiboSetup.exe`, `dist/bibo-0.8.0.vsix`, `dist/bibo_lang-2.9.0-py3-none-any.whl` and `dist/bibo_lang-2.9.0.tar.gz` as assets; Turkish edition: `release-v2.9.0-tr.md`) |
| `release-v2.2.0.md` | Release notes for v2.2.0 (also upload `dist/BiboSetup.exe`, `dist/bibo-0.8.0.vsix`, `dist/bibo_lang-2.2.0-py3-none-any.whl` and `dist/bibo_lang-2.2.0.tar.gz` as assets) |
| `release-v2.1.0.md` | Release notes for v2.1.0 (also upload `dist/BiboSetup.exe` and `dist/bibo-0.8.0.vsix` as assets) |
| `release-v2.0.0.md` | Release notes for v2.0.0 (also upload `dist/BiboSetup.exe` and `dist/bibo-0.7.0.vsix` as assets) |
| `release-v1.1.0.md` | Release notes for v1.1.0 |
| `release-v1.0.0.md` | Release notes for v1.0.0 |
| `release-v0.12.0.md` | Release notes for v0.12.0 |
| `release-v0.11.0.md` | Release notes for v0.11.0 |
| `release-v0.10.0.md` | Release notes for v0.10.0 |
| `release-v0.9.0.md` | Release notes for v0.9.0 |
| `release-v0.8.0.md` | Release notes for v0.8.0 |
| `release-v0.7.0.md` | Release notes for v0.7.0 |
| `release-v0.6.0.md` | Release notes for v0.6.0 |
| `release-v0.5.2.md` | Release notes for v0.5.2 |
| `release-v0.5.1.md` | Release notes for v0.5.1 |
| `release-v0.5.0.md` | Release notes for v0.5.0 |
| `release-v0.4.0.md` | Release notes for v0.4.0 |
| `release-v0.3.0.md` | Release notes for v0.3.0 |
| `release-v0.2.0.md` | Release notes for v0.2.0 |
| `release-v0.1.0.md` | Release notes for v0.1.0 |
| `announcement.md` | Release post for v1.1.0 (English; Turkish in `docs/tr/announcement.md`); the v2.2.0, v2.1.0 and v2.0.0 announcements are the blog posts at `blog/2026/12/27/Bibo-2.2.0/`, `blog/2026/12/27/Bibo-2.1.0/` and `blog/2026/12/27/Bibo-2.0.0/` |

## Order of operations

1. The repository and Discussions are already set up. The About description
   and topics live in `repo-about.md`; paste them into the repository's
   "About" panel whenever the version or features there change.
2. For a new release: commit and tag locally, then push with
   `git push -u origin main --follow-tags`.
3. Releases -> "Draft a new release": choose the tag, paste the title and the
   notes from the matching `release-vX.Y.Z.md` file and publish. Starting with
   v0.5.0, attach `dist/BiboSetup.exe` to the release. Releases that include
   the VS Code extension also attach `dist/bibo-<extension version>.vsix`.
   Both files are built by `python tools/build_installer.py`.
4. For an announcement: Discussions -> New discussion -> Announcements, then
   paste `announcement.md` (English) or `docs/tr/announcement.md` (Turkish).
5. Before posting anything, go through the checklist in
   [`docs/tr/github-posting.md`](../tr/github-posting.md) (Turkish writing
   guide).
