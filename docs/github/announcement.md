# Release post for v0.7.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.7.0: a faster backend, 7.6x faster fib and 5.8x faster loops

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.7.0, and this one is about
speed. There are no new language features; every program from v0.6.0 still
runs.

Until now, every Bibo program was compiled to bytecode and run by a stack VM
written in Python. That VM is easy to read and keeps the language rules in
one place, but it is slow: every instruction goes through a Python dispatch
loop. For v0.7.0 I added a second backend that compiles the same AST to
Python source and lets CPython run it. It is now the default.

```text
source -> tokens -> AST -> Python source -> CPython      (default)
                        -> bytecode -> stack VM          (--vm)
```

Bibo functions, locals, loops and closures become Python functions, locals,
loops and closures. Simple integer arithmetic and comparisons use a guarded
inline fast path. Calls to Bibo functions with the right argument count go
straight to the generated Python function. Everything else, like joining a
string with a number, strict equality, maps, lists and `try` / `catch`, calls
shared helpers so the error messages stay identical.

The old VM is still there as the semantic reference and the `--vm` fallback.
It also got faster: compare-and-jump fusion, inlined integer operations and
no frame allocation for leaf functions. Both engines now share
`bibo/runtime.py`.

You can see what the new backend generates:

```bash
bibo --emit-python examples/hello.bibo
bibo --vm examples/hello.bibo
```

The fast backend keeps a source map for every generated Python line. When a
program fails, it reports the same message, line, column, call trace and
module source as the VM. `tests/test_v07.py` checks that on every example,
benchmark, error case and module case, fuzzes 120 deterministic random
expressions in both engines, and checks tricky evaluation order. There are
now 546 Python tests.

Benchmarks on Windows with Python 3.11.6, best times with process startup
included:

| Benchmark | Bibo v0.6.0 | Bibo v0.7.0 fast | CPython 3.11 |
|---|---|---|---|
| `fib(25)` recursive | 1.644 s | 0.217 s | 0.078 s |
| `while` loop, 200,000 iterations | 1.092 s | 0.189 s | 0.090 s |
| 100,000 closure calls | 3.831 s | 0.340 s | 0.081 s |
| Map fill and lookup, 50,000 keys | 1.886 s | 0.305 s | 0.104 s |
| Empty program (startup) | 0.187 s | 0.106 s | 0.062 s |

`fib(25)` is 7.6x faster than v0.6.0 and the 200,000-iteration loop is 5.8x
faster. Bibo is now about 2 to 4 times slower than CPython on these programs
instead of 9 to 20 times slower. Startup went from 0.187 seconds to 0.106
seconds by removing heavy imports and `dataclasses` from the startup path.

Try it and tell me what you think:

1. Does the fast backend match the VM on your programs? If not, `--vm` lets
   you compare, and an issue with a small program would help a lot.
2. Which operations do you use most that could use a faster path next?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.7.0

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
