# GitHub posting kit

Drafts for repository settings, releases and posts. Everything here is a
draft: read it and rewrite anything that does not sound like you before
posting.

Turkish guides and the Turkish announcement are in [`docs/tr/`](../tr/).

| File | What it is for |
|---|---|
| `repo-about.md` | Repository "About" description and topics |
| `release-v0.5.1.md` | Release notes for v0.5.1 (also upload `dist/BiboSetup.exe` and `dist/bibo-0.1.0.vsix` as assets) |
| `release-v0.5.0.md` | Release notes for v0.5.0 |
| `release-v0.4.0.md` | Release notes for v0.4.0 |
| `release-v0.3.0.md` | Release notes for v0.3.0 |
| `release-v0.2.0.md` | Release notes for v0.2.0 |
| `release-v0.1.0.md` | Release notes for v0.1.0 |
| `announcement.md` | First announcement post (English) |

## Order of operations

1. The repository, description, topics and Discussions are already set up.
2. For a new release: commit and tag locally, then push with
   `git push -u origin main --follow-tags`.
3. Releases -> "Draft a new release": choose the tag, paste the title and the
   notes from the matching `release-vX.Y.Z.md` file and publish. Starting with
   v0.5.0, also attach `dist/BiboSetup.exe` (built with
   `python tools/build_installer.py`) to the release before publishing. For
   v0.5.1, attach `dist/bibo-0.1.0.vsix` as well (the same build script
   produces it).
4. For an announcement: Discussions -> New discussion -> Announcements, then
   paste `announcement.md` (English) or `docs/tr/announcement.md` (Turkish).
5. Before posting anything, go through the checklist in
   [`docs/tr/github-posting.md`](../tr/github-posting.md) (Turkish writing
   guide).
