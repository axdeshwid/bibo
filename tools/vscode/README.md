# Bibo for VS Code

Language support for the Bibo programming language (`.bibo` files).

- Syntax highlighting for keywords (`try` and `catch` too), built-in functions, strings, numbers, comments (`#` and `//`), `**`, augmented assignment operators and comparison operators.
- Bibo file icon for `.bibo` files in the Explorer: the teal `[B]` logo in light and dark themes.
- A play button in the editor title that saves and runs the current `.bibo` file in a terminal. Programs that read keyboard input with `input()` work.
- **Bibo: Open Bibo REPL** command in the Command Palette to start the interactive shell.
- Right-click a `.bibo` file in the Explorer and choose **Run Bibo File**.
- Code Runner support: Code Runner's **Run Code** button runs `.bibo` files too.

## Requirements

Bibo must be installed on your computer:

- with `BiboSetup.exe` (installs `bibo.cmd` to `%LOCALAPPDATA%\Programs\Bibo`), or
- from the project source folder with `bibo.cmd`, or
- with `pip install .`, which puts `bibo` on PATH.

The extension looks for the launcher automatically. To use a different one, set `bibo.executable` in your settings:

```json
"bibo.executable": "C:\\path\\to\\bibo.cmd"
```

If Bibo is not installed at all, the play button and **Bibo: Open Bibo REPL** show a warning with the download link and an **Open download page** button.

## Installing

`BiboSetup.exe` adds this extension automatically when VS Code is found. Without the installer, download `bibo-0.8.1.vsix` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and run `code --install-extension bibo-0.8.1.vsix`, or use **Extensions: Install from VSIX...** in VS Code.

Version 0.8.0 starts the Bibo language server (`bibo lsp`) for diagnostics, completion, hover, document symbols, go to definition and formatting. Turn it off with the `bibo.lsp` setting if needed.

The TextMate grammar in `syntaxes/bibo.tmLanguage.json` is also maintained in the standalone [axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar) repository for use with github/linguist. If the play button does not appear after installing, close and reopen VS Code or run **Developer: Reload Window**.

## Running a file

1. Open a `.bibo` file.
2. Click the play button in the editor title or run **Bibo: Run Bibo File** from the Command Palette.
3. The file is saved and runs in a new terminal named `Bibo: filename.bibo`.

To run from the keyboard without clicking, you can add your own shortcut in **File > Preferences > Keyboard Shortcuts** for the `bibo.runFile` command.

## Code Runner users

When Code Runner is installed, opening a `.bibo` file makes this extension add a `.bibo` entry to `code-runner.executorMapByFileExtension` in your user settings, unless you already have a `.bibo` entry in user, workspace or folder settings. Code Runner's other defaults stay as they are, so its **Run Code** button runs Bibo on the file instead of showing "Code language not supported or defined."

The entry uses the same launcher the play button uses: `bibo.executable`, `bibo.cmd` in the open Bibo project, `bibo.cmd` in the `BiboSetup.exe` install folder, or `bibo` from PATH. Paths with spaces are quoted. If you later move the project or install folder, remove the `.bibo` entry from your user settings once and reopen a `.bibo` file so the extension can add the new path.

Code Runner runs commands in its Output panel by default, where `input()` does not work. For programs that read input, set `code-runner.runInTerminal` to `true` or use the Bibo play button, which always opens a terminal.

## License

MIT. Bibo is at https://github.com/axdeshwid/bibo.
