# Bibo vs Python: speed and ease at a glance

This page is the quickest place to see how Bibo compares with Python. It has
two parts: measured speed and everyday ease. For raw numbers and how to run
the benchmarks yourself, see [`tools/benchmarks/README.md`](../tools/benchmarks/README.md).
For full side-by-side code and runnable programs, see
[`docs/comparisons/ease.md`](comparisons/ease.md) and the
[`docs/comparisons/`](comparisons/) folder.

Bibo is not trying to replace Python. Python has a huge ecosystem and is often
faster on other programs, and is better for large programs. Bibo is a small language built from scratch
for learning, small scripts and readable web apps. The comparisons below are
honest about both sides.

## 1. Speed · v2.12.0

Windows x64, Python 3.11.6, 1 January 2027. Medians in seconds from five fresh processes after one warm-up per case, including startup. Both versions ran on the same machine. All eight launcher medians increased by 0.5–10.7%. Small differences can reflect load and startup noise. The separate module invocation improved. [Alternating versions](https://github.com/axdeshwid/bibo/blob/v2.12.0/tools/benchmarks/results/v2.12.0-paired.json) for 12 runs per case after two warm-ups gave a smaller 0.8–5.3% increase.

| Program | 2.11.0 Python | 2.12.0 VM | 2.12.0 Python | CPython |
|---|---:|---:|---:|---:|
| fib(25) | 0.091 | 0.436 | 0.101 | 0.082 |
| loop 200000 | 0.081 | 1.029 | 0.088 | 0.106 |
| loop local 200000 | 0.080 | 0.973 | 0.088 | 0.080 |
| for range 200000 | 0.071 | 0.708 | 0.074 | 0.088 |
| closures 100000 | 0.089 | 0.461 | 0.089 | 0.082 |
| string build 4000 | 0.063 | 0.131 | 0.064 | 0.061 |
| map ops 50000 | 0.110 | 1.013 | 0.115 | 0.111 |
| startup | 0.062 | 0.114 | 0.067 | 0.062 |
| startup (python -m) | 0.116 | 0.138 | 0.101 | 0.060 |

Library calls in the Python backend, median milliseconds across seven runs after one warm-up. Outputs verified. Local dispatch excludes network time.

| Workload | 2.11.0 (ms) | 2.12.0 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 47.333 | 25.107 |
| `game.mat4_multiply` · 500 products | 27.029 | 9.777 |
| `web.handle` · 100 requests, 20 routes | 343.168 | 10.843 |
| `text.split` · 4,000 separators | 73.759 | 0.222 |

[Raw samples](https://github.com/axdeshwid/bibo/tree/v2.12.0/tools/benchmarks/results) · [HTTP latency and memory](https://axdeshwid.github.io/bibo/comparisons.html#libraries)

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

Bibo is not easier at everything. Python has classes, a huge library
ecosystem, better tooling and is faster in absolute terms. Use Python when
you need those. Use Bibo when you want a small, readable language whose whole
implementation you can study and whose web tools are built in.

## Where Python is still better

- **Libraries and ecosystem:** Python has packages for almost everything.
  Bibo has ten standard library modules.
- **Speed:** on the v1.0 benchmarks through the launcher, Bibo's fast backend
  runs in 0.8 to 1.1 times CPython's time, but CPython is still often faster
  on other programs and has optimized runtime implementations.
- **Big programs:** classes, type hints, packaging, async and mature debuggers
  make Python better for large codebases. Bibo is for small programs and
  learning.
- **Third-party web frameworks:** Flask, FastAPI and Django are far more
  capable than Bibo's built-in `web` module. Bibo's server is a small local
  development server, not a production web server.

## Detailed pages

- [`docs/comparisons/ease.md`](comparisons/ease.md): full side-by-side code and
  explanation.
- [`docs/comparisons/README.md`](comparisons/README.md): runnable comparison apps.
- [`tools/benchmarks/README.md`](../tools/benchmarks/README.md): benchmark programs, tables
  and methodology.
- Turkish overview: [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md).
