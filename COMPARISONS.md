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
the numbers below are current main-branch measurements from the v0.10.0
speed work (still version 0.9.0 until the next release).

| Benchmark | Bibo v0.6.0 VM | Bibo main fast | CPython 3.11 | Fast vs CPython | Faster than v0.6.0 by |
|---|---:|---:|---:|---:|---:|
| Recursive `fib(25)` (242,785 calls) | 1.644 s | **0.119 s** | 0.072 s | 1.7x slower | **13.8x** |
| `while` loop, 200,000 iterations | 1.092 s | **0.102 s** | 0.081 s | 1.3x slower | **10.7x** |
| `while` loop in a function (locals) | 1.391 s | **0.104 s** | 0.069 s | 1.5x slower | **13.4x** |
| `for` over `range(200000)` | 1.244 s | **0.095 s** | 0.070 s | 1.3x slower | **13.2x** |
| 100,000 closure calls | 3.831 s | **0.119 s** | 0.072 s | 1.6x slower | **32.3x** |
| Building an 8,000-character string | 0.243 s | **0.086 s** | 0.055 s | 1.6x slower | **2.8x** |
| Map fill and lookup, 50,000 keys | 1.886 s | **0.126 s** | 0.090 s | 1.4x slower | **14.9x** |
| Empty program (startup) | 0.187 s | **0.085 s** | 0.052 s | 1.6x slower | **2.2x** |

What changed in v0.7.0:

- The default fast backend compiles the Bibo AST to Python source and lets
  CPython run it, with guarded integer fast paths and direct calls to Bibo
  functions.
- The reference VM (`bibo --vm`) got compare-and-jump fusion, inlined integer
  paths and no frame allocation for leaf functions.
- Startup dropped from 0.187 s to 0.106 s through lazy imports and avoiding
  heavy modules such as `dataclasses` on the startup path.

What changed on the main branch after v0.7.0 (v0.10.0 work in progress):

- Bibo functions are plain Python functions called directly; top-level
  variables that no function reads are Python locals; local variables whose
  type is always `int`, `str`, `list`, `dict` or a fixed-size int list skip
  runtime type guards; constant list indexes and map lookups/stores have
  inline fast paths; self-recursive calls go straight to the generated
  function.
- Self-recursive and loop functions get a pure-integer twin that runs with
  plain Python ints and still keeps the VM's call-depth limit and trace. A
  `while` condition checks the int type of a loop-invariant local once before
  the loop. Lists that never escape keep int items with no bounds check, and
  maps with known type and string keys use a direct lookup/store fast path.
- Startup imports got lighter (quoted annotations instead of a `__future__`
  import, ASCII helper names so compiling does not load `unicodedata`, source
  files read as bytes), the VM owns the bytecode opcode tables so the fast
  path does not import bytecode, and `bibo.cmd` runs one `-S` process after
  cmd's own PATH lookup instead of an extra version check.
- The gap to CPython fell from 1.9x-3.6x at the start of this work (see
  `v0.10.0-baseline-python.json`) to 1.3x-1.7x. Four benchmarks are at 1.5x or
  better, with the local loop right on the line; `fib(25)` and closure calls
  (about 1.6x-1.7x) are still the largest gaps. The v1.0 target is 1.5x or
  better on every benchmark, so the speed work continues.

Reproduce it:

```bash
python benchmarks/run_benchmarks.py --repeats 9 --warmups 2 --json benchmarks/results/v0.10.0-python.json
python benchmarks/run_benchmarks.py --backend vm --repeats 5 --warmups 1 --json benchmarks/results/v0.10.0-vm.json
```

Raw results, medians and MAD are in
[`benchmarks/results/`](benchmarks/results/): `v0.6.0.json`,
`v0.10.0-baseline-python.json`, `v0.10.0-baseline-vm.json`,
`v0.10.0-python.json` and `v0.10.0-vm.json`. The earlier v0.7.0 files are
kept for history.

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
  Bibo has eight standard library modules.
- **Speed:** Bibo is about 1.3 to 1.7 times slower than CPython on the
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
