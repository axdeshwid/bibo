# Bibo vs Python: speed and ease at a glance

This page is the quickest place to see how Bibo compares with Python. It has
two parts: measured speed and everyday ease. For raw numbers and how to run
the benchmarks yourself, see [`tools/benchmarks/README.md`](../tools/benchmarks/README.md).
For full side-by-side code and runnable programs, see
[`docs/comparisons/ease.md`](comparisons/ease.md) and the
[`docs/comparisons/`](comparisons/) folder.

Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. The examples below use separate source files in each language. Results apply to these programs and the stated environment.

## 1. Speed · v2.12.2

Windows x64, Python 3.11.6, 2 January 2027. Three checkouts ran identical scripts in fresh processes. The six possible orders ran three times each after two warm-ups. All outputs checked. Medians in milliseconds include startup.

| Program | Bibo v2.12.0 (ms) | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) | Δ / 2.12.1 |
|---|---:|---:|---:|---:|
| fib(25) | 92.593 | 90.006 | 88.905 | -1.22% |
| loop 200000 | 81.785 | 69.946 | 70.247 | 0.43% |
| loop local 200000 | 83.282 | 71.617 | 71.341 | -0.39% |
| for range 200000 | 74.189 | 70.601 | 70.322 | -0.40% |
| closures 100000 | 87.221 | 84.486 | 84.884 | 0.47% |
| string build 4000 | 65.545 | 60.257 | 60.984 | 1.21% |
| map ops 50000 | 112.501 | 108.353 | 106.758 | -1.47% |
| startup | 63.387 | 60.105 | 60.222 | 0.20% |

Against 2.12.1, map operations took 1.47% less time and string building took 1.21% longer. Startup changed by +0.20%. Small differences can reflect system load. In a separate VM check we alternated versions 12 times after two warm-ups. Startup went from 62.58 to 62.56 ms, the global loop from 873.49 to 874.08 ms and the local loop from 913.11 to 927.62 ms.

Independent series in seconds, one warm-up and five runs.

| Program | Bibo v2.12.1 | Bibo v2.12.2 | Bibo VM v2.12.1 | Bibo VM v2.12.2 | Python 3.11 |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0.091 | 0.088 | 0.372 | 0.375 | 0.080 |
| loop 200000 | 0.070 | 0.068 | 0.882 | 0.874 | 0.092 |
| loop local 200000 | 0.072 | 0.071 | 0.931 | 0.902 | 0.077 |
| for range 200000 | 0.070 | 0.073 | 0.641 | 0.674 | 0.077 |
| closures 100000 | 0.083 | 0.082 | 0.401 | 0.401 | 0.080 |
| string build 4000 | 0.059 | 0.060 | 0.088 | 0.085 | 0.061 |
| map ops 50000 | 0.109 | 0.107 | 0.951 | 0.985 | 0.106 |
| startup | 0.059 | 0.057 | 0.062 | 0.063 | 0.064 |
| startup (python -m) | 0.104 | 0.104 | 0.102 | 0.097 | 0.060 |

Default engine, one warm-up and seven measured runs. Local dispatch excludes networking. On this machine text.words fell from 15.102 to 0.599 ms. Two operations took longer than in 2.12.1, text.split (+29.6%) and game.mat4_multiply (+8.3%). These results apply to the workloads below.

| Operation | Bibo v2.12.1 (ms) | Bibo v2.12.2 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 25.194 | 25.149 |
| `game.mat4_multiply` · 500 products | 7.507 | 8.133 |
| `web.handle` · 100 calls, 20 routes | 9.714 | 9.036 |
| `text.split` · 4,000 separators | 0.205 | 0.266 |
| `text.trim` · 23,889 characters + 5 spaces | 94.302 | 0.035 |
| `text.words` · 3,000 words | 15.102 | 0.599 |
| `lists.reverse` · 10,000 items | 5.505 | 0.059 |
| `maps.merge` · 2 × 3,000 keys | 2.363 | 0.240 |

[Raw measurements](https://github.com/axdeshwid/bibo/tree/v2.12.2/tools/benchmarks/results) · [Test report](https://axdeshwid.github.io/bibo/comparisons.html#libraries)

## 2. Ease comparison

The same small web app (HTML page, JSON greeting, JSON echo) in Bibo and in
Python's standard library:

| What | Bibo | Python standard library |
|---|---|---|
| Route table | One map: `"GET /api/greet": greet` | `BaseHTTPRequestHandler` subclass with `do_GET` / `do_POST` |
| URL parameters | `"/users/{name}"`, then `req["params"]["name"]` | Split the path and match segments yourself |
| Query, form and JSON input | `web.input(req, "name", "guest")` | `parse_qs`, form parsing and `json.loads` separately |
| Safe HTML values | `web.render("<h1>{{ name }}</h1>", {"name": name})` escapes by default | `html.escape(name)` must be remembered for every value |
| JSON response | `return web.json({"ok": true})` | `json.dumps(...)`, headers and length yourself |
| Local server | `web.serve(app, 8000)` | Create `HTTPServer`, handler class, `serve_forever()` |
| Dependencies | None; `web` is in the standard library | Standard library works; Flask/FastAPI need `pip install` |
| Code size of the example | **36 lines total, 22 code lines** | **63 lines total, 52 code lines** |

See the runnable pair:
[`docs/comparisons/bibo/hello_web.bibo`](comparisons/bibo/hello_web.bibo) and
[`docs/comparisons/python/hello_web.py`](comparisons/python/hello_web.py).

Bibo's web code is deliberately different from Python frameworks: handlers
are ordinary Bibo functions, routes are a plain map, there are no classes or
decorators, and templates escape values by default. That makes a first web
page short and readable for a beginner.

Since v0.8.0 the built-in `web` toolkit grew into a complete small framework:
templates with inheritance, loops and filters, static files, cookies, signed
sessions and flash messages, `before` / `after` middleware, custom error
pages, multipart uploads, route groups, wildcard routes and logging. v0.9.0
also adds a `sqlite` standard library module and a full example website in
`examples/web/notes_site.bibo`, still with no external packages.

Other everyday conveniences:

| Task | Bibo | Python |
|---|---|---|
| Join text and a number | `"Age: " + 18` | `"Age: " + str(18)` |
| Exact whole-number division | `math.idiv(7, 2)` | `7 // 2` |
| Friendly unknown-name hint | `Did you mean 'total'?` with line, column and `^` | Good traceback; hints vary by version |
| Safe template by default | `web.render` escapes every `{{ value }}` | Use `html.escape` or a template engine |

## Choosing a language

Bibo ships with a web toolkit, templates and SQLite. The [web guide](web.md) covers local development, worker processes and WSGI. Python offers a larger ecosystem of third-party frameworks, asynchronous libraries and type checkers. Compare the tools and workloads your project needs.

## Detailed pages

- [`docs/comparisons/ease.md`](comparisons/ease.md): full side-by-side code and
  explanation.
- [`docs/comparisons/README.md`](comparisons/README.md): runnable comparison apps.
- [`tools/benchmarks/README.md`](../tools/benchmarks/README.md): benchmark programs, tables
  and methodology.
- Turkish overview: [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md).
