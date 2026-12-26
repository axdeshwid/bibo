# GitHub release: v0.8.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.8.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.3.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.8.0 - web apps in Bibo, with a route map and safe templates

---

## What's new

v0.8.0 brings web programming to Bibo. The standard library now has a `web`
module for small local websites and JSON APIs, built with only Bibo and
Python's standard library. There is nothing to install.

Bibo's web code has its own style: routes are a plain Bibo map, handlers are
ordinary functions, and there are no classes or decorators. Templates escape
values by default.

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn greet(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /greet": greet
})

web.serve(app, 8000)
```

### Added

- Built-in `web` module:
  - `web.app(routes)` creates an app from a map like
    `{"GET /users/{name}": user_page, "POST /add": add}`.
  - `web.route` adds routes later.
  - `web.input(req, key, default)` reads route parameters, query strings,
    form bodies and JSON bodies in one call.
  - `web.render(template, values)` replaces `{{ key }}` with HTML-escaped
    values; `web.page(title, body)` wraps a complete HTML page.
  - `web.html`, `web.text`, `web.json`, `web.redirect` build responses.
  - `web.handle(app, method, path, body, headers)` handles one request inside
    the program, without opening a port.
  - `web.serve(app, port)` starts a local HTTP server on `127.0.0.1`
    (port 8000 by default).
  - `web.get`, `web.post` and `web.fetch` make outbound HTTP requests.
- Request map with `method`, `path`, `query`, `params`, `headers`, `body`,
  `form` and `json`. Unknown paths return 404, wrong methods return 405 and
  handler errors become a 500 response instead of stopping the server.
- Web examples: `examples/web/hello_site.bibo` (HTML plus JSON API) and
  `examples/web/guestbook.bibo` (saves messages to a file and escapes them).
- Documentation: `docs/web.md` (English) and `docs/tr/web.md` (Turkish), plus
  a Web apps section in README.md and README.tr.md.
- Comparison hub to make Bibo vs Python easy to see on GitHub:
  - `docs/comparisons.md`: speed and ease tables near the root of the repository.
  - `docs/comparisons/ease.md`: the same small web app in Bibo and Python
    side by side, with real error output and honest limits.
  - Runnable pair: `docs/comparisons/bibo/hello_web.bibo` (36 lines, 22 code lines)
    and `docs/comparisons/python/hello_web.py` (63 lines, 52 code lines).
  - `docs/tr/karsilastirma.md`: Turkish comparison overview.
- `tests/test_v08.py`: 17 new tests for routing, input, escaping, JSON,
  forms, headers, 404/405/500, both engines, real HTTP servers, the
  guestbook, client fetch and the Python comparison app. The suite now has
  563 tests.

### Performance

The engines are unchanged from v0.7.0, so the speed numbers are the same.
They are included in `docs/comparisons.md`:

| Benchmark | Bibo v0.6.0 VM | Bibo v0.8.0 fast | CPython 3.11 |
|---|---:|---:|---:|
| `fib(25)` recursive | 1.644 s | 0.217 s | 0.078 s |
| `while` loop, 200,000 iterations | 1.092 s | 0.189 s | 0.090 s |
| 100,000 closure calls | 3.831 s | 0.340 s | 0.081 s |
| Map fill and lookup, 50,000 keys | 1.886 s | 0.305 s | 0.104 s |
| Empty program (startup) | 0.187 s | 0.106 s | 0.062 s |

Fast times include process startup. Raw results, medians and MAD are in
`tools/benchmarks/results/`. Bibo's fast backend is about 1.7 to 4.2 times slower
than CPython on these benchmarks.

### Ease summary

| Task | Bibo | Python standard library |
|---|---|---|
| Route table | One map: `"GET /api/greet": greet` | Handler subclass with `do_GET` / `do_POST` |
| Query, form and JSON input | `web.input(req, "name", "guest")` | Parse each source separately |
| Safe HTML template | `web.render("<h1>{{ name }}</h1>", {"name": name})` | Call `html.escape` for every value |
| JSON response | `web.json(value, 201)` | `json.dumps`, headers, length |
| Local server | `web.serve(app, 8000)` | Create `HTTPServer`, handler class, `serve_forever()` |
| Code size of the example app | 36 lines total, 22 code lines | 63 lines total, 52 code lines |

Python is still faster, has a much larger ecosystem and is better for large
programs. Bibo is for learning, small scripts and readable web apps whose
whole implementation you can study. The `web` server is a local development
server, not a production web server.

### Upgrading

Run the new `BiboSetup.exe` and install over the existing folder. All
programs from v0.7.0 keep working. The REPL still uses the reference VM; web
apps work with both the default fast backend and `--vm`.

**Compare:** [v0.7.0...v0.8.0](https://github.com/axdeshwid/bibo/compare/v0.7.0...v0.8.0)
