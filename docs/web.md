# Web apps with Bibo

Bibo v0.10.0 has a full, beginner-friendly web toolkit in its standard library,
built with only Bibo and Python's standard library. No packages need to be
installed. It includes:

- route maps, URL parameters, wildcard routes, route groups and static files
- safe HTML templates with loops, conditions, filters, includes and template
  inheritance
- HTML, text, JSON and redirect responses
- cookies, signed server-side sessions and flash messages
- `before` / `after` middleware and custom error pages
- file uploads (`multipart/form-data`)
- a small SQLite module for real database-backed apps
- a local HTTP server and an HTTP client
- `web.json_parse`, `web.escape` and `web.today` helpers
- `web.handle` for trying requests without opening a port

The flagship example is [`examples/web/notes_site.bibo`](../examples/web/notes_site.bibo):
a complete notebook with templates, static CSS/JS, SQLite storage, sessions,
flash messages, search, a JSON API and a custom 404 page. Run it from the
project root:

```bash
bibo serve examples/web/notes_site.bibo 8080
```

Then open `http://127.0.0.1:8080/`.

## Quick start

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn hello(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /api/hello": hello
})

web.serve(app, 8080)
```

Bibo's web style has no classes and no decorators. Routes are a plain Bibo
map, handlers are ordinary functions, and templates escape values by default.

## Routes and apps

`web.app(routes)` creates an app. Keys in `routes` are `"METHOD /path"` and
values are handler functions. A route pattern can contain:

- `{name}`: one path segment, URL-decoded into `req["params"]["name"]`
- `{path...}` at the end: captures the rest of the path, including slashes

```bibo
app = web.app({
    "GET /": home,
    "GET /users/{name}": user_page,
    "GET /files/{path...}": file_page,
    "POST /api/echo": echo
})
```

Helpers:

| Function | What it does |
|---|---|
| `web.app(routes)` | Create an app from a map of routes |
| `web.route(app, method, path, handler)` | Add one route |
| `web.mount(app, prefix, routes)` | Add a map of routes under a URL prefix |
| `web.static(app, prefix, folder)` | Serve files from `folder` under `prefix` safely |
| `web.serve(app, port)` | Start the local server on `127.0.0.1` (default port 8000) |
| `web.handle(app, method, path, body, headers)` | Handle one request without a port |

`web.serve(app)` uses port 8000 by default. If port 8000 is busy, pass another
one such as 8080.

### Static files

```bibo
web.static(app, "/static", "public")
```

Serves `public/style.css` at `/static/style.css`, `public/logo.png` at
`/static/logo.png`, and `public/index.html` at both `/static` and
`/static/`. It sets the content type, sends binary files as bytes, blocks
`..` path traversal, and returns 404 for missing files. A custom 404 handler
still applies.

## Requests

Every handler receives a request map:

| Key | Type | Meaning |
|---|---|---|
| `"method"` | string | `"GET"`, `"POST"`, ... |
| `"path"` | string | Decoded URL path |
| `"url"` | string | Original path and query string |
| `"query"` | map | Query string values |
| `"params"` | map | Values from `{name}` route segments |
| `"headers"` | map | Request headers, names in lowercase |
| `"cookies"` | map | Parsed cookies (URL-decoded values) |
| `"body"` | string | Raw body text |
| `"form"` | map | Parsed URL-encoded or multipart form fields |
| `"json"` | value or null | Parsed JSON body, or null |
| `"files"` | map | Uploaded files, keyed by form field name |
| `"client"` | string | Client IP address (`"local"` for `web.handle`) |
| `"host"` | string | Host header |
| `"scheme"` | string | `"http"` for the local server |
| `"session"` | map | Session data when `web.sessions(app)` is enabled |
| `"error"` | string | Error message in custom error handlers |

`web.input(req, key, default)` checks route parameters, query string, form
data and JSON objects, in that order:

```bibo
name = web.input(req, "name", "guest")
```

### Uploads

Multipart forms are parsed into `req["files"]`. Each upload map has
`"filename"`, `"content_type"`, `"size"` and `"data"` (raw bytes).

```bibo
fn upload(req) {
    file = web.upload(req, "file")
    if file == null {
        return web.text("Choose a file.", 400)
    }
    text = web.upload_text(file)              # UTF-8 text
    bytes_written = web.save_upload(file, "uploads/" + file["filename"])
    return web.json({"saved": bytes_written, "text": text})
}
```

## Responses

Handlers can return plain text (treated as a 200 HTML response) or use:

| Helper | Result |
|---|---|
| `web.html(body, status = 200)` | HTML response |
| `web.text(body, status = 200)` | Plain-text response |
| `web.json(value, status = 200)` | JSON response |
| `web.redirect(url, status = 302)` | Redirect with a `Location` header |

A response map has `"status"`, `"headers"`, `"body"` and `"set_cookies"`:

```bibo
fn api(req) {
    response = web.json({"ok": true}, 201)
    response["headers"]["X-Bibo"] = "yes"
    return response
}
```

### Cookies

`web.cookie(response, name, value, max_age, path, http_only, same_site)`
adds a `Set-Cookie` header. `web.delete_cookie(response, name)` expires it.

```bibo
fn login(req) {
    response = web.json({"ok": true})
    return web.cookie(response, "theme", "dark", 3600)
}
```

Cookie values are URL-quoted automatically and URL-decoded again in
`req["cookies"]`.

### JSON, escaping and dates

- `web.json_parse(source)` reads JSON text into Bibo maps, lists, strings,
  numbers, booleans and null. Broken JSON gives an error with the line and
  column. The project website uses it to read `benchmarks/results/*.json`.
- `web.escape(value)` HTML-escapes a value for HTML built by hand in Bibo
  code. `web.render` already escapes template output, so this is only for
  markup you join together yourself.
- `web.today()` returns today's local date as `YYYY-MM-DD`.

## Templates

`web.render(template, values)` renders an inline template string.
`web.render_file(name, values)` loads a template from the folder set with
`web.set_templates(folder)`. Inline templates can still include files from
that folder.

```bibo
web.set_templates("templates")
html = web.render_file("home.html", {"title": "Hello", "items": [1, 2, 3]})
```

Template syntax:

```html
{# a comment #}
{% extends "base.html" %}

{% block title %}Home{% endblock %}

{% block content %}
<h1>{{ title | trim }}</h1>
{% if items %}
    <ul>
    {% for item in items %}
        <li>{{ loop.index }}: {{ item }}</li>
    {% endfor %}
    </ul>
{% else %}
    <p>No items.</p>
{% endif %}
<p>{{ missing | default("fallback") }}</p>
<div>{{ trusted_html | raw }}</div>
{% endblock %}
```

Supported features:

- `{{ value }}`: output, HTML-escaped by default. Dots read map keys
  (`user.name`), and `user["name"]` also works. Missing values give a clear
  error, unless a `default` filter is used.
- Filters: `raw` / `safe`, `escape`, `upper`, `lower`, `title`, `trim`,
  `length` / `len`, `default(value)`, `join(separator)`, `replace(old, new)`.
- `{% if expr %}`, `{% elif expr %}`, `{% else %}`, `{% endif %}` with
  comparisons, `and`, `or`, `not`, literals and math.
- `{% for item in items %}` over lists, strings, map keys and sets. The
  special `loop` map has `index`, `index0`, `first`, `last` and `length`.
- `{% for key, value in data %}` over a map (or a list of two-item pairs).
- `{% include "partial.html" %}` and `{% block name %}...{% endblock %}` with
  `{% extends "base.html" %}` inheritance. Child blocks override parent
  blocks. Includes and parents must stay inside the templates folder.
- `{# comment #}` comments.

Expressions are evaluated by a small safe evaluator: they can read values,
use literals (including set literals such as `{1, 2}`), comparisons,
boolean logic, basic arithmetic, bitwise operators and set operations
(`|`, `&`, `-`, `^`), but cannot call functions or run arbitrary Python.
Set values can be looped over in order and printed with `{{ items }}`.

`web.page(title, body)` is a simple complete-page wrapper for small pages
without a template file.

## Sessions and flash messages

```bibo
web.sessions(app, folder = "sessions", secret = "bibo-dev-secret", cookie_name = "bibo_session")
```

Sessions are stored as JSON files in `folder`. The browser receives a signed
session id cookie (`HttpOnly`, `SameSite=Lax`) and cannot read or change the
session data without the secret. `req["session"]` is a normal Bibo map loaded
before `before` hooks and saved after `after` hooks. An empty session removes
the cookie.

```bibo
fn login(req) {
    req["session"]["user"] = web.input(req, "name", "guest")
    web.flash(req, "Welcome!")
    return web.redirect("/profile")
}

fn profile(req) {
    messages = web.flashes(req)      # returns and clears flash messages
    return web.json({"user": req["session"]["user"], "messages": messages})
}
```

Before deploying a real site, change the default secret and keep the session
folder private. For production, use a production framework and server.

## Middleware and custom errors

```bibo
fn require_login(req) {
    if req["path"] == "/private" and "user" not in req["session"] {
        return web.text("Forbidden", 403)
    }
    return null
}

fn security_headers(req, response) {
    response["headers"]["X-Content-Type-Options"] = "nosniff"
    return response
}

fn custom_404(req) {
    return web.html(web.render_file("404.html", {"path": req["path"]}), 404)
}

web.before(app, require_login)       # return a response to stop early, or null
web.after(app, security_headers)     # return a changed response, or null
web.on_error(app, 404, custom_404)   # custom pages for any status
web.log_requests(app, true)          # print METHOD path -> status
```

For a custom 500 handler, `req["error"]` contains the error message. Errors
inside handlers are caught and turned into a 500 response instead of stopping
the server.

## Trying requests without a server

`web.handle(app, method, path, body = "", headers = {})` runs the full
dispatch pipeline in the current process, including routes, static files,
middleware, sessions, cookies and error handlers:

```bibo
import web

app = web.app({"GET /hello": home})
response = web.handle(app, "GET", "/hello?name=Ada")
print(response["status"], response["body"])

first = web.handle(app, "GET", "/login?name=Ada")
cookie = first["set_cookies"][0]
second = web.handle(app, "GET", "/profile", "", {"Cookie": cookie})
print(second["body"])
```

This is how the test suite checks both engines without opening sockets.

## HTTP client

```bibo
import web

response = web.get("https://example.com/")
print(response["status"])

response = web.post(
    "http://127.0.0.1:8080/api/notes",
    '{"title": "Hello", "body": "From Bibo"}',
    {"Content-Type": "application/json"}
)
print(response["status"], response["json"])
```

`web.fetch(url, method = "GET", body = "", headers = {})` returns a map with
`"status"`, `"headers"`, `"body"` and `"json"`. Connection errors become
friendly Bibo errors. It follows redirects and does not manage cookies or
streaming responses.

## SQLite database module

The `sqlite` standard library module wraps Python's built-in `sqlite3`.
Always pass user values with `?` placeholders:

```bibo
import sqlite

db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, body TEXT)")
sqlite.execute(db, "INSERT INTO notes (title, body) VALUES (?, ?)", ["Hello", "World"])
print(sqlite.last_id(db))                  # 1
rows = sqlite.query(db, "SELECT id, title FROM notes ORDER BY id")
print(rows)                                # [{"id": 1, "title": "Hello"}]
sqlite.close(db)
```

| Function | What it does |
|---|---|
| `sqlite.open(path)` | Open or create a database file; `":memory:"` is temporary |
| `sqlite.execute(db, sql, params = [])` | Run INSERT, UPDATE, DELETE, CREATE TABLE, ... |
| `sqlite.query(db, sql, params = [])` | Run SELECT and return a list of row maps |
| `sqlite.last_id(db)` | Row id from the latest INSERT |
| `sqlite.close(db)` | Close the connection |

SQL errors become Bibo errors with the SQLite message, so `try` / `catch`
works.

## The notes example

`examples/web/notes_site.bibo` shows how the pieces fit together:

- `examples/web/notes_templates/`: `base.html`, `index.html`, `note.html`,
  `form.html`, `404.html` with inheritance, includes, loops, conditions,
  filters and automatic escaping
- `examples/web/notes_static/`: `style.css` and `app.js` served by
  `web.static`
- SQLite table `notes`, seeded with two welcome notes on first run
- routes for list, search, create, view, edit, delete
- flash messages for "Note saved", "Note updated", "Note deleted"
- a JSON API at `GET /api/notes` and `POST /api/notes`
- security headers from an `after` hook and a custom 404 template

Run with custom database and session paths if you do not want files in the
project root:

```bash
bibo serve examples/web/notes_site.bibo 8080 notes.db notes_sessions
```

## The project website

The project website at https://axdeshwid.github.io/bibo/ is built by Bibo
itself: `website/site.bibo` is a Bibo program that reads the repository,
fills the templates in `website/templates/` with `web.render_file`, parses
the benchmark JSON with `web.json_parse` and writes the static site to
`_site/`. `.github/workflows/pages.yml` runs it and deploys the result. The
site shows every web release with a browser preview and its source code,
including the v0.8.0 first web module and the v0.9.0 Bibo Notes website, plus
the changelog timeline and the speed and ease comparisons. See
[`docs/website.md`](website.md) for what the site shows and how future web
releases are added.

## Limitations

- The server is single-threaded and meant for learning, local tools and
  prototypes. It is not a production web server: no HTTPS, no WSGI/ASGI, no
  reverse proxy support and no process manager.
- No user accounts, password hashing, CSRF helpers, rate limiting or admin
  panel. Sessions are a building block; security is the app author's job.
- Templates are deliberately small: no custom filters, no macros, no
  `super` in blocks, no async and no arbitrary Python calls.
- Uploads are read into memory and limited only by available memory; there
  is no file size limit or virus scanning.
- SQLite is the only database module. There is no ORM or migration system.
- For a public production site, use a mature framework and server.

## How it is built

- `bibo/lib/web.bibo`: apps, routes, static registration, middleware,
  sessions wiring, flash messages, responses, dispatch and error handling.
- `bibo/lib/sqlite.bibo`: the Bibo-facing database API.
- `bibo/webtemplate.py`: the safe template parser and renderer.
- `bibo/websupport.py`: HTTP parsing, multipart uploads, JSON, cookies,
  signed sessions, static files, the local server and HTTP client.
- `bibo/sqlitemodule.py`: SQLite helpers.
- All parts run on both engines (the fast Python backend and the reference
  VM), and `tests/test_v08.py` plus `tests/test_v09.py` check them.
- `website/site.bibo` and the templates in `website/templates/` build the
  static GitHub Pages site; they are written in Bibo and use
  `web.render_file`, `web.json_parse` and the `files` module.

See [`COMPARISONS.md`](../COMPARISONS.md) for speed and ease comparisons with
Python.
