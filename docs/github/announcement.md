# Release post for v0.5.2 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.5.2: Code Runner support in VS Code and a download hint when Bibo is missing

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.5.2, and it is a small one
for the VS Code extension (version 0.2.0).

Pressing Code Runner's **Run Code** button on a `.bibo` file used to show
"Code language not supported or defined." That text is inside Code Runner, so
our extension cannot rewrite it. Instead, the Bibo extension now makes Code
Runner work with `.bibo` files: when Code Runner is installed and you open a
`.bibo` file, it adds `".bibo": "bibo"` to `code-runner.executorMapByFileExtension`
in your user settings, unless you already set a `.bibo` entry. Code Runner's
other defaults are kept. Its **Run Code** button then runs the file. Code
Runner uses its Output panel by default, where `input()` does not work, so for
programs that read input either set `code-runner.runInTerminal` to `true` or
use the Bibo play button.

The second change is the "Bibo is not installed" case. If you installed only
the VS Code extension and not Bibo itself, the Bibo play button and **Bibo:
Open Bibo REPL** now show:

```text
Bibo is not installed. Download BiboSetup.exe from
https://github.com/axdeshwid/bibo/releases/latest, run it, then try again.
```

with an **Open download page** button. Before, they opened a terminal that
just said `bibo` was not found.

The Python tests still number 390 and pass. The extension checks in
`tools/test_vscode_extension.js` went from 7 to 11 (PATH lookup, detection of
an existing Code Runner entry, and a check that Code Runner's default
configuration is not overridden). I also tested the Code Runner setup inside
VS Code with a temporary profile: a `.bibo` file got the `.bibo` executor, and
Code Runner's own 36 other file-extension mappings stayed in place.

The language, compiler, VM and standard library did not change. Speed numbers
from v0.5.0 still apply: recursive `fib(25)` takes 1.431 seconds against 0.075
seconds for CPython 3.11, and the 200,000-iteration while loop takes 0.758
seconds against 0.086 seconds.

If you try it, I'd like to know:

1. Did Code Runner's **Run Code** button run your `.bibo` file after you opened
   it in VS Code? Which Code Runner version and VS Code version do you use?
2. If you skipped BiboSetup.exe and only installed the extension, did the
   download hint appear on the Bibo play button?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.5.2

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
