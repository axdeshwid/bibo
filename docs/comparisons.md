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

## 1. Speed · v2.12.1

Windows x64, Python 3.11.6, 2 January 2027. Three checkouts ran identical scripts in fresh processes. The six possible orders ran three times each after two warm-ups. All outputs checked. Medians in milliseconds include startup.

| Program | 2.11.0 (ms) | 2.12.0 (ms) | 2.12.1 (ms) | Δ / 2.12.0 |
|---|---:|---:|---:|---:|
| fib(25) | 94.530 | 95.300 | 90.115 | -5.44% |
| loop 200000 | 83.662 | 86.374 | 73.163 | -15.30% |
| loop local 200000 | 90.112 | 93.213 | 79.008 | -15.24% |
| for range 200000 | 70.749 | 72.368 | 68.225 | -5.72% |
| closures 100000 | 88.921 | 89.374 | 81.558 | -8.75% |
| string build 4000 | 61.204 | 65.777 | 61.288 | -6.83% |
| map ops 50000 | 111.652 | 116.955 | 116.561 | -0.34% |
| startup | 57.697 | 60.492 | 56.475 | -6.64% |

All eight medians fell against 2.12.0. Compared with 2.11.0, map operations took 4.40% longer and string building took 0.14% longer. Small differences can reflect process variability. The independent five-run series below, in seconds with one warm-up, showed mixed results including slower global loops (+6.7%), closures (+18.0%) and VM loops (+15.7% and +4.3%).

A [12-run alternating VM check](https://github.com/axdeshwid/bibo/blob/v2.12.1/tools/benchmarks/results/v2.12.1-vm-paired.json) after two warm-ups showed shorter startup (112.07 to 60.94 ms) and shorter loops (928.87 to 865.44 ms and 933.61 to 895.37 ms).

| Program | 2.12.0 Python | 2.12.1 Python | 2.12.0 VM | 2.12.1 VM | CPython |
|---|---:|---:|---:|---:|---:|
| fib(25) | 0.100 | 0.097 | 0.471 | 0.387 | 0.077 |
| loop 200000 | 0.079 | 0.085 | 0.975 | 1.127 | 0.102 |
| loop local 200000 | 0.078 | 0.069 | 1.083 | 1.130 | 0.077 |
| for range 200000 | 0.071 | 0.068 | 0.754 | 0.643 | 0.080 |
| closures 100000 | 0.085 | 0.100 | 0.477 | 0.411 | 0.103 |
| string build 4000 | 0.063 | 0.061 | 0.151 | 0.076 | 0.064 |
| map ops 50000 | 0.115 | 0.107 | 1.063 | 0.977 | 0.116 |
| startup | 0.063 | 0.061 | 0.141 | 0.067 | 0.064 |
| startup (python -m) | 0.102 | 0.097 | 0.202 | 0.098 | 0.068 |

Library operations in the Python engine, one warm-up and seven measured runs. No network for local dispatch. GUI and matrix times rose by 7.1% and 1.8% in this series.

| Operation | 2.12.0 (ms) | 2.12.1 (ms) |
|---|---:|---:|
| `gui.listbox` · 2,000 items | 32.878 | 35.215 |
| `game.mat4_multiply` · 500 products | 8.953 | 9.113 |
| `web.handle` · 100 calls, 20 routes | 14.790 | 8.857 |
| `text.split` · 4,000 separators | 0.344 | 0.186 |

[Raw measurements](https://github.com/axdeshwid/bibo/tree/v2.12.1/tools/benchmarks/results) · [Test report](https://axdeshwid.github.io/bibo/comparisons.html#launch)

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
