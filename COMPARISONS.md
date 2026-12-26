# Bibo vs Python: speed and ease at a glance

This page is the quickest place to see how Bibo compares with Python. It has
two parts: measured speed and everyday ease. For raw numbers and how to run
the benchmarks yourself, see [`benchmarks/README.md`](benchmarks/README.md).
For full side-by-side code and runnable programs, see
[`comparisons/ease.md`](comparisons/ease.md) and the
[`comparisons/`](comparisons/) folder.

Bibo is not trying to replace Python. Python is faster, has a huge ecosystem
and is better for large programs. Bibo is a small language built from scratch
for learning, small scripts and readable web apps. The comparisons below are
honest about both sides.

## 1. Speed comparison

The same programs are run in fresh processes, in Bibo and in CPython 3.11.6,
on Windows. Process startup is included. Times are best wall-clock seconds;
the Bibo engine is unchanged since v0.7.0.

| Benchmark | Bibo v0.6.0 VM | Bibo v0.9.0 fast | CPython 3.11 | Fast vs CPython | Faster than v0.6.0 by |
|---|---:|---:|---:|---:|---:|
| Recursive `fib(25)` (242,785 calls) | 1.644 s | **0.217 s** | 0.078 s | 2.8x slower | **7.6x** |
| `while` loop, 200,000 iterations | 1.092 s | **0.189 s** | 0.090 s | 2.1x slower | **5.8x** |
| `while` loop in a function (locals) | 1.391 s | **0.171 s** | 0.077 s | 2.2x slower | **8.1x** |
| `for` over `range(200000)` | 1.244 s | **0.139 s** | 0.080 s | 1.7x slower | **8.9x** |
| 100,000 closure calls | 3.831 s | **0.340 s** | 0.081 s | 4.2x slower | **11.3x** |
| Building an 8,000-character string | 0.243 s | **0.118 s** | 0.060 s | 2.0x slower | **2.1x** |
| Map fill and lookup, 50,000 keys | 1.886 s | **0.305 s** | 0.104 s | 2.9x slower | **6.2x** |
| Empty program (startup) | 0.187 s | **0.106 s** | 0.062 s | 1.7x slower | **1.8x** |

What changed in v0.7.0:

- The default fast backend compiles the Bibo AST to Python source and lets
  CPython run it, with guarded integer fast paths and direct calls to Bibo
  functions.
- The reference VM (`bibo --vm`) got compare-and-jump fusion, inlined integer
  paths and no frame allocation for leaf functions.
- Startup dropped from 0.187 s to 0.106 s through lazy imports and avoiding
  heavy modules such as `dataclasses` on the startup path.

Reproduce it:

```bash
python benchmarks/run_benchmarks.py
python benchmarks/run_benchmarks.py --backend vm --repeats 5
```

Raw results, medians and MAD are in
[`benchmarks/results/`](benchmarks/results/): `v0.6.0.json`,
`v0.7.0-python.json` and `v0.7.0-vm.json`.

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
[`comparisons/bibo/hello_web.bibo`](comparisons/bibo/hello_web.bibo) and
[`comparisons/python/hello_web.py`](comparisons/python/hello_web.py).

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
  Bibo has six standard library modules plus the new `web` module.
- **Speed:** Bibo is about 1.7 to 4.2 times slower than CPython on the
  benchmarks above, and CPython itself is not the fastest Python runtime.
- **Big programs:** classes, type hints, packaging, async and mature debuggers
  make Python better for large codebases. Bibo is for small programs and
  learning.
- **Third-party web frameworks:** Flask, FastAPI and Django are far more
  capable than Bibo's built-in `web` module. Bibo's server is a small local
  development server, not a production web server.

## Detailed pages

- [`comparisons/ease.md`](comparisons/ease.md): full side-by-side code and
  explanation.
- [`comparisons/README.md`](comparisons/README.md): runnable comparison apps.
- [`benchmarks/README.md`](benchmarks/README.md): benchmark programs, tables
  and methodology.
- Turkish overview: [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md).
