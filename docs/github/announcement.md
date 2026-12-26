# Release post for v1.0.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v1.0.0 is here: first stable release, faster launcher and complete docs

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. Today Bibo reaches **v1.0.0**, its first stable
release.

Bibo is a small, readable language with no dependencies. The parser, bytecode
compiler, reference VM, fast Python backend, standard library, web toolkit,
templates and even the project website are in the repository, and every
feature is tested on both engines.

What is in 1.0:

- **A faster launcher:** `bibo/launcher.py` runs the CLI with `python -S`,
  without Python's `runpy` and `site` startup work. `bibo.cmd` uses it, and
  the installer puts it on PATH.
- **v1.0 speed results:** through the launcher, the fast backend runs the
  benchmark programs in 0.8x to 1.1x of CPython 3.11 (including startup) and
  starts in 0.055 s vs 0.057 s. The `python -m bibo` fallback is still there;
  its startup is 0.094 s (1.6x) because of `runpy`, and the docs report both
  rows.
- **The complete language:** maps, slicing with steps, sets, bitwise
  operators, `try` / `catch` / `finally`, closures, default parameters,
  unpacking, f-strings, lazy `range` loops and modules.
- **Ten standard library modules written in Bibo:** `math`, `text`, `lists`,
  `random`, `maps`, `files`, `json`, `time`, `web` and `sqlite`.
- **A small web toolkit:** route maps, safe escaping templates with
  inheritance, filters and `{% for %}...{% else %}`, static files, signed
  sessions, flash messages, middleware, custom error pages, uploads, body
  limits with 413 responses, CSRF helpers, password hashing/verification,
  SQLite and the Bibo Notes example app.
- **Tools:** VS Code extension 0.5.0, Windows installer `BiboSetup.exe`, the
  website built by Bibo itself at https://axdeshwid.github.io/bibo/, 646
  tests, and a release check that validates versions, docs, benchmarks and
  assets.

A small taste of the language:

```bibo
import json

fn safe_divide(a, b) {
    try {
        return a / b
    } catch err {
        return "error: " + err
    } finally {
        print("checked")
    }
}

tags = {"bibo", "web", "bibo", 1 << 3}
print(tags | {"learning"})
print(safe_divide(10, 2))
print(json.stringify({"slices": "abcdef"[::2]}))
```

### Get it

- Windows installer: `BiboSetup.exe` (needs Python 3.10 or newer) and the
  `bibo-0.5.0.vsix` VS Code extension from the release page.
- From source: `python -S bibo/launcher.py run examples/hello.bibo`, or the
  fallback `python -m bibo`.
- Run everything: `bibo test` runs all 646 tests; the website is rebuilt with
  `bibo run docs/website/site.bibo build _site`.

Thank you to everyone who followed along, tried the language, read the code
or pointed out mistakes. Ideas that are not part of 1.0 stay in the post-v1
parking area; the stable core is ready to use and learn from.
