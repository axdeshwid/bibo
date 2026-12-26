# Release post for v0.11.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.11.0: sets, bitwise operators, slice steps, finally, and json and time modules

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.11.0, the language pack.

v0.11.0 adds the features that were next on the roadmap, all with the same
behaviour, errors and call traces on the fast backend and the reference VM:

- **Sets:** `{1, 2, 3}` with ordered printing and loops, `set()`, union `|`,
  intersection `&`, difference `-`, symmetric difference `^`, `add`,
  `remove`, `discard`, `len`, `in`, `for`, equality and `type(s) == "set"`.
  Sets hold numbers, text, booleans and null; `1` and `1.0` are the same item
  while `true` and `1` are different.
- **Bitwise operators:** `&`, `|`, `^`, `~`, `<<`, `>>` and their augmented
  forms on whole numbers, with Python-style precedence and clear errors for
  booleans, decimals and negative shift counts.
- **Slice steps:** `items[start:end:step]` for lists and strings, including
  `items[::-1]` and `items[::2]`.
- **`finally`:** `try { ... } catch err { ... } finally { ... }` and
  `try { ... } finally { ... }`. The finally block runs on errors, `return`,
  `break`, `continue` and `exit()`; a nested finally keeps the exact error
  line and call trace.
- **`json` module:** `json.parse`, `json.stringify`, `json.stringify(value,
  true)` and `json.pretty`.
- **`time` module:** `time.timestamp`, `time.today`, `time.now`,
  `time.clock` and `time.sleep`.
- **VS Code extension 0.4.0:** highlights `finally`, bitwise operators and the
  new set built-ins.

A small taste:

```bibo
import json

tags = {"bibo", "web", "bibo"}
print(tags | {"learning"})          # {"bibo", "web", "learning"}

fn safe_helper() {
    try {
        return 1 << 4
    } finally {
        print("cleanup always runs") # runs on return, errors and exit()
    }
}

print(safe_helper(), json.stringify({"slices": "abcdef"[::2]}))
```

The v0.10.0 website built by Bibo itself, its `bibo run` / `serve` / `test`
commands and the faster fast backend are all still here. The website showcase
and comparisons pages update from the repository automatically.

### Get it

- Windows installer: `BiboSetup.exe` (needs Python 3.10 or newer) and the
  `bibo-0.4.0.vsix` VS Code extension from the release page.
- From source: `bibo test` runs all 629 tests; `bibo test v11 -v` runs the
  new language pack group on both engines.

Thanks for following along. Feedback, bug reports and small examples are
welcome.
