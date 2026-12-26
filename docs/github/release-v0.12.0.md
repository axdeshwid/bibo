# GitHub release: v0.12.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.12.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.5.0.vsix` as release assets (both are
built with `python tools/build_installer.py`). Run
`python tools/release_check.py --tests --installer` first.

**Title:** Bibo v0.12.0 - body limits, CSRF protection, for-else, password helpers and files.is_file

---

## What's new

v0.12.0 hardens the Bibo web toolkit without adding a framework. Request
bodies and uploads can be capped, session forms get CSRF protection, templates
gain a `for-else` branch for empty loops, and two password helpers join the
`web` module. Every helper works the same on the fast Python backend and the
reference VM, with the same errors and responses.

### Added

- **Request body limits:** `web.max_body_size(app, bytes)` limits request
  bodies and uploads (default 2 MB; `0` or `null` turns the limit off). The
  local server checks `Content-Length` and answers `413 Payload too large`
  without reading the body; `web.handle` follows the same rule for in-process
  tests. Use `web.on_error(app, 413, handler)` to customize the page, and
  remember that multipart uploads count against the same limit.
- **CSRF helpers:** `web.csrf_token(req)` returns a random token stored in
  the session; `web.csrf_field(req)` returns a ready
  `<input type="hidden" name="_csrf" ...>` field; `web.check_csrf(req)` checks
  a form field, a JSON body's `_csrf` or the `X-CSRF-Token` header with a
  constant-time comparison. They require `web.sessions(app)` and give a
  friendly error without it. Bibo Notes now includes the hidden field in its
  forms, protects every form POST and renders a small 403 page when the token
  is missing or wrong.
- **Password helpers:** `web.password_hash(password, iterations = 200000)`
  hashes with PBKDF2-HMAC-SHA256 and a random salt (`pbkdf2_sha256$...`), and
  `web.verify_password(password, stored)` checks a password in constant time.
  They are building blocks for your own login table, not a user account
  system.
- **Template `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}`
  renders the `else` branch only when the loop was empty. Lists, strings, map
  keys, sets and two-variable pair loops all work, and existing `{% if %}`
  wrappers keep working.
- **Files helpers:** `files.is_file(path)` and `files.is_dir(path)` tell files
  and folders apart.
- **VS Code extension 0.5.0:** highlights the new web and files helper names
  alongside the v0.11.0 syntax.
- **Tests and showcase:** `tests/test_v12.py` adds 14 tests on both engines,
  including live server 413 checks, CSRF tokens in forms, JSON and headers,
  for-else, password hashing, 100 random language-pack expressions and 40
  random finally flows. The suite now has 643 tests and `bibo test v12 -v`
  runs the new group. The website gets a v0.12.0 `web-hardening` showcase
  entry with a self-contained preview and the real notes, web and files
  sources.

### Changed

- The standard library `web` module adds `max_body_size`, `csrf_token`,
  `csrf_field`, `check_csrf`, `password_hash` and `verify_password`; `files`
  adds `is_file` and `is_dir`.
- Bibo Notes forms send the CSRF token and write handlers return a 403 page
  for missing or wrong tokens. The end-to-end test now follows that flow.
- README, README.tr, the web guides, docs/website.md and the comparison pages
  document the new helpers.
- Version bumped to 0.12.0; the VS Code extension is 0.5.0
  (`bibo-0.5.0.vsix`).

### Install

- **Windows:** download `BiboSetup.exe` (needs Python 3.10 or newer) or
  `bibo-0.5.0.vsix` from the release page. The installer includes the website
  sources, examples, docs and benchmarks.
- **From source:** `bibo run`, `bibo serve` and `bibo test` work from the
  project root; `python -m bibo` remains the fallback without installing.
- Try the notes example with `bibo serve examples/web/notes_site.bibo 8080`,
  or run `bibo test v12 -v` from the project folder.
