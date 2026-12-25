# Release post for v0.5.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.5.0: modules, a standard library written in Bibo, and a Windows installer

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.5.0.

Bibo can now use code from other files. `import math` loads a module,
`name.member` reads its public names, and the standard library (`math`, `text`,
`lists`, `random`) is written in Bibo itself, so it runs on the same compiler
and virtual machine as your own programs. The implementation is about 3,300
lines of Python with no dependencies, the standard library is about 720 lines
of Bibo, and there are 390 tests.

```bibo
import math
import text as t
from lists import sort
import random

print(math.sqrt(144))
print(t.upper("bibo"))
print(sort([3, 1, 2]))

random.seed(99)
print(random.randint(1, 6))
```

Output:

```text
12
BIBO
[1, 2, 3]
4
```

For Windows there is now `BiboSetup.exe` attached to the release. It checks
for Python 3.10 or newer, extracts Bibo to `%LOCALAPPDATA%\Programs\Bibo`,
adds that folder to your user PATH, creates a Start Menu shortcut and
registers an uninstaller. It does not bundle or download Python; if Python is
missing it offers a button to open python.org. From a clone of the repository,
`pip install .` installs the same `bibo` command.

On recursive `fib(25)` this version takes 1.431 seconds against 0.075 seconds
for CPython 3.11, about 19 times slower. The 200,000-iteration while loop takes
0.758 seconds against 0.086 seconds, about 9 times slower. The compiler and
virtual machine did not change in this release, so speed is about the same as
v0.4.0. Every Bibo instruction is still executed by Python code.

I'd like two kinds of feedback:

1. If you tried the modules or the standard library, which function or error
   message was confusing or missing?
2. What should come next: maps and sets, more list and string helpers, or
   editor syntax highlighting and a web playground?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.5.0

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
