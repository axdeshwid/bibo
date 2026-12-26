# Bibo vs Python: ease comparison

This page shows the same tasks written in Bibo and in Python, with runnable
files in [`docs/comparisons/`](.). The goal is not to claim Bibo is better at
everything. It is to show the places where Bibo lets a beginner write less
code and get clearer feedback, and the places where Python is the better
tool.

## 1. A small web app: HTML page, JSON greeting, JSON echo

Files:

- Bibo: [`bibo/hello_web.bibo`](bibo/hello_web.bibo), 36 lines total, 22 code lines.
- Python standard library: [`python/hello_web.py`](python/hello_web.py), 63 lines total, 52 code lines.

Run both from the project root:

```bash
bibo serve docs/comparisons/bibo/hello_web.bibo 8000
python docs/comparisons/python/hello_web.py 8001
```

Then try:

```text
http://127.0.0.1:8000/?name=Ada
http://127.0.0.1:8000/api/greet?name=Ada
POST http://127.0.0.1:8000/api/echo  with JSON {"text": "hi"}
```

### Bibo version

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Hello", body))
}

fn greet(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

fn echo(req) {
    return web.json({"you_sent": web.input(req, "text", "")}, 201)
}

app = web.app({
    "GET /": home,
    "GET /api/greet": greet,
    "POST /api/echo": echo
})

port = 8000
if len(args) > 0 {
    port = num(args[0])
}
web.serve(app, port)
```

### Python standard library version

The Python file implements the same endpoints with `http.server`,
`urllib.parse`, `json` and `html`. That is the honest comparison when no
third-party packages are allowed. A framework such as Flask can make the
Python version shorter, but it requires installing a dependency first.

```python
#!/usr/bin/env python3
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def send(self, status, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query, keep_blank_values=True).items()}
        name = query.get("name", "world")
        if url.path == "/":
            body = f"<h1>Hello, {html.escape(name)}!</h1>"
            page = (
                "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                f"<title>Hello</title></head><body>{body}</body></html>"
            )
            self.send(200, page)
        elif url.path == "/api/greet":
            self.send(200, json.dumps({"message": f"Hello, {name}!"}), "application/json; charset=utf-8")
        elif url.path == "/api/echo":
            self.send(405, "405 - GET is not allowed for /api/echo", "text/plain; charset=utf-8")
        else:
            self.send(404, f"404 - Page not found: {url.path}", "text/plain; charset=utf-8")

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/api/echo":
            self.send(404, f"404 - Page not found: {url.path}", "text/plain; charset=utf-8")
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {}
        value = data.get("text", "") if isinstance(data, dict) else ""
        self.send(201, json.dumps({"you_sent": value}), "application/json; charset=utf-8")


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
print(f"Python web server: http://127.0.0.1:{port}", flush=True)
HTTPServer(("127.0.0.1", port), Handler).serve_forever()
```

### Why the Bibo version is shorter

- **Routes are data.** `web.app({...})` is a Bibo map whose keys are
  `"METHOD /path"` and whose values are ordinary functions. No class, no
  decorator, no registration boilerplate.
- **One input helper.** `web.input(req, "name", "world")` looks in route
  parameters, the query string, form data and JSON data, in that order. The
  Python version has to parse query strings, forms and JSON separately.
- **Responses are helpers.** `web.json(value, status)` builds the status,
  `Content-Type` header and JSON body together.
- **Templates escape by default.** `web.render("<h1>{{ name }}</h1>", ...)`
  HTML-escapes every inserted value, so `<script>` becomes `&lt;script&gt;`
  without remembering `html.escape` at every use.
- **The server is one call.** `web.serve(app, 8000)` replaces the handler
  class, server object and `serve_forever()` call.

The Bibo version also accepts form data through `web.input`, while the
Python comparison file only parses JSON for `/api/echo`. So Bibo is doing
slightly more with fewer lines.

## 2. Plain-language error messages

The same mistake in both languages: calling `greet()` without its argument.

Bibo:

```text
RuntimeError: Function 'greet' expects 1 argument, but got 0. (hello.bibo, line 4, column 7)
  4 | print(greet())
    |       ^
```

Python 3.11:

```text
Traceback (most recent call last):
  File "hello.py", line 3, in <module>
    print(greet())
          ~~~~~^^
TypeError: greet() missing 1 required positional argument: 'name'
```

Both are useful. Python's traceback gives experts a lot of context; Bibo's
message is shorter, starts with what went wrong in plain English and points
at the exact character. Bibo also suggests close names for typos such as
`Did you mean 'total'?` and prints `called from line 5, in run` lines when an
error passes through several functions.

## 3. Small conveniences

| Task | Bibo | Python |
|---|---|---|
| Print text plus a number | `print("Age: " + 18)` | `print("Age: " + str(18))` |
| Repeat text | `"ab" * 3` | `"ab" * 3` |
| Safe map default | `maps.get(user, "city", "unknown")` | `user.get("city", "unknown")` |
| Exact division | `math.idiv(7, 2)` | `7 // 2` |
| Built-in local web server | `web.serve(app, 8000)` | `HTTPServer(...).serve_forever()` |
| HTML template escaping | `web.render(template, values)` | `html.escape` or a template engine |

Bibo's implicit text joining is a convenience for beginners, but it can hide
a mistake when a number was not supposed to become text. Python's explicit
`str(...)` is noisier but clearer in large programs. Bibo's `//` comment
syntax also means `7 // 2` is a comment, not division; that is why Bibo uses
`math.idiv(7, 2)`.

## 4. Honest limits

- **Speed:** through the v1.0 launcher Bibo's fast backend runs the benchmark
  programs in 0.8x to 1.1x of CPython's time, and launcher startup is 0.055 s
  against 0.057 s; CPython is still often faster on other programs. See
  [`../comparisons.md`](../comparisons.md).
- **Ecosystem:** Python has thousands of libraries; Bibo has ten standard
  library modules.
- **Language size:** Python has classes, generators, decorators, type hints,
  async, packages and much more. Bibo deliberately keeps the language small
  so it can be read and learned from start to finish.
- **Web server:** Bibo's `web` module is a local development server built on
  Python's `http.server`. For production websites, use a real web framework
  and a production server.

## 5. Run the comparisons yourself

```bash
bibo test v08 -v
bibo test v07 -v
python tools/benchmarks/run_benchmarks.py
```

The web tests check that both engines handle the same requests and responses,
that the real HTTP server works, that the guestbook example saves and escapes
messages, and that the Python comparison app answers the same JSON request.
