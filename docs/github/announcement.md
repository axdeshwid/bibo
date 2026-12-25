# First post (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** I'm building a small programming language called Bibo

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.4.0.

Bibo now runs on a bytecode compiler and a small stack VM instead of walking
the syntax tree. It also became more relaxed to write: indentation is free,
lines continue after operators, conditions accept any value, `+` joins text
with numbers and `*` repeats text and lists. The implementation is about 2,890
lines of Python with no dependencies and 344 tests.

```bibo
name = "Bibo"
age =
    3 +
    4
print("Hello, " + name + "! Age: " + age)

if "ready" and [1, 2] {
    print("ready: " + "ok" * 2)
} elif
    false
{
    print("never")
}
```

On recursive `fib(25)` this version is about 2.7x faster than v0.3.0, and the
200,000-iteration while loop is about 2.6x faster. It is still about 18 times
slower than CPython on `fib(25)` and 9 times slower on the loop, because every
Bibo instruction is executed by Python code.

I'd like two kinds of feedback:

1. If you tried it, which error message or example was confusing?
2. What should come next: maps, more string functions, or modules?

Repo: https://github.com/axdeshwid/bibo

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
