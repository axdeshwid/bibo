# Release post for v0.12.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.12.0: body limits, CSRF protection, for-else, password helpers and files.is_file

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.12.0, a web hardening
release.

v0.12.0 makes the little Bibo web toolkit stricter about the places small
apps usually leave open, with the same behaviour on the fast backend and the
reference VM:

- **Request body limits:** `web.max_body_size(app, bytes)` caps request
  bodies and uploads (default 2 MB; `0` or `null` turns it off). The server
  checks `Content-Length` first and answers `413 Payload too large` without
  reading the body; `web.handle` follows the same rule in tests.
- **CSRF helpers:** `web.csrf_token(req)`, `web.csrf_field(req)` and
  `web.check_csrf(req)` protect session forms. The token can come from a form
  field, a JSON body's `_csrf` or the `X-CSRF-Token` header, and comparison is
  constant-time. Bibo Notes uses them and now has a 403 error page.
- **Password helpers:** `web.password_hash(password, iterations = 200000)`
  and `web.verify_password(password, stored)` use PBKDF2-HMAC-SHA256 with a
  random salt. They are helpers for your own login table, not a complete
  account system.
- **Template `for-else`:** `{% for item in items %}...{% else %}...{% endfor %}`
  renders the `else` branch only when the loop had nothing to show.
- **Files helpers:** `files.is_file(path)` and `files.is_dir(path)`.
- **VS Code extension 0.5.0:** highlights the new helper names along with the
  v0.11.0 syntax.

A small taste:

```bibo
import web

fn save(req) {
    if not web.check_csrf(req) {
        return web.text("That form expired.", 403)
    }
    return web.text("saved: " + web.input(req, "title", ""))
}

app = web.app({"POST /save": save})
web.sessions(app, "sessions", "change-this-secret")
web.max_body_size(app, 100000)
```

And in a template:

```html
{% for note in notes %}
  <h2>{{ note.title }}</h2>
{% else %}
  <p>No notes yet.</p>
{% endfor %}
```

The v0.11.0 language pack (sets, bitwise operators, slice steps, `finally`,
`json` and `time`) and the Bibo-built website are all still here. The website
showcase gets a new v0.12.0 entry, `web-hardening`, with its own preview and
the real notes, web and files sources.

### Get it

- Windows installer: `BiboSetup.exe` (needs Python 3.10 or newer) and the
  `bibo-0.5.0.vsix` VS Code extension from the release page.
- From source: `bibo test` runs all 643 tests; `bibo test v12 -v` runs the
  new hardening group on both engines.
- Try the notebook: `bibo serve examples/web/notes_site.bibo 8080`.

Thanks for following along. Feedback, bug reports and small examples are
welcome.
