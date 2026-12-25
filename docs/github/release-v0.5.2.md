# GitHub release: v0.5.2

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.5.2`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.2.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.5.2 - Code Runner support and a missing-Bibo hint in VS Code

---

## What's new

Pressing Code Runner's **Run Code** button on a `.bibo` file used to show "Code
language not supported or defined." That message is hardcoded in Code Runner
and cannot be changed by another extension, so this release makes Code Runner
work with `.bibo` files instead. The VS Code extension is now version 0.2.0.

### Added

- Code Runner support in the VS Code extension. When Code Runner is installed
  and a `.bibo` file is opened, the extension adds `".bibo": "bibo"` to
  `code-runner.executorMapByFileExtension` in your user settings, unless you
  already have a `.bibo` entry in user, workspace or folder settings. Code
  Runner's other defaults stay as they are. A one-time message explains the
  setup.
- Code Runner runs commands in its Output panel by default, where `input()`
  does not work. For programs that read input, set `code-runner.runInTerminal`
  to `true` or use the Bibo play button, which always opens a terminal.
- A missing-Bibo warning. If Bibo itself is not installed (for example when
  only the extension is installed), the Bibo play button and **Bibo: Open Bibo
  REPL** show "Bibo is not installed. Download BiboSetup.exe from
  https://github.com/axdeshwid/bibo/releases/latest, run it, then try again."
  with an **Open download page** button.
- `tools/test_vscode_extension.js` now has 11 checks (was 7): PATH lookup for
  `bibo`, detection of an existing Code Runner entry, and a check that the
  extension does not override Code Runner's default configuration. The Code
  Runner setup was also tested inside VS Code with a temporary profile.

### How to use it

1. Download `BiboSetup.exe` and double-click it. Leave the tick box "Install
   the Bibo extension for VS Code" selected if you use VS Code.
2. If VS Code was open, close and open it again, or run **Developer: Reload
   Window**.
3. Open a `.bibo` file. The Bibo play button runs it in a terminal. If Code
   Runner is installed, its **Run Code** button also runs the file; the first
   time, Bibo adds the `.bibo` entry to your Code Runner settings and shows a
   short message.

You can also install the extension without the installer: download
`bibo-0.2.0.vsix` and run

```bash
code --install-extension bibo-0.2.0.vsix
```

or use **Extensions: Install from VSIX...** in VS Code.

For Code Runner, `bibo` must be on PATH. `BiboSetup.exe` adds it. If you use
the project source folder without installing, the Bibo play button still finds
`bibo.cmd` in the project, while Code Runner needs its `.bibo` entry changed
to your `bibo.cmd` path.

### Unchanged

- The language, compiler, VM and standard library are the same as in v0.5.0.
- The Python test suite still has 390 tests, and all of them pass.
- Speed is unchanged: recursive `fib(25)` takes 1.431 s against 0.075 s for
  CPython 3.11 (about 19 times slower), and the 200,000-iteration `while` loop
  takes 0.758 s against 0.086 s (about 9 times slower).

### Upgrading from v0.5.1

Run the new `BiboSetup.exe` and install over the existing folder. It replaces
the VS Code extension with version 0.2.0. If you already set `.bibo` in Code
Runner's settings, that entry is left as it is.

**Compare:** [v0.5.1...v0.5.2](https://github.com/axdeshwid/bibo/compare/v0.5.1...v0.5.2)
