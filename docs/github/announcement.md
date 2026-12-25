# Release post for v0.6.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.6.0: maps, slicing, try/catch, f-strings and files

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.6.0, the largest language
update so far.

When I wrote down what Bibo still lacked, the list was long: maps, slicing,
`+=`, `in`, `**`, default parameters, unpacking, f-strings, multi-line
strings, a way to catch errors and a way to read and write files. v0.6.0 has
all of them.

```bibo
import maps

scores = {"Ada": 90, "Sam": 75, "Lee": 84}
scores["Sam"] = 80
scores["Kai"] = 88

for name in scores {
    print(f"{name}: {scores[name]}")
}
print("names:", maps.keys(scores))
```

Maps use string keys and keep insertion order. `maps` adds `keys`, `values`,
`items`, `get` and `remove`. Slicing works on lists and strings
(`items[1:3]`, `text[:2]`, negative positions). `for n in range(...)` now
iterates lazily and no longer builds a list first.

Errors can be caught:

```bibo
try {
    print(10 / 0)
} catch err {
    print("Error:", err)   # Error: Division by zero is not allowed.
}
```

Uncaught errors now list the calls that led to them (`called from line 5, in
run`) and suggest a close name for typos (`Did you mean 'total'?`).

Other additions: default parameters (`fn greet(name, greeting = "Hello")`),
unpacking (`a, b = [1, 2]`), f-strings (`f"Hello, {name}!"`), triple-quoted
strings that span lines, a `files` module (`read`, `write`, `append`,
`exists`), `args` with the command-line arguments after the script name,
`exit(code)`, and `is_number(value)`. The standard library grew with
`lists.map/filter/reduce/zip`, `text.slice/count/title/pad_left/pad_right/lines`
and `math.idiv`.

One conflict I did not work around: Bibo has used `//` for comments since the
first release, so `7 // 2` stays a comment and floor division is
`math.idiv(7, 2)`. Slice steps (`items[::2]`) and slice assignment are also
not in this release. The README lists every remaining limit.

There are now 516 Python tests, 123 of them new in `tests/test_v06.py`. The
Windows installer includes VS Code extension 0.3.0, which highlights `try`,
`catch`, `is_number`, `exit`, `**` and `+=` and friends.

Benchmarks on Windows with Python 3.11.6, best of 3 runs with process startup
included: recursive `fib(25)` takes 1.657 seconds against 0.081 seconds for
CPython 3.11 (about 20 times slower), and the 200,000-iteration while loop
takes 0.886 seconds against 0.094 seconds (about 9 times slower). The
benchmark programs use only `while`, functions and arithmetic; the run
happened while other programs were open on the same machine.

If you try it, I'd like to know:

1. Which feature made your program shorter or clearer?
2. What did you miss while writing it?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.6.0

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
