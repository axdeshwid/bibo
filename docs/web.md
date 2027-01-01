# Web apps with Bibo

Bibo v1.0.0 has a full, beginner-friendly web toolkit in its standard library,
built with only Bibo and Python's standard library. No packages need to be
installed. It includes:

- route maps, URL parameters, wildcard routes, route groups and static files
- safe HTML templates with loops (including a `for-else` branch for empty loops),
  conditions, filters, includes and template inheritance
- HTML, text, JSON and redirect responses
- cookies, signed server-side sessions and flash messages
- request body limits with `413` responses and CSRF helpers for session forms
- password hashing and checking helpers (PBKDF2-HMAC-SHA256, random salt)
- `before` / `after` middleware and custom error pages
- file uploads (`multipart/form-data`)
- a small SQLite module for real database-backed apps
- a local HTTP server and an HTTP client
- `web.json_parse`, `web.escape` and `web.today` helpers
- `web.handle` for trying requests without opening a port

The flagship example is [`examples/web/notes_site.bibo`](../examples/web/notes_site.bibo):
a complete notebook with templates, static CSS/JS, SQLite storage, sessions,
CSRF-protected forms, a 1 MB body limit, flash messages, search, a JSON API
and custom 404 and 403 pages. Run it from the
project root:

```bash
bibo serve examples/web/notes_site.bibo 8080
```

Then open `http://127.0.0.1:8080/`.

## Route inspection in 2.12.0

Run `bibo run examples/libraries/routes.bibo`. `web.resolve(app, "GET", "/items/42")` exposes the matched parameters without middleware or handler execution. `web.handle` dispatches the request. A missing path gives 404. A method mismatch gives 405 with an `Allow` header. HEAD falls back to GET. Return `web.no_content()` for an empty 204. `web.query_string({"q": "tea & coffee"})` returns `q=tea+%26+coffee`. A list produces repeated keys.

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
Uploads are part of the request body, so `web.max_body_size` (below) limits
them too; a larger request gets `413` before it is parsed.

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

`web.cookie(response, name, value, max_age, path, http_only, same_site, secure)`
adds a `Set-Cookie` header. `web.delete_cookie(response, name, path, secure)`
expires it. Set `secure = true` when the site is served over HTTPS;
`SameSite="None"` is rejected unless `secure = true`. Response header names and
values cannot contain line breaks, and the server adds `X-Content-Type-Options:
nosniff` and `Referrer-Policy: same-origin` when the app does not set them.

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
  column. The `json` module (`json.parse`, `json.stringify`) is the general
  way to read and write JSON; `web.json_parse` keeps working and the project
  website now uses `json.parse` to read `tools/benchmarks/results/*.json`.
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
- `{% for item in items %}...{% else %}...{% endfor %}`: the `else` branch
  renders only when the loop had nothing to show (an empty list, string,
  set or map). `{% empty %}` is not a tag; `else` must come before `endfor`.
- `{% include "partial.html" %}` and `{% block name %}...{% endblock %}` with
  `{% extends "base.html" %}` inheritance. Child blocks override parent
  blocks. Includes and parents must stay inside the templates folder.
- `{# comment #}` comments.

Expressions are evaluated by a small safe evaluator: they can read values,
use literals (including set literals such as `{1, 2}`), comparisons,
boolean logic, basic arithmetic, bitwise operators and set operations
(`|`, `&`, `-`, `^`), but cannot call functions or run arbitrary Python.
Set values can be looped over in order and printed with `{{ items }}`.

An empty list can be handled without wrapping the loop in `{% if %}`:

```html
{% for item in items %}
    <li>{{ item }}</li>
{% else %}
    <li>No items.</li>
{% endfor %}
```

`web.page(title, body)` is a simple complete-page wrapper for small pages
without a template file.

## Sessions and flash messages

```bibo
web.sessions(app, folder = "sessions", secret = null, cookie_name = "bibo_session", secure = false, max_age = 604800)
```

There is no default secret. `secret` is required and must be at least 32
characters; `web.random_secret()` makes a random URL-safe one. `max_age` is the
session lifetime in seconds (60 to 31536000, seven days by default) and is
stored both in the cookie and in the session file. Set `secure = true` when
the site is served over HTTPS. Sessions are stored as JSON files in `folder`;
the browser receives a signed session id cookie (`HttpOnly`, `SameSite=Lax`,
plus `Secure` when enabled) and cannot read or change the session data without
the secret. Expired session files are rejected and removed, and old files are
cleaned up whenever a session is saved.

`req["session"]` is a normal Bibo map loaded before `before` hooks and saved
after `after` hooks. An empty session removes the cookie and deletes its file.
Call `web.regenerate_session(req)` after login or a permission change to get a
new session id and delete the old file.

```bibo
fn login(req) {
    req["session"]["user"] = web.input(req, "name", "guest")
    web.regenerate_session(req)
    web.flash(req, "Welcome!")
    return web.redirect("/profile")
}

fn profile(req) {
    messages = web.flashes(req)      # returns and clears flash messages
    return web.json({"user": req["session"]["user"], "messages": messages})
}
```

Keep the session folder private and the secret out of source control. The
notes example reads the secret from its fourth command-line argument and makes
a random one when it is omitted. For a public deployment, serve over HTTPS with
production mode (`tls_cert` and `tls_key`) or a reverse proxy (`behind_proxy`),
and keep the session secret out of source control.

## Body limits

```bibo
web.max_body_size(app, 100000)   # bytes; the default is 2 MB (2097152)
web.max_body_size(app, 0)        # no limit (null also turns it off)
```

`web.max_body_size(app, bytes)` limits the size of every request body and
upload. In `web.serve`, a request whose `Content-Length` is larger than the
limit is answered with `413 Payload too large` without reading the body. In
`web.handle`, a body longer than the limit gets the same 413 response, so
tests see the same behaviour. The limit counts UTF-8 bytes and includes
multipart upload bodies, so uploads are covered by the same setting. A custom
page works like any other error:

```bibo
fn too_large(req) {
    return web.html("<h1>That upload is too big.</h1>", 413)
}
web.on_error(app, 413, too_large)
```

## CSRF protection

Forms that change data should prove they came from your own page. With
sessions enabled, `web.csrf_token(req)` keeps a random token in
`req["session"]["_csrf"]` and returns it:

- `web.csrf_field(req)` returns `<input type="hidden" name="_csrf" value="...">`,
  ready to put inside a form with `{{ csrf_field | raw }}`.
- `web.check_csrf(req)` compares the token from a form field `_csrf`, a JSON
  body's `_csrf` or the `X-CSRF-Token` header with the session token in
  constant time. It returns `true` or `false`.

```bibo
fn create_note(req) {
    if not web.check_csrf(req) {
        return web.html(web.render_file("403.html", {}), 403)
    }
    ...
}
```

All three helpers need `web.sessions(app)`; without it they give a clear
error. A missing session token or a wrong token makes `check_csrf` return
`false`, and the example turns that into a 403 page. The same token works for
JSON clients that send `{"_csrf": "...", ...}` or an `X-CSRF-Token` header.

## Passwords

```bibo
stored = web.password_hash(password)              # 200000 iterations by default
if web.verify_password(password, stored) {
    print("welcome back")
}
```

`web.password_hash(password, iterations = 200000)` hashes a password with
PBKDF2-HMAC-SHA256 and a random 16-byte salt. The result is text that starts
with `pbkdf2_sha256$` and includes the iteration count and salt, so
`web.verify_password(password, stored)` can check it later with a
constant-time comparison. Bad stored values return `false` instead of raising
an error. Use at least 1000 iterations (tests can pass `1000` to stay fast).
These helpers store and check one password; user accounts, login pages and
rate limiting stay in your app.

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
the server. Without a custom 500 handler the client only receives
`500 - Internal server error`; the local server writes the real message to its
output log. `web.serve(app, port, host, threaded)` binds to `127.0.0.1` by
default; `host = "0.0.0.0"` and `threaded = true` are available for local
testing, but handler calls are still serialized and the server is plain HTTP.
Passing an options map as the fifth argument selects the production server
described below.

## Production mode

`web.serve(app, port = 8000, host = "127.0.0.1", threaded = false, options = {})`
keeps the small learning server when `options` is empty. Any option switches to
the production server in `bibo/webserver.py`:

| Option | Default | Meaning |
|---|---|---|
| `parallel` | `false` | `true` runs handler calls concurrently in threads (implies a threaded server). |
| `workers` | `1` | Number of worker processes from 1 to 64. Values above 1 start the supervising master mode. |
| `keep_alive` | `true` | Serve HTTP/1.1 persistent connections with `Content-Length`. |
| `tls_cert`, `tls_key` | none | PEM certificate and key paths; both together enable HTTPS. |
| `request_timeout` | `15` | Seconds before a slow client is dropped. |
| `behind_proxy` | `false` | Trust the first `X-Forwarded-For` value and `X-Forwarded-Proto` (`http` or `https`) from a reverse proxy. |
| `access_log` | `true` | Write `ACCESS METHOD path status bytes ms client` lines to the server output. |
| `graceful_timeout` | `15` | Seconds to let active requests finish after SIGINT, SIGTERM or SIGBREAK. |

```bibo
import web

app = web.app({"GET /": home, "GET /health": health})
web.serve(app, 8443, "0.0.0.0", false, {
    "parallel": true,
    "tls_cert": "cert.pem",
    "tls_key": "key.pem",
    "behind_proxy": false,
    "request_timeout": 20,
    "graceful_timeout": 15
})
```

- With `parallel: true`, handlers can run at the same time on threads of one
  process. Keep shared state in SQLite or signed session files, or guard it
  yourself; there is no shared-nothing worker pool yet.
- Only enable `behind_proxy` when a trusted reverse proxy sits in front of Bibo;
  otherwise clients can spoof `X-Forwarded-For` and `X-Forwarded-Proto`.
- A graceful shutdown stops accepting connections, lets active requests finish
  within `graceful_timeout`, and sends `Connection: close` on responses that
  finish during the drain.
- **Workers:** `workers: 2` or more starts a supervising master process. The
  master binds one listening socket, re-runs the current Bibo script in each
  worker process (sharing the socket through `socket.share` on Windows and an
  inherited descriptor on POSIX), restarts a worker that exits unexpectedly and
  forwards SIGINT, SIGTERM or SIGBREAK to every worker for a graceful drain.
  Workers can share SQLite files and signed session folders; in-memory globals
  are per worker. Use `parallel: true` inside each worker when threaded
  concurrency is also wanted.
- **Benchmark:** `python tools/bench_web.py --workers 4 --requests 1000
  --concurrency 20` starts a temporary app, sends keep-alive requests and
  reports throughput, latency percentiles and errors; `--quick --json` is a
  short machine-readable run.

### WSGI adapter

`web.wsgi(app)` returns a Python WSGI callable handle for the app. Pass it to a
WSGI server through the `py` module:

```bibo
import web
import py

app = web.app({"GET /hello": hello})
application = web.wsgi(app)
wsgiref = py.load("wsgiref.simple_server")
server = py.call(wsgiref, "make_server", ["127.0.0.1", 8080, application])
py.call(server, "serve_forever", [])
```

The callable builds a Bibo request from the WSGI environ, dispatches it and
returns the response with `Content-Length` and the same security headers as the
built-in server. Calls are serialized with a lock inside one process; use
several worker processes or an external WSGI server for parallelism. Waitress
can be used with `py.call(py.load("waitress"), "serve", [application], {...})`
when it is installed. Gunicorn and uWSGI load applications by import string, so
they need a small Python launcher module that imports or creates the Bibo
application; use the built-in `workers` option when a separate Python launcher
is not wanted.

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

`web.fetch(url, method = "GET", body = "", headers = {}, max_bytes = 1048576)`
returns a map with `"status"`, `"headers"`, `"body"` and `"json"`. Only
`http://` and `https://` URLs are accepted; redirects to other schemes are
rejected and responses larger than `max_bytes` (1 MB by default) give a Bibo
error. `web.get` and `web.post` accept the same `max_bytes` option. Connection
errors become friendly Bibo errors. It does not manage cookies or stream
responses. The client can reach any address the host can reach, so never pass
untrusted URLs to it from a server open to other users (SSRF): use an allowlist
for user-supplied URLs.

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
| `sqlite.open(path, timeout = 5.0)` | Open or create a database file; `":memory:"` is temporary; `timeout` is the lock wait in seconds (0 to 120) |
| `sqlite.execute(db, sql, params = [])` | Run INSERT, UPDATE, DELETE, CREATE TABLE, ...; commits on its own outside an explicit transaction |
| `sqlite.query(db, sql, params = [], limit = 0)` | Run SELECT and return a list of row maps; `limit > 0` returns at most that many rows |
| `sqlite.begin(db)` | Start an explicit transaction with `BEGIN IMMEDIATE` |
| `sqlite.commit(db)` | Save the changes since `begin` |
| `sqlite.rollback(db)` | Undo the changes since `begin` |
| `sqlite.transaction(db, callback)` | Call `callback()`, commit on return, roll back and re-raise when it fails |
| `sqlite.busy_timeout(db, milliseconds)` | Wait up to 0 to 600000 ms for another connection to release a lock |
| `sqlite.last_id(db)` | Row id from the latest INSERT |
| `sqlite.close(db)` | Close the connection |

SQL errors become Bibo errors with the SQLite message, so `try` / `catch`
works. `BLOB` values are returned as raw byte values (Bibo type `"unknown"`)
instead of being decoded as UTF-8, so binary data survives a round trip. Each
database handle has a lock, so sharing one handle between threads inside a
process is safe; use `timeout` or `busy_timeout` when several processes write
to the same file.

```bibo
fn rename_note() {
    sqlite.execute(db, "UPDATE notes SET title = ? WHERE id = ?", ["New", 1])
    return "ok"
}
sqlite.transaction(db, rename_note)
```

## The notes example

`examples/web/notes_site.bibo` shows how the pieces fit together:

- `examples/web/notes_templates/`: `base.html`, `index.html`, `note.html`,
  `form.html`, `404.html`, `403.html` with inheritance, includes, loops,
  `for-else`, conditions, filters and automatic escaping
- `examples/web/notes_static/`: `style.css` and `app.js` served by
  `web.static`
- SQLite table `notes`, seeded with two welcome notes on first run
- routes for list, search, create, view, edit, delete
- flash messages for "Note saved", "Note updated", "Note deleted"
- a JSON API at `GET /api/notes` and `POST /api/notes`
- CSRF-protected form POSTs with a hidden `_csrf` field and a 403 page for
  missing or wrong tokens
- a 1 MB request body limit with `web.max_body_size(app, 1048576)`
- security headers from an `after` hook and custom 404 and 403 templates

Run with custom database and session paths if you do not want files in the
project root:

```bash
bibo serve examples/web/notes_site.bibo 8080 notes.db notes_sessions
```

Add a fourth argument with a secret of at least 32 characters to keep sessions
across restarts. Without it, the example makes a random secret at startup, so
sessions reset when the server restarts.

## The project website

The project website at https://axdeshwid.github.io/bibo/ is built by Bibo
itself: `docs/website/site.bibo` is a Bibo program that reads the repository,
fills the templates in `docs/website/templates/` with `web.render_file`, parses
the benchmark JSON with `json.parse` and writes the static site to
`_site/`. `.github/workflows/pages.yml` runs it and deploys the result. The
site shows every web release with a browser preview and its source code,
including the v0.8.0 first web module, the v0.9.0 Bibo Notes website, the
v0.10.0 `bibo-website` entry and the v0.12.0 `web-hardening` entry, plus
the changelog timeline and the speed and ease comparisons. See
[`docs/website.md`](website.md) for what the site shows and how future web
releases are added.

## Limitations

- The default server is meant for learning, local tools and prototypes. It is
  single-threaded and its optional `threaded = true` mode still serializes
  handler calls. Production mode adds HTTPS, parallel request threads,
  multi-process workers, HTTP/1.1 keep-alive, request timeouts, proxy headers,
  access logs, graceful shutdown and a WSGI callable handle. Worker processes
  are supervised by the master (restart on crash and graceful signal
  forwarding); there is no configurable process manager beyond `workers`.
- No user account system, login pages, rate limiting or admin panel.
  `web.password_hash` / `web.verify_password` and the CSRF helpers are
  building blocks for your own app, not a full auth framework.
- Templates are deliberately small: no custom filters, no macros, no
  `super` in blocks, no async and no arbitrary Python calls.
- Uploads are read into memory. `web.max_body_size` limits request bodies
  and uploads (2 MB by default; `0` or `null` turns the limit off), but
  there is no virus scanning.
- SQLite is the only database module. There is no ORM or migration system.
- Bibo code runs with the permissions of the user running it. `files.*` can
  read, write and remove any file that user can access, so do not run
  untrusted Bibo programs without an operating-system sandbox.
- For very high-traffic public sites, put a TLS-terminating reverse proxy in
  front of production mode (with `behind_proxy: true`) or use an external WSGI
  server through the `web.wsgi` handle.

## How it is built

- `bibo/lib/web.bibo`: apps, routes, static registration, middleware,
  sessions wiring, flash messages, responses, dispatch and error handling.
- `bibo/lib/sqlite.bibo`: the Bibo-facing database API.
- `bibo/webtemplate.py`: the safe template parser and renderer.
- `bibo/websupport.py`: HTTP parsing, multipart uploads, JSON, cookies,
  signed sessions, CSRF and password helpers, static files, the local
  server and HTTP client.
- `bibo/sqlitemodule.py`: SQLite helpers.
- All parts run on both engines (the fast Python backend and the reference
  VM), and `tests/test_v08.py`, `tests/test_v09.py`, `tests/test_v12.py` and
  `tests/test_hardening.py` check them.
- `docs/website/site.bibo` and the templates in `docs/website/templates/` build the
  static GitHub Pages site; they are written in Bibo and use
  `web.render_file`, `web.json_parse` and the `files` module.

See [`docs/comparisons.md`](../docs/comparisons.md) for speed and ease comparisons with
Python.
