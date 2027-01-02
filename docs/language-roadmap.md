# Bibo language roadmap, v2.12.0 to v3.0.0

**Decision status** | Baseline [v2.11.0](https://github.com/axdeshwid/bibo/tree/v2.11.0) · v2.12.0 complete · later milestones proposed · [Türkçe](tr/dil-yol-haritasi.md)

A Bibo program should give predictable results on both engines, report errors at the failing expression and scale to larger data sets within measurable time and memory budgets. Start with changes that benefit existing programs. Extend the language, concurrent execution and the package ecosystem in that order. Editors follow the language contract. Version numbers indicate sequencing without a calendar commitment.

## 1. Source audit

The v2.11.0 inventory covers 38 Python modules and 18 Bibo libraries. Findings below come from the relevant implementation paths, documentation and selected programs run on both engines. This is a targeted review. Cross-platform verification remains a release task.

| Area | Evidence at baseline | Impact and decision |
|---|---|---|
| Syntax | The [lexer](../bibo/lexer.py), [parser](../bibo/parser.py) and [grammar](grammar.md) disagreed about operators. A trailing single F could trigger an internal exception. | P0. Keep regression tests, implement documented power assignment, describe single-name loop targets and read-only slices. |
| Values | The [runtime](../bibo/runtime.py) distinguishes booleans from numbers. List and map equality descends into nested values. range creates a mutable list and lazy_range a reusable progression. | P1. Specify cycles, deep nesting, large integers, NaN and overflow. Preserve existing list behavior. |
| Scope | Both engines share [AST nodes](../bibo/ast_nodes.py) and parsing. Assignment makes a name local throughout a function. Defaults are evaluated at definition time. | P0. Dead code elimination, shadowing and closures must share binding facts. Preserve default argument semantics. |
| Compilation | The [VM compiler](../bibo/compiler.py) folds bounded constants, removes unreachable instructions and fuses operations. The [default Bibo engine](../bibo/pybackend.py) emits code separately from the AST. Name scans are duplicated. | P0. Share scope and location analysis first. A new intermediate representation must reproduce both paths. |
| Execution | The [VM](../bibo/vm.py) has a stack, local slots and specialized call paths. Python code generation has type inference, integer specialization and caching. The REPL and debugger use the VM. | P0. Fused instructions lost load positions. Test failures, tracing and loops together. |
| Diagnostics | The [fuzzer](../tools/fuzz.py) recorded and excluded error columns from comparison. Python could suggest a name before its assignment executed. | P0. Compare complete errors including columns that catch handlers can read. |
| Collections | [lists.bibo](../bibo/lib/lists.bibo) used insertion sort and repeated scans of a growing list for unique. Both could take quadratic time. | P1. Address sorting first. Plan scalar keys for unique with an equality fallback for nested values. |
| Data and I/O | [Files](../bibo/lib/files.bibo) streams lines, [SQLite](../bibo/sqlitemodule.py) supports batches with savepoints, [numeric](../bibo/numericmodule.py) supports explicit release. | P1. Bound result chunks, define cancellation and ownership, measure single writes separately from batches. |
| Lifetime and concurrency | [Network](../bibo/netmodule.py), [process](../bibo/processmodule.py), [native](../bibo/nativemodule.py) and numeric resources have process-level registries. [Web](../bibo/lib/web.bibo) offers TLS, parallel dispatch and workers. | P0 prerequisite. Locks alone cannot express session ownership. Specify cleanup before language-level tasks. |
| Modules and delivery | Both engines implement find_module. [LSP](../bibo/lsp.py) has separate resolution logic. Dotted imports, templates and Python packages exist. A Bibo dependency solver and lockfile are missing. | P1. Settle resolution order and conflicts before offline installations. |
| Tools | [Lint](../bibo/linter.py), [formatter](../bibo/formatter.py), [test runner](../bibo/testrunner.py), profiler and language server exist. The Bibo test runner uses the default Bibo engine directly. | P1. Offer explicit engine selection and common syntax and diagnostic fixtures. No IDE redesign planned. |
| Platform boundary | The [Python bridge](../bibo/pymodule.py), C calls, GUI, games and media modules exist. Both engines rely on a Python process. | P2. Prototype a narrow compute subset. Calling an external library still requires a runtime. |

P0 covers correctness or blocking prerequisites, P1 measurable user benefits and P2 feasibility studies. Keep the [previous platform plan](platform-roadmap.md) as history and the [performance plan](performance-plan.md) for earlier measurements.

## 2. v2.12.0 | Correctness and scaling

| Work | State | Deliverable and evidence |
|---|---|---|
| 12A Source locations | Local candidate | Missing name at the variable, type error at the operator, bad call at the call site. Test nested frames, caught errors, suggestions and traces. Refresh module cache schema for source maps. |
| 12B Iteration | Local candidate | Fuse VM iteration and assignment on the same line. Reuse Python arithmetic guards for variable updates using addition, subtraction and multiplication. Preserve separate instructions for jump targets and line changes. Cover empty sequences, break, continue, finally, nesting, debugger and shadowed range. |
| 12C Sorting | Local candidate | Stably merge natural runs. Worst-case O(n log n) time, O(n) for ordered data, O(n) extra space. Cover empty, singleton, equal numbers, Unicode, mixed types and input immutability. |
| 12D Grammar | Local candidate | Power assignment, trailing f/F, floating-point overflow, formatting, REPL continuation and syntax highlighting. A failed power operation skips the store. |
| 12E Shared analysis | Local candidate | Compared both legacy collectors with the new declaration order. Compilers and lint now consume shared binding information. |
| 12F Larger data | Local candidate | Measured deduplication, SQLite and UTF-8 file processing at 1k, 10k and 100k items with separate timing, traced allocation and process peaks. |
| 12G Performance | Local candidate | Against v2.10.0, Fibonacci time fell 45.3% and individual SQLite writes with page reads fell 24.7%. All three comparisons passed the respective 30% and 20% targets. |
| 12H Release candidate | Windows | Clean installs from Setup, wheel and source distribution. Both engines, offline guides, bilingual migration notes and working examples verified. |

**Measurement policy.** Target at least 10% lower time for each VM for-loop and 30% for reverse and shuffled 384-element sorts on each engine against v2.11.0 on the same machine. Track startup, while, calls, web p95 and memory separately. Investigate a regression over 5% in two independent comparisons with sample distributions. Keep existing CI thresholds. An unmet target needs a measured, documented decision to defer it.

**12E results.** The [binding check](../tools/check_bindings.py) covers 20 manual cases, REPL redefinition and 445 functions across 81 files. The scope table records parameters, first write, first read span and capture depth. Lint follows shadowing. Compilers consume only the declaration stream and can independently disable `USE_SHARED_BINDINGS`. Python escape analysis scans only potential literal list bindings. At 400 names, both comparisons reduced generation time by over 90%.

**12F–H results.** [Measurements and limits](core-212.md) · [Migration](github/release-v2.12.0.md) · [Row example](../examples/stream_rows.bibo). `lists.unique` hashes scalar values. `sqlite.each_row` bounds the current page. Fibonacci and individual SQLite inserts retain the v2.10.0 comparison. Local checks cover Windows. Other CI platforms and public distribution are separate steps.

```sh
python tools/check_bindings.py
python -m unittest tests.test_v212 tests.test_v212_core
python tools/benchmarks/bench_scale.py
python tools/fuzz.py --iterations 2000 --seed 212
```

## 3. v2.13.0 | Language design and static checks

Requires 12E. Write runnable examples and counterexamples for each proposal.

1. Define named arguments, evaluation order, duplicates, missing arguments, defaults and unknown names. Deliver both engines before extending the API surface.
2. Design optional annotations and a checker that runs without executing user code. Start with numbers, strings, booleans, null, lists, maps and function signatures. Unannotated code stays dynamic. Inferred types alone cannot remove runtime checks.
3. Prototype constant, list and map patterns with explicit binding scope, failed matches and guards. Contextual keywords must preserve old identifiers. Study real library use and inference cost before freezing generics or record syntax.

**Exit.** Every accepted feature needs positive and negative grammar tests, engine parity, idempotent formatting, REPL, LSP and bilingual documentation. Existing examples work unchanged. Experiments stay outside the default language.

## 4. v2.14.0 | Tasks, cancellation and ownership

1. Specify owner, shutdown and repeated release for network, process and numeric handles. Measure outstanding resources after success, failure and cancellation.
2. Start with timers, waiting, timeouts and bounded task groups. Specify failure propagation to siblings and finally blocks. Use a bounded worker queue for blocking I/O. Measure process isolation for parallel CPU work separately.
3. Prototype contextual async and await syntax only once these semantics hold. Suspended VM frames and the Python path must agree on cancellation and traces. Include cancellation during SQLite transactions and connection shutdown.

**Exit.** Deterministic fake-clock tests, slow loopback clients and 1,000 create/cancel cycles. Pending tasks, handles and workers return to baseline. Report latency, queue size and peak memory at single and concurrent load.

## 5. v2.15.0 | Packages and standard library

1. Unify resolution for the runtime, CLI and LSP. Preserve standard library precedence, package initialization, dotted names and cycle reporting.
2. Prototype a manifest and version constraints with local dependencies. Lock direct and transitive versions, sources and integrity information. Show dependency chains on conflict. Deliver offline caching and atomic installs before deciding on a remote registry.
3. Expand paths, streaming CSV/JSON, dates and time zones. Document encoding and missing values. Disable network downloads and installation hooks by default.

**Exit.** Two clean directories resolve the same dependency tree. Test offline reinstall, corrupt archives, conflicts, interruption, rollback and Windows paths. Single scripts continue to run without a manifest.

## 6. v2.16.0 | Compiler and native feasibility

Depends on 12E and language conformance tests. Prototyping can proceed independently of packaging.

- Model basic blocks, branches, types, effects, error edges and source spans. Start with pure integer functions and loops.
- Reject invalid targets, missing definitions and broken source maps. Measure folding, dead-code removal and small-function inlining independently. Preserve traces in debug and profile modes.
- Isolate the ahead-of-time prototype from default installs. Fall back before side effects on overflow or unsupported types. Include compilation, binary size, call boundaries, cold startup and memory in cost. Consider JIT separately only if profiles justify it.

**Decision.** Compare at least three distinct compute workloads with the default Bibo engine. Require a geometric mean speedup of 1.5x on warm workloads, equivalent results and a documented break-even call count before considering a new default. A negative result can close the experiment. An independent implementation still requires memory management, loading, error semantics and FFI.

## 7. v3.0.0 | Compatibility and migration

Start a major release only for an approved incompatibility under the [versioning policy](versioning.md). No breaking change is approved today. Candidates include shared mutable defaults, resource ownership and ambiguous conversions. Record user benefit, affected programs, a compatible alternative and rollback for each.

| Phase | Required evidence |
|---|---|
| Last 2.x | Deprecation warnings, scanner reporting files and lines, old/new examples. |
| Alpha | Diff-only migration preview, explicit opt-in for edits, manual flags for ambiguity and idempotent reruns. |
| Beta | Freeze grammar, standard library surface and any ABI. Compare original and migrated examples on both engines. |
| Candidate | Clean install, upgrade, rollback preserving user data, 2.x support decision and bilingual migration guide. |
| Decision | Block on unexplained differences or data loss risk. Continue compatible 2.x releases if no break is needed. |

## 8. Verification for every release

- Supply a minimal Bibo program, expected result, negative example and engine comparison. Independent expectations catch defects shared by both engines.
- Compare output, exit status, error kind, message, line, column and call trace. Minimize failures into permanent examples.
- Keep the current supported Python matrix on Windows, Linux and macOS. Local Windows runs cover only one environment.
- Record the baseline, interpreter, machine, warm-up, repetitions, raw samples and output checks. Separate timings from memory tracing. See the [first comparison](core-212.md) and [regression suite](../tests/test_v212.py).
- Check source, packages, installer, examples and offline documentation for agreement. Publication and social promotion are separate decisions.
