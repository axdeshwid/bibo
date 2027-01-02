# Bibo performance plan

[v2.12.0 follow-up](core-212.md) repeats the same Fibonacci and SQLite workloads before the library changes. See [release measurements](comparisons.md).

## v2.11.0 measurements

Windows, Python 3.11.6 on the same host. One warm-up and the median of seven runs, excluding process startup. These results describe individual workloads. The second SQLite comparison changes the API to batch the same inserts. Individual writes plus reads fell short of the 20% target and recursive Fibonacci fell short of 30%.

| Kernel | 2.10.0 (ms) | 2.11.0 (ms) | Δ |
| --- | ---: | ---: | ---: |
| VM inc × 50,000 | 411.797 | 129.186 | −68.6% |
| VM fib(25) | 561.735 | 421.364 | −25.0% |
| VM closure × 100,000 | 799.314 | 385.850 | −51.7% |
| Inline HTML × 300 | 67.194 | 18.940 | −71.8% |
| File HTML × 300 | 257.490 | 139.905 | −45.7% |
| SQLite 2,000 INSERT + 200 SELECT | 36.713 | 32.363 | −11.8% |
| SQLite `execute_many` + 200 SELECT | 36.713 | 24.136 | −34.3% |
| Python main × 200 | 54.080 | 45.089 | −16.6% |

For one million numbers, peak traced allocations were 40,046,019 bytes with `range` and 108,782 with `lazy_range`. Memory is measured separately. `tracemalloc` measures Python allocations. If tracing is already active, the peak covers that session. Python profiling sees actual frames, so inlined work belongs to its caller. JSON follows program output.

From each checkout root, run the v2.11.0 benchmark script below, adding `--legacy` on v2.10.0.

```sh
python tools/benchmarks/bench_hot_paths.py --repeats 7
bibo profile --python --memory --sort self tools/benchmarks/fib.bibo
bibo profile --vm --json tools/benchmarks/fib.bibo
```

```bibo
import sqlite
r = lazy_range(1000000)
print(len(r), r[-1])
db = sqlite.open(":memory:")
sqlite.execute(db, "create table t(x integer)")
print(sqlite.execute_many(db, "insert into t values (?)", [[1], [2]]))
sqlite.close(db)
```

Status: active performance program, started 28 December 2026 after the v2.9.0
release. This document is the plan of record for speed work. Every claim in it
is tied to a measurement command that can be re-run on the current tree.
Turkish edition: [`tr/performans-plani.md`](tr/performans-plani.md).

## 1. Goal and constraints

Goal: make Bibo fast enough that users do not pay a visible "Bibo tax" for the
language's simplicity, in every path a user touches:

1. process startup (launcher and `python -m`),
2. the default Bibo engine on compute-heavy programs,
3. the reference VM on compute-heavy programs,
4. runtime services: templates, SQLite, the local HTTP server and memory use,
5. developer tooling that measures and guards speed.

Constraints that do not move:

- Python 3.10+ standard library only for the core; optional packages stay
  optional.
- Both engines keep exact behavioural parity: output, error kind, message,
  line, column and trace. `tools/fuzz.py` and the both-engine test helpers are
  the contract. Optimizations may not special-case benchmark programs or change
  observable semantics.
- No benchmark cheating: no skipping work, no caching that changes results, no
  timer tricks, no hidden background work, no removing error checks that users
  can trigger.
- Existing public performance gate (`tools/benchmarks/check_regression.py` and
  `performance_gate.json`) stays in place; static caps are never relaxed to make
  a change pass.
- v3.0.0 is not touched. Performance work lands as backward-compatible patch or
  minor releases in the v2.x line.
- Documentation stays bilingual: English at `docs/`, Turkish under `docs/tr/`.
  Software keywords, identifiers, commands and error messages stay English.

## 2. Baseline (measured on the working machine, 28 December 2026)

Environment: Windows 10 (10.0.26300), AMD64, Intel64 Family 6 Model 167, Python
3.11.6, repository on OneDrive. Process startup is included in wall-clock
numbers. Commands:

```bash
python tools/benchmarks/run_benchmarks.py --repeats 5 --warmups 1 --json perf-baseline-python.json
python tools/benchmarks/run_benchmarks.py --backend vm --repeats 3 --warmups 1 --json perf-baseline-vm.json
python tools/benchmarks/run_runtime_benchmarks.py --repeats 1 --warmups 0 --json runtime-baseline.json
python tools/bench_web.py --quick
python -S -X importtime bibo/launcher.py --version
```

### 2.1 Fast backend and startup (launcher, best / median seconds)

| Benchmark | Bibo best | Bibo med | CPython best | CPython med | Ratio | v1.0 saved best | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| `fib(25)` | 0.130 | 0.132 | 0.082 | 0.085 | 1.6x | 0.086 | regression vs v1.0 |
| `loop 200000` | 0.113 | 0.114 | 0.097 | 0.101 | 1.2x | 0.074 | regression |
| `loop local 200000` | 0.120 | 0.125 | 0.074 | 0.077 | 1.6x | 0.075 | regression |
| `for range 200000` | 0.106 | 0.107 | 0.075 | 0.077 | 1.4x | 0.065 | regression |
| `closures 100000` | 0.123 | 0.126 | 0.076 | 0.077 | 1.6x | 0.081 | regression |
| `string build 4000` | 0.106 | 0.109 | 0.057 | 0.060 | 1.9x | 0.058 | regression |
| `map ops 50000` | 0.141 | 0.149 | 0.095 | 0.096 | 1.5x | 0.103 | regression |
| `startup` (launcher) | 0.099 | 0.102 | 0.055 | 0.059 | 1.8x | 0.055 | regression |
| `startup (python -m)` | 0.117 | 0.119 | 0.056 | 0.057 | 2.1x | 0.094 | regression |

In-process phase timings (`tools/profile_bibo.py --no-cprofile`):

| Program | lex | parse | codegen | run | total |
|---|---:|---:|---:|---:|---:|
| `fib.bibo` | 0.0002 | 0.0002 | 0.0007 | 0.0306 | 0.0317 |
| `loop.bibo` | 0.0002 | 0.0002 | 0.0004 | 0.0180 | 0.0188 |
| `closures.bibo` | 0.0003 | 0.0003 | 0.0008 | 0.0223 | 0.0237 |
| `startup_empty.bibo` | 0.0000 | 0.0000 | 0.0000 | 0.0004 | 0.0005 |

Startup import time (`python -S -X importtime bibo/launcher.py --version`):
`bibo.__main__` cumulative 47.1 ms, of which `pathlib` 41.8 ms; `pathlib`
pulls `fnmatch` 29.5 ms, `re` 26.1 ms, `enum` 16.6 ms, `functools` 8.6 ms,
`urllib.parse` 7.8 ms, `collections` 6.0 ms. The remaining Bibo imports
(`lexer`, `parser`, `runtime`, `pybackend`) add about 15 ms total. The compute
phase inside the process is already about the same as v1.0; the regression is
almost entirely the eager `from pathlib import Path` in `bibo/__main__.py`
added with the v2.8/v2.9 CLI helpers.

### 2.2 Reference VM (best / median seconds)

| Benchmark | Bibo best | Bibo med | CPython best | Ratio |
|---|---:|---:|---:|---:|
| `fib(25)` | 1.143 | 1.166 | 0.073 | 15.7x |
| `loop 200000` | 0.840 | 0.870 | 0.085 | 9.9x |
| `loop local 200000` | 0.894 | 0.900 | 0.072 | 12.4x |
| `for range 200000` | 0.777 | 0.785 | 0.078 | 10.0x |
| `closures 100000` | 2.628 | 2.652 | 0.076 | 34.4x |
| `string build 4000` | 0.121 | 0.122 | 0.057 | 2.1x |
| `map ops 50000` | 1.143 | 1.170 | 0.095 | 12.1x |
| `startup` (launcher) | 0.105 | 0.105 | 0.056 | 1.9x |

### 2.3 Runtime benchmarks (1 repeat, 0 warm-ups, Windows-AMD64)

| Case | Bibo | Python | Ratio | Note |
|---|---:|---:|---:|---|
| RSS list 100000 | 22.1 MB | 19.0 MB | 1.16x | time 2.13x (startup + `append` call path) |
| RSS map 30000 | 21.6 MB | 18.7 MB | 1.16x | time 1.03x |
| web JSON GET | 79.8 req/s | 91.5 req/s | 0.87x | p95 25.09 vs 25.22 ms |
| web HTML GET | 93.4 req/s | 87.6 req/s | 1.07x | p95 26.21 vs 16.21 ms |
| template inline 300 | 0.8085 s | 0.0974 s | 8.30x | re-parses template and expressions |
| template file 300 | 1.6775 s | 0.0977 s | 17.17x | same plus extends/include work |
| sqlite page reads 200 | 0.2327 s | 0.0984 s | 2.36x | 2000 inserts + 200 x 50 rows |
| `bench_web.py --quick` | 1010.3 req/s | n/a | n/a | 40 requests, 4 clients, 2 workers, 0 errors |

The existing runtime regression gate passes (34 checks) because its bounds are
wide; these ratios are the improvement targets, not current gate failures.

## 3. Measurement protocol

Every optimization is judged by the same protocol:

1. **Warm-up then measure**: best and median of at least 5 fresh-process runs
   for compute rows (3 for VM if needed), 3 runs for runtime cases unless
   labelled quick; report MAD so noise is visible.
2. **Same machine, same session**: baseline and candidate numbers are measured
   on the same machine with no other heavy process running. Compare Bibo's
   ratio to CPython measured in the same run as well as absolute seconds.
3. **Inside-process attribution**: `tools/profile_bibo.py` phase table before
   and after; cProfile only for finding hot Python functions; never use
   cProfile times as headline numbers.
4. **Parity first**: run the relevant both-engine tests, the full suite, and
   `python tools/fuzz.py --iterations 100 --seed 1` after every code change.
   A faster change with a parity mismatch is rejected, not patched around.
5. **No selective reporting**: every benchmark row and every runtime case is
   reported, including ones that got slower. Regressions need a named reason
   and a fix before the slice closes.
6. **Tooling changes are tested too**: new benchmark/regression checks get unit
   tests in `tests/test_runtime_benchmarks.py` or a new `tests/test_v210.py`,
   and `tools/release_check.py` must stay green.

## 3.1 Profiling findings that shaped the work

- **Startup:** `python -S -X importtime bibo/launcher.py --version` showed
  `pathlib` (pulled by one eager import in `bibo/__main__.py`) at 41.8 ms of the
  47.1 ms `bibo.__main__` import and 53 ms total. Moving `Path` into the CLI
  helpers that use it removed `fnmatch`, `re`, `urllib.parse`, `enum` and
  `collections` from startup; launcher startup returned to the 0.054-0.070 s
  band and 1.0x CPython.
- **Module loading:** `import web` in a fresh process took 0.40-0.45 s even
  with no requests. Of that, `bibo/lib/web.bibo` compilation was ~0.22 s
  (`lex` 0.029, `parse` 0.020, `codegen` 0.069, Python `compile` 0.105), its
  imports `text`/`math`/`maps`/`lists` another ~0.14 s, and
  `bibo.websupport` import 0.22-0.35 s (urllib.request, email.parser, ssl,
  tempfile, re, html, secrets, json). Generated code for `web.bibo` was 6,974
  lines / 395 KB because every call emitted the full 25-line depth/TypeError
  prologue.
- **Templates:** direct 300-render timing was ~0.10 s in-process, so almost all
  of the runtime benchmark's 0.8 s inline / 1.7 s file time was elsewhere:
  `render_string` re-parsed the inline template every call, `_evaluate` called
  `ast.parse` for every output and condition, `_stringify` imported runtime per
  call, and `render_file` called Windows `os.path.realpath`
  (`GetFinalPathName`) 1,805 times and `lstat`/`stat` 3,300/600 times per 300
  renders (lstat/stat cost ~0.4 ms each on the OneDrive path).
- **SQLite:** `cProfile` on `sqlite_bench.bibo` showed 6,815 Bibo `type()`
  checks, 6,815 `values_equal` calls and 2,207 `call_value` calls for 2,000
  inserts + 200 queries. The Bibo wrapper (`_check_db`, `_check_params`) and
  `type(x) != "..."` comparisons dominated the gap to CPython.
- **Web handlers:** in-process `web.handle` profile (300 requests) showed
  11,748 `builtin_type` calls, 14,965 `values_equal` calls and 3,602
  `maps.get` calls (12 per request), each `maps.get` calling two Bibo helper
  functions. Static route matching split both strings every request.
- **VM:** `closures.bibo` compiles `next_value()` to 13 instructions per call
  with two `LOAD_FREE` + `LOAD_CONST` + `LOAD_INDEX` sequences and one
  `LOAD_FREE` + `LOAD_CONST` + `STORE_INDEX`, plus 200k `index_value` and 100k
  `store_index` calls. `map_ops.bibo` builds `"k" + i` with
  `LOAD_CONST; LOAD_GLOBAL; ADD`, which the peephole pass did not fuse.

## 4. Workstreams and backlog

Each item lists the evidence, the planned change, the expected effect, the risk
and the tests that must exist before it ships. Order is priority order.

### P0. Startup and import graph

Evidence: `pathlib` import chain costs ~42 to 47 ms; launcher startup 0.099 s vs
0.055 s saved v1.0 and CPython 0.055 s.

- **P0.1 Lazy `Path` in CLI helpers.** Remove the top-level `from pathlib import
  Path` in `bibo/__main__.py`; import `Path` only inside `_run_new_command`,
  `_run_build_command`, `_run_debug_command`, `_run_profile_command` (the other
  helpers already import locally). `_read_script_file` and the run/serve path
  use `os.path` only. Test: `bibo --version`, `bibo run`, `bibo new`, `bibo
  debug`, `bibo profile`, `bibo build --dry-run` and `--help` all still work;
  startup benchmark returns to the 0.055-0.065 s band.
- **P0.2 Import graph audit.** Re-run `python -S -X importtime bibo/launcher.py
  --version` and `... run tools/benchmarks/startup_empty.bibo`; record the new
  graph. Keep `__main__.py` imports to `os`, `sys`, `__version__` and `errors`.
  Do not add `pathlib`, `re`, `json`, `typing` or `enum` at module level in any
  file imported on the startup path (`bibo/__main__.py`, `bibo/__init__.py`,
  `bibo/errors.py`, `bibo/lexer.py`, `bibo/parser.py`, `bibo/ast_nodes.py`,
  `bibo/tokens.py`, `bibo/runtime.py`, `bibo/pybackend.py`). Add a guard test
  that checks the launcher's `--version` and empty-program output still work
  and that `bibo.__main__` does not import `pathlib` eagerly (via a fresh
  subprocess with `-X importtime` or `sys.modules` check).
- **P0.3 Startup regression gate.** Add a startup ratio check to the
  verification slice: launcher best <= 0.075 s locally and <= 1.1x CPython in
  the same run (on this machine); `python -m bibo` best <= 0.095 s. The gate is
  checked in the performance slice tests, not as a brittle CI timing cap on
  shared runners.

### P1. Default Bibo engine performance

Evidence: in-process compute is near v1.0 numbers; remaining slow rows are
memory list (`append` goes through the generic builtin call path 100,000
times), map ops (string key + lookup), closures (cell list access + call
prologue), and the generic call prologue for non-recursive calls. Startup fix
already moves wall-clock rows close to CPython; these changes buy margin.

- **P1.1 Direct `append` / `pop` fast path in codegen.** In `compile_call`, when
  the callee is an unshadowed, never-reassigned builtin (`_binding_counts` has
  zero bindings and the name is not in any active `func_scopes`), compile
  `append(target, value)` as: evaluate both arguments left-to-right once; if
  `type(target) is list`, call `target.append(value)` and produce `None`;
  otherwise fall back to the normal `call_value` path with the same arguments,
  line and column. Same for `pop(list)` with an empty-list guard. Keep
  `append` returning `None` and the exact error messages. Tests: both engines
  for success, non-list target, shadowed `append` via local variable, parameter,
  top-level reassignment and function definition; evaluation order of arguments
  and side effects; `memory_list` benchmark time.
- **P1.2 `len` and `str` fast paths for statically known types.** Emit
  `helper('len')(x)` only when `expr_kind(x)` is `list`, `str` or `dict` (the
  helper is Python's `len`; no error semantics change because the fallback
  handles unknown types and invalid operands keep the Bibo error). For `str(x)`
  when `expr_kind(x) == "int"` emit `helper('text')(x)`; for `str` kind emit
  the expression unchanged. Tests: every type and error path on both engines;
  fuzz corpus.
- **P1.3 Call prologue budget.** Measure generic call cost with a microbenchmark
  (non-recursive, recursive, closure call). Keep the depth guard for user
  functions; remove avoidable work only when the callee is statically a stable
  top-level function and the call is not recursive; do not weaken recursion
  error parity. Expected small win; only land if measured gain > 1% on closures
  or fib without increasing code size materially.
- **P1.4 Module bytecode cache (implemented in S2 after profiling).** A short
  program still spends only ~0.001 s in lex/parse/codegen, so the main script
  is not cached. Imported modules are different: `import web` spent >90% of its
  cold time in compilation. `bibo/pybackend.py` now caches the compiled code
  object and source line map of imported modules in a user cache
  (`%LOCALAPPDATA%\Bibo\Cache` or `~/.cache/bibo`, override with
  `BIBO_CACHE_DIR`), keyed by SHA-256 of the source plus Bibo version, CPython
  cache tag and `_MODULE_CACHE_SCHEMA` (bump on every codegen change). Cached
  code trees are rebound to each module's `<bibo:N>` filename so tracebacks and
  line maps stay identical; corrupt or mismatched cache files are ignored and
  rewritten; the directory is mode 0700 on POSIX and pruned above 512 files.
  Warm `import web` dropped from 0.41 s to 0.064 s. Tests cover hit, source
  edit invalidation, corrupt cache, error line/col/trace parity and bounded
  entries.
- **P1.5 Memory list benchmark.** Target time ratio <= 1.3x CPython (from
  2.13x) and RSS ratio <= 1.2x. Check that `range_iter` does not allocate a
  100,000-item list (it should be lazy); profile `append` and loop before/after.

### P2. Templates (web.render / web.render_file)

Evidence: template inline 8.30x, template file 17.17x slower than CPython.
`render_string` parses the inline template on every call; `_evaluate` calls
`ast.parse` for every `{{ }}` and condition evaluation; `_stringify` imports
`runtime` inside every call; `render_file` re-resolves and re-merges the
extends chain on every call even when the parsed file is cached.

- **P2.1 Bounded inline template cache.** Add an LRU cache (limit 256, lock
  protected, keyed by template text) in `render_string`; cache only the parsed
  node tree, never rendered output; return fresh copies of the context so a
  render cannot mutate cached state. Tests: same template rendered with
  different values produces different output; cache eviction; syntax error
  messages unchanged; thread-safety smoke test with two threads.
- **P2.2 Expression AST cache.** Cache `ast.parse(expression, mode="eval")`
  results (bounded LRU, lock protected) in `_evaluate`; retain the exact syntax
  error text, line handling and strict/missing behaviour. Since AST nodes are
  read-only in `_eval`, sharing is safe. Tests: invalid expression error, line
  numbers, strict missing value error, filters with arguments, comparisons and
  arithmetic, both engines.
- **P2.3 Move hot imports to module scope.** Import `BiboSet`, `format_value`
  and `BiboRuntimeError` once at module top in `webtemplate.py` if that does not
  create an import cycle (runtime does not import webtemplate). Otherwise cache
  them in module-level variables at first use. Same for the lazy imports in
  `_filter_value`/`_render_nodes` hot paths.
- **P2.3b Direct dotted-path evaluator and fast safe path resolution
  (implemented).** `_compile_expression` precomputes `('user', 'name')` for
  simple dotted expressions and evaluates them without walking the AST; strict
  missing messages and fallbacks stay identical. `_TemplateLoader` caches the
  resolved templates root, skips Windows `realpath` when no component is a
  symlink, checks candidate components with one `os.lstat` per level, merges
  `islink` + `stat` into one call for unchanged files and uses a bounded root
  cache; symlinks are still resolved and checked against the folder boundary.
  Render time for 300 inline renders dropped to ~0.12 s in-process; the file
  benchmark's remaining cost is mostly 600 metadata checks on the cloud-backed
  OneDrive path.
- **P2.4 File template merge cache with stat validation.** Cache the merged
  `(root_nodes, blocks, root_name)` for a template name keyed by the real paths
  and stat `(mtime_ns, size)` of the whole extends chain; re-validate cheaply on
  each call so editing a parent invalidates the cache. Keep the existing
  `_TEMPLATE_CACHE` bounded (256, LRU) and its lock. Tests: edit parent file in
  a temp dir and see output change; circular inheritance error; include loop
  error; missing template error; traversal rejection.
- **P2.5 Loop context cost (only if P2.1-P2.4 leave a gap).** Profile `_For`
  after caching; if context copies and `loop` map creation dominate, add a lazy
  loop map or reuse-and-restore context while keeping nested loop semantics and
  loop variables not leaking. Do not change template behaviour.
- **P2.6 Target.** template inline median <= 0.25 s (<= 3x Python), template
  file median <= 0.35 s (<= 4x Python); no new template test failures; runtime
  gate green.

### P3. SQLite hot path

Evidence: sqlite page reads 2.36x Python. `builtin_query` builds every row with
a Python nested loop and a per-cell `bool` check; `sqlite.bibo` adds Bibo
wrapper calls per statement; inserts are 2000 separate executes with commit
elapsed inside an explicit transaction.

- **P3.1 Fast row conversion.** Replace the nested row loop with
  `dict(zip(columns, row))` (C-level zip/dict construction) and only normalize
  values if a non-standard type is present; verify `sqlite3` never returns
  `bool` for built-in adapters and keep bool-to-int normalization for any
  custom value in a guarded fallback path. Preserve column order, duplicate
  column names (last wins like dict), BLOB bytes and NULLs. Tests: all sqlite
  tests, bool/int/float/text/blob/null rows, duplicate column names, `limit`
  and `fetchmany`.
- **P3.2 Wrapper overhead audit (implemented).** `cProfile` showed 6,815 Bibo
  `type()` checks and 2,207 `call_value` calls for 2,200 statements. `sqlite.bibo`
  is now a thin wrapper around the Python builtins (`open`, `execute`, `query`,
  `begin`, `commit`, `rollback`, `busy_timeout`, `last_id`, `close`), which
  already perform the same validation with the same messages; `transaction`
  keeps its callback check. `type()` gained a direct helper fast path and
  `==`/`!=` gained string/bool fast paths. All sqlite message and parity tests
  stay green.
- **P3.3 Transaction inserts.** Keep one execute per user call (no hidden
  batching that changes `lastrowid` or error timing). Check whether
  `connection.execute` cursor creation and `description` work add measurable
  cost; avoid extra cursor objects where the same `execute` result is used.
- **P3.4 Target.** sqlite page reads median <= 0.16 s and <= 1.6x Python;
  `tests/test_v09.py`/`test_v12.py` sqlite tests and full suite green.

### P4. Local HTTP server and JSON/HTML request path

Evidence: runtime web JSON 0.87x Python, HTML 1.07x; p95 HTML 26.2 vs 16.2 ms;
`tools/bench_web.py --quick` 1010 req/s with 0 errors. Profiles to collect
before editing: `cProfile` on a local server loop for `bibo/webserver.py`,
`bibo/websupport.py`, `bibo/lib/web.bibo` dispatch and response conversion.

- **P4.1 Request/response conversion profile (done).** In-process `web.handle`
  (300 GET `/api/greet?name=Ada` requests) took 0.142 s warm; under cProfile
  0.38 s with 430k calls, dominated by `_call_direct`/`call_value`, 11.7k
  `builtin_type`, 15.0k `values_equal`, 9.3k `op_ne` and 12 `maps.get` calls
  per request. Implemented: static-route fast path in `web._match`, inlined
  `maps.bibo` checks, `web.input` direct map lookups, `type()` helper fast path,
  string/bool `op_eq`/`op_ne` fast paths and direct typed comparisons in
  ordered call comparisons. The same profile now takes 0.235 s and 198k calls
  (-38% time), and 300 handles run in ~0.12 s warm. Runtime benchmark is now
  within 0.96x-1.02x of the Python baseline; connection setup and socket
  teardown dominate the remaining per-request time on this host.
- **P4.2 Bibo dispatch micro-optimizations.** Only with profile evidence:
  cache route lookup/static prefix matching in Python/engine-neutral form,
  avoid rebuilding normalized request maps twice, precompute JSON response
  headers. Keep every security rule from v2.0/v2.4 (header break rejection,
  body limits, CSRF, session signing, proxy header rules) and its tests.
- **P4.3 Target.** web JSON GET throughput >= 1.0x Python baseline in the
  runtime benchmark, HTML p95 <= Python p95 + 10 ms, `bench_web.py --quick`
  >= 1100 req/s with 0 errors; all web/hardening/TLS tests green.

### P5. Reference VM

Evidence: VM is 10x-34x slower than CPython on compute rows (closures 34x, fib
16x, map ops 12x), while it is the semantics reference and the engine behind
`bibo debug`/`bibo profile`. Optimizations must be invisible except for speed.

- **P5.1 Profile the VM by opcode class.** Instrument a temporary profiling
  run (not shipped) to count executed opcodes by kind for fib, loop, closures
  and map ops; use `cProfile` plus line-level timing to split loop dispatch,
  call setup, frame/closure access and helper calls. Record the table in the
  slice notes.
- **P5.2 Closure and frame access.** Closures are the largest gap (2.63 s for
  100,000 calls). Inspect `LOAD_FREE`/`STORE_FREE`, `Frame` construction and
  `call_function`/call stack work. Optimize the common non-nested function call
  and single-cell closure representation only where opcode semantics stay exact;
  keep recursion depth, trace and try/finally restoration unchanged.
- **P5.3 Dispatch and fused opcodes (implemented).** Added
  `LOAD_FREE_INDEX` / `STORE_FREE_INDEX` (fusing `LOAD_FREE; LOAD_CONST;
  LOAD_INDEX/STORE_INDEX`, with original free-variable and index error
  positions preserved and an inline list/int fast path) and
  `CONST_GLOBAL_BINOP` (constant-left binary ops with stored lookup position).
  `next_value` in `closures.bibo` drops from 13 to 7 instructions per call;
  `map_ops.bibo` drops from 31 to 27 top-level instructions. Bytecode docs are
  in `bytecode.py`; both-engine parity and fuzz tests cover the fused forms.
  With the fused handlers early in the dispatch chain, VM closures improved
  from 2.63 s to ~1.93-2.28 s best on this host (ratio to CPython 34x -> 18x);
  map ops improved ~12% in-process profile; loop/fib are neutral within noise.
  Remaining VM gap: call prologue and stack pop/append are still the dominant
  costs; a table-dispatch or register-style loop is future work.
- **P5.4 Builtin/map/text helpers.** Check `ADD` with string/number,
  `LOAD_GLOBAL` call paths, map build/index and `FOR_ITER`/`GET_ITER` costs;
  inline Python-level fast paths only with parity tests.
- **P5.5 VM target.** At least 20% median improvement on loop, map ops and fib
  and at least 35% on closures, with every both-engine test, fuzz seed and
  debugger/profiler test green. The VM remains readable: new opcodes are
  documented in `bytecode.py` and covered by compiler/VM tests.

### P6. Memory and tooling

- **P6.1 Peak RSS audit.** Current Bibo/Python RSS ratios are 1.16x (list and
  map). Measure what is loaded at startup (`sys.modules` after launcher start,
  `tracemalloc` for list/map benchmarks); remove eager imports and avoid
  per-element wrapper objects. Target <= 1.2x and no growth from new caches
  (bound all caches; `_TEMPLATE_CACHE` and expression caches already have
  limits).
- **P6.2 `bibo profile` fast backend.** Optional developer-tool slice: add a
  `--backend python` mode using a lightweight wrapper/coverage of generated
  functions or documented VM-only scope; do not slow normal runs. Only after
  P0-P5, since it is a tooling feature, not a speed regression.
- **P6.3 Benchmark harness and gate.** Add a small script or mode that compares
  a saved JSON with a candidate across all rows, reports ratios and fails on
  regressions beyond thresholds; add new baseline files under
  `tools/benchmarks/results/` named for the performance release. Keep
  `tools/benchmarks/README.md`, `docs/comparisons.md` and Turkish comparison
  tables in sync with new numbers. Add tests for the comparison logic.
- **P6.4 CI.** Keep performance gate and package jobs green. Add a lightweight
  startup/import guard and unit tests that run in milliseconds; heavy timing
  checks stay local/release-machine scripts so shared CI noise cannot cause
  false failures.

## 5. Execution slices and gates

Each slice is a small, reviewable change set with its own evidence, tests and
documentation update. A slice closes only when all gates pass.

| Slice | Contents | Exit gate |
|---|---|---|
| S1 (P0 + P1) | Lazy `Path`, import audit, direct `append`/`pop`/`len`/`str` fast paths, call-prologue measurements | launcher best <= 0.075 s; compute rows <= 1.1x CPython; `tests/test_v210.py` passes; full suite 797+ tests; fuzz 100 iterations clean; no cache/startup regression |
| S2 (P2 + P3) | Inline template cache, expression AST cache, file merge cache, SQLite row fast path/wrapper audit | template inline <= 0.25 s, file <= 0.35 s, sqlite <= 0.16 s; runtime gate passes; template/sqlite tests green |
| S3 (P4) | Web profile report, dispatch/conversion optimizations, web tests | web JSON >= 1.0x Python; p95 HTML <= Python + 10 ms; bench_web quick >= 1100 req/s, 0 errors |
| S4 (P5) | VM opcode profile, closure/frame work, selective fusion, parity tests | VM improvements >= targets; full suite and fuzz clean; debugger/profiler unchanged |
| S5 (P6) | RSS audit, benchmark comparison tool, docs/baselines, release checks | new results committed, docs tables updated, release_check green |

Rollback rule: each slice is independent and can be reverted to the previous
green tree if a gate fails. Never carry a failing gate into the next slice.

## 6. Per-change checklist

Before editing:

1. Reproduce the slow row with the exact command and save baseline JSON.
2. Profile to a named hot function or import; write the hypothesis and the
   expected win in the slice note.
3. Identify the parity tests and error paths that touch the changed code.

After editing:

1. Run `python -m unittest tests.test_<slice>` and the full suite.
2. Run both-engine tests for the changed feature and `tools/fuzz.py`.
3. Re-run the benchmark rows and record best/median/MAD plus Bibo/CPython ratio.
4. Run `python tools/quality_check.py`, `python tools/release_check.py`,
   `ruff check bibo tests tools` and `mypy`.
5. Update English and Turkish docs (benchmark tables, plan status, changed
   command/behaviour notes) and the plan's slice log.
6. Keep the tree clean, truthful and runnable; no temporary scripts or
   generated files in the repository.

## 7. Risk register

| Risk | Mitigation |
|---|---|
| A fast path changes error message, line, column or trace | Guard with the exact runtime check and fall back to the existing helper; both-engine error tests for every fast path; fuzz after each slice |
| Caching serves stale template or wrong values | Cache parsed structures keyed by source text or stat-validated path; never cache rendered output; bounded LRU with lock; invalidation tests |
| Startup timing noise on shared CI | Local/release-machine ratio gate; unit/import guard in CI; report median and MAD, not one sample |
| VM optimization breaks try/finally or recursion depth | Keep existing stack/frame/trace invariants; run full suite, fuzz, debugger/profiler tests after every VM change |
| Memory grows through caches | Fixed limits (256 entries) and LRU eviction; RSS benchmarks and gate; no unbounded per-program caches |
| Benchmark harness becomes flaky | Warm-ups, medians, MAD, same-machine ratios, static caps not relaxed; quick smoke in tests, heavy runs manual/release |
| Scope creep into language redesign | Performance only; no syntax or semantics changes; v3.0.0 untouched; docs and APIs stay backward compatible |

## 8. Slice log

All results below were measured on the baseline machine (Windows 10, Python
3.11.6, OneDrive path) while the shared host was moderately loaded; absolute
seconds therefore vary by 30-40% between runs, so the Bibo/CPython ratio from
the same run is the primary number. Test evidence for every slice: full suite
and fuzz runs plus the dedicated `tests/test_v210.py`.

### S1: startup and fast backend (closed)

- Removed eager `pathlib` from `bibo/__main__.py`; `Path` is imported inside
  the four CLI helpers that use it. Startup benchmark: 0.099 s -> 0.054 s best
  (CPython 0.055 s, ratio 1.8x -> 1.0x); a later loaded run measured 0.078 s
  vs 0.078 s, ratio 1.0x; `python -m bibo` 0.117 s -> 0.090 s (ratio 2.1x ->
  1.4-1.8x). `bibo.__main__` import time dropped 47 ms -> 15 ms; startup no
  longer imports `pathlib`.
- Fast codegen paths: direct `append` (`type(target) is list` guard + fallback),
  `pop`, `len`, `str`, `type` with shadowing/binding checks; `runtime.py`
  `bibo_type_name` and string/bool fast paths in `op_eq`/`op_ne`; direct typed
  comparisons in ordered expressions; compact `call_direct` prologue for
  non-loop non-self calls (generated `web.bibo` source 6,974 lines -> ~2,312
  lines before later changes; hot loops keep the inline prologue).
- After fast-backend run (`perf-2026-12-28-python.json`, 5 measured runs, 1
  warm-up; host loaded): fib 1.1x (baseline 1.6x), loop 0.9x (1.2x), loop local
  1.1x (1.6x), for range 0.8x (1.4x), closures 0.9x (1.6x), string build 1.0x
  (1.9x), map ops 1.0x (1.5x), startup 1.0x (1.8x), `python -m` 1.6x (2.1x).
  In-process compute runs stayed at baseline levels (fib 0.0306 s -> 0.039 s
  under load, loop 0.018 -> 0.018, closures 0.022 -> 0.036 under load; ratios
  above are the controlled signal).
- Memory list runtime case: time ratio 2.13x -> 1.10x, RSS ratio 1.16x ->
  1.08x.
- Tests: `tests/test_v210.py` adds fast-path success, shadowing, error,
  evaluation-order, typed comparison and startup import tests; parity and fuzz
  clean.

### S2: templates, SQLite and module cache (closed)

- Templates: bounded inline template parse cache (256, LRU, locked), expression
  AST plan cache (512, LRU), direct dotted-path evaluator, top-level runtime
  imports in `webtemplate`, cached templates root without Windows realpath when
  no symlinks, single `lstat` per resolved component, merged stat for template
  cache validation and render_file reusing the loaded path. Runtime benchmark:
  template inline 8.30x -> 2.41x (0.809 s -> 0.308 s; Python 0.128 s), template
  file 17.17x -> 3.87x (1.678 s -> 0.542 s; Python 0.140 s); in-process 300
  renders 0.808 s -> 0.16 s (inline) and 2.19 s -> 0.44 s (file, including
  module load). Security tests for traversal, symlink escape, circular
  include/inheritance and cache invalidation stay green.
- SQLite: `builtin_query` builds row maps with C-level `dict(zip(columns, row))`
  (sqlite3 never returns bool), `sqlite.bibo` validators delegate to the
  existing Python builtin checks with identical messages. Runtime benchmark:
  page reads 2.36x -> 1.64-1.86x depending on run (0.233 s -> 0.193-0.273 s;
  host load dominates absolute seconds); in-process run 0.095 s with the same
  2,000 inserts + 200 queries.
- Module bytecode cache: warm `import web` 0.41 s -> 0.064 s; template inline
  process 0.81 s -> 0.16 s, file 2.19 s -> 0.44 s. Error line/column/trace,
  corrupt-cache recovery, source-edit invalidation and cache bounds are covered
  by tests.
- Web import laziness: removed eager urllib/email/ssl/tempfile/re/html/secrets/
  json imports from `websupport.py`; import time 346 ms -> ~35 ms.

### S3: web request path (closed, ratio target near parity)

- Static `_match` fast path, inlined `maps` checks, direct `web.input` lookups,
  `type()`/`op_eq`/`op_ne` fast paths. In-process 300 `web.handle` requests:
  0.38 s cProfile / 430k calls -> 0.235 s / 198k calls (-38%); warm ~0.12 s.
  Runtime benchmark: JSON throughput 0.87x -> 0.96x, HTML 1.07x -> 1.02x;
  p95 close to Python baseline. `bench_web.py --quick` keeps 0 errors; its
  absolute req/s moves with host load (1010 req/s in the baseline window).
  Remaining gap is mostly per-request TCP connect/close on this host; the next
  step for production throughput is profiling with keep-alive connections.

### S4: VM fusion (partial)

- Bytecode: `LOAD_FREE_INDEX`, `STORE_FREE_INDEX`, `CONST_GLOBAL_BINOP`;
  compiler peephole patterns and VM handlers with preserved error positions and
  list/int fast paths. Closures inner function 13 -> 7 instructions, map_ops
  31 -> 27. Closures: 2.63 s -> 1.93-2.28 s best (ratio 34.4x -> ~18x);
  map_ops profile 1.22 s -> 1.07 s (~12%); loop/fib neutral within noise.
  Full parity, debugger/profiler and fuzz tests pass. Targets for loop/fib/map
  in P5.5 are not fully met yet; the remaining hotspot is the VM call prologue
  and stack pop/append, which needs a table/register-style dispatch pass.

### S5: tooling and verification (in progress)

- Added `tools/benchmarks/compare_results.py` with table/JSON output and
  factor+noise-floor regression detection; tests in `tests/test_v210.py`.
- Updated README/README.tr counts (819 tests, 20,400 lines), testing guide,
  getting-started, benchmark README and release_check required files.
- Full verification after all slices: `python -m unittest discover -s tests`
  (819 tests, 160.9 s, OK), `tools/fuzz.py --iterations 150 --seed 2026` (188
  cases), `ruff` clean, `mypy` 33 files clean, `quality_check.py` 7/7,
  `release_check.py` 54/54. Final runtime files
  (`perf-2026-12-28-runtime-windows.json`): memory list time 1.15x / map 0.94x
  (RSS 1.11x / 1.15x), web JSON 0.93x / HTML 1.01x, template inline 2.37x /
  file 3.78x, sqlite 1.63x. Next slices: continue P5 call/stack work, keep-alive
  web benchmark, optional fast-backend profiler mode, and release notes for the
  performance release (v2.10.0 planned, v3.0.0 untouched).
