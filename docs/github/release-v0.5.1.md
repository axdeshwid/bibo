# GitHub release: v0.5.1

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.5.1`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.1.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.5.1 - a VS Code extension, installed by BiboSetup.exe

---

## What's new

Bibo now has a VS Code extension. `.bibo` files get syntax highlighting and a
play button that saves the file and runs it in a terminal, so programs that
read keyboard input with `input()` work. On Windows, `BiboSetup.exe` installs
the extension automatically when VS Code is found.

### Added

- VS Code extension `axdeshwid.bibo` in `tools/vscode/`:
  - `.bibo` language support and syntax highlighting for keywords, built-in
    functions, strings, numbers, comments (`#` and `//`) and operators;
  - a play button in the editor title for `.bibo` files and a **Run Bibo
    File** entry in the Explorer right-click menu. The file is saved and runs
    in a new terminal;
  - **Bibo: Open Bibo REPL** in the Command Palette;
  - the `bibo.executable` setting. When it is empty, the extension uses
    `bibo.cmd` from the Bibo project that contains the file, then `bibo.cmd`
    from the `BiboSetup.exe` install folder (`%LOCALAPPDATA%\Programs\Bibo`),
    then `bibo` from PATH.
- The installer now embeds the extension and adds it to VS Code (stable or
  Insiders) when VS Code is found. The setup window has a tick box for it,
  silent installs accept `/NOVSCODE` to skip it, and the uninstaller removes
  the extension again.
- `tools/build_vscode_extension.py` builds `dist/bibo-0.1.0.vsix` offline,
  with only Python. `tools/build_installer.py` rebuilds the extension and
  embeds both the payload and the extension in `dist/BiboSetup.exe`.
- `tools/test_vscode_extension.js` has 7 Node.js checks for launcher
  detection and argument quoting.

### How to use it

1. Download `BiboSetup.exe` and double-click it. Leave the tick box
   "Install the Bibo extension for VS Code" selected if you use VS Code.
2. If VS Code was open, close and open it again, or run **Developer: Reload
   Window**.
3. Open a `.bibo` file such as `%LOCALAPPDATA%\Programs\Bibo\examples\hello.bibo`.
   The file is colored and a play button appears in the editor title. Click it
   to run the program in a terminal.

You can also install the extension without the installer: download
`bibo-0.1.0.vsix` and run

```bash
code --install-extension bibo-0.1.0.vsix
```

or use **Extensions: Install from VSIX...** in VS Code.

Note: the separate Code Runner extension still does not know `.bibo` files.
Its **Run Code** button shows "Code language not supported or defined." Use
the Bibo play button instead; the installation notes and README explain this.

### Unchanged

- The language, compiler, VM and standard library are the same as in v0.5.0.
- The Python test suite still has 390 tests, and all of them pass.
- Speed is unchanged: recursive `fib(25)` takes 1.431 s against 0.075 s for
  CPython 3.11 (about 19 times slower), and the 200,000-iteration `while` loop
  takes 0.758 s against 0.086 s (about 9 times slower).

### Upgrading from v0.5.0

Run the new `BiboSetup.exe` and install over the existing folder. The
extension is added to VS Code at the same time. To remove Bibo and the
extension, use the uninstaller as before.

**Compare:** [v0.5.0...v0.5.1](https://github.com/axdeshwid/bibo/compare/v0.5.0...v0.5.1)
