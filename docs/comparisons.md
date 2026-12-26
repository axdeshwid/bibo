# Bibo vs Python: speed and ease at a glance

This page is the quickest place to see how Bibo compares with Python. It has
two parts: measured speed and everyday ease. For raw numbers and how to run
the benchmarks yourself, see [`tools/benchmarks/README.md`](tools/benchmarks/README.md).
For full side-by-side code and runnable programs, see
[`docs/comparisons/ease.md`](docs/comparisons/ease.md) and the
[`docs/comparisons/`](docs/comparisons/) folder.

Bibo is not trying to replace Python. Python has a huge ecosystem and is often
faster on other programs, and is better for large programs. Bibo is a small language built from scratch
for learning, small scripts and readable web apps. The comparisons below are
honest about both sides.

## 1. Speed comparison

The same programs are run in fresh processes, in Bibo and in CPython 3.11.6,
on Windows. Process startup is included. Times are best wall-clock seconds;
the numbers below are v1.0.0 measurements. Fast-backend rows use the `bibo`
launcher (`python -S bibo/launcher.py`, the same entry point as `bibo.cmd`);
CPython runs the matching `.py` file directly. The `python -m bibo` startup
row is kept for reference and shows the extra cost of Python's `runpy`.

| Benchmark | Bibo v0.6.0 VM | Bibo v1.0 fast | CPython 3.11 | Fast time vs CPython | Faster than v0.6.0 by |
|---|---:|---:|---:|---:|---:|
| Recursive `fib(25)` (242,785 calls) | 1.644 s | **0.086 s** | 0.077 s | 1.1x slower | **19.1x** |
| `while` loop, 200,000 iterations | 1.092 s | **0.074 s** | 0.088 s | 0.8x (faster) | **14.8x** |
| `while` loop in a function (locals) | 1.391 s | **0.075 s** | 0.074 s | 1.0x (about equal) | **18.5x** |
| `for` over `range(200000)` | 1.244 s | **0.065 s** | 0.076 s | 0.9x (faster) | **19.1x** |
| 100,000 closure calls | 3.831 s | **0.081 s** | 0.080 s | 1.0x (about equal) | **47.3x** |
| Building an 8,000-character string | 0.243 s | **0.058 s** | 0.058 s | 1.0x (about equal) | **4.2x** |
| Map fill and lookup, 50,000 keys | 1.886 s | **0.103 s** | 0.102 s | 1.0x (about equal) | **18.3x** |
| Empty program (startup, launcher) | 0.187 s | **0.055 s** | 0.057 s | 1.0x (about equal) | **3.4x** |
| Empty program (startup, `python -m bibo`, reference) | 0.187 s | **0.094 s** | 0.057 s | 1.6x slower | **2.0x** |

What changed since v0.7.0:

- v0.7.0 added the default fast backend (AST compiled to Python source),
  compare-and-jump fusion and inlined integer paths in the VM, and lighter
  startup.
- v0.10.0 added typed locals, pure-integer twins for recursive and loop
  functions, typed lists and maps with inline lookup/store paths, direct
  calls to Bibo functions and a faster launcher path (`-S`). That brought the
  gap from 1.9x-3.6x down to 1.3x-1.7x.
- v1.0 adds a fast launcher (`bibo/launcher.py`, `python -S`, no `runpy`),
  shares one depth check across self-calls in the same statement, and lets
  top-level calls to a leaf function returned by a known factory skip the
  generic call boilerplate.
- Through the launcher the fast backend runs these programs in 0.8x to 1.1x
  of CPython 3.11's time (target 1.5x), and launcher startup is 0.055 s vs
  0.057 s (target 1.3x). The `python -m bibo` fallback stays at 0.094 s (1.6x)
  for startup because Python's `runpy` loads extra modules first; it is kept
  as a reference row, not hidden.

Reproduce it:

```bash
python tools/benchmarks/run_benchmarks.py --repeats 9 --warmups 2 --json tools/benchmarks/results/v1.0.0-python.json
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1 --json tools/benchmarks/results/v1.0.0-vm.json
```

Raw results, medians and MAD are in
[`tools/benchmarks/results/`](tools/benchmarks/results/): `v0.6.0.json`,
`v0.10.0-baseline-python.json`, `v0.10.0-baseline-vm.json`,
`v0.10.0-python.json`, `v0.10.0-vm.json`, `v1.0.0-python.json` and
`v1.0.0-vm.json`. The earlier v0.7.0 files are kept for history.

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
[`docs/comparisons/bibo/hello_web.bibo`](docs/comparisons/bibo/hello_web.bibo) and
[`docs/comparisons/python/hello_web.py`](docs/comparisons/python/hello_web.py).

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

- [`docs/comparisons/ease.md`](docs/comparisons/ease.md): full side-by-side code and
  explanation.
- [`docs/comparisons/README.md`](docs/comparisons/README.md): runnable comparison apps.
- [`tools/benchmarks/README.md`](tools/benchmarks/README.md): benchmark programs, tables
  and methodology.
- Turkish overview: [`docs/tr/karsilastirma.md`](docs/tr/karsilastirma.md).
