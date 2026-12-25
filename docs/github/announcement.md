# Release post for v0.5.1 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.5.1: a VS Code extension, installed by BiboSetup.exe

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.5.1.

Bibo now has a VS Code extension. `.bibo` files get syntax highlighting, and a
play button in the editor title saves the file and runs it in a terminal, so
programs that use `input()` work. There is also a **Bibo: Open Bibo REPL**
command in the Command Palette. The extension lives in `vscode/` in the
repository and is built without npm or vsce: `tools/build_vscode_extension.py`
packs `dist/bibo-0.1.0.vsix` with only Python.

On Windows, the new `BiboSetup.exe` installs the extension for you when it
finds VS Code (stable or Insiders). The setup window has a tick box for it,
silent installs accept `/NOVSCODE` to skip it, and the uninstaller removes the
extension again. If VS Code is not found, or you do not use the installer, the
`bibo-0.1.0.vsix` file attached to this release installs with
`code --install-extension bibo-0.1.0.vsix`.

One thing to know: the separate Code Runner extension still does not recognise
`.bibo` files, so its **Run Code** button shows "Code language not supported or
defined." Use Bibo's own play button instead.

The language, compiler, VM and standard library are the same as in v0.5.0. The
Python test suite still has 390 tests, and the extension has 7 checks of its
own in `tools/test_vscode_extension.js` (launcher detection and argument
quoting). Speed is unchanged: on recursive `fib(25)` Bibo takes 1.431 seconds
against 0.075 seconds for CPython 3.11, about 19 times slower, and the
200,000-iteration while loop takes 0.758 seconds against 0.086 seconds, about 9
times slower.

I'd like two kinds of feedback:

1. If you tried the VS Code extension, did the play button run your file? Which
   VS Code version and operating system did you use?
2. What should come next: maps and sets, more list and string helpers, or a web
   playground?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.5.1

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
