# Bibo for VS Code

Language support for the Bibo programming language (`.bibo` files).

- Syntax highlighting for keywords, built-in functions, strings, numbers, comments (`#` and `//`) and operators.
- A play button in the editor title that saves and runs the current `.bibo` file in a terminal. Programs that read keyboard input with `input()` work.
- **Bibo: Open Bibo REPL** command in the Command Palette to start the interactive shell.
- Right-click a `.bibo` file in the Explorer and choose **Run Bibo File**.

## Requirements

Bibo must be installed on your computer:

- with `BiboSetup.exe` (installs `bibo.cmd` to `%LOCALAPPDATA%\Programs\Bibo`), or
- from the project source folder with `bibo.cmd`, or
- with `pip install .`, which puts `bibo` on PATH.

The extension looks for the launcher automatically. To use a different one, set `bibo.executable` in your settings:

```json
"bibo.executable": "C:\\path\\to\\bibo.cmd"
```

## Installing

`BiboSetup.exe` adds this extension automatically when VS Code is found. Without the installer, download `bibo-0.1.0.vsix` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and run `code --install-extension bibo-0.1.0.vsix`, or use **Extensions: Install from VSIX...** in VS Code. If the play button does not appear after installing, close and reopen VS Code or run **Developer: Reload Window**.

## Running a file

1. Open a `.bibo` file.
2. Click the play button in the editor title or run **Bibo: Run Bibo File** from the Command Palette.
3. The file is saved and runs in a new terminal named `Bibo: filename.bibo`.

To run from the keyboard without clicking, you can add your own shortcut in **File > Preferences > Keyboard Shortcuts** for the `bibo.runFile` command.

## Code Runner users

The separate Code Runner extension does not know `.bibo` files. Its own play button shows "Code language not supported or defined." Use the Bibo play button instead. If you added a `.bibo` entry to Code Runner's settings, you can remove it. Installing this extension gives `.bibo` files their own language, highlighting and run button, so Code Runner is not needed for Bibo.

## License

MIT. Bibo is at https://github.com/axdeshwid/bibo.
