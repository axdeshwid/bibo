# Bibo IDE (`bibo ide`)

`bibo ide` is a dark, Visual Studio-inspired workspace for the Bibo programming
language. It is built with Tkinter and only Python's standard library, and
turns the command-line tools into one focused application: a multi-tab editor
with syntax highlighting and a minimap, project creation under a single
projects folder, an Explorer with inline file and folder management,
project-wide search, a Welcome page, a Ctrl+P quick open palette, an integrated
Bibo terminal, a running Output panel, a Problems table, a debug console and a
debugger that runs to the first breakpoint. The official Bibo `[B]` logo appears
in the window icon, the top bar, the Welcome page, the Bibo Docs view and the
About dialog.

## Starting the IDE

```bash
bibo ide                         # Welcome page
bibo ide examples/hello.bibo     # open a file; its folder becomes the workspace
bibo ide --folder myproject      # open a project folder
bibo ide src/main.bibo --folder myproject
bibo ide --help
```

From a source checkout use `python -m bibo ide`. On a machine without Tkinter
or without a graphical display the command prints an error and exits with
status 2; use `bibo debug`, `bibo repl` or the VS Code extension there.

The window is organised like a small Visual Studio:

1. **Top bar:** Bibo logo, menu buttons (`File`, `Edit`, `View`, `Run`,
   `Terminal`, `Help`) with dark dropdown menus, and a `Search files Ctrl+P`
   button on the right. The Bibo icon is also the window icon.
2. **Toolbar:** icon buttons for New, Open File, Open Folder, Save, Save All,
   Run, Run on VM, Debug, Stop, Check, Format, Search and Manual, with hover
   tooltips and enabled/disabled states.
3. **Activity bar (left):** Explorer, Search, Run and Debug, and Bibo Docs. The
   active view has a blue indicator. The gear at the bottom opens About.
4. **Side bar:** the selected activity view (folder tree and Outline, project
   search, run controls and breakpoints, or Bibo Docs with the logo and
   manual/API shortcuts).
5. **Editor area:** document tabs, the active editor with a line-number gutter,
   minimap and scrollbar, or the Welcome page when no file is open. The floating
   debug toolbar appears here while debugging, and the Find/Replace overlay
   docks at the top right.
6. **Bottom panel:** Output, Problems, Debug Console and Terminal tabs, opened
   by run/check/debug actions or with `Ctrl+J` / `Ctrl+backtick` and closed with the
   panel `×` button.
7. **Status bar (blue):** Bibo version and project folder on the left;
   debugging indicator; problem count, `Ln`/`Col`, `Spaces: 4`, `UTF-8`, `LF`
   and `Bibo` on the right. Click the position to go to a line, or the problem
   count to open Problems.

## Welcome page

With no file open the editor area shows a start page with the Bibo logo, quick
actions (New Project, Open File, Open Folder, Open Offline Manual, Python API
Docs), a Recent list, a keyboard shortcut card and the Bibo, Python and Tk
versions. Opening a file closes the start page; closing the last editor brings
it back. `Help -> Welcome` closes open editors (asking to save unsaved ones) to
return to it. `New File` (`Ctrl+N`) stays on the toolbar.

## Projects and where programs live

A Bibo program is just a folder on disk. New projects go under the **projects
folder**, `Bibo` inside the user's Documents folder: `Documents/Bibo`
(`C:\Users\<you>\Documents\Bibo`; on Windows the real Documents known folder is
used, including a OneDrive-redirected Documents folder, elsewhere
`~/Documents/Bibo`). The folder is created on first use.

- `File -> New Project...` (or the first button on the Welcome page) asks for a
  project name and creates `<projects folder>/<name>/main.bibo` with a small
  runnable starter program (`fn main()` that prints `Hello, Bibo!`). The new
  folder becomes the workspace, the file opens in a tab with syntax
  highlighting, and the status bar confirms where the project was created.
  Empty names, invalid characters, reserved Windows names and names that
  already exist are rejected inside the dark dialog.
- `File -> Open Projects Folder` opens the projects folder itself as the
  workspace, so every project appears as a subfolder in the Explorer.
- `File -> Open Folder...` opens any existing folder as the workspace; programs
  can live anywhere on disk (for example a folder on the Desktop or in another
  drive). Opening a single file without a folder uses the file's parent folder
  as the workspace.
- `New File` (`Ctrl+N`) starts an untitled buffer. While no folder is open, the
  Open dialogs and `Save As` (`Ctrl+Shift+S`) start in the projects folder, or
  in the most recent folder when one exists. Saving an untitled file outside
  any workspace adopts the file's folder as the workspace, so files appear in
  the Explorer right away.
- Inside a project, Explorer creates `.bibo` files and folders (double-click
  empty space, the header buttons or the right-click menu), `Ctrl+P` finds
  files by name and `Ctrl+Shift+F` searches the whole folder. `F5` runs the
  active file from its own folder, so local `import` statements resolve as
  usual.

## Explorer and Outline

- `File -> Open Folder...` (or the toolbar / Welcome button) opens a workspace.
  Opening a single file without a folder automatically uses the file's parent
  folder as the workspace.
- The Explorer tree shows folders and files; folders expand lazily on click,
  open with `Enter` or double-click, and open files load in an editor tab.
  Build and cache folders such as `.git`, `__pycache__`, `node_modules`,
  `_site`, `dist`, `build` and virtual environments are hidden. `.bibo` files
  use the Bibo logo icon; other files use a generic file icon.
- Header buttons collapse or refresh the tree and start a new folder or a new
  file. `File -> New File in Project Folder` (`Ctrl+Shift+N`) and
  `File -> New Folder in Project Folder` do the same from the menu.
- **Creating files and folders:** use the header buttons, double-click empty
  space in the Explorer, or right-click a file, folder or empty space and pick
  `New File` / `New Folder`. A dark inline text box appears inside the tree;
  type a name and press `Enter`. A file name without an extension gets
  `.bibo`; `Escape` or clicking elsewhere cancels an empty box. Invalid
  characters, reserved Windows names and names that already exist are rejected
  with a dialog and the box stays open for correction. The new file opens in an
  editor tab and is selected in the tree; a new folder is expanded and
  selected. Explorer rows placed under a folder create the item inside it;
  empty space targets the project root.
- **Renaming and deleting:** right-click a row (or press `F2` / `Delete`) for
  `Rename`, `Delete`, `Copy Path` and `Reveal in File Explorer`. Rename uses the
  same inline box; open documents and recent lists follow the new name, even
  when a folder is renamed. Delete asks for confirmation, removes files or
  folder trees, and closes clean tabs that pointed inside the deleted item.
  The workspace root itself cannot be renamed or deleted from the Explorer.
- A hint line under the tree repeats the two shortcuts: double-click empty
  space for a new file, right-click for everything else.
- The **Outline** section below the tree lists the top-level functions of the
  active file with parentheses after their names. Double-click a function to
  jump to its line; the number at the right is the function count.
- `Ctrl+B` hides or shows the side bar. Clicking the active activity icon also
  toggles it.

## Editor

- **Document tabs:** several files and untitled buffers can be open at once.
  The active tab is highlighted with a blue line; the close `×` appears on
  hover, middle-click closes a tab, and an orange dot marks unsaved changes.
  `Ctrl+W` closes the active editor; the last closed editor falls back to its
  neighbour or the Welcome page.
- **Syntax highlighting:** keywords, built-in functions, strings including
  f-strings, numbers, comments (`#` and `//`), operators and brackets use a
  dark Visual Studio-style palette. The scanner tolerates incomplete input.
- **Gutter:** line numbers, the current line in a brighter colour, red dots for
  breakpoints, a yellow arrow for the line where the debugger is stopped, and
  red/yellow dots for error and warning lines. Clicking the gutter toggles a
  breakpoint.
- **Minimap:** a narrow overview on the right shows a simplified colour map of
  the code and a viewport box. Click or drag in the minimap to scroll.
- **Bracket matching** highlights the matching `()`, `[]` or `{}` around the
  cursor, ignoring brackets inside strings and comments.
- **Auto-indent:** Enter after a line ending in `{` indents by four spaces;
  pressing Enter before `}` creates an indented blank line and puts the brace at
  the outer indent. Enter on a line starting with a closing bracket dedents it.
- **Tab / Shift+Tab** indent or dedent the selected lines (or insert/remove
  four spaces at the cursor).
- **Toggle comment** (`Ctrl+/`) adds or removes `# ` on the selected lines.
- **Zoom** with `Ctrl+=`, `Ctrl+-`, `Ctrl+0` or `Ctrl+mouse wheel`. The chosen
  size, recent files and folders, and window geometry are stored in
  `~/.bibo-ide.json` and restored on the next start.
- **Save:** `Ctrl+S` saves the active file, `Ctrl+Shift+S` saves as, and
  `Ctrl+Alt+S` saves every modified file. New files default to `Untitled-N`.
  Saving writes UTF-8 with `\n` line endings and adds a missing trailing
  newline. Unsaved changes are protected by a dark Save / Don't Save / Cancel
  dialog when closing an editor or the window.

## Find and replace

`Ctrl+F` opens a dark Find/Replace overlay at the top right of the editor:

- **Find** searches from the cursor and wraps around; `Enter` finds the next
  match, `Shift+Enter` the previous one, and `↑`/`↓` buttons do the same.
- **Aa** toggles case sensitivity; all matches in the active file are
  highlighted while the bar is open.
- **Replace All** replaces every occurrence in the active buffer.
- `Escape` or `×` closes the bar and clears the highlights.

## Quick open

`Ctrl+P` (or the top-bar `Search files` button) opens a centered quick open
palette. Typing filters project files by name and path; file names that start
with the typed text rank first. Use `↑`/`↓` to choose and `Enter` (or
double-click) to open the file in a tab. `Escape` closes the palette. The same
file list powers the Explorer; hidden folders and binary suffixes are skipped.

## Project search

The **Search** view (`Ctrl+Shift+F`) searches every text file in the project
folder for a term and shows results grouped by file with line numbers and
snippets. **Aa** enables case-sensitive search. Double-click a result to open
the file and jump to the line and column. Build/cache folders are skipped and
very large files are ignored; the result limit is 200 matches.

## Running programs

- **F5** runs the active file on the fast Python backend in a child process,
  after saving it if needed. The Output panel opens automatically with a header
  such as `> bibo --python main.bibo (fast Python backend)`, the program output
  and a green `[program exited with code N]` line (red for a non-zero code).
- **Ctrl+F5** runs the same file on the reference VM (`--vm`).
- **Shift+F5**, the toolbar Stop button or `Run -> Stop` terminates the running
  program without closing the IDE.
- Programs run with the file's folder as the working directory and Bibo's
  standard environment, so local imports behave like on the command line. The
  Output panel is not a terminal: `input()` in a program run with F5 is not
  interactive. Use the Terminal tab or a real terminal/VS Code play button for
  keyboard input.
- The **Run and Debug** view provides the same Run, Debug, Run on VM and Stop
  actions plus the breakpoint list.

## Checking and formatting

- **F6 Check (lint)** runs the linter on the active buffer, fills the Problems
  table (severity icon, description, file, line, code) and shows the count in
  the tab title, status bar and panel footer. Problem lines are tinted in the
  editor and marked with red or yellow dots in the gutter. Double-click a row to
  jump to the problem. Syntax errors appear as `E001` with their line and column.
  Warnings are W001 to W005, the same codes as `bibo lint`.
- **F7 Format** runs the canonical Bibo formatter on the active buffer and
  re-checks it afterwards. If the buffer has a syntax error the Problems panel
  opens and the text is left untouched; if it is already formatted the status
  bar says so.

## Terminal (Bibo REPL)

The **Terminal** tab (`Ctrl+backtick` or `View -> Terminal`) runs the normal Bibo REPL
in a child process, so it behaves like typing `bibo` in a terminal:

- Expressions print their value, statements run immediately, and variables and
  functions persist between lines.
- Multi-line blocks use the `  ... ` continuation prompt; meta commands
  `:help`, `:vars`, `:quit` and `:exit` work, and `exit()` closes the REPL.
- Commands you type appear after `bibo> ` in the transcript. `Up`/`Down` walk
  the history of the IDE session; **Restart** starts a fresh REPL process.
- If the REPL exits, the transcript shows its exit code; press Restart.

## Debugger

- **F8 Debug** saves the active file and starts `bibo debug` on the reference
  VM in a child process, passing every gutter breakpoint of the active file
  with `--break LINE`. Like Visual Studio, the session automatically runs to
  the first breakpoint; if there is none the program runs to completion.
- When the debugger stops, the editor highlights the line with a yellow
  background and gutter arrow, the floating debug toolbar appears at the top
  centre of the editor (`Paused at file:line`), the Debug Console tab opens and
  the status bar shows `Debugging`. The debug command box and quick buttons
  become active. **Locals**, **Globals**, **Stack** and **Quit** are in the
  console; the floating toolbar has **Continue** (`F5`), **Step Over** (`F10`),
  **Step Into** (`F11`) and **Stop** (`Shift+F5` with the mouse or toolbar).
- The command box accepts any `bibo debug` command, for example `break 12`,
  `print total`, `list` or `locals`. Breakpoints can also be toggled from the
  gutter/`F9` before starting or shown in the Run and Debug side view (click to
  jump, `Delete` to remove, **Remove All** to clear every breakpoint in every
  open file).
- Finishing or stopping the debugger clears the stopped-line highlight, hides
  the floating toolbar, clears the `Debugging` status and appends the exit code
  to the Debug Console.

## Bibo Docs view and Help menu

The **Bibo Docs** activity icon opens a sidebar with the Bibo logo, the IDE
version and Python version, and buttons for **Open Offline Manual**, **Python
API Docs**, **Language Guide**, **Website** and **About Bibo IDE**. The Help
menu repeats these actions, opens the Welcome page and has About.

- `Open Offline Manual` starts the `bibo docs` server on a free loopback port
  inside the IDE process and opens the manual in the browser; `Language Guide`
  opens the language page. The server stops when the IDE closes.
- `Python API Docs` starts the `bibo docs api` server (shared with the manual)
  and opens the module index for the `bibo` Python package.
- `Website` opens the public Bibo site.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `F5` | Run on the fast backend; continue when paused in the debugger |
| `Ctrl+F5` | Run on the reference VM |
| `Shift+F5` | Stop the running program or debugger |
| `F6` | Check the active file with the linter |
| `F7` | Format the document |
| `F8` | Debug on the VM (runs to the first breakpoint) |
| `F9` | Toggle a breakpoint on the current line |
| `F10` / `F11` | Step over / step into while debugging |
| `Ctrl+N` / `Ctrl+O` / `Ctrl+S` | New file, open file, save |
| `Ctrl+Shift+N` | New file in the project folder (Explorer inline box) |
| `F2` / `Delete` | Rename / delete the selected Explorer item |
| `Ctrl+Shift+S` / `Ctrl+Alt+S` | Save as / save all |
| `Ctrl+W` | Close the active editor |
| `Ctrl+P` | Quick open a file in the project folder |
| `Ctrl+F` / `Ctrl+G` | Find/replace, go to line |
| `Ctrl+/` | Toggle comment on selected lines |
| `Ctrl+B` / `Ctrl+J` | Toggle side bar / bottom panel |
| `Ctrl+Shift+E/F/D/M` | Explorer, Search, Run and Debug, Problems |
| `Ctrl+backtick` | Terminal (Bibo REPL) |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | Zoom editor in, out, reset |
| `Ctrl+Q` | Quit (asks to save unsaved files) |

## How it is built

- `bibo/ide.py` contains the pure helpers that can be imported and tested
  without Tkinter (`highlight_source`, `outline_source`, `lint_diagnostics`,
  `format_document`, `matching_bracket`, `quick_open_files`, `search_project`,
  `normalize_project_entry_name`, `create_project_entry`, `rename_project_entry`,
  `delete_project_entry`, `documents_directory`, `default_projects_root`,
  `create_project`, `PROJECT_STARTER`, `bibo_command`, `bibo_environment`), the
  `EditorDocument` tab model, the `BiboIDE` window and `run_ide`.
- `bibo/ide_ui.py` contains the dark theme palette, syntax colours, asset
  cache, tooltip, flat button, canvas tab strip, popup menu, find/replace bar,
  quick open palette and dark dialogs. It does not import Tkinter at import
  time; the GUI entry point passes the `tkinter` modules in, so `bibo.ide` and
  `bibo.ide_ui` work on headless machines and in `bibo docs api`.
- `bibo/assets/` ships the official `[B]` logo (`bibo.ico`, `logo-24.png` to
  `logo-256.png`) and a set of PNG toolbar/activity/tab icons. They are loaded
  through `tk.PhotoImage`; no Pillow or other package is required at runtime.
  The assets are listed in `pyproject.toml` package data for wheels.

Processes:

- Run, Debug and Terminal use `sys.executable -m bibo ...` child processes with
  the package root prepended to `PYTHONPATH` and UTF-8 I/O, in the file's or
  project folder.
- Reader threads push decoded text and exit codes into `queue.Queue` objects;
  the Tk main thread drains them with `after`. No Tk call happens from a worker
  thread. All child processes and the manual/API servers are stopped and their
  streams closed when the IDE closes.

Tests:

`tests/test_ide.py` covers the pure helpers (highlighting, outline, linting,
formatting, bracket matching, project file helpers, project search, project
creation and starter program, logo/icon assets and the CLI) on every platform.
When a display is available it also drives the real Tk window: tabs, editor
edits, minimap, find/replace, quick open, lint/format, run on both backends,
terminal, debugger (auto-run to the breakpoint, step, continue, exit), Explorer
(inline create, rename, delete), New Project and the projects folder, project
search, side bar and panel toggling, menus, zoom and the unsaved-changes flow.
On headless CI those GUI tests are skipped while the helper tests still run.

## Limits and notes

- Tkinter and a graphical display are required. A terminal-only session can
  use `bibo debug`, `bibo lint`, `bibo fmt`, `bibo profile` and `bibo docs`.
- The IDE is a single-window, dark-themed editor. It has no split editor groups,
  no project tree drag-and-drop, no extensions marketplace, and the Tk editor
  intentionally omits calltips and semantic completion; the VS Code extension
  with `bibo lsp` provides completion, hover, go-to-definition and formatting
  for larger projects.
- Programs run in child processes; the Output panel is not a terminal and does
  not provide interactive `input()`. The Terminal tab and a real terminal/VS
  Code play button cover interactive programs.
- The minimap is a simplified line/colour overview, not a pixel-perfect text
  preview. Find/replace works on the active buffer and replaces all matches in
  one pass.
- `bibo ide` state is stored per user in `~/.bibo-ide.json` (recent files and
  folders, window geometry, editor font size). Pass a different home or remove
  the file to reset the workspace.

See also [docs/offline-docs.md](offline-docs.md) for the manual and Python API
reference, [docs/debug-profile.md](debug-profile.md) for the command-line
debugger and profiler, and [docs/language.md](language.md) for the language.
