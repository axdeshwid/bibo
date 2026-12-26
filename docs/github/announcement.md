# Release post for v0.9.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.9.0: templates, sessions, SQLite and a complete notes website

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.9.0. v0.8.0 added a small
`web` module; people told me the example website was too simple, so this time
I made the web toolkit much more complete, still with no external packages.

The flagship example is a full notes website. It has a base template and
child templates, static CSS and JavaScript, a SQLite database, sessions with
flash messages, search, create/edit/delete pages, a JSON API and a custom 404
page. Run it from the project root:

```bash
python -m bibo examples/web/notes_site.bibo 8080
```

Open `http://127.0.0.1:8080/` and you get a real little app, not a hello
world page.

### What's new in the web toolkit

- **Templates** with `{% extends %}` and `{% block %}` inheritance,
  `{% include %}`, `{% if %}` / `{% elif %}` / `{% else %}` and
  `{% for %}` with `loop.index`, `first`, `last` and `length`. Values like
  `{{ name }}` are HTML-escaped by default; `{{ value | raw }}` opts out.
  Filters include `upper`, `lower`, `title`, `trim`, `length`, `join`,
  `replace` and `default`. Expressions are evaluated by a small safe
  evaluator: no function calls or arbitrary Python.
- **Static files** with `web.static(app, "/static", "public")`: correct
  content types, binary files, index.html, blocked path traversal and custom
  404 pages.
- **Cookies and sessions**: `web.sessions(app, "sessions", "secret")` stores
  JSON session files on the server and gives the browser a signed HttpOnly
  cookie. `web.flash` and `web.flashes` give one-time messages after
  redirects.
- **Middleware and errors**: `web.before`, `web.after`,
  `web.on_error(app, 404, handler)` for custom pages and
  `web.log_requests(app, true)`.
- **Uploads**: multipart forms fill `req["files"]`; `web.upload`,
  `web.upload_text` and `web.save_upload` read and save uploaded files.
- **SQLite standard library module**: `sqlite.open`, `sqlite.execute`,
  `sqlite.query`, `sqlite.last_id` and `sqlite.close`, wrapping Python's
  built-in sqlite3 with `?` parameters and Bibo-friendly errors.
- **Routing extras**: `{path...}` wildcard segments, `web.mount` for route
  groups and HEAD support for GET routes.

Bibo's web style is still different from Python frameworks: no classes and no
decorators. Routes are a plain Bibo map, handlers are ordinary functions, and
a page handler usually looks like this:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    return web.html(web.render_file("home.html", {"name": name}))
}

app = web.app({"GET /": home})
web.serve(app, 8080)
```

There are now 575 Python tests. The 12 new tests in `tests/test_v09.py`
check templates, static files, cookie parsing, signed sessions and tamper
resistance, flash messages, before/after hooks, custom 404/500 pages,
wildcard routes, route groups, uploads, SQLite and the notes website end to
end on both the fast Python backend and the reference VM.

The speed numbers are unchanged from v0.7.0: `fib(25)` takes 0.217 s in Bibo
against 0.078 s in CPython 3.11, the 200,000-iteration loop takes 0.189 s
against 0.090 s, and startup takes 0.106 s against 0.062 s. Bibo is about 1.7
to 4.2 times slower than CPython on those benchmarks, and the docs say so
clearly. The comparison hub in `COMPARISONS.md` and the top of the README
still shows both speed and ease comparisons.

The web server is still a single-threaded local development server, not a
production server. There is no HTTPS, user account system, CSRF helper or
admin panel. For a real public site, use a production framework and server.
For learning, small tools and complete little personal sites, Bibo is now a
much more capable place to build.

Try the notes site and tell me:

1. What would you build with templates, sessions and SQLite?
2. Which web feature should come next: a browser playground, an admin panel
   or more template features?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.9.0

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
