# GitHub release: v1.2.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v1.2.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.7.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v1.2.0 - security and reliability hardening

---

## Bibo 1.2.0

Bibo is a small, beginner-friendly programming language written from scratch in
Python with no dependencies. v1.2.0 is a hardening release: it adds no new
syntax, and makes the web toolkit, the Windows installer, the test pipeline and
the website safer and more predictable.

### Highlights

- **Safer web defaults:** `web.sessions` no longer ships a default secret. It
  requires a secret of at least 32 characters, adds server-side expiry
  (`max_age`), a `secure` cookie flag and `web.regenerate_session(req)` for
  session id rotation. Expired session files are rejected and cleaned up.
- **Cookie and header validation:** `web.cookie` and `web.delete_cookie`
  accept `secure`; `SameSite=None` requires it. Response header names and
  values reject invalid characters and line breaks, so headers and cookies
  cannot split a response.
- **Safer HTTP client and local server:** `web.fetch` accepts only `http://`
  and `https://`, rejects redirects to other schemes and limits response size
  (1 MB by default). The local server returns a generic
  `500 - Internal server error` page, logs the detail and adds basic security
  headers. `web.serve` supports optional `host` and `threaded` arguments.
- **SQLite and templates:** explicit transactions (`begin`, `commit`,
  `rollback`, `transaction`), row limits, busy timeouts, a per-handle lock and
  BLOB values returned as raw bytes. Template include cycles are detected and
  the template cache is bounded.
- **Manifest-based Windows installer:** install refuses foreign non-empty
  folders, writes a file manifest, upgrades with rollback and removes files
  from the old manifest. Uninstall removes only Bibo files and keeps user
  files. Folders from pre-manifest 1.1.x installs are recognised and upgraded
  in place without deleting unknown files. The executable now has `Bibo Setup` version metadata, a DPI-aware
  manifest, the Bibo shortcut icon and asynchronous CLI pipe reads.
  `tools/sign_installer.py` adds optional Authenticode signing when a
  certificate is supplied; releases without a certificate are unsigned.
- **Testing and CI:** 14 new hardening tests (662 total), `quality_check.py`,
  an installer smoke test, coverage on Ubuntu 3.13, Windows 3.10/3.13/3.14,
  macOS, SHA-pinned actions, a test-gated website workflow, CodeQL and
  Dependabot.
- **VS Code extension 0.7.0:** Marketplace metadata and icon, plus a Code
  Runner entry that uses the resolved launcher path instead of assuming
  `bibo` is on PATH. 14 Node.js checks.
- **Website and docs:** the blog index, posts, RSS feeds, sitemap and JSON-LD
  are generated from one `blog_posts()` list; canonical URLs, default social
  cards, keyboard-accessible theme menu and reduced-motion support. README is
  shorter and points to the new language guide, architecture, contributing,
  conduct, grammar and getting-started/testing docs, in English and Turkish.

### Upgrading from 1.1.0

- `web.sessions(app, folder, secret)` callers must use a secret of at least 32
  characters. Existing session files are invalidated because they now carry
  an expiry; users sign in again.
- The default 500 response body is now `500 - Internal server error`. Use
  `web.on_error(app, 500, handler)` if you want a custom page; `req["error"]`
  still contains the internal message for that handler.
- `web.fetch` rejects non-HTTP(S) URLs and raises when a response is larger
  than `max_bytes` (pass a bigger limit if you need one).
- `sqlite.query` returns BLOB columns as bytes (Bibo type `"unknown"`) rather
  than UTF-8 text.
- The Windows installer now refuses a custom folder that already contains
  files not installed by Bibo. Choose an empty folder or remove the old
  installation first.

### Checksums and assets

`BiboSetup.exe` and `bibo-0.7.0.vsix` are built by
`python tools/build_installer.py`. SHA-256 hashes are printed by
`python tools/release_check.py --installer`.
