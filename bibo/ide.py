"""Bibo IDE: a Visual Studio-inspired Tkinter editor, shell, runner and debugger.

``bibo ide [file.bibo] [--folder DIR]`` opens a dark, multi-tab workspace built
for Bibo:

- custom top menu bar, toolbar, activity bar, Explorer, Search, Run/Debug and
  Docs side bars;
- multi-document editor tabs, line numbers, Bibo syntax highlighting, a
  minimap, bracket matching, auto-indent, find/replace, go to line, comment
  toggle, linter problems and the canonical formatter;
- Run (fast backend), Run on VM, Check, Format, Debug (reference VM) and Stop,
  each in a child process so a stuck program cannot freeze the IDE;
- an integrated terminal running the Bibo REPL, a debug console with quick
  commands and a floating debug toolbar, a dark Problems table, an Output panel,
  a Welcome page, a Ctrl+P quick open palette and a project folder search;
- the Bibo logo in the window icon, top bar, Welcome page, Docs view and the
  About dialog.

Everything below the Tk layer is importable without Tkinter, so the helpers,
CLI and asset checks work on headless machines.
"""

from __future__ import annotations

import codecs
import json
import os
import platform
import queue
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from . import __version__
from . import ast_nodes as ast
from . import ide_ui as ui
from .errors import BiboSyntaxError
from .formatter import format_source, parse_for_format
from .lexer import KEYWORDS, Lexer
from .linter import Diagnostic, lint_source
from .parser import Parser
from .runtime import BUILTINS

COLORS = ui.COLORS
SYNTAX_COLORS = ui.SYNTAX_COLORS
PACKAGE_ROOT = Path(__file__).resolve().parent.parent
_PUBLIC_BUILTINS = frozenset(name for name in BUILTINS if not name.startswith("_"))
_NUMBER_RE = re.compile(r"0[xX][0-9a-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?")
_PAIRS = {"(": ")", "[": "]", "{": "}"}
_CLOSERS = {")": "(", "]": "[", "}": "{"}
_BREAK_RE = re.compile(r"Stopped at (?:.+?):(\d+) \[(?:breakpoint|step|next)\]")
_STOPPED_RE = re.compile(r"Stopped at ([^:\r\n]+):(\d+) \[(breakpoint|step|next)\]")
_IGNORED_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    "_site",
    "dist",
    "build",
    ".venv",
    "venv",
    ".vscode-test",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
}
_SEARCH_SUFFIXES = {
    ".bibo",
    ".py",
    ".md",
    ".txt",
    ".json",
    ".html",
    ".css",
    ".js",
    ".yml",
    ".yaml",
    ".toml",
    ".cs",
    ".cmd",
    ".bat",
    ".ps1",
    ".c",
    ".h",
}
_QUICK_OPEN_SKIP_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".exe",
    ".dll",
    ".zip",
    ".whl",
    ".gz",
    ".pdf",
    ".wav",
    ".mp3",
    ".mp4",
    ".sqlite",
    ".db",
    ".vsix",
}

IDE_USAGE = """Open the Bibo IDE (Visual Studio-inspired editor, shell, runner and debugger).

Usage:
  bibo ide                         Open the Welcome page
  bibo ide <file.bibo>             Open a file (its folder becomes the workspace)
  bibo ide --folder <dir>          Open a project folder
  bibo ide <file> --folder <dir>   Open a file inside a project folder
  bibo ide -h                      Show this help

Keyboard shortcuts:
  F5            Run the active file on the fast Python backend (continues when debugging)
  Ctrl+F5       Run the active file on the reference VM
  Shift+F5      Stop the running program or debugger
  F6            Check the active file with the linter
  F7            Format the document
  F8            Start debugging on the reference VM (runs to the first breakpoint)
  F9            Toggle a breakpoint on the current line (or click a line number)
  F10 / F11     Step over / step into while debugging
  Ctrl+N/O/S    New file, open file, save
  Ctrl+Shift+S  Save as
  Ctrl+W        Close the active editor
  Ctrl+P        Quick open a file in the project folder
  Ctrl+F/G      Find/replace, go to line
  Ctrl+/        Comment or uncomment the selected lines
  Ctrl+B        Toggle the side bar
  Ctrl+J        Toggle the bottom panel
  Ctrl+Shift+E/F/D/M  Explorer, Search, Run and Debug, Problems
  Ctrl+= / - / 0      Zoom the editor font in, out, reset
  Ctrl+Q        Quit

The IDE needs Tkinter (included in the standard Windows Python installer) and a
graphical display. Programs run in child processes, so Stop can end a stuck
program without closing the editor. The Help menu opens the offline manual and
the Python API reference from 'bibo docs' and 'bibo docs api'.
"""


@dataclass
class HighlightSpan:
    """A syntax-colored range on one line (0-based columns, end exclusive)."""

    line: int
    start: int
    end: int
    tag: str


@dataclass
class OutlineItem:
    """One function shown in the outline."""

    name: str
    line: int
    detail: str


@dataclass
class Problem:
    """A lint diagnostic or syntax error shown in the Problems panel."""

    line: int
    col: int
    code: str
    severity: str
    message: str

    def format(self, filename: str = "") -> str:
        prefix = f"{filename}:" if filename else ""
        return f"{prefix}{self.line}:{self.col}: {self.severity} {self.code}: {self.message}"


@dataclass
class SearchMatch:
    """One project-wide search hit."""

    path: Path
    rel_path: str
    line: int
    col: int
    text: str


@dataclass
class _ProcessEvent:
    process: Optional[subprocess.Popen[bytes]]
    kind: str
    text: str = ""
    code: Optional[int] = None


def highlight_source(source: str) -> list[HighlightSpan]:
    """Scan Bibo source into syntax spans without requiring a valid program."""
    spans: list[HighlightSpan] = []
    for line_number, line in enumerate(source.split("\n"), 1):
        index = 0
        length = len(line)
        while index < length:
            char = line[index]
            if char in " \t\r":
                index += 1
                continue
            if char == "#" or (char == "/" and index + 1 < length and line[index + 1] == "/"):
                spans.append(HighlightSpan(line_number, index, length, "com"))
                break
            if (char in "fF" and index + 1 < length and line[index + 1] in "\"'") or char in "\"'":
                start = index
                if char in "fF":
                    index += 1
                quote = line[index]
                index += 1
                while index < length:
                    if line[index] == "\\":
                        index += 2
                        continue
                    if line[index] == quote:
                        index += 1
                        break
                    index += 1
                spans.append(HighlightSpan(line_number, start, min(index, length), "str"))
                continue
            if char.isdigit():
                match = _NUMBER_RE.match(line, index)
                end = match.end() if match is not None else index + 1
                spans.append(HighlightSpan(line_number, index, end, "num"))
                index = end
                continue
            if char.isalpha() or char == "_":
                end = index + 1
                while end < length and (line[end].isalnum() or line[end] == "_"):
                    end += 1
                word = line[index:end]
                tag = "kw" if word in KEYWORDS else ("bi" if word in _PUBLIC_BUILTINS else "")
                if tag:
                    spans.append(HighlightSpan(line_number, index, end, tag))
                index = end
                continue
            if char in "{}()[]":
                spans.append(HighlightSpan(line_number, index, index + 1, "br"))
                index += 1
                continue
            if char in "+-*/%=<>.:,&|^~;":
                spans.append(HighlightSpan(line_number, index, index + 1, "op"))
                index += 1
                continue
            index += 1
    return spans


def outline_source(source: str) -> list[OutlineItem]:
    """Return top-level functions from Bibo source, or [] when it cannot be parsed."""
    try:
        program = Parser(Lexer(source).tokenize()).parse()
    except BiboSyntaxError:
        return []
    items: list[OutlineItem] = []
    for statement in program.statements:
        if isinstance(statement, ast.FunctionDef):
            optional = len(statement.defaults)
            params: list[str] = []
            for position, name in enumerate(statement.params):
                if optional and position >= len(statement.params) - optional:
                    params.append(f"{name}=?")
                else:
                    params.append(name)
            items.append(OutlineItem(name=statement.name, line=statement.line, detail=", ".join(params)))
    return items


def lint_diagnostics(source: str, filename: str = "") -> list[Problem]:
    """Run the linter, turning a syntax error into one error problem."""
    try:
        diagnostics: list[Diagnostic] = lint_source(source, filename)
    except BiboSyntaxError as error:
        return [
            Problem(
                line=error.line or 1,
                col=error.col or 1,
                code="E001",
                severity="error",
                message=error.message,
            )
        ]
    return [
        Problem(line=item.line, col=item.col, code=item.code, severity=item.severity, message=item.message)
        for item in diagnostics
    ]


def format_document(source: str) -> str:
    """Format Bibo source, raising BiboSyntaxError for invalid input."""
    parse_for_format(source)
    return format_source(source)


def _code_characters(source: str) -> list[tuple[int, int, str]]:
    """Return (line, 1-based column, char) for code characters, skipping strings and comments."""
    characters: list[tuple[int, int, str]] = []
    for line_number, line in enumerate(source.split("\n"), 1):
        index = 0
        length = len(line)
        while index < length:
            char = line[index]
            if char == "#" or (char == "/" and index + 1 < length and line[index + 1] == "/"):
                break
            if (char in "fF" and index + 1 < length and line[index + 1] in "\"'") or char in "\"'":
                if char in "fF":
                    index += 1
                quote = line[index]
                index += 1
                while index < length:
                    if line[index] == "\\":
                        index += 2
                        continue
                    if line[index] == quote:
                        index += 1
                        break
                    index += 1
                continue
            characters.append((line_number, index + 1, char))
            index += 1
    return characters


def matching_bracket(source: str, line: int, col: int) -> Optional[tuple[int, int]]:
    """Find the matching bracket for the character at (line, col), or None."""
    characters = _code_characters(source)
    target_index = -1
    for position, (char_line, char_col, _char) in enumerate(characters):
        if char_line == line and char_col == col:
            target_index = position
            break
    if target_index == -1:
        return None
    char = characters[target_index][2]
    if char in _PAIRS:
        opener, closer, direction = char, _PAIRS[char], 1
    elif char in _CLOSERS:
        opener, closer, direction = _CLOSERS[char], char, -1
    else:
        return None
    depth = 0
    position = target_index
    while 0 <= position < len(characters):
        current = characters[position][2]
        if direction == 1:
            if current == opener:
                depth += 1
            elif current == closer:
                depth -= 1
                if depth == 0:
                    return (characters[position][0], characters[position][1])
        else:
            if current == closer:
                depth += 1
            elif current == opener:
                depth -= 1
                if depth == 0:
                    return (characters[position][0], characters[position][1])
        position += direction
    return None


def bibo_environment() -> dict[str, str]:
    """Environment for child Bibo processes started by the IDE."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(PACKAGE_ROOT) + (os.pathsep + existing if existing else "")
    return env


def bibo_command(arguments: list[str]) -> list[str]:
    """Command line for running the bibo package with this Python interpreter."""
    return [sys.executable, "-m", "bibo", *arguments]


def _iter_project_files(root: Path, max_files: int = 3000) -> list[Path]:
    """List files under root, skipping build caches and dependency folders."""
    results: list[Path] = []
    if not root.is_dir():
        return results
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dirnames[:] = sorted((name for name in dirnames if name not in _IGNORED_DIRS), key=str.casefold)
        for name in sorted(filenames, key=str.casefold):
            results.append(Path(dirpath) / name)
            if len(results) >= max_files:
                return results
    return results


def quick_open_files(root: Path, max_files: int = 3000) -> list[str]:
    """Relative POSIX paths of project files shown by the Ctrl+P quick open palette."""
    files: list[str] = []
    for path in _iter_project_files(root, max_files * 2):
        if path.suffix.lower() in _QUICK_OPEN_SKIP_SUFFIXES:
            continue
        try:
            files.append(path.relative_to(root).as_posix())
        except ValueError:
            continue
        if len(files) >= max_files:
            break
    return sorted(files, key=str.casefold)


def search_project(
    root: Path,
    query: str,
    *,
    match_case: bool = False,
    max_results: int = 200,
    max_files: int = 1500,
    max_bytes: int = 1_000_000,
) -> list[SearchMatch]:
    """Search text files under root and return line matches."""
    if not query or not root.is_dir():
        return []
    needle = query if match_case else query.casefold()
    matches: list[SearchMatch] = []
    for path in _iter_project_files(root, max_files):
        suffix = path.suffix.lower()
        if suffix and suffix not in _SEARCH_SUFFIXES:
            continue
        try:
            if path.stat().st_size > max_bytes:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
        except OSError:
            continue
        if "\x00" in text:
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            haystack = line if match_case else line.casefold()
            position = haystack.find(needle)
            if position == -1:
                continue
            matches.append(
                SearchMatch(
                    path=path,
                    rel_path=rel,
                    line=line_number,
                    col=position + 1,
                    text=line.strip()[:220],
                )
            )
            if len(matches) >= max_results:
                return matches
    return matches


_INVALID_NAME_CHARS = set('/\\:*?"<>|')
_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


def normalize_project_entry_name(name: str, *, is_folder: bool = False) -> tuple[Optional[str], Optional[str]]:
    """Validate a new or renamed Explorer entry and return (clean name, error)."""
    clean = name.strip()
    if not clean:
        return None, "Enter a name."
    if clean in (".", ".."):
        return None, "That name is not allowed."
    if any(char in _INVALID_NAME_CHARS or ord(char) < 32 for char in clean):
        return None, 'A name cannot contain any of \\ / : * ? " < > | or control characters.'
    if clean.endswith(".") or clean.endswith(" "):
        return None, "A name cannot end with a space or a dot."
    stem = clean.split(".", 1)[0].upper()
    if stem in _WINDOWS_RESERVED_NAMES:
        return None, f"'{stem}' is a reserved device name on Windows."
    if not is_folder and "." not in clean:
        clean += ".bibo"
    return clean, None


def create_project_entry(parent: Path, name: str, *, is_folder: bool = False) -> Path:
    """Create an empty file or a folder inside parent, raising ValueError or OSError."""
    clean, error = normalize_project_entry_name(name, is_folder=is_folder)
    if error is not None or clean is None:
        raise ValueError(error or "Invalid name.")
    parent = Path(parent)
    if not parent.is_dir():
        raise NotADirectoryError(f"Folder not found: {parent}")
    target = parent / clean
    if target.exists():
        raise FileExistsError(f"'{clean}' already exists in '{parent.name}'.")
    if is_folder:
        target.mkdir()
    else:
        with open(target, "x", encoding="utf-8", newline="\n"):
            pass
    return target


def rename_project_entry(path: Path, new_name: str) -> Path:
    """Rename a file or folder in place, raising ValueError or OSError."""
    path = Path(path)
    clean, error = normalize_project_entry_name(new_name, is_folder=path.is_dir())
    if error is not None or clean is None:
        raise ValueError(error or "Invalid name.")
    target = path.parent / clean
    if target == path:
        return path
    if target.exists():
        raise FileExistsError(f"'{clean}' already exists in '{path.parent.name}'.")
    path.rename(target)
    return target


def delete_project_entry(path: Path) -> None:
    """Delete a file or a folder tree."""
    path = Path(path)
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


PROJECTS_FOLDER_NAME = "Bibo"
PROJECT_STARTER = """// Created with Bibo IDE.
// Press F5 to run, F8 to debug.

fn main() {
    print("Hello, Bibo!")
}

main()
"""


def documents_directory() -> Path:
    """Return the user's Documents folder (Windows known folder when available)."""
    if sys.platform == "win32":
        pointer = None
        try:
            import ctypes
            from ctypes import wintypes

            class _Guid(ctypes.Structure):
                _fields_ = [
                    ("Data1", wintypes.DWORD),
                    ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8),
                ]

            # FOLDERID_Documents {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
            guid = _Guid(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
            pointer = ctypes.c_wchar_p()
            result = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(pointer))
            if result == 0 and pointer.value:
                path = Path(pointer.value)
                ctypes.windll.ole32.CoTaskMemFree(pointer)
                pointer = None
                return path
        except Exception:  # noqa: BLE001
            pass
        finally:
            if pointer is not None:
                try:
                    import ctypes

                    ctypes.windll.ole32.CoTaskMemFree(pointer)
                except Exception:  # noqa: BLE001
                    pass
    return Path.home() / "Documents"


def default_projects_root() -> Path:
    """Folder that holds new Bibo projects (``Documents/Bibo``)."""
    return documents_directory() / PROJECTS_FOLDER_NAME


def create_project(root: Path, name: str) -> tuple[Path, Path]:
    """Create ``root/<name>/main.bibo`` with starter code and return (folder, main)."""
    clean, error = normalize_project_entry_name(name, is_folder=True)
    if error is not None or clean is None:
        raise ValueError(error or "Invalid project name.")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    folder = root / clean
    if folder.exists():
        raise FileExistsError(f"'{clean}' already exists in '{root}'.")
    folder.mkdir()
    main_path = folder / "main.bibo"
    try:
        with open(main_path, "x", encoding="utf-8", newline="\n") as handle:
            handle.write(PROJECT_STARTER)
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder, main_path


def _drain_queue(target: "queue.Queue[_ProcessEvent]", process: Optional[subprocess.Popen[bytes]], kind: str, text: str = "", code: Optional[int] = None) -> None:
    target.put(_ProcessEvent(process=process, kind=kind, text=text, code=code))


def _reader_bytes(process: subprocess.Popen[bytes], target: "queue.Queue[_ProcessEvent]", prefix: str) -> None:
    """Copy a child process's merged stdout/stderr into a queue as decoded text."""
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    stream = process.stdout
    if stream is None:
        _drain_queue(target, process, "exit", code=process.wait())
        return
    try:
        while True:
            chunk = os.read(stream.fileno(), 4096)
            if not chunk:
                break
            text = decoder.decode(chunk)
            if text:
                _drain_queue(target, process, prefix, text=text)
        tail = decoder.decode(b"", final=True)
        if tail:
            _drain_queue(target, process, prefix, text=tail)
    except (OSError, ValueError):
        pass
    finally:
        code = process.wait()
        _drain_queue(target, process, "exit", code=code)


class EditorDocument:
    """One open editor tab with its own Text widget, gutter, minimap and state."""

    def __init__(self, ide: "BiboIDE", doc_id: str, *, path: Optional[Path], content: str, title: str) -> None:
        self.ide = ide
        self.id = doc_id
        self.path = path
        self.title = title
        self.dirty = False
        self.breakpoints: set[int] = set()
        self.problems: list[Problem] = []
        self.problem_lines: dict[int, str] = {}
        self.outline_items: list[OutlineItem] = []
        self.debug_line: Optional[int] = None
        self._gutter_lines: list[tuple[int, int, int]] = []
        self._suppress_modified = False
        self._refresh_job: Optional[str] = None
        self._activate_job: Optional[str] = None
        self._click_job: Optional[str] = None
        self._closing = False

        tk = ide.tk
        self.frame = tk.Frame(ide.editor_stack, bg=COLORS["bg_editor"])
        self.frame.rowconfigure(0, weight=1)
        self.frame.columnconfigure(1, weight=1)
        self.gutter = tk.Canvas(
            self.frame,
            width=72,
            bg=COLORS["bg_editor"],
            highlightthickness=0,
            bd=0,
            takefocus=0,
        )
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.text = tk.Text(
            self.frame,
            wrap="none",
            undo=True,
            maxundo=-1,
            font=ide.mono_font,
            bg=COLORS["bg_editor"],
            fg=COLORS["fg"],
            insertbackground="#e8e8e8",
            insertwidth=2,
            selectbackground="#264f78",
            selectforeground=COLORS["fg_bright"],
            padx=10,
            pady=8,
            relief="flat",
            bd=0,
            highlightthickness=0,
            yscrollcommand=self._on_scroll,
        )
        self.text.grid(row=0, column=1, sticky="nsew")
        self.minimap = tk.Canvas(
            self.frame,
            width=68,
            bg=COLORS["bg_editor"],
            highlightthickness=0,
            bd=0,
            takefocus=0,
        )
        self.minimap.grid(row=0, column=2, sticky="ns")
        self.vscroll = ide.ttk.Scrollbar(
            self.frame,
            orient="vertical",
            command=self.text.yview,
            style="Bibo.Vertical.TScrollbar",
        )
        self.vscroll.grid(row=0, column=3, sticky="ns")
        ide._configure_text_tags(self.text)

        self.text.bind("<<Modified>>", lambda _e: ide._on_document_modified(self))
        self.text.bind("<KeyRelease>", lambda _e: ide._on_document_key(self), add="+")
        self.text.bind("<Button-1>", self._on_click, add="+")
        self.text.bind("<Return>", lambda _e: ide._on_return(self))
        self.text.bind("<Tab>", lambda _e: ide._indent_selection(False, self))
        self.text.bind("<Shift-Tab>", lambda _e: ide._indent_selection(True, self))
        try:
            self.text.bind("<ISO_Left_Tab>", lambda _e: ide._indent_selection(True, self))
        except Exception:  # noqa: BLE001 - X11-only keysym
            pass
        self.text.bind("<Control-slash>", lambda _e: ide._comment_shortcut(self))
        try:
            self.text.bind("<Control-MouseWheel>", lambda _e: ide._zoom_from_wheel(self, _e))
        except Exception:  # noqa: BLE001
            pass
        self.text.bind("<Configure>", lambda _e: ide._on_editor_resize(self), add="+")
        self.gutter.bind("<Button-1>", lambda _e: ide._on_gutter_click(self, _e))
        self.gutter.bind("<Configure>", lambda _e: ide._redraw_gutter(self))
        self.minimap.bind("<Button-1>", lambda _e: ide._on_minimap_drag(self, _e))
        self.minimap.bind("<B1-Motion>", lambda _e: ide._on_minimap_drag(self, _e))
        self.minimap.bind("<Configure>", lambda _e: ide._draw_minimap(self))
        self.set_content(content)

    def set_content(self, content: str) -> None:
        self._suppress_modified = True
        try:
            self.text.delete("1.0", "end")
            self.text.insert("1.0", content)
            self.text.edit_reset()
            self.text.edit_modified(False)
            self.text.mark_set("insert", "1.0")
            self.text.see("1.0")
        finally:
            self._suppress_modified = False

    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def _on_click(self, _event: Any = None) -> None:
        self._click_job = self.text.after_idle(self._click_refresh)

    def _click_refresh(self) -> None:
        self._click_job = None
        self.ide._on_document_click(self)

    def _on_scroll(self, first: str, last: str) -> None:
        self.vscroll.set(first, last)
        self.ide._update_minimap_viewport(self)


class BiboIDE:
    """Tkinter front end. Construct with real tkinter modules from ``run_ide``."""

    def __init__(
        self,
        root: Any,
        tk: Any,
        ttk: Any,
        filedialog: Any,
        messagebox: Any,
        initial_path: Optional[Path] = None,
        *,
        state_path: Optional[Path] = None,
        initial_folder: Optional[Path] = None,
    ) -> None:
        self.root = root
        self.tk = tk
        self.ttk = ttk
        self.filedialog = filedialog
        self.messagebox = messagebox
        self.state_path = state_path
        self.documents: dict[str, EditorDocument] = {}
        self.doc_order: list[str] = []
        self.active_id: Optional[str] = None
        self._untitled_counter = 0
        self.project_folder: Optional[Path] = None
        self.recent_files: list[str] = []
        self.recent_folders: list[str] = []
        self.current_sidebar = "explorer"
        self.sidebar_visible = True
        self.panel_visible = True
        self.current_panel_tab = "output"
        self._closing = False
        self._last_find_selection = ""

        self.run_queue: "queue.Queue[_ProcessEvent]" = queue.Queue()
        self.shell_queue: "queue.Queue[_ProcessEvent]" = queue.Queue()
        self.debug_queue: "queue.Queue[_ProcessEvent]" = queue.Queue()
        self.run_process: Optional[subprocess.Popen[bytes]] = None
        self.shell_process: Optional[subprocess.Popen[bytes]] = None
        self.debug_process: Optional[subprocess.Popen[bytes]] = None
        self._debug_waiting = False
        self._debug_accum = ""
        self._debug_started = False
        self._debug_auto_run_sent = False
        self._debug_target: Optional[Path] = None
        self._shell_history: list[str] = []
        self._shell_history_index = 0
        self._manual_server: Any = None
        self._manual_thread: Any = None
        self._api_server: Any = None
        self._api_thread: Any = None
        self._poll_job: Optional[str] = None
        self._tree_nodes: dict[str, Path] = {}
        self._problem_rows: dict[str, tuple[str, int, int]] = {}
        self._search_node_map: dict[str, tuple[Optional[Path], int, int]] = {}
        self._breakpoint_map: dict[int, tuple[str, int]] = {}
        self.quick_open: Any = None
        self._inline_entry: Any = None
        self._inline_state: Optional[dict[str, Any]] = None
        self._inline_committing = False

        self._load_state()
        import tkinter.font as tkfont

        self._build_focus()
        self._build_fonts(tkfont)
        self._build_styles()
        self.assets = ui.Assets(root, tk)
        self.window_icon = self.assets.logo(32)
        try:
            icon_path = ui.asset_path("bibo.ico")
            if sys.platform == "win32" and icon_path.is_file():
                root.iconbitmap(default=str(icon_path))
            elif self.window_icon is not None:
                root.iconphoto(True, self.window_icon)
        except Exception:  # noqa: BLE001
            pass
        self.root.title("Bibo IDE")
        self.root.configure(bg=COLORS["bg_editor"])
        self.root.geometry("1380x860")
        self.root.minsize(1020, 640)
        if self._saved_geometry:
            try:
                self.root.geometry(self._saved_geometry)
            except Exception:  # noqa: BLE001
                pass

        self.status_var = tk.StringVar(value="Ln 1, Col 1")
        self.status_left_var = tk.StringVar(value=f"Bibo {__version__}")
        self.status_problems_var = tk.StringVar(value="0 problems")
        self.status_debug_var = tk.StringVar(value="")
        self.status_language_var = tk.StringVar(value="Bibo")
        self.status_encoding_var = tk.StringVar(value="UTF-8")
        self.status_eol_var = tk.StringVar(value="LF")
        self.status_indent_var = tk.StringVar(value="Spaces: 4")
        self.problems_status_var = tk.StringVar(value="Press F6 to check the active file.")

        self._build_ui()
        self._bind_shortcuts()
        if initial_folder is not None:
            self.set_project_folder(initial_folder)
        if initial_path is not None:
            self.load_file(initial_path)
        else:
            self._show_welcome()
        self._apply_geometry_state()
        self._ensure_shell()
        self._update_command_states()
        self._poll_job = self.root.after(40, self._poll_processes)

    # --- state --------------------------------------------------------------
    def _load_state(self) -> None:
        self._saved_geometry: Optional[str] = None
        self._saved_font_size: Optional[int] = None
        if self.state_path is None:
            return
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            geometry = data.get("geometry")
            if isinstance(geometry, str) and re.match(r"^\d+x\d+[+-]\d+[+-]\d+$", geometry):
                self._saved_geometry = geometry
            font_size = data.get("font_size")
            if isinstance(font_size, int) and 7 <= font_size <= 28:
                self._saved_font_size = font_size
            files = data.get("recent_files")
            if isinstance(files, list):
                self.recent_files = [str(item) for item in files if isinstance(item, str)][:10]
            folders = data.get("recent_folders")
            if isinstance(folders, list):
                self.recent_folders = [str(item) for item in folders if isinstance(item, str)][:8]

    def _save_state(self) -> None:
        if self.state_path is None:
            return
        try:
            geometry = self.root.geometry()
        except Exception:  # noqa: BLE001
            geometry = ""
        payload = {
            "geometry": geometry,
            "font_size": int(self.editor_font_size),
            "recent_files": self.recent_files[:10],
            "recent_folders": self.recent_folders[:8],
        }
        try:
            self.state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _remember_recent_file(self, path: Path) -> None:
        value = str(path.resolve())
        self.recent_files = [value] + [item for item in self.recent_files if item != value]
        self.recent_files = self.recent_files[:10]
        self._refresh_welcome()

    def _remember_recent_folder(self, folder: Path) -> None:
        value = str(folder.resolve())
        self.recent_folders = [value] + [item for item in self.recent_folders if item != value]
        self.recent_folders = self.recent_folders[:8]
        self._refresh_welcome()

    def _apply_geometry_state(self) -> None:
        if self._saved_font_size is not None:
            self.editor_font_size = self._saved_font_size
            try:
                self.mono_font.configure(size=self.editor_font_size)
            except Exception:  # noqa: BLE001
                pass
            self._refresh_all_documents()

    # --- fonts, styles and focus -------------------------------------------
    def _build_focus(self) -> None:
        """Update the root so Tk sends keyboard focus to the first mapped widget."""
        try:
            self.root.focus_set()
        except Exception:  # noqa: BLE001
            pass

    def _build_fonts(self, tkfont: Any) -> None:
        ui_family = ui.choose_font_family(tkfont, ui.UI_FONT_CANDIDATES, "TkDefaultFont")
        mono_family = ui.choose_font_family(tkfont, ui.MONO_FONT_CANDIDATES, "TkFixedFont")
        self.ui_family = ui_family
        self.mono_family = mono_family
        self.ui_font = tkfont.Font(root=self.root, family=ui_family, size=9)
        self.ui_bold = tkfont.Font(root=self.root, family=ui_family, size=9, weight="bold")
        self.ui_small = tkfont.Font(root=self.root, family=ui_family, size=8)
        self.ui_small_bold = tkfont.Font(root=self.root, family=ui_family, size=8, weight="bold")
        self.ui_title = tkfont.Font(root=self.root, family=ui_family, size=22, weight="bold")
        self.ui_subtitle = tkfont.Font(root=self.root, family=ui_family, size=10)
        self.ui_heading = tkfont.Font(root=self.root, family=ui_family, size=11, weight="bold")
        self.editor_font_size = self._saved_font_size or 10
        self.mono_font = tkfont.Font(root=self.root, family=mono_family, size=self.editor_font_size)
        self.mono_small = tkfont.Font(root=self.root, family=mono_family, size=max(7, self.editor_font_size - 2))
        self.mono_bold = tkfont.Font(root=self.root, family=mono_family, size=self.editor_font_size, weight="bold")
        self.mono_italic = tkfont.Font(root=self.root, family=mono_family, size=self.editor_font_size, slant="italic")

    def _build_styles(self) -> None:
        style = self.ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:  # noqa: BLE001
            pass
        style.configure(
            "Bibo.Vertical.TScrollbar",
            background="#424242",
            troughcolor=COLORS["bg_editor"],
            bordercolor=COLORS["bg_editor"],
            darkcolor="#424242",
            lightcolor="#424242",
            arrowcolor="#9da3a9",
            gripcount=0,
            arrowsize=12,
            relief="flat",
            borderwidth=0,
            width=10,
        )
        style.map(
            "Bibo.Vertical.TScrollbar",
            background=[("active", "#4f4f4f"), ("pressed", "#5a5a5a")],
            arrowcolor=[("active", "#ffffff")],
        )
        style.configure(
            "Bibo.Treeview",
            background=COLORS["bg_sidebar"],
            fieldbackground=COLORS["bg_sidebar"],
            foreground=COLORS["fg"],
            borderwidth=0,
            relief="flat",
            rowheight=23,
            font=self.ui_font,
            indent=14,
        )
        style.map(
            "Bibo.Treeview",
            background=[("selected", COLORS["bg_selected"])],
            foreground=[("selected", COLORS["fg_bright"])],
        )
        try:
            style.layout("Bibo.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        except Exception:  # noqa: BLE001
            pass
        style.configure(
            "Bibo.Treeview.Heading",
            background="#2d2d30",
            foreground=COLORS["fg"],
            relief="flat",
            padding=(6, 4),
            font=self.ui_small_bold,
            borderwidth=0,
        )
        style.map("Bibo.Treeview.Heading", background=[("active", "#3e3e42")])
        style.configure(
            "Bibo.TCheckbutton",
            background=COLORS["bg_sidebar"],
            foreground=COLORS["fg"],
            font=self.ui_small,
            focuscolor=COLORS["bg_sidebar"],
            borderwidth=0,
        )
        style.map("Bibo.TCheckbutton", background=[("active", COLORS["bg_sidebar"])])

    # --- UI construction ----------------------------------------------------
    def _build_ui(self) -> None:
        self._build_topbar()
        self._build_toolbar()
        self._build_workbench()
        self._build_statusbar()

    def _make_menu_items(self, name: str) -> list[ui.PopupItem]:
        doc = self.doc
        has_doc = doc is not None
        running = self.run_process is not None and self.run_process.poll() is None
        debugging = self.debug_process is not None and self.debug_process.poll() is None
        item = ui.PopupItem
        if name == "File":
            return [
                item("New File", self.new_file, "Ctrl+N"),
                item("New Project...", self.new_project),
                item("New File in Project Folder", self.new_file_in_explorer, "Ctrl+Shift+N", self.project_folder is not None),
                item("New Folder in Project Folder", self.new_folder_in_explorer, "", self.project_folder is not None),
                ui.PopupItem(separator=True),
                item("Open File...", self.open_file, "Ctrl+O"),
                item("Open Folder...", self.open_folder, "Ctrl+Shift+O"),
                item("Open Projects Folder", self.open_projects_folder),
                ui.PopupItem(separator=True),
                item("Save", self.save_file, "Ctrl+S", has_doc),
                item("Save As...", lambda: self.save_file(save_as=True), "Ctrl+Shift+S", has_doc),
                item("Save All", self.save_all, "Ctrl+Alt+S", any(d.dirty for d in self.documents.values())),
                ui.PopupItem(separator=True),
                item("Close Editor", lambda: self.close_document(), "Ctrl+W", has_doc),
                ui.PopupItem(separator=True),
                item("Exit", self._on_close, "Ctrl+Q"),
            ]
        if name == "Edit":
            return [
                item("Undo", lambda: self._event_generate("<<Undo>>"), "Ctrl+Z", has_doc),
                item("Redo", lambda: self._event_generate("<<Redo>>"), "Ctrl+Y", has_doc),
                ui.PopupItem(separator=True),
                item("Cut", lambda: self._event_generate("<<Cut>>"), "Ctrl+X", has_doc),
                item("Copy", lambda: self._event_generate("<<Copy>>"), "Ctrl+C", has_doc),
                item("Paste", lambda: self._event_generate("<<Paste>>"), "Ctrl+V", has_doc),
                item("Select All", self._select_all, "Ctrl+A", has_doc),
                ui.PopupItem(separator=True),
                item("Find / Replace...", self.show_find_dialog, "Ctrl+F", has_doc),
                item("Go to Line...", self.go_to_line, "Ctrl+G", has_doc),
                item("Toggle Comment", lambda: self.toggle_comment(), "Ctrl+/", has_doc),
                ui.PopupItem(separator=True),
                item("Format Document", self.format_code, "F7", has_doc),
            ]
        if name == "View":
            return [
                item("Explorer", lambda: self.show_sidebar_view("explorer"), "Ctrl+Shift+E", check=self.current_sidebar == "explorer" and self.sidebar_visible),
                item("Search", lambda: self.show_sidebar_view("search"), "Ctrl+Shift+F", check=self.current_sidebar == "search" and self.sidebar_visible),
                item("Run and Debug", lambda: self.show_sidebar_view("run"), "Ctrl+Shift+D", check=self.current_sidebar == "run" and self.sidebar_visible),
                item("Bibo Docs", lambda: self.show_sidebar_view("docs"), check=self.current_sidebar == "docs" and self.sidebar_visible),
                ui.PopupItem(separator=True),
                item("Problems", lambda: self.show_panel("problems"), "Ctrl+Shift+M", check=self.panel_visible and self.current_panel_tab == "problems"),
                item("Output", lambda: self.show_panel("output"), check=self.panel_visible and self.current_panel_tab == "output"),
                item("Debug Console", lambda: self.show_panel("debug"), check=self.panel_visible and self.current_panel_tab == "debug"),
                item("Terminal", lambda: self.show_panel("terminal"), "Ctrl+`", check=self.panel_visible and self.current_panel_tab == "terminal"),
                ui.PopupItem(separator=True),
                item("Toggle Side Bar", self.toggle_sidebar, "Ctrl+B", check=self.sidebar_visible),
                item("Toggle Panel", self.toggle_panel, "Ctrl+J", check=self.panel_visible),
                ui.PopupItem(separator=True),
                item("Zoom In", lambda: self.change_font_size(1), "Ctrl+="),
                item("Zoom Out", lambda: self.change_font_size(-1), "Ctrl+-"),
                item("Reset Zoom", self.reset_font_size, "Ctrl+0"),
            ]
        if name == "Run":
            return [
                item("Run Active File", self.run_program, "F5", has_doc and not debugging),
                item("Run on VM", lambda: self.run_program(use_vm=True), "Ctrl+F5", has_doc and not debugging),
                item("Stop", self.stop_active, "Shift+F5", running or debugging),
                ui.PopupItem(separator=True),
                item("Check (lint)", self.check_problems, "F6", has_doc),
                item("Format Document", self.format_code, "F7", has_doc),
                ui.PopupItem(separator=True),
                item("Debug on VM", self.start_debug, "F8", has_doc and not running),
                item("Toggle Breakpoint", self.toggle_breakpoint, "F9", has_doc),
                item("Step Over", lambda: self._debug_send("next"), "F10", debugging and self._debug_waiting),
                item("Step Into", lambda: self._debug_send("step"), "F11", debugging and self._debug_waiting),
            ]
        if name == "Terminal":
            return [
                item("Focus Terminal", lambda: self.show_panel("terminal"), "Ctrl+`"),
                item("Restart Terminal", self._shell_restart),
                ui.PopupItem(separator=True),
                item("Clear Output", self._clear_output),
                item("Close Panel", self.hide_panel, "Ctrl+J", self.panel_visible),
            ]
        return [
            item("Welcome", self.show_welcome_tab),
            ui.PopupItem(separator=True),
            item("Bibo Manual", self.open_manual),
            item("Python API Docs", self.open_api_docs),
            item("Bibo Language Guide", self.open_language_guide),
            item("Website", self.open_website),
            ui.PopupItem(separator=True),
            item("About Bibo IDE", self.show_about),
        ]

    def _open_menu(self, name: str, button: Any) -> None:
        self.popup_menu.show(button.widget, self._make_menu_items(name))

    def _build_topbar(self) -> None:
        tk = self.tk
        topbar = tk.Frame(self.root, bg=COLORS["bg_topbar"], height=38)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)
        self.topbar = topbar
        logo = self.assets.logo(24)
        if logo is not None:
            tk.Label(topbar, image=logo, bg=COLORS["bg_topbar"], bd=0).pack(side="left", padx=(10, 6), pady=5)
        tk.Label(
            topbar,
            text="Bibo IDE",
            bg=COLORS["bg_topbar"],
            fg=COLORS["fg_bright"],
            font=self.ui_bold,
        ).pack(side="left", padx=(0, 12))
        self.popup_menu = ui.PopupMenu(self.root, tk, self.ui_font, mono_font=self.ui_small)
        self.menu_buttons: dict[str, ui.FlatButton] = {}
        for name in ("File", "Edit", "View", "Run", "Terminal", "Help"):
            button = ui.FlatButton(
                topbar,
                tk,
                name,
                lambda n=name: self._open_menu(n, self.menu_buttons[n]),
                bg=COLORS["bg_topbar"],
                fg=COLORS["fg"],
                hover_bg=COLORS["bg_hover"],
                hover_fg=COLORS["fg_bright"],
                font=self.ui_font,
                padx=9,
                pady=5,
            )
            button.pack(side="left", padx=1)
            self.menu_buttons[name] = button
        quick = ui.FlatButton(
            topbar,
            tk,
            "Search files  Ctrl+P",
            self.show_quick_open,
            bg="#3c3c3c",
            fg="#a9a9a9",
            hover_bg="#4a4a4f",
            hover_fg=COLORS["fg_bright"],
            font=self.ui_font,
            padx=10,
            pady=4,
            image=self.assets.icon("search"),
            compound="left",
            border="#474747",
            anchor="w",
        )
        quick.pack(side="right", padx=(0, 10), pady=5)
        self.quick_open_button = quick

    def _build_toolbar(self) -> None:
        tk = self.tk
        toolbar = tk.Frame(self.root, bg=COLORS["bg_toolbar"], height=40)
        toolbar.grid(row=1, column=0, sticky="ew")
        toolbar.grid_propagate(False)
        self.toolbar = toolbar
        self.tool_buttons: dict[str, ui.FlatButton] = {}

        def add_tool(name: str, icon: str, command: Any, tooltip: str) -> None:
            button = ui.FlatButton(
                toolbar,
                tk,
                "",
                command,
                bg=COLORS["bg_toolbar"],
                fg=COLORS["fg"],
                hover_bg=COLORS["bg_hover"],
                hover_fg=COLORS["fg_bright"],
                padx=7,
                pady=5,
                image=self.assets.icon(icon),
                tooltip=tooltip,
            )
            button.pack(side="left", padx=1, pady=2)
            self.tool_buttons[name] = button

        def add_separator() -> None:
            tk.Frame(toolbar, width=1, bg=COLORS["border"]).pack(side="left", fill="y", padx=6, pady=8)

        add_tool("new", "new-file", self.new_file, "New File (Ctrl+N)")
        add_tool("open", "open-file", self.open_file, "Open File... (Ctrl+O)")
        add_tool("open_folder", "open-folder", self.open_folder, "Open Folder... (Ctrl+Shift+O)")
        add_tool("save", "save", self.save_file, "Save (Ctrl+S)")
        add_tool("save_all", "save-all", self.save_all, "Save All (Ctrl+Alt+S)")
        add_separator()
        add_tool("run", "run", self.run_program, "Run Active File (F5)")
        add_tool("run_vm", "run-view", lambda: self.run_program(use_vm=True), "Run on VM (Ctrl+F5)")
        add_tool("debug", "debug", self.start_debug, "Debug on VM (F8)")
        add_tool("stop", "stop", self.stop_active, "Stop (Shift+F5)")
        add_separator()
        add_tool("check", "check", self.check_problems, "Check with the linter (F6)")
        add_tool("format", "format", self.format_code, "Format Document (F7)")
        add_separator()
        add_tool("search", "search", lambda: self.show_sidebar_view("search"), "Search in Project (Ctrl+Shift+F)")
        add_tool("manual", "docs", self.open_manual, "Open Bibo Manual")
        spacer = tk.Frame(toolbar, bg=COLORS["bg_toolbar"])
        spacer.pack(side="left", fill="x", expand=True)
        self.toolbar_title = tk.Label(
            toolbar,
            text="Bibo IDE",
            bg=COLORS["bg_toolbar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small,
        )
        self.toolbar_title.pack(side="right", padx=12)

    def _build_workbench(self) -> None:
        tk = self.tk
        main = tk.Frame(self.root, bg=COLORS["bg_editor"])
        main.grid(row=2, column=0, sticky="nsew")
        self.root.rowconfigure(2, weight=1)
        self.root.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)
        main.columnconfigure(2, weight=1)
        self.main_area = main

        # Activity bar
        self.activity_bar = tk.Frame(main, bg=COLORS["bg_activity"], width=50)
        self.activity_bar.grid(row=0, column=0, sticky="ns")
        self.activity_bar.grid_propagate(False)
        self.activity_bar.grid_rowconfigure(10, weight=1)
        self._activity: dict[str, tuple[Any, Any, Any]] = {}
        for position, (key, icon, tooltip) in enumerate(
            (
                ("explorer", "explorer", "Explorer (Ctrl+Shift+E)"),
                ("search", "search", "Search (Ctrl+Shift+F)"),
                ("run", "run-view", "Run and Debug (Ctrl+Shift+D)"),
                ("docs", "docs", "Bibo Docs"),
            )
        ):
            frame = tk.Frame(self.activity_bar, bg=COLORS["bg_activity"], cursor="hand2")
            frame.grid(row=position, column=0, sticky="ew")
            indicator = tk.Frame(frame, width=2, bg=COLORS["bg_activity"])
            indicator.pack(side="left", fill="y")
            label = tk.Label(frame, image=self.assets.icon(icon), bg=COLORS["bg_activity"], bd=0, padx=0, pady=8, cursor="hand2")
            label.pack(side="left", fill="x", expand=True)
            for widget in (frame, label):
                widget.bind("<Button-1>", lambda _e, k=key: self._activity_clicked(k))
                widget.bind("<Enter>", lambda _e, k=key: self._activity_hover(k, True))
                widget.bind("<Leave>", lambda _e, k=key: self._activity_hover(k, False))
            ui.Tooltip(label, tk, tooltip, font=self.ui_small)
            self._activity[key] = (frame, indicator, label)
        bottom = tk.Frame(self.activity_bar, bg=COLORS["bg_activity"])
        bottom.grid(row=11, column=0, sticky="ew", pady=(0, 4))
        gear = tk.Label(bottom, image=self.assets.icon("gear"), bg=COLORS["bg_activity"], cursor="hand2", pady=8)
        gear.pack(fill="x")
        gear.bind("<Button-1>", lambda _e: self.show_about())
        ui.Tooltip(gear, tk, "About Bibo IDE", font=self.ui_small)

        # Sidebar
        self.sidebar = tk.Frame(main, bg=COLORS["bg_sidebar"], width=272)
        self.sidebar.grid(row=0, column=1, sticky="ns")
        self.sidebar.grid_propagate(False)
        self.sidebar_content = tk.Frame(self.sidebar, bg=COLORS["bg_sidebar"])
        self.sidebar_content.pack(fill="both", expand=True)
        self.sidebar_views: dict[str, Any] = {}
        self._build_explorer_view()
        self._build_search_view()
        self._build_run_view()
        self._build_docs_view()

        # Editor area
        editor_area = tk.Frame(main, bg=COLORS["bg_editor"])
        editor_area.grid(row=0, column=2, sticky="nsew")
        editor_area.rowconfigure(0, weight=1)
        editor_area.columnconfigure(0, weight=1)
        self.editor_area = editor_area
        self.editor_container = tk.Frame(editor_area, bg=COLORS["bg_editor"])
        self.editor_container.grid(row=0, column=0, sticky="nsew")
        self.editor_container.rowconfigure(1, weight=1)
        self.editor_container.columnconfigure(0, weight=1)
        self.editor_tabs = ui.TabStrip(
            self.editor_container,
            tk,
            self.ui_font,
            height=35,
            bg=COLORS["bg_tabs"],
            active_bg=COLORS["bg_editor"],
            inactive_bg=COLORS["bg_tabs"],
            fg="#9da3a9",
            active_fg=COLORS["fg_bright"],
            indicator="top",
            closable=True,
            on_select=self._on_editor_tab_selected,
            on_close=self.close_document,
        )
        self.editor_tabs.canvas.grid(row=0, column=0, sticky="ew")
        self.editor_stack = tk.Frame(self.editor_container, bg=COLORS["bg_editor"])
        self.editor_stack.grid(row=1, column=0, sticky="nsew")
        self._build_welcome()
        self.find_bar = ui.FindBar(
            self.editor_stack,
            tk,
            self.ui_font,
            self.mono_font,
            self._find_in_active,
            self._replace_all_in_active,
            self._close_find,
        )
        self._build_debug_bar()

        # Bottom panel
        self._build_bottom_panel(editor_area)
        self._apply_sidebar_state()
        self.hide_panel()

    def _sidebar_header(self, parent: Any, title: str) -> Any:
        tk = self.tk
        header = tk.Frame(parent, bg=COLORS["bg_sidebar"], height=36)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text=title,
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small_bold,
            anchor="w",
            padx=16,
        ).pack(side="left", fill="y")
        return header

    def _sidebar_action(self, parent: Any, icon: str, command: Any, tooltip: str) -> None:
        button = ui.FlatButton(
            parent,
            self.tk,
            "",
            command,
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg"],
            hover_bg=COLORS["bg_hover"],
            font=self.ui_font,
            padx=4,
            pady=4,
            image=self.assets.icon(icon),
            tooltip=tooltip,
        )
        button.pack(side="right", padx=1, pady=2)

    def _build_explorer_view(self) -> None:
        tk, ttk = self.tk, self.ttk
        view = tk.Frame(self.sidebar_content, bg=COLORS["bg_sidebar"])
        self.sidebar_views["explorer"] = view
        header = self._sidebar_header(view, "EXPLORER")
        self._sidebar_action(header, "collapse", self._collapse_tree, "Collapse Folders in Explorer")
        self._sidebar_action(header, "refresh", self._refresh_explorer, "Refresh Explorer")
        self._sidebar_action(header, "new-folder", self.new_folder_in_explorer, "New Folder (right-click for more)")
        self._sidebar_action(header, "new-file", self.new_file_in_explorer, "New File in Folder (double-click empty space)")
        self.outline_frame = tk.Frame(view, bg=COLORS["bg_sidebar"])
        self.outline_frame.pack(side="bottom", fill="x")
        outline_header = tk.Frame(self.outline_frame, bg=COLORS["bg_sidebar"], height=28)
        outline_header.pack(fill="x")
        outline_header.pack_propagate(False)
        tk.Label(
            outline_header,
            text="OUTLINE",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small_bold,
            anchor="w",
            padx=16,
        ).pack(side="left", fill="y")
        self.outline_count_label = tk.Label(
            outline_header,
            text="",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small,
            padx=12,
        )
        self.outline_count_label.pack(side="right", fill="y")
        outline_body = tk.Frame(self.outline_frame, bg=COLORS["bg_sidebar"])
        outline_body.pack(fill="both", expand=True, padx=(8, 4), pady=(0, 6))
        self.outline_list = tk.Listbox(
            outline_body,
            height=7,
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg"],
            selectbackground=COLORS["bg_selected"],
            selectforeground=COLORS["fg_bright"],
            highlightthickness=0,
            bd=0,
            font=self.ui_font,
            activestyle="none",
            exportselection=False,
        )
        self.outline_list.pack(side="left", fill="both", expand=True)
        outline_scroll = ttk.Scrollbar(outline_body, orient="vertical", command=self.outline_list.yview, style="Bibo.Vertical.TScrollbar")
        outline_scroll.pack(side="right", fill="y")
        self.outline_list.configure(yscrollcommand=outline_scroll.set)
        self.outline_list.bind("<Double-Button-1>", self._on_outline_activate)
        self.outline_list.bind("<Return>", self._on_outline_activate)
        self.explorer_body = tk.Frame(view, bg=COLORS["bg_sidebar"])
        self.explorer_body.pack(fill="both", expand=True)
        self.explorer_placeholder = tk.Frame(self.explorer_body, bg=COLORS["bg_sidebar"])
        placeholder_title = tk.Label(
            self.explorer_placeholder,
            text="No folder opened",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_font,
        )
        placeholder_title.pack(pady=(26, 4))
        open_button = ui.FlatButton(
            self.explorer_placeholder,
            self.tk,
            "Open Folder",
            self.open_folder,
            bg=COLORS["accent"],
            fg=COLORS["fg_bright"],
            hover_bg=COLORS["accent_hover"],
            font=self.ui_font,
            padx=14,
            pady=6,
            image=self.assets.icon("open-folder"),
            compound="left",
        )
        open_button.pack(pady=4)
        placeholder_help = tk.Label(
            self.explorer_placeholder,
            text="or double-click here to pick a folder.\nYou can also open a single .bibo file from File > Open File.",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_dim"],
            font=self.ui_small,
            wraplength=230,
            justify="center",
        )
        placeholder_help.pack(pady=(8, 0))
        for widget in (placeholder_title, placeholder_help):
            widget.bind("<Double-Button-1>", lambda _e: self.open_folder())
        self.explorer_tree_frame = tk.Frame(self.explorer_body, bg=COLORS["bg_sidebar"])
        self.explorer_hint = tk.Label(
            self.explorer_body,
            text="Double-click empty space: New File  ·  Right-click: more",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_dim"],
            font=self.ui_small,
            anchor="w",
            padx=12,
            pady=4,
        )
        self.explorer_hint.pack(side="bottom", fill="x")
        self.project_tree = ttk.Treeview(
            self.explorer_tree_frame,
            show="tree",
            style="Bibo.Treeview",
            selectmode="browse",
        )
        self.project_tree.pack(side="left", fill="both", expand=True)
        tree_scroll = ttk.Scrollbar(self.explorer_tree_frame, orient="vertical", command=self.project_tree.yview, style="Bibo.Vertical.TScrollbar")
        tree_scroll.pack(side="right", fill="y")
        self.project_tree.configure(yscrollcommand=tree_scroll.set)
        self.project_tree.bind("<<TreeviewOpen>>", self._on_tree_open)
        self.project_tree.bind("<<TreeviewClose>>", self._on_tree_close)
        self.project_tree.bind("<Double-Button-1>", self._on_tree_double_click)
        self.project_tree.bind("<Return>", self._on_tree_activate)
        self.project_tree.bind("<Button-3>", self._on_tree_context_menu)
        self.project_tree.bind("<F2>", self._on_tree_rename_key)
        self.project_tree.bind("<Delete>", self._on_tree_delete_key)

    def _build_search_view(self) -> None:
        tk, ttk = self.tk, self.ttk
        view = tk.Frame(self.sidebar_content, bg=COLORS["bg_sidebar"])
        self.sidebar_views["search"] = view
        self._sidebar_header(view, "SEARCH")
        search_box = tk.Frame(view, bg=COLORS["bg_sidebar"])
        search_box.pack(fill="x", padx=12, pady=(4, 2))
        self.search_entry = tk.Entry(
            search_box,
            bg=COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border_light"],
            highlightcolor=COLORS["accent"],
            font=self.mono_font,
        )
        self.search_entry.pack(fill="x", ipady=4)
        self.search_entry.bind("<Return>", lambda _e: self._run_search_view())
        options = tk.Frame(view, bg=COLORS["bg_sidebar"])
        options.pack(fill="x", padx=12, pady=(3, 4))
        self.search_case_var = tk.BooleanVar(value=False)
        case_button = tk.Label(options, text="Aa", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small, padx=6, pady=2, cursor="hand2")
        case_button.pack(side="left")
        self._search_case_button = case_button
        case_button.bind("<Button-1>", lambda _e: self._toggle_search_case())
        ui.Tooltip(case_button, tk, "Match case", font=self.ui_small)
        search_button = ui.FlatButton(
            options,
            tk,
            "Search",
            self._run_search_view,
            bg=COLORS["accent"],
            fg=COLORS["fg_bright"],
            hover_bg=COLORS["accent_hover"],
            font=self.ui_small,
            padx=9,
            pady=3,
        )
        search_button.pack(side="right")
        self.search_status = tk.Label(view, text="Type a term and press Enter", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small, anchor="w", padx=14)
        self.search_status.pack(fill="x", pady=(2, 4))
        results_frame = tk.Frame(view, bg=COLORS["bg_sidebar"])
        results_frame.pack(fill="both", expand=True)
        self.search_tree = ttk.Treeview(results_frame, show="tree", style="Bibo.Treeview", selectmode="browse")
        self.search_tree.pack(side="left", fill="both", expand=True)
        search_scroll = ttk.Scrollbar(results_frame, orient="vertical", command=self.search_tree.yview, style="Bibo.Vertical.TScrollbar")
        search_scroll.pack(side="right", fill="y")
        self.search_tree.configure(yscrollcommand=search_scroll.set)
        self.search_tree.bind("<Double-Button-1>", self._on_search_result_activate)
        self.search_tree.bind("<Return>", self._on_search_result_activate)

    def _build_run_view(self) -> None:
        tk, ttk = self.tk, self.ttk
        view = tk.Frame(self.sidebar_content, bg=COLORS["bg_sidebar"])
        self.sidebar_views["run"] = view
        self._sidebar_header(view, "RUN AND DEBUG")
        buttons = tk.Frame(view, bg=COLORS["bg_sidebar"])
        buttons.pack(fill="x", padx=12, pady=(4, 6))
        self.run_sidebar_button = ui.FlatButton(
            buttons,
            tk,
            "Run Active File",
            self.run_program,
            bg=COLORS["accent"],
            fg=COLORS["fg_bright"],
            hover_bg=COLORS["accent_hover"],
            font=self.ui_font,
            padx=12,
            pady=7,
            image=self.assets.icon("run"),
            compound="left",
            anchor="w",
        )
        self.run_sidebar_button.pack(fill="x", pady=(0, 4))
        self.debug_sidebar_button = ui.FlatButton(
            buttons,
            tk,
            "Debug Active File",
            self.start_debug,
            bg="#2d5a27",
            fg=COLORS["fg_bright"],
            hover_bg="#3a7332",
            font=self.ui_font,
            padx=12,
            pady=7,
            image=self.assets.icon("debug"),
            compound="left",
            anchor="w",
        )
        self.debug_sidebar_button.pack(fill="x", pady=(0, 4))
        self.vm_sidebar_button = ui.FlatButton(
            buttons,
            tk,
            "Run on VM",
            lambda: self.run_program(use_vm=True),
            bg=COLORS["bg_hover"],
            fg=COLORS["fg"],
            hover_bg="#4a4a4f",
            font=self.ui_font,
            padx=12,
            pady=6,
            image=self.assets.icon("run-view"),
            compound="left",
            anchor="w",
        )
        self.vm_sidebar_button.pack(fill="x", pady=(0, 4))
        self.stop_sidebar_button = ui.FlatButton(
            buttons,
            tk,
            "Stop",
            self.stop_active,
            bg=COLORS["bg_hover"],
            fg=COLORS["fg"],
            hover_bg="#5a2a2a",
            font=self.ui_font,
            padx=12,
            pady=6,
            image=self.assets.icon("stop"),
            compound="left",
            anchor="w",
        )
        self.stop_sidebar_button.pack(fill="x")
        self.run_status_label = tk.Label(view, text="Not running", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small, anchor="w", padx=14)
        self.run_status_label.pack(fill="x", pady=(2, 8))
        bp_header = tk.Frame(view, bg=COLORS["bg_sidebar"])
        bp_header.pack(fill="x", padx=12, pady=(4, 2))
        tk.Label(bp_header, text="BREAKPOINTS", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small_bold, anchor="w").pack(side="left")
        remove_all = ui.FlatButton(bp_header, tk, "Remove All", self.clear_breakpoints, bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], hover_bg=COLORS["bg_hover"], hover_fg=COLORS["fg"], font=self.ui_small, padx=6, pady=2)
        remove_all.pack(side="right")
        bp_body = tk.Frame(view, bg=COLORS["bg_sidebar"])
        bp_body.pack(fill="both", expand=True, padx=(8, 4), pady=(0, 8))
        self.breakpoints_list = tk.Listbox(
            bp_body,
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg"],
            selectbackground=COLORS["bg_selected"],
            selectforeground=COLORS["fg_bright"],
            highlightthickness=0,
            bd=0,
            font=self.ui_font,
            activestyle="none",
            exportselection=False,
        )
        self.breakpoints_list.pack(side="left", fill="both", expand=True)
        bp_scroll = ttk.Scrollbar(bp_body, orient="vertical", command=self.breakpoints_list.yview, style="Bibo.Vertical.TScrollbar")
        bp_scroll.pack(side="right", fill="y")
        self.breakpoints_list.configure(yscrollcommand=bp_scroll.set)
        self.breakpoints_list.bind("<Double-Button-1>", self._on_breakpoint_activate)
        self.breakpoints_list.bind("<Return>", self._on_breakpoint_activate)
        self.breakpoints_list.bind("<Delete>", lambda _e: self._remove_selected_breakpoint())

    def _build_docs_view(self) -> None:
        tk = self.tk
        view = tk.Frame(self.sidebar_content, bg=COLORS["bg_sidebar"])
        self.sidebar_views["docs"] = view
        self._sidebar_header(view, "BIBO")
        body = tk.Frame(view, bg=COLORS["bg_sidebar"])
        body.pack(fill="both", expand=True, padx=20, pady=(10, 12))
        logo = self.assets.logo(96)
        if logo is not None:
            tk.Label(body, image=logo, bg=COLORS["bg_sidebar"]).pack(pady=(6, 8))
        tk.Label(body, text="Bibo IDE", bg=COLORS["bg_sidebar"], fg=COLORS["fg_bright"], font=self.ui_heading).pack()
        tk.Label(body, text=f"Version {__version__}  ·  Python {platform.python_version()}", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small).pack(pady=(2, 8))
        tk.Label(
            body,
            text="A small language you can read, with a focused editor, shell and debugger.",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg"],
            font=self.ui_font,
            wraplength=220,
            justify="center",
        ).pack(pady=(0, 14))

        def docs_button(label: str, icon: str, command: Any) -> None:
            ui.FlatButton(
                body,
                tk,
                label,
                command,
                bg=COLORS["bg_hover"],
                fg=COLORS["fg_bright"],
                hover_bg=COLORS["accent"],
                hover_fg=COLORS["fg_bright"],
                font=self.ui_font,
                padx=12,
                pady=7,
                image=self.assets.icon(icon),
                compound="left",
                anchor="w",
            ).pack(fill="x", pady=3)

        docs_button("Open Offline Manual", "docs", self.open_manual)
        docs_button("Python API Docs", "symbol", self.open_api_docs)
        docs_button("Language Guide", "file-bibo", self.open_language_guide)
        docs_button("Website", "globe", self.open_website)
        docs_button("About Bibo IDE", "gear", self.show_about)
        tk.Frame(body, height=1, bg=COLORS["border"]).pack(fill="x", pady=12)
        tk.Label(body, text="TIP", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small_bold, anchor="w").pack(fill="x")
        tk.Label(
            body,
            text="Ctrl+P opens files by name. Ctrl+Shift+F searches every file in the project folder. F8 starts debugging and runs to the first breakpoint.",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small,
            wraplength=232,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

    def _build_welcome(self) -> None:
        tk = self.tk
        frame = tk.Frame(self.editor_stack, bg=COLORS["bg_editor"])
        self.welcome_frame = frame
        center = tk.Frame(frame, bg=COLORS["bg_editor"])
        center.place(relx=0.5, rely=0.49, anchor="center")
        logo = self.assets.logo(96)
        if logo is not None:
            tk.Label(center, image=logo, bg=COLORS["bg_editor"]).pack(pady=(0, 8))
        tk.Label(center, text="Bibo IDE", bg=COLORS["bg_editor"], fg=COLORS["fg_bright"], font=self.ui_title).pack()
        tk.Label(
            center,
            text="A clean, fast editor, terminal and debugger for the Bibo programming language",
            bg=COLORS["bg_editor"],
            fg=COLORS["fg_muted"],
            font=self.ui_subtitle,
        ).pack(pady=(4, 18))
        columns = tk.Frame(center, bg=COLORS["bg_editor"])
        columns.pack()

        def card(title: str) -> Any:
            wrapper = tk.Frame(columns, bg=COLORS["border"], padx=1, pady=1)
            wrapper.pack(side="left", padx=8, anchor="n")
            inner = tk.Frame(wrapper, bg=COLORS["bg_sidebar"], width=384, height=396)
            inner.pack(fill="both", expand=True)
            inner.pack_propagate(False)
            tk.Label(inner, text=title.upper(), bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small_bold, anchor="w", padx=14).pack(fill="x", pady=(12, 6))
            return inner

        start_card = card("Start")

        def welcome_button(parent: Any, text: str, icon: str, shortcut: str, command: Any) -> None:
            row = tk.Frame(parent, bg=COLORS["bg_sidebar"])
            row.pack(fill="x", padx=8, pady=2)
            button = ui.FlatButton(
                row,
                tk,
                text,
                command,
                bg=COLORS["bg_sidebar"],
                fg=COLORS["fg"],
                hover_bg=COLORS["bg_hover"],
                hover_fg=COLORS["fg_bright"],
                font=self.ui_font,
                padx=8,
                pady=6,
                image=self.assets.icon(icon),
                compound="left",
                anchor="w",
            )
            button.pack(side="left", fill="x", expand=True)
            tk.Label(row, text=shortcut, bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small).pack(side="right", padx=(4, 8))

        welcome_button(start_card, "New Project...", "new-folder", "", self.new_project)
        welcome_button(start_card, "Open File...", "open-file", "Ctrl+O", self.open_file)
        welcome_button(start_card, "Open Folder...", "open-folder", "Ctrl+Shift+O", self.open_folder)
        welcome_button(start_card, "Open Offline Manual", "docs", "", self.open_manual)
        welcome_button(start_card, "Python API Docs", "symbol", "", self.open_api_docs)
        tk.Frame(start_card, height=1, bg=COLORS["border"]).pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(start_card, text="RECENT", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small_bold, anchor="w", padx=14).pack(fill="x", pady=(2, 2))
        self.welcome_recent_frame = tk.Frame(start_card, bg=COLORS["bg_sidebar"])
        self.welcome_recent_frame.pack(fill="x", padx=8)
        self._refresh_welcome()

        shortcuts = card("Keyboard Shortcuts")
        rows = [
            ("Run active file", "F5"),
            ("Run on VM", "Ctrl+F5"),
            ("Stop", "Shift+F5"),
            ("Debug (runs to breakpoint)", "F8"),
            ("Toggle breakpoint", "F9"),
            ("Step over / Step into", "F10 / F11"),
            ("Check with linter", "F6"),
            ("Format document", "F7"),
            ("Find / Replace", "Ctrl+F"),
            ("Quick open file", "Ctrl+P"),
            ("Search in project", "Ctrl+Shift+F"),
            ("Terminal / Problems", "Ctrl+` / Ctrl+Shift+M"),
            ("Toggle side bar / panel", "Ctrl+B / Ctrl+J"),
            ("Zoom editor", "Ctrl+= / - / 0"),
        ]
        grid = tk.Frame(shortcuts, bg=COLORS["bg_sidebar"])
        grid.pack(fill="x", padx=14, pady=(0, 8))
        for index, (label, keys) in enumerate(rows):
            tk.Label(grid, text=label, bg=COLORS["bg_sidebar"], fg=COLORS["fg"], font=self.ui_font, anchor="w").grid(row=index, column=0, sticky="w", pady=2)
            tk.Label(grid, text=keys, bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.mono_small, anchor="e").grid(row=index, column=1, sticky="e", padx=(16, 0), pady=2)
        tk.Label(
            center,
            text=f"Bibo {__version__}  ·  Python {platform.python_version()}  ·  Tk {self.root.tk.call('info', 'patchlevel')}",
            bg=COLORS["bg_editor"],
            fg=COLORS["fg_dim"],
            font=self.ui_small,
        ).pack(pady=(16, 0))

    def _build_debug_bar(self) -> None:
        tk = self.tk
        bar = tk.Frame(self.editor_stack, bg=COLORS["bg_debug_bar"], highlightbackground=COLORS["border_light"], highlightthickness=1)
        self.debug_bar = bar
        self.debug_state_label = tk.Label(bar, text="Debugging", bg=COLORS["bg_debug_bar"], fg=COLORS["fg"], font=self.ui_small, padx=8)
        self.debug_state_label.pack(side="left")
        controls = [
            ("continue", "play-continue", lambda: self._debug_continue(), "Continue (F5)"),
            ("over", "step-over", lambda: self._debug_send("next"), "Step Over (F10)"),
            ("into", "step-into", lambda: self._debug_send("step"), "Step Into (F11)"),
            ("stop", "stop", self.stop_debug, "Stop (Shift+F5)"),
        ]
        self.debug_bar_buttons: dict[str, ui.FlatButton] = {}
        for name, icon, command, tooltip in controls:
            button = ui.FlatButton(
                bar,
                tk,
                "",
                command,
                bg=COLORS["bg_debug_bar"],
                fg=COLORS["fg"],
                hover_bg=COLORS["bg_hover"],
                hover_fg=COLORS["fg_bright"],
                padx=6,
                pady=4,
                image=self.assets.icon(icon),
                tooltip=tooltip,
            )
            button.pack(side="left", padx=1, pady=2)
            self.debug_bar_buttons[name] = button
        self._debug_bar_visible = False

    def _build_bottom_panel(self, editor_area: Any) -> None:
        tk, ttk = self.tk, self.ttk
        bottom = tk.Frame(editor_area, bg=COLORS["bg_panel"], height=230)
        bottom.grid(row=1, column=0, sticky="nsew")
        bottom.grid_propagate(False)
        bottom.rowconfigure(1, weight=1)
        bottom.columnconfigure(0, weight=1)
        self.bottom_container = bottom
        header = tk.Frame(bottom, bg=COLORS["bg_panel"], height=35)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.columnconfigure(0, weight=1)
        self.panel_tabs = ui.TabStrip(
            header,
            tk,
            self.ui_font,
            height=35,
            bg=COLORS["bg_panel"],
            active_bg=COLORS["bg_panel"],
            inactive_bg=COLORS["bg_panel"],
            hover_bg="#2a2d2e",
            fg="#9da3a9",
            active_fg=COLORS["fg_bright"],
            indicator="bottom",
            closable=False,
            on_select=self._on_panel_tab_selected,
            border=COLORS["border"],
        )
        self.panel_tabs.canvas.grid(row=0, column=0, sticky="ew")
        close_button = ui.FlatButton(
            header,
            tk,
            "✕",
            self.hide_panel,
            bg=COLORS["bg_panel"],
            fg=COLORS["fg_muted"],
            hover_bg=COLORS["bg_hover"],
            hover_fg=COLORS["fg_bright"],
            font=self.ui_small,
            padx=8,
            pady=4,
            tooltip="Close Panel (Ctrl+J)",
        )
        close_button.grid(row=0, column=1, sticky="e", padx=(0, 6))
        self.panel_tabs.set_tabs(
            [
                ui.TabItem("output", "Output", self.assets.icon("output"), closable=False),
                ui.TabItem("problems", "Problems", self.assets.icon("problems"), closable=False),
                ui.TabItem("debug", "Debug Console", self.assets.icon("debug"), closable=False),
                ui.TabItem("terminal", "Terminal", self.assets.icon("terminal"), closable=False),
            ],
            "output",
        )
        self.panel_stack = tk.Frame(bottom, bg=COLORS["bg_panel"])
        self.panel_stack.grid(row=1, column=0, sticky="nsew")
        self.panel_stack.rowconfigure(0, weight=1)
        self.panel_stack.columnconfigure(0, weight=1)

        # Output
        output_frame = tk.Frame(self.panel_stack, bg=COLORS["bg_panel"])
        self.output_frame = output_frame
        output_frame.rowconfigure(0, weight=1)
        output_frame.columnconfigure(0, weight=1)
        self.output_text = tk.Text(
            output_frame,
            wrap="word",
            font=self.mono_font,
            bg=COLORS["bg_panel"],
            fg=COLORS["fg"],
            insertbackground=COLORS["fg_bright"],
            selectbackground="#264f78",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=10,
            pady=8,
            state="disabled",
        )
        self.output_text.grid(row=0, column=0, sticky="nsew")
        output_scroll = ttk.Scrollbar(output_frame, orient="vertical", command=self.output_text.yview, style="Bibo.Vertical.TScrollbar")
        output_scroll.grid(row=0, column=1, sticky="ns")
        self.output_text.configure(yscrollcommand=output_scroll.set)
        self.output_text.tag_configure("header", foreground=COLORS["fg_muted"])
        self.output_text.tag_configure("ok", foreground=COLORS["green"])
        self.output_text.tag_configure("error", foreground=COLORS["red"])
        self.output_text.tag_configure("normal", foreground=COLORS["fg"])

        # Problems
        problems_frame = tk.Frame(self.panel_stack, bg=COLORS["bg_panel"])
        self.problems_frame = problems_frame
        problems_frame.rowconfigure(0, weight=1)
        problems_frame.columnconfigure(0, weight=1)
        self.problems_tree = ttk.Treeview(
            problems_frame,
            columns=("message", "file", "line", "code"),
            show="tree headings",
            style="Bibo.Treeview",
            selectmode="browse",
        )
        self.problems_tree.heading("#0", text="")
        self.problems_tree.column("#0", width=34, minwidth=34, stretch=False, anchor="center")
        self.problems_tree.heading("message", text="Description", anchor="w")
        self.problems_tree.column("message", width=560, minwidth=200, stretch=True, anchor="w")
        self.problems_tree.heading("file", text="File", anchor="w")
        self.problems_tree.column("file", width=180, minwidth=80, stretch=False, anchor="w")
        self.problems_tree.heading("line", text="Line", anchor="e")
        self.problems_tree.column("line", width=60, minwidth=45, stretch=False, anchor="e")
        self.problems_tree.heading("code", text="Code", anchor="w")
        self.problems_tree.column("code", width=70, minwidth=50, stretch=False, anchor="w")
        self.problems_tree.grid(row=0, column=0, sticky="nsew")
        problems_scroll = ttk.Scrollbar(problems_frame, orient="vertical", command=self.problems_tree.yview, style="Bibo.Vertical.TScrollbar")
        problems_scroll.grid(row=0, column=1, sticky="ns")
        self.problems_tree.configure(yscrollcommand=problems_scroll.set)
        self.problems_tree.bind("<Double-1>", self._on_problem_activate)
        self.problems_tree.bind("<Return>", self._on_problem_activate)
        self.problems_status = tk.Label(problems_frame, textvariable=self.problems_status_var, bg=COLORS["bg_panel"], fg=COLORS["fg_muted"], font=self.ui_small, anchor="w", padx=10, pady=3)
        self.problems_status.grid(row=1, column=0, columnspan=2, sticky="ew")

        # Debug console
        debug_frame = tk.Frame(self.panel_stack, bg=COLORS["bg_panel"])
        self.debug_frame = debug_frame
        debug_frame.rowconfigure(0, weight=1)
        debug_frame.columnconfigure(0, weight=1)
        self.debug_text = tk.Text(
            debug_frame,
            wrap="word",
            font=self.mono_font,
            bg=COLORS["bg_panel"],
            fg=COLORS["fg"],
            selectbackground="#264f78",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=10,
            pady=8,
            state="disabled",
        )
        self.debug_text.grid(row=0, column=0, sticky="nsew")
        debug_scroll = ttk.Scrollbar(debug_frame, orient="vertical", command=self.debug_text.yview, style="Bibo.Vertical.TScrollbar")
        debug_scroll.grid(row=0, column=1, sticky="ns")
        self.debug_text.configure(yscrollcommand=debug_scroll.set)
        self.debug_text.tag_configure("prompt", foreground=COLORS["accent_bright"])
        self.debug_text.tag_configure("stopped", foreground=COLORS["yellow"])
        self.debug_text.tag_configure("header", foreground=COLORS["fg_muted"])
        debug_row = tk.Frame(debug_frame, bg=COLORS["bg_panel"])
        debug_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(2, 6))
        debug_row.columnconfigure(1, weight=1)
        tk.Label(debug_row, text="(bibo)", bg=COLORS["bg_panel"], fg=COLORS["accent_bright"], font=self.mono_small).grid(row=0, column=0, padx=(0, 6))
        self.debug_entry = tk.Entry(
            debug_row,
            bg=COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            disabledbackground="#2b2b2b",
            disabledforeground="#7a7a7a",
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border_light"],
            highlightcolor=COLORS["accent"],
            font=self.mono_font,
        )
        self.debug_entry.grid(row=0, column=1, sticky="ew", ipady=3)
        self.debug_entry.bind("<Return>", lambda _e: self._debug_send())
        self.debug_buttons: list[ui.FlatButton] = []
        for label, command in (("Locals", "locals"), ("Globals", "globals"), ("Stack", "bt"), ("Quit", "quit")):
            button = ui.FlatButton(
                debug_row,
                self.tk,
                label,
                lambda value=command: self._debug_send(value),
                bg=COLORS["bg_hover"],
                fg=COLORS["fg"],
                hover_bg=COLORS["accent"],
                hover_fg=COLORS["fg_bright"],
                font=self.ui_small,
                padx=7,
                pady=4,
            )
            button.grid(row=0, column=len(self.debug_buttons) + 2, padx=(5, 0))
            self.debug_buttons.append(button)

        # Terminal (Bibo shell)
        terminal_frame = tk.Frame(self.panel_stack, bg="#181818")
        self.terminal_frame = terminal_frame
        terminal_frame.rowconfigure(0, weight=1)
        terminal_frame.columnconfigure(0, weight=1)
        self.shell_text = tk.Text(
            terminal_frame,
            wrap="word",
            font=self.mono_font,
            bg="#181818",
            fg="#e7f0ee",
            insertbackground="#e7f0ee",
            selectbackground="#264f78",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=10,
            pady=8,
            state="disabled",
        )
        self.shell_text.grid(row=0, column=0, sticky="nsew")
        shell_scroll = ttk.Scrollbar(terminal_frame, orient="vertical", command=self.shell_text.yview, style="Bibo.Vertical.TScrollbar")
        shell_scroll.grid(row=0, column=1, sticky="ns")
        self.shell_text.configure(yscrollcommand=shell_scroll.set)
        shell_row = tk.Frame(terminal_frame, bg="#181818")
        shell_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(2, 6))
        shell_row.columnconfigure(1, weight=1)
        tk.Label(shell_row, text="bibo>", bg="#181818", fg=COLORS["accent_bright"], font=self.mono_small).grid(row=0, column=0, padx=(0, 6))
        self.shell_entry = tk.Entry(
            shell_row,
            bg="#252526",
            fg="#e7f0ee",
            insertbackground="#e7f0ee",
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border_light"],
            highlightcolor=COLORS["accent"],
            font=self.mono_font,
        )
        self.shell_entry.grid(row=0, column=1, sticky="ew", ipady=3)
        self.shell_entry.bind("<Return>", self._shell_send)
        self.shell_entry.bind("<Up>", lambda _e: self._shell_history_move(-1))
        self.shell_entry.bind("<Down>", lambda _e: self._shell_history_move(1))
        restart = ui.FlatButton(
            shell_row,
            self.tk,
            "Restart",
            self._shell_restart,
            bg="#2d2d2d",
            fg=COLORS["fg"],
            hover_bg="#3e3e42",
            hover_fg=COLORS["fg_bright"],
            font=self.ui_small,
            padx=9,
            pady=4,
            image=self.assets.icon("restart"),
            compound="left",
            tooltip="Restart the Bibo shell",
        )
        restart.grid(row=0, column=2, padx=(6, 0))

        self.panel_frames = {
            "output": output_frame,
            "problems": problems_frame,
            "debug": debug_frame,
            "terminal": terminal_frame,
        }
        self._show_panel_frame("output")
        self._set_debug_enabled(False)

    def _build_statusbar(self) -> None:
        tk = self.tk
        bar = tk.Frame(self.root, bg=COLORS["bg_status"], height=24)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_propagate(False)
        self.status_bar = bar
        tk.Label(bar, textvariable=self.status_left_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=10).pack(side="left", fill="y")
        self.status_debug_label = tk.Label(bar, textvariable=self.status_debug_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small_bold, padx=8)
        self.status_debug_label.pack(side="left", fill="y")
        for var in (self.status_language_var, self.status_eol_var, self.status_encoding_var, self.status_indent_var):
            tk.Label(bar, textvariable=var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8).pack(side="right", fill="y")
        position = tk.Label(bar, textvariable=self.status_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8, cursor="hand2")
        position.pack(side="right", fill="y")
        position.bind("<Button-1>", lambda _e: self.go_to_line())
        self.status_position_label = position
        problems = tk.Label(bar, textvariable=self.status_problems_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8, cursor="hand2")
        problems.pack(side="right", fill="y")
        problems.bind("<Button-1>", lambda _e: self.show_panel("problems"))
        self.status_problems_label = problems

    def _bind_shortcuts(self) -> None:
        bindings = {
            "<Control-n>": lambda _e: self.new_file(),
            "<Control-o>": lambda _e: self.open_file(),
            "<Control-s>": lambda _e: self.save_file(),
            "<Control-Shift-S>": lambda _e: self.save_file(save_as=True),
            "<Control-Shift-s>": lambda _e: self.save_file(save_as=True),
            "<Control-Alt-s>": lambda _e: self.save_all(),
            "<Control-w>": lambda _e: self.close_document(),
            "<Control-q>": lambda _e: self._on_close(),
            "<Control-f>": lambda _e: self.show_find_dialog(),
            "<Control-g>": lambda _e: self.go_to_line(),
            "<Control-slash>": lambda _e: self.toggle_comment(),
            "<Control-p>": lambda _e: self.show_quick_open(),
            "<Control-Shift-N>": lambda _e: self.new_file_in_explorer(),
            "<Control-Shift-n>": lambda _e: self.new_file_in_explorer(),
            "<Control-Shift-O>": lambda _e: self.open_folder(),
            "<Control-Shift-o>": lambda _e: self.open_folder(),
            "<Control-Shift-E>": lambda _e: self.show_sidebar_view("explorer"),
            "<Control-Shift-e>": lambda _e: self.show_sidebar_view("explorer"),
            "<Control-Shift-F>": lambda _e: self.show_sidebar_view("search"),
            "<Control-Shift-f>": lambda _e: self.show_sidebar_view("search"),
            "<Control-Shift-D>": lambda _e: self.show_sidebar_view("run"),
            "<Control-Shift-d>": lambda _e: self.show_sidebar_view("run"),
            "<Control-Shift-M>": lambda _e: self.show_panel("problems"),
            "<Control-Shift-m>": lambda _e: self.show_panel("problems"),
            "<Control-b>": lambda _e: self.toggle_sidebar(),
            "<Control-j>": lambda _e: self.toggle_panel(),
            "<Control-equal>": lambda _e: self.change_font_size(1),
            "<Control-plus>": lambda _e: self.change_font_size(1),
            "<Control-minus>": lambda _e: self.change_font_size(-1),
            "<Control-0>": lambda _e: self.reset_font_size(),
            "<F5>": lambda _e: self._f5(),
            "<Control-F5>": lambda _e: self.run_program(use_vm=True),
            "<Shift-F5>": lambda _e: self.stop_active(),
            "<F6>": lambda _e: self.check_problems(),
            "<F7>": lambda _e: self.format_code(),
            "<F8>": lambda _e: self.start_debug(),
            "<F9>": lambda _e: self.toggle_breakpoint(),
            "<F10>": lambda _e: self._debug_send("next"),
            "<F11>": lambda _e: self._debug_send("step"),
        }
        for sequence, callback in bindings.items():
            try:
                self.root.bind(sequence, callback)
            except Exception:  # noqa: BLE001
                pass
        for sequence in ("<Control-grave>", "<Control-asciitilde>"):
            try:
                self.root.bind(sequence, lambda _e: self.show_panel("terminal"))
            except Exception:  # noqa: BLE001
                pass
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # --- document properties and compatibility helpers ----------------------
    @property
    def doc(self) -> Optional[EditorDocument]:
        if self.active_id is None:
            return None
        return self.documents.get(self.active_id)

    @property
    def text(self) -> Any:
        doc = self.doc
        return doc.text if doc is not None else None

    @property
    def minimap(self) -> Any:
        doc = self.doc
        return doc.minimap if doc is not None else None

    @property
    def path(self) -> Optional[Path]:
        doc = self.doc
        return doc.path if doc is not None else None

    @path.setter
    def path(self, value: Optional[Path]) -> None:
        doc = self.doc
        if doc is not None:
            doc.path = Path(value).resolve() if value is not None else None
            doc.title = doc.path.name if doc.path is not None else doc.title
            self._update_tab_for(doc)
            self._update_title()

    @property
    def dirty(self) -> bool:
        doc = self.doc
        return bool(doc.dirty) if doc is not None else False

    @dirty.setter
    def dirty(self, value: bool) -> None:
        doc = self.doc
        if doc is not None:
            doc.dirty = bool(value)
            self._update_tab_for(doc)
            self._update_title()

    @property
    def breakpoints(self) -> set[int]:
        doc = self.doc
        return doc.breakpoints if doc is not None else set()

    @breakpoints.setter
    def breakpoints(self, value: set[int]) -> None:
        doc = self.doc
        if doc is not None:
            doc.breakpoints = set(value)
            self._on_breakpoints_changed()

    @property
    def outline_items(self) -> list[OutlineItem]:
        doc = self.doc
        return doc.outline_items if doc is not None else []

    @property
    def problems(self) -> list[Problem]:
        doc = self.doc
        return doc.problems if doc is not None else []

    @problems.setter
    def problems(self, value: list[Problem]) -> None:
        doc = self.doc
        if doc is not None:
            doc.problems = list(value)

    @property
    def problem_lines(self) -> dict[int, str]:
        doc = self.doc
        return doc.problem_lines if doc is not None else {}

    @property
    def debug_line(self) -> Optional[int]:
        doc = self.doc
        return doc.debug_line if doc is not None else None

    @debug_line.setter
    def debug_line(self, value: Optional[int]) -> None:
        doc = self.doc
        if doc is not None:
            doc.debug_line = value
            self._apply_line_tags(doc)

    # --- sidebar and panel visibility --------------------------------------
    def _activity_hover(self, key: str, entering: bool) -> None:
        frame, indicator, label = self._activity[key]
        active = self.current_sidebar == key and self.sidebar_visible
        bg = COLORS["bg_sidebar"] if active else ("#3f3f46" if entering else COLORS["bg_activity"])
        frame.configure(bg=bg)
        label.configure(bg=bg)

    def _activity_clicked(self, key: str) -> None:
        if self.sidebar_visible and self.current_sidebar == key:
            self.toggle_sidebar()
            return
        self.sidebar_visible = True
        self.current_sidebar = key
        self._apply_sidebar_state()

    def _apply_sidebar_state(self) -> None:
        if self.sidebar_visible:
            self.sidebar.grid()
        else:
            self.sidebar.grid_remove()
        for key, (frame, indicator, label) in self._activity.items():
            active = key == self.current_sidebar and self.sidebar_visible
            bg = COLORS["bg_sidebar"] if active else COLORS["bg_activity"]
            frame.configure(bg=bg)
            label.configure(bg=bg)
            indicator.configure(bg=COLORS["accent"] if active else COLORS["bg_activity"])
        for view in self.sidebar_views.values():
            view.pack_forget()
        view = self.sidebar_views.get(self.current_sidebar)
        if view is not None:
            view.pack(fill="both", expand=True)

    def show_sidebar_view(self, key: str) -> None:
        if key not in self.sidebar_views:
            return
        self.current_sidebar = key
        self.sidebar_visible = True
        self._apply_sidebar_state()
        if key == "search":
            self.search_entry.focus_set()
        elif key == "explorer":
            self._refresh_outline_panel()

    def toggle_sidebar(self) -> None:
        self.sidebar_visible = not self.sidebar_visible
        self._apply_sidebar_state()

    def _show_panel_frame(self, tab_id: str) -> None:
        for name, frame in self.panel_frames.items():
            if name == tab_id:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_remove()
        self.current_panel_tab = tab_id
        self.panel_tabs.set_active(tab_id)

    def _on_panel_tab_selected(self, tab_id: str) -> None:
        self.panel_visible = True
        self.bottom_container.grid()
        self._show_panel_frame(tab_id)
        if tab_id == "terminal":
            self._ensure_shell()
            self.shell_entry.focus_set()

    def show_panel(self, tab_id: Optional[str] = None) -> None:
        if tab_id is None:
            tab_id = self.current_panel_tab
        if tab_id not in self.panel_frames:
            tab_id = "output"
        self.panel_visible = True
        self.bottom_container.grid()
        self._show_panel_frame(tab_id)
        if tab_id == "terminal":
            self._ensure_shell()
            self.shell_entry.focus_set()

    def hide_panel(self) -> None:
        self.panel_visible = False
        self.bottom_container.grid_remove()

    def toggle_panel(self) -> None:
        if self.panel_visible:
            self.hide_panel()
        else:
            self.show_panel()

    # --- welcome page -------------------------------------------------------
    def _refresh_welcome(self) -> None:
        frame = getattr(self, "welcome_recent_frame", None)
        if frame is None:
            return
        tk = self.tk
        for child in frame.winfo_children():
            child.destroy()
        existing = [path for path in self.recent_files if Path(path).is_file()][:5]
        if not existing:
            tk.Label(frame, text="No recent files", bg=COLORS["bg_sidebar"], fg=COLORS["fg_dim"], font=self.ui_small, anchor="w", padx=6, pady=4).pack(fill="x")
            return
        for path_text in existing:
            path = Path(path_text)
            row = tk.Frame(frame, bg=COLORS["bg_sidebar"])
            row.pack(fill="x", pady=1)
            button = ui.FlatButton(
                row,
                tk,
                path.name,
                lambda p=path: self.load_file(p),
                bg=COLORS["bg_sidebar"],
                fg=COLORS["fg"],
                hover_bg=COLORS["bg_hover"],
                hover_fg=COLORS["fg_bright"],
                font=self.ui_font,
                padx=7,
                pady=4,
                image=self.assets.icon("file-bibo" if path.suffix.lower() == ".bibo" else "file"),
                compound="left",
                anchor="w",
            )
            button.pack(side="left", fill="x", expand=True)
            ui.Tooltip(button.widget, tk, str(path), font=self.ui_small)

    def _show_welcome(self) -> None:
        for doc in self.documents.values():
            doc.frame.pack_forget()
        self.welcome_frame.pack(fill="both", expand=True)
        self.find_bar.hide()
        self._refresh_welcome()
        self._rebuild_tabs()
        self._update_title()
        self._update_status()
        self._update_command_states()
        self.outline_list.delete(0, "end")
        self.outline_count_label.configure(text="")
        self._refresh_breakpoints_view()
        self._populate_problems_panel(None)

    def show_welcome_tab(self) -> None:
        for doc_id in list(self.doc_order):
            if not self.close_document(doc_id):
                break
        if not self.documents:
            self._show_welcome()

    # --- tabs ---------------------------------------------------------------
    def _rebuild_tabs(self) -> None:
        if not self.doc_order:
            items = [ui.TabItem("__welcome__", "Start", self.assets.logo(24), closable=False)]
            self.editor_tabs.set_tabs(items, "__welcome__")
            return
        items = []
        for doc_id in self.doc_order:
            doc = self.documents[doc_id]
            icon = self.assets.icon("file-bibo" if (doc.path is not None and doc.path.suffix.lower() == ".bibo") else "file")
            items.append(ui.TabItem(doc.id, doc.title, icon, dirty=doc.dirty, closable=True))
        self.editor_tabs.set_tabs(items, self.active_id)

    def _update_tab_for(self, doc: EditorDocument) -> None:
        self.editor_tabs.update_item(doc.id, label=doc.title, dirty=doc.dirty)

    def _on_editor_tab_selected(self, doc_id: str) -> None:
        if doc_id == "__welcome__":
            if not self.doc_order:
                self._show_welcome()
            return
        if doc_id in self.documents:
            self._activate_document(doc_id)

    def _on_editor_tab_close(self, doc_id: str) -> None:
        self.close_document(doc_id)

    # --- document lifecycle -------------------------------------------------
    def _next_untitled_title(self) -> str:
        self._untitled_counter += 1
        return f"Untitled-{self._untitled_counter}"

    def _add_document(self, doc: EditorDocument) -> None:
        self.documents[doc.id] = doc
        self.doc_order.append(doc.id)
        self._rebuild_tabs()
        self._activate_document(doc.id)

    def _activate_document(self, doc_id: str) -> None:
        doc = self.documents.get(doc_id)
        if doc is None:
            return
        for other in self.documents.values():
            other.frame.pack_forget()
        self.welcome_frame.pack_forget()
        doc.frame.pack(fill="both", expand=True)
        self.active_id = doc_id
        self.find_bar.hide()
        self.editor_tabs.set_active(doc_id)
        self._populate_problems_panel(doc)
        self._refresh_outline_panel()
        self._refresh_breakpoints_view()
        self._update_title()
        self._update_status()
        self._update_command_states()
        # Defer geometry-dependent work until the frame is mapped.
        if doc._activate_job is not None:
            try:
                self.root.after_cancel(doc._activate_job)
            except Exception:  # noqa: BLE001
                pass
        doc._activate_job = self.root.after_idle(self._refresh_after_activate, doc)
        doc.text.focus_set()

    def _refresh_after_activate(self, doc: EditorDocument) -> None:
        doc._activate_job = None
        if self._closing or doc.id not in self.documents:
            return
        self._refresh_analysis(doc)

    def _close_document_internal(self, doc_id: str) -> None:
        if doc_id in self.doc_order:
            self._removed_index = self.doc_order.index(doc_id)
        self._remove_document(doc_id)

    def new_file(self, content: str = "", title: Optional[str] = None) -> EditorDocument:
        self._untitled_counter += 1
        doc_id = f"untitled-{self._untitled_counter}"
        doc_title = title or f"Untitled-{self._untitled_counter}"
        doc = EditorDocument(self, doc_id, path=None, content=content, title=doc_title)
        self._add_document(doc)
        self._refresh_breakpoints_view()
        return doc

    def open_file(self, path: Optional[Path] = None) -> None:
        if path is not None:
            self.load_file(Path(path))
            return
        selected = self.filedialog.askopenfilenames(
            title="Open Bibo file",
            initialdir=str(self._dialog_initial_dir()),
            filetypes=[("Bibo files", "*.bibo"), ("All files", "*.*")],
        )
        if not selected:
            return
        for item in selected:
            self.load_file(Path(item))

    def load_file(self, path: Path, *, focus: bool = True) -> bool:
        path = Path(path)
        if not path.is_file():
            self._show_error("Cannot Open File", f"File not found:\n{path}")
            return False
        resolved = path.resolve()
        for doc in self.documents.values():
            if doc.path == resolved:
                self._activate_document(doc.id)
                return True
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            self._show_error("Cannot Open File", f"Could not open {path}:\n{error}")
            return False
        source = source.replace("\r\n", "\n").replace("\r", "\n")
        doc_id = f"file:{resolved}"
        counter = 1
        while doc_id in self.documents:
            counter += 1
            doc_id = f"file:{resolved}#{counter}"
        doc = EditorDocument(self, doc_id, path=resolved, content=source, title=resolved.name)
        if self.project_folder is None:
            self.set_project_folder(resolved.parent, remember=False)
        self._add_document(doc)
        self._remember_recent_file(resolved)
        if focus:
            doc.text.focus_set()
        return True

    def save_file(self, save_as: bool = False, doc: Optional[EditorDocument] = None) -> bool:
        target_doc = doc or self.doc
        if target_doc is None:
            return False
        target = target_doc.path
        if target is None or save_as:
            initial = str(target) if target is not None else str(self._dialog_initial_dir() / "untitled.bibo")
            selected = self.filedialog.asksaveasfilename(
                title="Save Bibo file",
                initialfile=Path(initial).name,
                initialdir=str(Path(initial).parent),
                defaultextension=".bibo",
                filetypes=[("Bibo files", "*.bibo"), ("All files", "*.*")],
            )
            if not selected:
                return False
            target = Path(selected)
        try:
            content = target_doc.get_text()
            if not content.endswith("\n"):
                content += "\n"
            target.write_text(content, encoding="utf-8", newline="\n")
        except OSError as error:
            self._show_error("Cannot Save File", f"Could not save {target}:\n{error}")
            return False
        target_doc.path = target.resolve()
        target_doc.title = target_doc.path.name
        target_doc.dirty = False
        self._update_tab_for(target_doc)
        self._remember_recent_file(target_doc.path)
        if self.project_folder is None:
            self.set_project_folder(target_doc.path.parent)
        if target_doc.id == self.active_id:
            self._update_title()
            self._update_status()
        self._update_command_states()
        return True

    def save_all(self) -> bool:
        for doc_id in list(self.doc_order):
            doc = self.documents.get(doc_id)
            if doc is None or not doc.dirty:
                continue
            if doc.path is not None:
                if not self.save_file(doc=doc):
                    return False
            else:
                self._activate_document(doc_id)
                if not self.save_file(doc=doc):
                    return False
        return True

    def close_document(self, doc_id: Optional[str] = None) -> bool:
        target_id = doc_id or self.active_id
        if target_id is None or target_id not in self.documents:
            return False
        doc = self.documents[target_id]
        if doc.dirty:
            choice = self._confirm_save(doc)
            if choice == "cancel":
                return False
            if choice == "save":
                if not self.save_file(doc=doc):
                    return False
        self._close_document_internal(target_id)
        return True

    def _remove_document(self, doc_id: str) -> None:
        doc = self.documents.pop(doc_id, None)
        if doc is None:
            return
        if doc_id in self.doc_order:
            self.doc_order.remove(doc_id)
        for job_name in ("_refresh_job", "_activate_job", "_click_job"):
            job = getattr(doc, job_name, None)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except Exception:  # noqa: BLE001
                    pass
                setattr(doc, job_name, None)
        try:
            doc.frame.destroy()
        except Exception:  # noqa: BLE001
            pass
        if self.active_id == doc_id:
            self.active_id = None
        if self.doc_order:
            index = min(len(self.doc_order) - 1, max(0, getattr(self, "_removed_index", 0)))
            self._activate_document(self.doc_order[index])
        else:
            self._show_welcome()
        self._rebuild_tabs()
        self._refresh_breakpoints_view()

    def _confirm_save(self, doc: EditorDocument) -> str:
        key = ui.show_dialog(
            self.root,
            self.tk,
            "Unsaved Changes",
            f"Save changes to {doc.title} before closing?",
            buttons=[("Save", "save", True), ("Don't Save", "discard", False), ("Cancel", "cancel", False)],
            font=self.ui_font,
            default_key="save",
            cancel_key="cancel",
            width=380,
        )
        if key not in ("save", "discard"):
            return "cancel"
        return str(key)

    def _show_error(self, title: str, message: str) -> None:
        ui.show_dialog(
            self.root,
            self.tk,
            title,
            message,
            buttons=[("OK", "ok", True)],
            font=self.ui_font,
            default_key="ok",
            cancel_key="ok",
            width=420,
        )

    def _show_message(self, title: str, message: str) -> None:
        self._show_error(title, message)

    # --- compatibility editing helpers -------------------------------------
    def _active_or_new(self) -> EditorDocument:
        doc = self.doc
        if doc is None:
            doc = self.new_file()
        return doc

    def _set_text(self, content: str) -> None:
        doc = self._active_or_new()
        doc.set_content(content)
        self._refresh_analysis(doc)
        self._update_tab_for(doc)

    def _get_text(self) -> str:
        doc = self.doc
        return doc.get_text() if doc is not None else ""

    def get_line(self, line: int, doc: Optional[EditorDocument] = None) -> str:
        target = doc or self.doc
        if target is None:
            return ""
        return target.text.get(f"{line}.0", f"{line}.end")

    # --- editor events ------------------------------------------------------
    def _configure_text_tags(self, text: Any) -> None:
        for tag, color in SYNTAX_COLORS.items():
            if tag == "com":
                text.tag_configure(tag, foreground=color, font=self.mono_italic)
            elif tag == "kw":
                text.tag_configure(tag, foreground=color, font=self.mono_bold)
            else:
                text.tag_configure(tag, foreground=color)
        text.tag_configure("currentline", background="#282828")
        text.tag_configure("debugline", background="#3a3418")
        text.tag_configure("warnline", background="#332f1c")
        text.tag_configure("errline", background="#3a1d1d")
        text.tag_configure("match", background="#3a3d41", foreground=COLORS["fg_bright"])
        text.tag_configure("searchhit", background="#515c6a")
        for tag in ("currentline", "debugline", "warnline", "errline", "searchhit", "match"):
            text.tag_lower(tag)
        text.tag_raise("match")

    def _on_document_modified(self, doc: EditorDocument) -> None:
        if self._closing or doc._suppress_modified:
            return
        try:
            modified = bool(doc.text.edit_modified())
        except Exception:  # noqa: BLE001
            return
        if not modified:
            return
        doc.text.edit_modified(False)
        if not doc.dirty:
            doc.dirty = True
            self._update_tab_for(doc)
            self._update_title()
        self._update_command_states()
        self._schedule_document_refresh(doc)

    def _schedule_document_refresh(self, doc: EditorDocument) -> None:
        if self._closing:
            return
        if doc._refresh_job is not None:
            try:
                self.root.after_cancel(doc._refresh_job)
            except Exception:  # noqa: BLE001
                pass
        doc._refresh_job = self.root.after(140, self._refresh_analysis, doc)

    def _on_document_key(self, doc: EditorDocument) -> None:
        if doc.id != self.active_id:
            return
        self._update_cursor(doc)
        self._schedule_document_refresh(doc)

    def _on_document_click(self, doc: EditorDocument) -> None:
        if doc.id == self.active_id:
            self._update_cursor(doc)

    def _refresh_analysis(self, doc: Optional[EditorDocument] = None) -> None:
        target = doc or self.doc
        if target is None or self._closing:
            return
        target._refresh_job = None
        self._highlight_syntax(target)
        self._refresh_outline(target)
        self._apply_line_tags(target)
        self._redraw_gutter(target)
        self._draw_minimap(target)
        self._update_minimap_viewport(target)
        if target.id == self.active_id:
            self._refresh_outline_panel()
            self._update_status()

    def _refresh_all_documents(self) -> None:
        for doc in self.documents.values():
            self._refresh_analysis(doc)

    def _highlight_syntax(self, doc: EditorDocument) -> None:
        content = doc.get_text()
        for tag in ("kw", "bi", "str", "num", "com", "op", "br"):
            doc.text.tag_remove(tag, "1.0", "end")
        spans = highlight_source(content)
        for span in spans:
            doc.text.tag_add(span.tag, f"{span.line}.{span.start}", f"{span.line}.{span.end}")

    def _refresh_outline(self, doc: EditorDocument) -> None:
        doc.outline_items = outline_source(doc.get_text())

    def _refresh_outline_panel(self) -> None:
        doc = self.doc
        self.outline_list.delete(0, "end")
        if doc is None:
            self.outline_count_label.configure(text="")
            return
        for item in doc.outline_items:
            self.outline_list.insert("end", f"  {item.name}({item.detail})")
        self.outline_count_label.configure(text=str(len(doc.outline_items)) if doc.outline_items else "")

    def _on_outline_activate(self, _event: Any = None) -> None:
        selection = self.outline_list.curselection()
        if not selection or self.doc is None:
            return
        index = int(selection[0])
        if 0 <= index < len(self.doc.outline_items):
            item = self.doc.outline_items[index]
            self.jump_to(item.line, 1)

    def _apply_line_tags(self, doc: EditorDocument) -> None:
        text = doc.text
        for tag in ("currentline", "debugline", "warnline", "errline", "match"):
            text.tag_remove(tag, "1.0", "end")
        for line, severity in doc.problem_lines.items():
            tag = "errline" if severity == "error" else "warnline"
            text.tag_add(tag, f"{line}.0", f"{line}.0 lineend +1c")
        if doc.debug_line is not None:
            text.tag_add("debugline", f"{doc.debug_line}.0", f"{doc.debug_line}.0 lineend +1c")
        current = text.index("insert").split(".")[0]
        text.tag_add("currentline", f"{current}.0", f"{current}.0 lineend +1c")
        if doc.id == self.active_id:
            self._highlight_matching_bracket(doc)

    def _highlight_matching_bracket(self, doc: EditorDocument) -> None:
        text = doc.text
        text.tag_remove("match", "1.0", "end")
        index = text.index("insert")
        line_text, col_text = index.split(".")
        line, col = int(line_text), int(col_text)
        bracket = None
        if col > 0:
            candidate = text.get(f"{line}.{col - 1}", f"{line}.{col}")
            if candidate in "()[]{}":
                bracket = (line, col)
        if bracket is None:
            candidate = text.get(index, f"{index}+1c")
            if candidate in "()[]{}":
                bracket = (line, col + 1)
        if bracket is None:
            return
        match = matching_bracket(doc.get_text(), bracket[0], bracket[1])
        if match is None:
            return
        for point in (bracket, match):
            text.tag_add("match", f"{point[0]}.{point[1] - 1}", f"{point[0]}.{point[1]}")

    def _update_cursor(self, doc: Optional[EditorDocument] = None) -> None:
        if self._closing:
            return
        target = doc or self.doc
        if target is None or (doc is not None and target.id != self.active_id):
            return
        line = target.text.index("insert").split(".")[0]
        target.text.tag_remove("currentline", "1.0", "end")
        target.text.tag_add("currentline", f"{line}.0", f"{line}.0 lineend +1c")
        self._highlight_matching_bracket(target)
        self._update_status()
        self._redraw_gutter(target)

    def _on_editor_resize(self, doc: EditorDocument) -> None:
        if doc.id == self.active_id and not self._closing:
            self._redraw_gutter(doc)
            self._draw_minimap(doc)
            self._update_minimap_viewport(doc)

    def _redraw_gutter(self, doc: EditorDocument) -> None:
        canvas = doc.gutter
        canvas.delete("all")
        doc._gutter_lines = []
        text = doc.text
        try:
            top = text.index("@0,0")
            bottom_index = text.index(f"@0,{max(1, text.winfo_height())}")
            top_line = int(top.split(".")[0])
            bottom_line = int(bottom_index.split(".")[0])
        except Exception:  # noqa: BLE001
            return
        width = max(58, 34 + 8 * len(str(max(1, bottom_line))))
        if int(float(canvas.cget("width"))) != width:
            canvas.configure(width=width)
        height = text.winfo_height()
        current_line = int(text.index("insert").split(".")[0])
        for line in range(top_line, bottom_line + 2):
            info = text.dlineinfo(f"{line}.0")
            if info is None:
                continue
            _x, y, _w, line_height, _baseline = info
            doc._gutter_lines.append((line, y, y + line_height))
            color = "#c6c6c6" if line == current_line else "#858585"
            canvas.create_text(width - 10, y + 2, anchor="ne", text=str(line), fill=color, font=self.mono_small)
            if line in doc.breakpoints:
                canvas.create_oval(7, y + line_height / 2 - 4, 15, y + line_height / 2 + 4, fill="#e51400", outline="#ff6b6b")
            if line == doc.debug_line:
                canvas.create_polygon(5, y + line_height / 2 - 5, 16, y + line_height / 2, 5, y + line_height / 2 + 5, fill="#ffcc00", outline="")
            severity = doc.problem_lines.get(line)
            if severity and line not in doc.breakpoints and line != doc.debug_line:
                fill = COLORS["red"] if severity == "error" else COLORS["yellow"]
                canvas.create_oval(20, y + line_height / 2 - 3, 26, y + line_height / 2 + 3, fill=fill, outline="")
        canvas.configure(scrollregion=(0, 0, width, height))

    def _on_gutter_click(self, doc: EditorDocument, event: Any) -> None:
        for line, start, end in doc._gutter_lines:
            if start <= event.y <= end:
                if doc.id != self.active_id:
                    self._activate_document(doc.id)
                self._toggle_breakpoint_line(doc, line)
                return

    def _toggle_breakpoint_line(self, doc: EditorDocument, line: int) -> None:
        if line in doc.breakpoints:
            doc.breakpoints.remove(line)
        else:
            doc.breakpoints.add(line)
        self._redraw_gutter(doc)
        self._on_breakpoints_changed()

    def toggle_breakpoint(self, doc: Optional[EditorDocument] = None) -> None:
        target = doc or self.doc
        if target is None:
            return
        line = int(target.text.index("insert").split(".")[0])
        self._toggle_breakpoint_line(target, line)

    def clear_breakpoints(self) -> None:
        for doc in self.documents.values():
            if doc.breakpoints:
                doc.breakpoints.clear()
                self._redraw_gutter(doc)
        self._on_breakpoints_changed()

    def _on_breakpoints_changed(self) -> None:
        self._refresh_breakpoints_view()
        self._update_command_states()

    def _refresh_breakpoints_view(self) -> None:
        if not hasattr(self, "breakpoints_list"):
            return
        self.breakpoints_list.delete(0, "end")
        self._breakpoint_map = {}
        row = 0
        # Active document first, then the remaining documents in tab order.
        ordered = ([self.doc] if self.doc is not None else []) + [
            self.documents[doc_id] for doc_id in self.doc_order if doc_id != self.active_id
        ]
        for doc in ordered:
            if doc is None:
                continue
            for line in sorted(doc.breakpoints):
                self.breakpoints_list.insert("end", f"  {doc.title}:{line}")
                self._breakpoint_map[row] = (doc.id, line)
                row += 1
        if row == 0:
            self.breakpoints_list.insert("end", "  No breakpoints")
            self.breakpoints_list.itemconfigure(0, foreground=COLORS["fg_dim"])

    def _on_breakpoint_activate(self, _event: Any = None) -> None:
        selection = self.breakpoints_list.curselection()
        if not selection:
            return
        entry = self._breakpoint_map.get(int(selection[0]))
        if entry is None:
            return
        doc_id, line = entry
        if doc_id in self.documents:
            self._activate_document(doc_id)
            self.jump_to(line, 1)

    def _remove_selected_breakpoint(self) -> None:
        selection = self.breakpoints_list.curselection()
        if not selection:
            return
        entry = self._breakpoint_map.get(int(selection[0]))
        if entry is None:
            return
        doc_id, line = entry
        doc = self.documents.get(doc_id)
        if doc is not None:
            doc.breakpoints.discard(line)
            self._redraw_gutter(doc)
        self._on_breakpoints_changed()

    # --- minimap ------------------------------------------------------------
    def _draw_minimap(self, doc: EditorDocument) -> None:
        canvas = doc.minimap
        canvas.delete("code")
        canvas.delete("viewport")
        try:
            height = canvas.winfo_height()
            width = int(float(canvas.cget("width")))
        except Exception:  # noqa: BLE001
            return
        if height <= 1:
            height = 240
        if width < 10 or height < 10 or doc.id != self.active_id:
            return
        content = doc.get_text()
        lines = content.split("\n")
        total = max(1, len(lines))
        padding = 4
        usable = max(1, height - 2 * padding)
        step = usable / total
        max_columns = max((len(line) for line in lines), default=1) or 1
        spans = highlight_source(content)
        spans_by_line: dict[int, list[HighlightSpan]] = {}
        for span in spans:
            spans_by_line.setdefault(span.line, []).append(span)
        colors = {"kw": "#4f8fca", "bi": "#b8b77c", "str": "#b07a62", "num": "#9aa889", "com": "#5a8a55", "op": "#6f6f6f", "br": "#8a8a8a"}
        max_items = 2200
        stride = max(1, total // max_items)
        for line_number in range(1, total + 1, stride):
            line = lines[line_number - 1]
            if not line.strip():
                continue
            y = padding + (line_number - 1) * step * stride
            if y > height - padding:
                break
            line_spans = spans_by_line.get(line_number)
            if line_spans:
                for span in line_spans:
                    x1 = padding + (span.start / max_columns) * (width - 2 * padding)
                    x2 = padding + (span.end / max_columns) * (width - 2 * padding)
                    if x2 - x1 < 1:
                        x2 = x1 + 1
                    color = colors.get(span.tag, "#7a7a7a")
                    canvas.create_line(x1, y, min(x2, width - padding), y, fill=color, width=1, tags="code")
            else:
                x2 = padding + (min(len(line), max_columns) / max_columns) * (width - 2 * padding)
                canvas.create_line(padding, y, min(x2, width - padding), y, fill="#6c6c6c", width=1, tags="code")
        self._update_minimap_viewport(doc)

    def _update_minimap_viewport(self, doc: EditorDocument) -> None:
        canvas = doc.minimap
        canvas.delete("viewport")
        if doc.id != self.active_id:
            return
        try:
            height = max(1, canvas.winfo_height())
            width = int(float(canvas.cget("width")))
            first, last = doc.text.yview()
        except Exception:  # noqa: BLE001
            return
        padding = 4
        usable = max(1, height - 2 * padding)
        y1 = padding + float(first) * usable
        y2 = padding + float(last) * usable
        if y2 - y1 < 10:
            y2 = min(height - padding, y1 + 10)
        canvas.create_rectangle(1, y1, width - 1, y2, outline="#4a4a4a", fill="#2a2d2e", tags="viewport")
        if canvas.find_withtag("code"):
            canvas.tag_lower("viewport", "code")

    def _on_minimap_drag(self, doc: EditorDocument, event: Any) -> str:
        if doc.id != self.active_id:
            return "break"
        try:
            height = max(1, doc.minimap.winfo_height())
            first, last = doc.text.yview()
        except Exception:  # noqa: BLE001
            return "break"
        fraction = max(0.0, min(1.0, (event.y - 4) / max(1, height - 8)))
        span = max(0.0, float(last) - float(first))
        doc.text.yview_moveto(max(0.0, min(1.0, fraction - span / 2)))
        self._update_minimap_viewport(doc)
        self._redraw_gutter(doc)
        return "break"

    # --- editor commands ----------------------------------------------------
    def _on_return(self, doc: Optional[EditorDocument] = None, _event: Any = None) -> str:
        target = doc or self.doc
        if target is None:
            return "break"
        text = target.text
        before = text.get("insert linestart", "insert")
        after = text.get("insert", "insert lineend")
        base = len(before) - len(before.lstrip(" "))
        stripped = before.lstrip(" ")
        if stripped.startswith(("}", ")", "]")):
            indent = max(0, base - 4)
        else:
            indent = base
            if before.rstrip().endswith("{"):
                indent += 4
        if after.lstrip().startswith("}"):
            text.insert("insert", "\n" + " " * indent + "\n" + " " * base)
            text.mark_set("insert", f"insert-{1 + base}c")
        else:
            text.insert("insert", "\n" + " " * indent)
        text.see("insert")
        self._on_document_key(target)
        return "break"

    def _dedent_line(self, doc: EditorDocument, line: int) -> None:
        text = doc.text
        content = doc.text.get(f"{line}.0", f"{line}.end")
        if content.startswith("    "):
            text.delete(f"{line}.0", f"{line}.4")
        elif content.startswith("\t"):
            text.delete(f"{line}.0", f"{line}.1")
        elif content.startswith(" "):
            count = 0
            while count < 4 and count < len(content) and content[count] == " ":
                count += 1
            text.delete(f"{line}.0", f"{line}.{count}")

    def _indent_selection(self, dedent: bool, doc: Optional[EditorDocument] = None) -> str:
        target = doc or self.doc
        if target is None:
            return "break"
        text = target.text
        has_selection = bool(text.tag_ranges("sel"))
        first = text.index("sel.first") if has_selection else text.index("insert linestart")
        last = text.index("sel.last") if has_selection else text.index("insert lineend")
        try:
            start_line = int(first.split(".")[0])
            end_line = int(last.split(".")[0])
            if has_selection and last.endswith(".0") and end_line > start_line:
                end_line -= 1
            if start_line == end_line and not has_selection:
                if dedent:
                    self._dedent_line(target, start_line)
                else:
                    text.insert("insert", "    ")
                self._on_document_key(target)
                return "break"
            for line in range(end_line, start_line - 1, -1):
                if dedent:
                    self._dedent_line(target, line)
                elif doc_text_line(text, line).strip():
                    text.insert(f"{line}.0", "    ")
            if has_selection:
                text.tag_add("sel", f"{start_line}.0", f"{end_line}.end")
            self._on_document_key(target)
        except Exception:  # noqa: BLE001
            pass
        return "break"

    def _selected_line_range(self, doc: EditorDocument) -> tuple[int, int]:
        text = doc.text
        if text.tag_ranges("sel"):
            start = int(text.index("sel.first").split(".")[0])
            last_index = text.index("sel.last")
            end = int(last_index.split(".")[0])
            if last_index.endswith(".0") and end > start:
                end -= 1
            return start, end
        line = int(text.index("insert").split(".")[0])
        return line, line

    def _comment_shortcut(self, doc: EditorDocument) -> str:
        self.toggle_comment(doc)
        return "break"

    def toggle_comment(self, doc: Optional[EditorDocument] = None) -> None:
        target = doc or self.doc
        if target is None:
            return
        text = target.text
        start_line, end_line = self._selected_line_range(target)
        lines = range(start_line, end_line + 1)
        contents = [text.get(f"{line}.0", f"{line}.end") for line in lines]
        all_commented = all(not line.strip() or line.lstrip().startswith("#") for line in contents)
        for line, content in zip(lines, contents):
            if not content.strip():
                continue
            stripped = content.lstrip()
            leading = content[: len(content) - len(stripped)]
            if all_commented:
                if stripped.startswith("# "):
                    new_line = leading + stripped[2:]
                else:
                    new_line = leading + stripped[1:]
            else:
                new_line = leading + "# " + stripped
            text.delete(f"{line}.0", f"{line}.end")
            text.insert(f"{line}.0", new_line)
        self._on_document_key(target)

    def _select_all(self) -> None:
        doc = self.doc
        if doc is None:
            return
        doc.text.tag_add("sel", "1.0", "end-1c")
        doc.text.mark_set("insert", "1.0")
        self._update_cursor(doc)

    def _event_generate(self, sequence: str) -> None:
        doc = self.doc
        if doc is None:
            return
        doc.text.event_generate(sequence)
        self._on_document_key(doc)

    def _zoom_from_wheel(self, doc: EditorDocument, event: Any) -> str:
        self.change_font_size(1 if event.delta > 0 else -1)
        return "break"

    def change_font_size(self, delta: int) -> None:
        self.editor_font_size = max(7, min(28, self.editor_font_size + delta))
        try:
            self.mono_font.configure(size=self.editor_font_size)
            self.mono_bold.configure(size=self.editor_font_size)
            self.mono_italic.configure(size=self.editor_font_size)
            self.mono_small.configure(size=max(7, self.editor_font_size - 2))
        except Exception:  # noqa: BLE001
            pass
        self._refresh_all_documents()

    def reset_font_size(self) -> None:
        self.editor_font_size = 10
        self.change_font_size(0)

    def jump_to(self, line: int, col: int = 1) -> None:
        doc = self.doc
        if doc is None:
            return
        total = int(doc.text.index("end-1c").split(".")[0])
        line = max(1, min(line, total))
        doc.text.mark_set("insert", f"{line}.{max(0, col - 1)}")
        doc.text.see(f"{line}.0")
        doc.text.focus_set()
        self._update_cursor(doc)
        self._redraw_gutter(doc)
        self._update_minimap_viewport(doc)

    # --- dialogs ------------------------------------------------------------
    def go_to_line(self) -> None:
        doc = self.doc
        if doc is None:
            return
        total = int(doc.text.index("end-1c").split(".")[0])

        def validate(value: str) -> Optional[str]:
            if not value.isdigit():
                return "Enter a whole line number."
            number = int(value)
            if number < 1 or number > total:
                return f"Line must be between 1 and {total}."
            return None

        current = doc.text.index("insert").split(".")[0]
        value = ui.ask_text_dialog(
            self.root,
            self.tk,
            "Go to Line",
            f"Line number (1-{total}):",
            initial=current,
            font=self.ui_font,
            mono_font=self.mono_font,
            validator=validate,
            ok_label="Go",
        )
        if value is not None:
            self.jump_to(int(value), 1)

    def show_find_dialog(self) -> None:
        doc = self.doc
        if doc is None:
            return
        initial = ""
        if doc.text.tag_ranges("sel"):
            selected = doc.text.get("sel.first", "sel.last")
            if "\n" not in selected:
                initial = selected
        self.find_bar.show(initial)

    def _close_find(self) -> None:
        self.find_bar.hide()
        for doc in self.documents.values():
            doc.text.tag_remove("searchhit", "1.0", "end")
            doc.text.tag_remove("sel", "1.0", "end")

    def _find_in_active(self, query: str, forward: bool, match_case: bool) -> None:
        doc = self.doc
        if doc is None:
            return
        text = doc.text
        self._highlight_find_matches(doc, query, match_case)
        if not query:
            return
        start = text.index("insert")
        if forward:
            position = text.search(query, start, stopindex="end", nocase=not match_case)
            wrapped = False
            if not position:
                position = text.search(query, "1.0", stopindex=start, nocase=not match_case)
                wrapped = True
        else:
            position = text.search(query, start, stopindex="1.0", backwards=True, nocase=not match_case)
            wrapped = False
            if not position:
                position = text.search(query, "end", stopindex=start, backwards=True, nocase=not match_case)
                wrapped = True
        if not position:
            self.status_left_var.set(f"No matches for '{query}'")
            return
        end = f"{position}+{len(query)}c"
        text.tag_remove("sel", "1.0", "end")
        text.tag_add("sel", position, end)
        text.mark_set("insert", end if forward else position)
        text.see(position)
        self._last_find_selection = position
        self._update_cursor(doc)
        if wrapped:
            self.status_left_var.set("Search wrapped")

    def _highlight_find_matches(self, doc: EditorDocument, query: str, match_case: bool) -> None:
        text = doc.text
        text.tag_remove("searchhit", "1.0", "end")
        if not query:
            return
        start = "1.0"
        count = 0
        while count < 500:
            position = text.search(query, start, stopindex="end", nocase=not match_case)
            if not position:
                break
            end = f"{position}+{len(query)}c"
            text.tag_add("searchhit", position, end)
            start = end
            count += 1

    def _replace_all_in_active(self, query: str, replacement: str, match_case: bool) -> None:
        doc = self.doc
        if doc is None or not query:
            return
        text = doc.text
        content = doc.get_text()
        haystack = content if match_case else content.casefold()
        needle = query if match_case else query.casefold()
        positions: list[int] = []
        start = 0
        while True:
            found = haystack.find(needle, start)
            if found == -1:
                break
            positions.append(found)
            start = found + len(query)
        if not positions:
            self.status_left_var.set(f"No matches for '{query}'")
            return
        for position in reversed(positions):
            first = f"1.0+{position}c"
            last = f"1.0+{position + len(query)}c"
            text.delete(first, last)
            text.insert(first, replacement)
        self.status_left_var.set(f"Replaced {len(positions)} occurrence(s)")

    # --- project folder and explorer ---------------------------------------
    def _projects_root(self, *, show_error: bool = False) -> Optional[Path]:
        """Return the default projects folder, creating it on first use."""
        root = default_projects_root()
        if root.is_dir():
            return root
        try:
            root.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            if show_error:
                self._show_error("Projects Folder", f"Could not create the projects folder:\n{root}\n\n{error}")
            return None
        return root

    def _dialog_initial_dir(self) -> Path:
        if self.project_folder is not None:
            return self.project_folder
        for item in self.recent_folders:
            candidate = Path(item)
            if candidate.is_dir():
                return candidate
        root = self._projects_root()
        if root is not None:
            return root
        home = Path.home()
        return home if home.is_dir() else Path.cwd()

    def open_folder(self, folder: Optional[Path] = None) -> None:
        if folder is None:
            selected = self.filedialog.askdirectory(title="Open Folder", initialdir=str(self._dialog_initial_dir()))
            if not selected:
                return
            folder = Path(selected)
        self.set_project_folder(Path(folder))

    def open_projects_folder(self) -> None:
        root = self._projects_root(show_error=True)
        if root is None:
            return
        self.set_project_folder(root)

    def new_project(self) -> None:
        root = self._projects_root(show_error=True)
        if root is None:
            return

        def validate(value: str) -> Optional[str]:
            clean, error = normalize_project_entry_name(value, is_folder=True)
            if error is not None or clean is None:
                return error or "Enter a project name."
            if (root / clean).exists():
                return f"'{clean}' already exists here. Use File > Open Folder to open it."
            return None

        name = ui.ask_text_dialog(
            self.root,
            self.tk,
            "New Project",
            f"Project name\nA new folder and main.bibo will be created in {root}",
            initial="my-program",
            font=self.ui_font,
            mono_font=self.mono_font,
            validator=validate,
            ok_label="Create",
        )
        if name is None:
            return
        try:
            folder, main_path = create_project(root, name)
        except (ValueError, OSError) as error:
            self._show_error("New Project", f"Could not create the project:\n{error}")
            return
        self.set_project_folder(folder)
        self.load_file(main_path)
        self.status_left_var.set(f"Created project {folder.name} in {root}")

    def set_project_folder(self, folder: Path, *, remember: bool = True) -> None:
        folder = Path(folder)
        if not folder.is_dir():
            self._show_error("Cannot Open Folder", f"Folder not found:\n{folder}")
            return
        self.project_folder = folder.resolve()
        if remember:
            self._remember_recent_folder(self.project_folder)
        self._refresh_explorer()
        if self.project_folder.name:
            self.toolbar_title.configure(text=self.project_folder.name)
            self.status_left_var.set(f"Bibo {__version__}  ·  {self.project_folder.name}")
        self._refresh_welcome()

    def _refresh_explorer(self) -> None:
        if self._inline_state is not None:
            self._cancel_inline_entry(refresh=False)
        tree = self.project_tree
        for item in tree.get_children():
            tree.delete(item)
        self._tree_nodes = {}
        if self.project_folder is None:
            self.explorer_tree_frame.pack_forget()
            self.explorer_hint.pack_forget()
            self.explorer_placeholder.pack(fill="both", expand=True, padx=12, pady=20)
            return
        self.explorer_placeholder.pack_forget()
        if not self.explorer_hint.winfo_manager():
            if self.explorer_tree_frame.winfo_manager():
                self.explorer_hint.pack(side="bottom", fill="x", before=self.explorer_tree_frame)
            else:
                self.explorer_hint.pack(side="bottom", fill="x")
        if not self.explorer_tree_frame.winfo_manager():
            self.explorer_tree_frame.pack(fill="both", expand=True)
        root_path = self.project_folder
        iid = str(root_path)
        self._tree_nodes[iid] = root_path
        tree.insert("", "end", iid=iid, text=root_path.name, image=self.assets.icon("folder-open"), open=True)
        self._populate_tree_node(iid, root_path)
        tree.item(iid, open=True)
        self._expand_root(iid)

    def _expand_root(self, iid: str) -> None:
        # Children are inserted lazily when the node opens; fill the root now.
        self._on_tree_open_by_iid(iid)

    def _populate_tree_node(self, parent_iid: str, folder: Path) -> None:
        tree = self.project_tree
        try:
            entries = sorted(folder.iterdir(), key=lambda path: (not path.is_dir(), path.name.casefold()))
        except OSError:
            return
        folders = []
        files = []
        for entry in entries:
            if entry.name in _IGNORED_DIRS:
                continue
            if entry.is_dir():
                folders.append(entry)
            elif entry.is_file():
                files.append(entry)
        for directory in folders:
            child_iid = str(directory)
            self._tree_nodes[child_iid] = directory
            tree.insert(parent_iid, "end", iid=child_iid, text=directory.name, image=self.assets.icon("folder"))
            try:
                if any(
                    child.name not in _IGNORED_DIRS
                    for child in directory.iterdir()
                ):
                    tree.insert(child_iid, "end", iid=f"{child_iid}::dummy", text="")
            except OSError:
                pass
        for file_path in files:
            child_iid = str(file_path)
            self._tree_nodes[child_iid] = file_path
            image = self.assets.icon("file-bibo" if file_path.suffix.lower() == ".bibo" else "file")
            tree.insert(parent_iid, "end", iid=child_iid, text=file_path.name, image=image)

    def _on_tree_open(self, _event: Any = None) -> None:
        item = self.project_tree.focus()
        self._on_tree_open_by_iid(item)

    def _on_tree_open_by_iid(self, iid: str) -> None:
        tree = self.project_tree
        if not iid:
            return
        path = self._tree_nodes.get(iid)
        if path is None or not path.is_dir():
            return
        tree.item(iid, image=self.assets.icon("folder-open"))
        dummy = f"{iid}::dummy"
        if tree.exists(dummy):
            tree.delete(dummy)
            self._populate_tree_node(iid, path)

    def _on_tree_close(self, _event: Any = None) -> None:
        item = self.project_tree.focus()
        if item and item in self._tree_nodes and self._tree_nodes[item].is_dir():
            self.project_tree.item(item, image=self.assets.icon("folder"))

    def _collapse_tree(self) -> None:
        if self.project_folder is None:
            return
        root_iid = str(self.project_folder)
        if self.project_tree.exists(root_iid):
            self._refresh_explorer()
            self.project_tree.item(root_iid, open=True)

    def _on_tree_activate(self, _event: Any = None) -> str:
        selection = self.project_tree.selection()
        if not selection:
            return "break"
        iid = selection[0]
        path = self._tree_nodes.get(iid)
        if path is None:
            return "break"
        if path.is_dir():
            opened = bool(self.project_tree.item(iid, "open"))
            self.project_tree.item(iid, open=not opened)
            if not opened:
                self._on_tree_open_by_iid(iid)
            else:
                self.project_tree.item(iid, image=self.assets.icon("folder"))
        else:
            self.load_file(path)
        return "break"

    def _on_tree_double_click(self, event: Any) -> str:
        if self._inline_state is not None:
            return "break"
        row = self.project_tree.identify_row(event.y) if hasattr(event, "y") else ""
        if not row:
            if self.project_folder is None:
                self.open_folder()
            else:
                self.new_file_in_explorer()
            return "break"
        self.project_tree.selection_set(row)
        self.project_tree.focus(row)
        return self._on_tree_activate()

    def _explorer_target_dir(self, path: Optional[Path] = None) -> Optional[Path]:
        if self.project_folder is None:
            return None
        root = self.project_folder.resolve()
        candidate: Optional[Path] = None
        if path is not None:
            candidate = Path(path)
        else:
            selection = self.project_tree.selection()
            if selection:
                candidate = self._tree_nodes.get(selection[0])
        if candidate is None:
            return root
        candidate = candidate.resolve()
        if candidate.is_file() or (not candidate.exists() and candidate.suffix):
            candidate = candidate.parent
        try:
            candidate.relative_to(root)
        except ValueError:
            return root
        current = candidate
        while current != root and not current.is_dir():
            current = current.parent
        return current if current.is_dir() else root

    def _expand_tree_to_path(self, path: Path) -> None:
        if self.project_folder is None:
            return
        tree = self.project_tree
        root = self.project_folder.resolve()
        try:
            relative = Path(path).resolve().relative_to(root)
        except ValueError:
            return
        root_iid = str(root)
        if not tree.exists(root_iid):
            return
        tree.item(root_iid, open=True)
        current = root
        for part in relative.parts:
            current = current / part
            iid = str(current)
            if not tree.exists(iid):
                break
            if current.is_dir():
                if tree.exists(f"{iid}::dummy"):
                    self._on_tree_open_by_iid(iid)
                tree.item(iid, open=True)
        target_iid = str(Path(path).resolve())
        if tree.exists(target_iid):
            tree.see(target_iid)

    def new_file_in_explorer(self, parent: Optional[Path] = None) -> None:
        if self.project_folder is None:
            self.new_file()
            return
        target = self._explorer_target_dir(parent)
        if target is not None:
            self._start_inline_create(target, is_folder=False)

    def new_folder_in_explorer(self, parent: Optional[Path] = None) -> None:
        if self.project_folder is None:
            self._show_message("New Folder", "Open a folder first, then create files and folders inside it.")
            return
        target = self._explorer_target_dir(parent)
        if target is not None:
            self._start_inline_create(target, is_folder=True)

    def _show_inline_entry(
        self,
        item_iid: str,
        initial: str,
        *,
        kind: str,
        parent: Path,
        old_path: Optional[Path],
        new_item: bool,
    ) -> None:
        if self._inline_state is not None:
            self._cancel_inline_entry(refresh=False)
        tree = self.project_tree
        tree.update_idletasks()
        bbox = tree.bbox(item_iid, "#0")
        if bbox:
            x, y, width, height = bbox
            x = max(0, x + 1)
            width = max(120, tree.winfo_width() - x - 8)
            height = max(20, height)
        else:
            x, y, width, height = 28, 28, 180, 24
        entry = self.tk.Entry(
            tree,
            bg="#3c3c3c",
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["accent"],
            highlightcolor=COLORS["accent"],
            font=self.ui_font,
        )
        entry.insert(0, initial)
        entry.selection_range(0, "end")
        entry.place(in_=tree, x=x, y=y, width=width, height=height)
        entry.lift()
        entry.bind("<Return>", self._commit_inline_entry)
        entry.bind("<Escape>", self._cancel_inline_entry)
        entry.bind("<FocusOut>", self._on_inline_focus_out)
        self._inline_entry = entry
        self._inline_state = {
            "kind": kind,
            "item": item_iid,
            "parent": parent.resolve(),
            "old_path": old_path.resolve() if old_path is not None else None,
            "new_item": new_item,
        }
        entry.focus_set()

    def _finish_inline_entry(self, *, delete_item: bool = False) -> None:
        entry = self._inline_entry
        state = self._inline_state
        self._inline_entry = None
        self._inline_state = None
        self._inline_committing = False
        if entry is not None:
            try:
                entry.destroy()
            except Exception:  # noqa: BLE001
                pass
        if delete_item and state is not None and state.get("new_item"):
            item_iid = state.get("item")
            if item_iid and self.project_tree.exists(item_iid):
                self.project_tree.delete(item_iid)

    def _on_inline_focus_out(self, event: Any = None) -> None:
        if self._inline_state is None:
            return
        self._commit_inline_entry(event)

    def _cancel_inline_entry(self, event: Any = None, *, refresh: bool = True) -> str:
        if self._inline_state is None:
            return "break"
        self._inline_committing = True
        self._finish_inline_entry(delete_item=True)
        if refresh:
            self.project_tree.focus_set()
        return "break"

    def _start_inline_create(self, parent: Path, is_folder: bool) -> None:
        target_dir = self._explorer_target_dir(parent)
        if target_dir is None:
            return
        self._cancel_inline_entry(refresh=False)
        self._expand_tree_to_path(target_dir)
        tree = self.project_tree
        parent_iid = str(target_dir.resolve())
        if not tree.exists(parent_iid):
            if self.project_folder is None:
                return
            target_dir = self.project_folder.resolve()
            parent_iid = str(target_dir)
            self._refresh_explorer()
        tree.item(parent_iid, open=True)
        kind = "new_folder" if is_folder else "new_file"
        item_iid = f"__inline_new__:{parent_iid}"
        if tree.exists(item_iid):
            tree.delete(item_iid)
        image = self.assets.icon("folder" if is_folder else "file-bibo")
        tree.insert(parent_iid, "end", iid=item_iid, text="", image=image)
        self._tree_nodes[item_iid] = target_dir / ""
        tree.see(item_iid)
        self._show_inline_entry(
            item_iid,
            "",
            kind=kind,
            parent=target_dir,
            old_path=None,
            new_item=True,
        )

    def _commit_inline_entry(self, event: Any = None) -> str:
        state = self._inline_state
        entry = self._inline_entry
        if state is None or entry is None or self._inline_committing:
            return "break"
        text = entry.get()
        if not text.strip():
            self._finish_inline_entry(delete_item=True)
            self.project_tree.focus_set()
            return "break"
        self._inline_committing = True
        kind = state["kind"]
        parent = state["parent"]
        old_path = state.get("old_path")
        try:
            if kind in ("new_file", "new_folder"):
                target = create_project_entry(parent, text, is_folder=(kind == "new_folder"))
            else:
                if old_path is None:
                    raise ValueError("No item to rename.")
                target = rename_project_entry(old_path, text)
        except (ValueError, OSError) as error:
            self.status_left_var.set(f"Explorer: {error}")
            self.root.bell()
            self._show_error("Explorer", str(error))
            self._inline_committing = False
            if self._inline_entry is entry:
                try:
                    entry.focus_set()
                    entry.selection_range(0, "end")
                except Exception:  # noqa: BLE001
                    pass
            return "break"
        self._finish_inline_entry(delete_item=True)
        if kind in ("new_file", "new_folder"):
            self._refresh_explorer()
            self._expand_tree_to_path(parent)
            if target.is_dir():
                self._expand_tree_to_path(target)
            target_resolved = target.resolve()
            parent_resolved = parent.resolve()
            self._expand_tree_to_path(parent_resolved)
            if kind == "new_file":
                self.load_file(target)
            else:
                self._refresh_welcome()
            if self.project_tree.exists(str(target_resolved)):
                self.project_tree.selection_set(str(target_resolved))
                self.project_tree.see(str(target_resolved))
            else:
                self._expand_tree_to_path(parent_resolved)
            if kind == "new_folder":
                self.status_left_var.set(f"Created folder {target.name}")
            else:
                self.status_left_var.set(f"Created file {target.name}")
                if target.suffix.lower() == ".bibo":
                    self.show_sidebar_view("explorer")
        else:
            assert old_path is not None
            old_resolved = old_path.resolve()
            new_resolved = target.resolve()
            self._update_paths_after_rename(old_resolved, new_resolved, is_dir=target.is_dir())
            self._refresh_explorer()
            self._expand_tree_to_path(target.parent)
            if target.is_dir():
                self._expand_tree_to_path(target)
            if self.project_tree.exists(str(new_resolved)):
                self.project_tree.selection_set(str(new_resolved))
                self.project_tree.see(str(new_resolved))
            self.status_left_var.set(f"Renamed to {target.name}")
        return "break"

    def _update_paths_after_rename(self, old_resolved: Path, new_resolved: Path, *, is_dir: bool) -> None:
        for doc in list(self.documents.values()):
            if doc.path is None:
                continue
            old_doc = doc.path
            try:
                old_doc.relative_to(old_resolved)
                inside = True
            except ValueError:
                inside = False
            if not inside:
                continue
            if old_doc == old_resolved:
                new_doc = new_resolved
            elif is_dir:
                new_doc = new_resolved / old_doc.relative_to(old_resolved)
            else:
                continue
            doc.path = new_doc
            doc.title = new_doc.name
            self._update_tab_for(doc)
        updated_recent: list[str] = []
        seen_recent: set[str] = set()
        for item in self.recent_files:
            path = Path(item)
            try:
                path.relative_to(old_resolved)
                inside = True
            except ValueError:
                inside = False
            if inside:
                if path == old_resolved:
                    path = new_resolved
                elif is_dir:
                    path = new_resolved / path.relative_to(old_resolved)
                else:
                    path = new_resolved
            text_path = str(path)
            if text_path not in seen_recent:
                seen_recent.add(text_path)
                updated_recent.append(text_path)
        self.recent_files = updated_recent[:10]
        updated_folders: list[str] = []
        for item in self.recent_folders:
            path = Path(item)
            try:
                path.relative_to(old_resolved)
                inside = True
            except ValueError:
                inside = False
            if inside and is_dir:
                path = new_resolved / path.relative_to(old_resolved) if path != old_resolved else new_resolved
            updated_folders.append(str(path))
        self.recent_folders = updated_folders[:8]
        self._update_title()
        self._update_status()
        self._update_command_states()

    def rename_in_explorer(self, path: Optional[Path] = None) -> None:
        if self.project_folder is None:
            return
        if path is None:
            selection = self.project_tree.selection()
            if not selection:
                return
            path = self._tree_nodes.get(selection[0])
        if path is None:
            return
        path = Path(path).resolve()
        if path == self.project_folder:
            self._show_message("Rename", "The workspace folder cannot be renamed from the Explorer. Use Open Folder to switch.")
            return
        if not path.exists():
            self._refresh_explorer()
            return
        self._cancel_inline_entry(refresh=False)
        self._expand_tree_to_path(path.parent)
        item_iid = str(path)
        if not self.project_tree.exists(item_iid):
            self._refresh_explorer()
            self._expand_tree_to_path(path.parent)
        if not self.project_tree.exists(item_iid):
            return
        self.project_tree.selection_set(item_iid)
        self.project_tree.see(item_iid)
        self._show_inline_entry(
            item_iid,
            path.name,
            kind="rename",
            parent=path.parent,
            old_path=path,
            new_item=False,
        )

    def delete_in_explorer(self, path: Optional[Path] = None) -> None:
        if self.project_folder is None:
            return
        if path is None:
            selection = self.project_tree.selection()
            if not selection:
                return
            path = self._tree_nodes.get(selection[0])
        if path is None:
            return
        path = Path(path).resolve()
        if path == self.project_folder:
            self._show_message("Delete", "The workspace folder cannot be deleted from the Explorer. Use Open Folder to switch.")
            return
        if not path.exists():
            self._refresh_explorer()
            return
        self._cancel_inline_entry(refresh=False)
        kind = "folder" if path.is_dir() else "file"
        key = ui.show_dialog(
            self.root,
            self.tk,
            "Delete",
            f"Delete the {kind} '{path.name}'?\n\nThis cannot be undone.",
            buttons=[("Delete", "delete", True), ("Cancel", "cancel", False)],
            font=self.ui_font,
            default_key="cancel",
            cancel_key="cancel",
            width=380,
        )
        if key != "delete":
            return
        is_dir = path.is_dir()
        try:
            delete_project_entry(path)
        except OSError as error:
            self._show_error("Delete", f"Could not delete {path.name}:\n{error}")
            return
        for doc in list(self.documents.values()):
            if doc.path is None:
                continue
            inside = doc.path == path or (is_dir and path in doc.path.parents)
            if inside and not doc.dirty:
                self._close_document_internal(doc.id)
        self.recent_files = [
            item
            for item in self.recent_files
            if not (
                Path(item) == path
                or (is_dir and path in Path(item).parents)
            )
        ]
        self._refresh_explorer()
        if self.project_folder is not None:
            self._expand_tree_to_path(self.project_folder)
        self.status_left_var.set(f"Deleted {path.name}")

    def copy_path_to_clipboard(self, path: Path) -> None:
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(str(path))
            self.status_left_var.set(f"Copied path: {path}")
        except Exception as error:  # noqa: BLE001
            self.status_left_var.set(f"Could not copy path: {error}")

    def reveal_in_explorer(self, path: Path) -> None:
        path = Path(path)
        try:
            if sys.platform == "win32":
                if path.is_dir():
                    subprocess.Popen(["explorer", str(path)])
                else:
                    subprocess.Popen(["explorer", "/select,", str(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(path)])
            else:
                webbrowser.open(path.parent.as_uri())
        except Exception as error:  # noqa: BLE001
            self.status_left_var.set(f"Could not reveal in file manager: {error}")

    def _on_tree_rename_key(self, _event: Any = None) -> str:
        selection = self.project_tree.selection()
        if selection:
            path = self._tree_nodes.get(selection[0])
            if path is not None:
                self.rename_in_explorer(path)
        return "break"

    def _on_tree_delete_key(self, _event: Any = None) -> str:
        selection = self.project_tree.selection()
        if selection:
            path = self._tree_nodes.get(selection[0])
            if path is not None:
                self.delete_in_explorer(path)
        return "break"

    def _on_tree_context_menu(self, event: Any) -> str:
        self._cancel_inline_entry(refresh=False)
        tree = self.project_tree
        row = tree.identify_row(event.y)
        path: Optional[Path] = None
        if row:
            tree.selection_set(row)
            tree.focus(row)
            path = self._tree_nodes.get(row)
        else:
            selection = tree.selection()
            if selection:
                tree.selection_remove(*selection)
        items: list[ui.PopupItem] = []
        item = ui.PopupItem
        is_root = (
            path is not None
            and self.project_folder is not None
            and path.resolve() == self.project_folder.resolve()
        )
        if path is not None and path.is_file():
            items.append(item("Open", lambda p=path: self.load_file(p)))
            items.append(ui.PopupItem(separator=True))
        target_dir = self._explorer_target_dir(path)
        if self.project_folder is not None and target_dir is not None:
            items.append(item("New File", lambda d=target_dir: self.new_file_in_explorer(d), "Double-click"))
            items.append(item("New Folder", lambda d=target_dir: self.new_folder_in_explorer(d)))
        if path is not None and not is_root:
            items.append(ui.PopupItem(separator=True))
            items.append(item("Rename", lambda p=path: self.rename_in_explorer(p), "F2"))
            items.append(item("Delete", lambda p=path: self.delete_in_explorer(p), "Del"))
        if path is not None:
            items.append(ui.PopupItem(separator=True))
            items.append(item("Copy Path", lambda p=path: self.copy_path_to_clipboard(p)))
            items.append(item("Reveal in File Explorer", lambda p=path: self.reveal_in_explorer(p)))
        if not items:
            items.append(item("Open Folder...", self.open_folder))
        items.append(ui.PopupItem(separator=True))
        items.append(item("Refresh Explorer", self._refresh_explorer, "F5"))
        self.popup_menu.show_at(
            event.x_root,
            event.y_root,
            items,
            flip_x=event.x_root + 290 > self.root.winfo_screenwidth(),
            anchor_y=event.y_root,
        )
        return "break"

    # --- project search view ------------------------------------------------
    def _toggle_search_case(self) -> None:
        self.search_case_var.set(not self.search_case_var.get())
        self._search_case_button.configure(fg=COLORS["accent_bright"] if self.search_case_var.get() else COLORS["fg_muted"])

    def _run_search_view(self) -> None:
        query = self.search_entry.get().strip()
        tree = self.search_tree
        for item in tree.get_children():
            tree.delete(item)
        self._search_node_map = {}
        if not query:
            self.search_status.configure(text="Type a term and press Enter")
            return
        if self.project_folder is None:
            self.search_status.configure(text="Open a folder to search in the project")
            return
        matches = search_project(self.project_folder, query, match_case=bool(self.search_case_var.get()))
        if not matches:
            self.search_status.configure(text="No results found")
            return
        grouped: dict[str, list[SearchMatch]] = {}
        for match in matches:
            grouped.setdefault(match.rel_path, []).append(match)
        for file_index, (rel_path, file_matches) in enumerate(grouped.items()):
            file_iid = f"file:{file_index}"
            first = file_matches[0]
            self._search_node_map[file_iid] = (first.path, first.line, first.col)
            icon = self.assets.icon("file-bibo" if first.path.suffix.lower() == ".bibo" else "file")
            tree.insert("", "end", iid=file_iid, text=f"{rel_path}  ({len(file_matches)})", image=icon, open=True)
            for match_index, match in enumerate(file_matches):
                child_iid = f"match:{file_index}:{match_index}"
                self._search_node_map[child_iid] = (match.path, match.line, match.col)
                tree.insert(file_iid, "end", iid=child_iid, text=f"  {match.line}: {match.text}")
        self.search_status.configure(text=f"{len(matches)} results in {len(grouped)} files")

    def _on_search_result_activate(self, _event: Any = None) -> None:
        selection = self.search_tree.selection()
        if not selection:
            return
        entry = self._search_node_map.get(selection[0])
        if entry is None:
            return
        path, line, col = entry
        if path is not None and self.load_file(path):
            self.jump_to(line, col)

    # --- quick open ---------------------------------------------------------
    def show_quick_open(self) -> None:
        if self.project_folder is None:
            self._show_message("Quick Open", "Open a folder first to browse its files.")
            return
        if getattr(self, "quick_open", None) is not None and self.quick_open.is_open:
            self.quick_open.close()
            return
        root = self.project_folder
        items = [(rel, str(root / rel)) for rel in quick_open_files(root)]
        if not items:
            self._show_message("Quick Open", "No files found in the project folder.")
            return
        self.quick_open = ui.QuickOpenPalette(
            self.root,
            self.tk,
            self.ui_font,
            self.mono_font,
            lambda: items,
            lambda value: self.load_file(Path(value)),
        )
        self.quick_open.show()

    # --- running programs ---------------------------------------------------
    def _spawn(
        self,
        arguments: list[str],
        target: "queue.Queue[_ProcessEvent]",
        cwd: Path,
        with_stdin: bool = False,
    ) -> Optional[subprocess.Popen[bytes]]:
        try:
            process = subprocess.Popen(
                bibo_command(arguments),
                cwd=str(cwd),
                env=bibo_environment(),
                stdin=subprocess.PIPE if with_stdin else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
            )
        except OSError as error:
            self._show_error("Bibo IDE", f"Could not start Bibo:\n{error}")
            return None
        thread = threading.Thread(target=_reader_bytes, args=(process, target, "data"), daemon=True)
        thread.start()
        return process

    def _ensure_saved_for_process(self) -> Optional[Path]:
        doc = self.doc
        if doc is None:
            return None
        if doc.path is None or doc.dirty:
            if not self.save_file(doc=doc):
                return None
        return doc.path

    def _append_readonly(self, widget: Any, text: str, tag: Optional[str] = None) -> None:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        widget.configure(state="normal")
        if tag:
            widget.insert("end", text, tag)
        else:
            widget.insert("end", text)
        widget.see("end")
        widget.configure(state="disabled")

    def _append_output(self, text: str, tag: Optional[str] = None) -> None:
        self._append_readonly(self.output_text, text, tag or "normal")

    def _clear_output(self) -> None:
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.configure(state="disabled")

    def run_program(self, use_vm: bool = False) -> None:
        path = self._ensure_saved_for_process()
        if path is None:
            return
        if self.run_process is not None and self.run_process.poll() is None:
            self._terminate(self.run_process)
        if self.debug_process is not None and self.debug_process.poll() is None:
            self.stop_debug()
        self._clear_output()
        backend = "reference VM" if use_vm else "fast Python backend"
        self._append_output(f"> bibo {'--vm' if use_vm else '--python'} {path.name}   ({backend})\n\n", "header")
        arguments = (["--vm"] if use_vm else ["--python"]) + [str(path)]
        self.run_process = self._spawn(arguments, self.run_queue, path.parent)
        self.show_panel("output")
        self.status_left_var.set(f"Running {path.name} ({backend})...")
        self.run_status_label.configure(text=f"Running {path.name}", fg=COLORS["green"])
        self._update_command_states()

    def stop_run(self) -> None:
        if self.run_process is not None and self.run_process.poll() is None:
            self._terminate(self.run_process)
            self._append_output("\n[run stopped]\n", "error")
            self.run_status_label.configure(text="Stopped", fg=COLORS["yellow"])
            self.status_left_var.set("Run stopped")
        self._update_command_states()

    def stop_active(self) -> None:
        if self.debug_process is not None and self.debug_process.poll() is None:
            self.stop_debug()
        if self.run_process is not None and self.run_process.poll() is None:
            self.stop_run()

    def _update_command_states(self) -> None:
        doc = self.doc
        has_doc = doc is not None
        running = self.run_process is not None and self.run_process.poll() is None
        debugging = self.debug_process is not None and self.debug_process.poll() is None
        for name, enabled in (
            ("save", has_doc),
            ("save_all", any(item.dirty for item in self.documents.values())),
            ("run", has_doc and not debugging),
            ("run_vm", has_doc and not debugging),
            ("debug", has_doc and not running),
            ("stop", running or debugging),
            ("check", has_doc),
            ("format", has_doc),
        ):
            button = self.tool_buttons.get(name)
            if button is not None:
                button.set_enabled(enabled)
        for button, enabled in (
            (getattr(self, "run_sidebar_button", None), has_doc and not debugging),
            (getattr(self, "debug_sidebar_button", None), has_doc and not running),
            (getattr(self, "vm_sidebar_button", None), has_doc and not debugging),
            (getattr(self, "stop_sidebar_button", None), running or debugging),
        ):
            if button is not None:
                button.set_enabled(enabled)

    # --- debugging ----------------------------------------------------------
    def start_debug(self) -> None:
        path = self._ensure_saved_for_process()
        if path is None:
            return
        if self.run_process is not None and self.run_process.poll() is None:
            self.stop_run()
        if self.debug_process is not None and self.debug_process.poll() is None:
            self._terminate(self.debug_process)
        self.debug_text.configure(state="normal")
        self.debug_text.delete("1.0", "end")
        self.debug_text.configure(state="disabled")
        self._debug_accum = ""
        self._debug_waiting = False
        self._debug_started = False
        self._debug_auto_run_sent = False
        self._debug_target = path
        for doc in self.documents.values():
            if doc.debug_line is not None:
                doc.debug_line = None
                self._apply_line_tags(doc)
                self._redraw_gutter(doc)
        arguments = ["debug"]
        for line in sorted(self.breakpoints):
            arguments.extend(["--break", str(line)])
        arguments.append(str(path))
        self.debug_process = self._spawn(arguments, self.debug_queue, path.parent, with_stdin=True)
        if self.debug_process is None:
            return
        self._set_debug_enabled(False)
        self.show_panel("debug")
        self._append_debug(f"> bibo debug {path.name}\n", "header")
        self._show_debug_bar("Running...")
        self.status_debug_var.set("Debugging")
        self.run_status_label.configure(text=f"Debugging {path.name}", fg=COLORS["yellow"])
        self.status_left_var.set(f"Debugging {path.name} on the reference VM")
        self._update_command_states()

    def stop_debug(self) -> None:
        process = self.debug_process
        if process is not None and process.poll() is None:
            self._terminate(process)
            self._append_debug("\n[debugger stopped]\n", "header")
        self._debug_waiting = False
        self._set_debug_enabled(False)
        self._hide_debug_bar()
        for doc in self.documents.values():
            if doc.debug_line is not None:
                doc.debug_line = None
                self._apply_line_tags(doc)
                self._redraw_gutter(doc)
        self.debug_process = None
        self.status_debug_var.set("")
        self.run_status_label.configure(text="Not running", fg=COLORS["fg_muted"])
        self._update_command_states()

    def _show_debug_bar(self, state: str = "Running...") -> None:
        self.debug_state_label.configure(text=state)
        self.debug_bar.place(relx=0.5, y=10, anchor="n")
        self.debug_bar.lift()
        self._debug_bar_visible = True

    def _hide_debug_bar(self) -> None:
        self.debug_bar.place_forget()
        self._debug_bar_visible = False

    def _f5(self) -> None:
        if self.debug_process is not None and self.debug_process.poll() is None:
            self._debug_continue()
        else:
            self.run_program()

    def _debug_continue(self) -> None:
        if self.debug_process is None or self.debug_process.poll() is not None:
            return
        if self._debug_waiting:
            self._debug_send("continue")
        else:
            self._debug_send("run")

    def _set_debug_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        try:
            self.debug_entry.configure(state=state)
        except Exception:  # noqa: BLE001
            pass
        for button in getattr(self, "debug_buttons", []):
            button.set_enabled(enabled)
        bar_buttons = getattr(self, "debug_bar_buttons", {})
        for name in ("continue", "over", "into"):
            if name in bar_buttons:
                bar_buttons[name].set_enabled(enabled)

    def _append_debug(self, text: str, tag: Optional[str] = None) -> None:
        self._append_readonly(self.debug_text, text, tag)

    def _debug_send(self, command: Optional[str] = None) -> None:
        process = self.debug_process
        if process is None or process.poll() is not None or process.stdin is None:
            return
        if command is None:
            if not self._debug_waiting:
                return
            command = self.debug_entry.get()
            if not command.strip():
                return
        else:
            if not self._debug_waiting and command in ("step", "next", "locals", "globals", "bt"):
                return
            if command == "run" and self._debug_waiting:
                return
        self._append_debug(command + "\n")
        try:
            process.stdin.write((command + "\n").encode("utf-8"))
            process.stdin.flush()
        except OSError:
            return
        if command in ("run", "continue", "step", "next"):
            self._debug_started = True
        self.debug_entry.delete(0, "end")
        self._debug_waiting = False
        self._set_debug_enabled(False)
        self._show_debug_bar("Running...")

    def _handle_debug_event(self, event: _ProcessEvent) -> None:
        if event.process is not self.debug_process:
            return
        if event.kind == "data":
            self._append_debug(event.text)
            self._debug_accum = (self._debug_accum + event.text)[-4000:]
            if "Stopped at " in self._debug_accum:
                matches = list(_STOPPED_RE.finditer(self._debug_accum))
                match = matches[-1] if matches else None
                if match is not None:
                    file_name, line_text, _reason = match.groups()
                    line = int(line_text)
                    target_doc = None
                    for doc in self.documents.values():
                        if doc.path is not None and (doc.path.name == Path(file_name).name or doc.path == self._debug_target):
                            target_doc = doc
                            if doc.path.name == Path(file_name).name:
                                break
                    for doc in self.documents.values():
                        if doc is not target_doc and doc.debug_line is not None:
                            doc.debug_line = None
                            self._apply_line_tags(doc)
                            self._redraw_gutter(doc)
                    if target_doc is not None:
                        target_doc.debug_line = line
                        if target_doc.id != self.active_id:
                            self._activate_document(target_doc.id)
                        self._apply_line_tags(target_doc)
                        self._redraw_gutter(target_doc)
                        self._show_debug_bar(f"Paused at {target_doc.title}:{line}")
                    else:
                        self._show_debug_bar(f"Paused at {Path(file_name).name}:{line}")
            if self._debug_accum.endswith("(bibo) "):
                if not self._debug_auto_run_sent:
                    # Visual Studio behavior: starting a debug session runs to the first breakpoint.
                    self._debug_auto_run_sent = True
                    self._debug_started = True
                    self._append_debug("run\n")
                    if self.debug_process is not None and self.debug_process.stdin is not None:
                        try:
                            self.debug_process.stdin.write(b"run\n")
                            self.debug_process.stdin.flush()
                        except OSError:
                            pass
                    self._debug_waiting = False
                    self._set_debug_enabled(False)
                    self._show_debug_bar("Running...")
                else:
                    self._debug_waiting = True
                    self._set_debug_enabled(True)
                    self.debug_entry.focus_set()
                    if self._debug_bar_visible and "Paused at" not in self.debug_state_label.cget("text"):
                        self._show_debug_bar("Paused")
        elif event.kind == "exit":
            code = event.code if event.code is not None else 0
            self._append_debug(f"\n[debugger exited with code {code}]\n", "header")
            self._close_streams(self.debug_process)
            self.debug_process = None
            self._debug_waiting = False
            self._set_debug_enabled(False)
            self._hide_debug_bar()
            for doc in self.documents.values():
                if doc.debug_line is not None:
                    doc.debug_line = None
                    self._apply_line_tags(doc)
                    self._redraw_gutter(doc)
            self.status_debug_var.set("")
            self.run_status_label.configure(text="Not running", fg=COLORS["fg_muted"])
            self.status_left_var.set(f"Bibo {__version__}" + (f"  ·  {self.project_folder.name}" if self.project_folder is not None else ""))
            self._update_command_states()

    # --- terminal (Bibo REPL) ----------------------------------------------
    def _spawn_shell(self) -> Optional[subprocess.Popen[bytes]]:
        if self.project_folder is not None:
            cwd = self.project_folder
        elif self.doc is not None and self.doc.path is not None:
            cwd = self.doc.path.parent
        else:
            cwd = Path.cwd()
        return self._spawn([], self.shell_queue, cwd, with_stdin=True)

    def _ensure_shell(self) -> None:
        if self.shell_process is not None and self.shell_process.poll() is None:
            return
        process = self._spawn_shell()
        if process is None:
            return
        self.shell_process = process
        try:
            self.shell_entry.configure(state="normal")
        except Exception:  # noqa: BLE001
            pass

    def _shell_restart(self) -> None:
        if self.shell_process is not None:
            self._terminate(self.shell_process)
            self.shell_process = None
        self._append_readonly(self.shell_text, "\n[terminal restarted]\n")
        self._ensure_shell()

    def _shell_send(self, _event: Any = None) -> str:
        process = self.shell_process
        if process is None or process.poll() is not None or process.stdin is None:
            self._ensure_shell()
            process = self.shell_process
            if process is None or process.stdin is None:
                return "break"
        command = self.shell_entry.get()
        self.shell_entry.delete(0, "end")
        self._append_readonly(self.shell_text, command + "\n")
        if command.strip() and (not self._shell_history or self._shell_history[-1] != command):
            self._shell_history.append(command)
        self._shell_history_index = len(self._shell_history)
        try:
            process.stdin.write((command + "\n").encode("utf-8"))
            process.stdin.flush()
        except OSError:
            pass
        return "break"

    def _shell_history_move(self, delta: int) -> str:
        if not self._shell_history:
            return "break"
        self._shell_history_index = max(0, min(len(self._shell_history), self._shell_history_index + delta))
        self.shell_entry.delete(0, "end")
        if self._shell_history_index < len(self._shell_history):
            self.shell_entry.insert(0, self._shell_history[self._shell_history_index])
        return "break"

    # --- process events -----------------------------------------------------
    def _poll_processes(self) -> None:
        if self._closing:
            return
        self._drain(self.run_queue, self._handle_run_event)
        self._drain(self.shell_queue, self._handle_shell_event)
        self._drain(self.debug_queue, self._handle_debug_event)
        self._poll_job = self.root.after(40, self._poll_processes)

    @staticmethod
    def _drain(target: "queue.Queue[_ProcessEvent]", handler: Any) -> None:
        while True:
            try:
                event = target.get_nowait()
            except queue.Empty:
                break
            handler(event)

    def _handle_run_event(self, event: _ProcessEvent) -> None:
        if event.process is not self.run_process:
            return
        if event.kind == "data":
            self._append_output(event.text)
        elif event.kind == "exit":
            code = event.code if event.code is not None else 0
            self._append_output(f"\n[program exited with code {code}]\n", "ok" if code == 0 else "error")
            self._close_streams(self.run_process)
            self.run_process = None
            self.run_status_label.configure(text="Not running", fg=COLORS["fg_muted"])
            self.status_left_var.set(f"Program exited with code {code}")
            self._update_command_states()

    def _handle_shell_event(self, event: _ProcessEvent) -> None:
        if event.process is not self.shell_process:
            return
        if event.kind == "data":
            self._append_readonly(self.shell_text, event.text)
        elif event.kind == "exit":
            code = event.code if event.code is not None else 0
            self._append_readonly(self.shell_text, f"\n[shell exited with code {code}; press Restart]\n")
            self._close_streams(self.shell_process)
            self.shell_process = None

    # --- command methods ----------------------------------------------------
    def check_problems(self) -> None:
        doc = self.doc
        if doc is None:
            return
        self._run_check(doc, show_panel=True)

    def _run_check(self, doc: EditorDocument, *, show_panel: bool = False) -> None:
        filename = str(doc.path) if doc.path is not None else doc.title
        problems = lint_diagnostics(doc.get_text(), filename)
        doc.problems = problems
        doc.problem_lines = {problem.line: problem.severity for problem in problems}
        if doc.id == self.active_id:
            self._populate_problems_panel(doc)
        self._apply_line_tags(doc)
        self._redraw_gutter(doc)
        if doc.id == self.active_id:
            self.status_problems_var.set(f"{len(problems)} problems" if problems else "0 problems")
            self.status_left_var.set(f"{len(problems)} problem(s) found in {doc.title}" if problems else f"No problems found in {doc.title}")
        if show_panel and doc.id == self.active_id:
            self.show_panel("problems")

    def _populate_problems_panel(self, doc: Optional[EditorDocument]) -> None:
        tree = self.problems_tree
        for item in tree.get_children():
            tree.delete(item)
        self._problem_rows = {}
        if doc is None:
            self.problems_status_var.set("No active file")
            self.panel_tabs.update_item("problems", label="Problems")
            return
        if doc.id == self.active_id:
            self.problems_status_var.set(f"{len(doc.problems)} problem(s) found." if doc.problems else "No problems found.")
        else:
            self.problems_status_var.set(f"{len(doc.problems)} problem(s) found in {doc.title}." if doc.problems else f"No problems found in {doc.title}.")
        self.panel_tabs.update_item("problems", label=f"Problems ({len(doc.problems)})" if doc.problems else "Problems")
        filename = doc.path.name if doc.path is not None else doc.title
        for index, problem in enumerate(doc.problems):
            row_id = f"problem:{index}"
            image = self.assets.icon("error" if problem.severity == "error" else "warning")
            tree.insert("", "end", iid=row_id, image=image, text="", values=(problem.message, filename, problem.line, problem.code))
            self._problem_rows[row_id] = (doc.id, problem.line, problem.col)
        if doc.id == self.active_id:
            self.status_problems_var.set(f"{len(doc.problems)} problems" if doc.problems else "0 problems")

    def _on_problem_activate(self, _event: Any = None) -> None:
        selection = self.problems_tree.selection()
        if not selection:
            return
        entry = self._problem_rows.get(selection[0])
        if entry is None:
            return
        doc_id, line, col = entry
        if doc_id in self.documents:
            self._activate_document(doc_id)
            self.jump_to(line, col)

    def format_code(self) -> None:
        doc = self.doc
        if doc is None:
            return
        content = doc.get_text()
        try:
            formatted = format_document(content)
        except BiboSyntaxError as error:
            problem = Problem(error.line or 1, error.col or 1, "E001", "error", error.message)
            doc.problems = [problem]
            doc.problem_lines = {problem.line: "error"}
            self._populate_problems_panel(doc)
            self._apply_line_tags(doc)
            self._redraw_gutter(doc)
            self.status_problems_var.set("1 problems")
            self.status_left_var.set(f"Could not format {doc.title}: fix the syntax error first")
            self.show_panel("problems")
            return
        if formatted == content:
            self.status_left_var.set(f"{doc.title} is already formatted")
            return
        insert_index = doc.text.index("insert")
        view = doc.text.yview()
        doc._suppress_modified = True
        try:
            doc.text.delete("1.0", "end")
            doc.text.insert("1.0", formatted)
            doc.text.mark_set("insert", insert_index)
            doc.text.yview_moveto(view[0])
            doc.text.edit_modified(False)
        finally:
            doc._suppress_modified = False
        doc.dirty = True
        self._update_tab_for(doc)
        self._update_title()
        self._refresh_analysis(doc)
        self._run_check(doc, show_panel=False)
        self._update_command_states()
        self.status_left_var.set(f"Formatted {doc.title}")

    # --- manual and help ----------------------------------------------------
    def _ensure_manual_server(self) -> Optional[int]:
        if self._manual_server is not None:
            return int(self._manual_server.server_address[1])
        try:
            from .manual import DocCatalog, ManualServer, default_docs_dir

            docs_dir = default_docs_dir()
            if docs_dir is None:
                self._show_message("Bibo Manual", "The Bibo docs folder was not found next to the installed package.")
                return None
            catalog = DocCatalog(docs_dir)
            server = ManualServer(0, catalog)
            self._manual_server = server
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
            thread.start()
            self._manual_thread = thread
            return int(server.server_address[1])
        except Exception as error:  # noqa: BLE001
            self._show_message("Bibo Manual", f"Could not open the manual:\n{error}")
            return None

    def open_manual(self) -> None:
        port = self._ensure_manual_server()
        if port is not None:
            webbrowser.open(f"http://127.0.0.1:{port}/en/")

    def open_language_guide(self) -> None:
        port = self._ensure_manual_server()
        if port is not None:
            webbrowser.open(f"http://127.0.0.1:{port}/en/language")

    def open_api_docs(self) -> None:
        try:
            if self._api_server is not None:
                port = int(self._api_server.server_address[1])
                webbrowser.open(f"http://127.0.0.1:{port}/api")
                return
            from .apidocs import ApiServer
            from .manual import DocCatalog, default_docs_dir

            catalog = None
            docs_dir = default_docs_dir()
            if docs_dir is not None:
                try:
                    catalog = DocCatalog(docs_dir)
                except OSError:
                    catalog = None
            server = ApiServer(0, catalog)
            self._api_server = server
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
            thread.start()
            self._api_thread = thread
            port = int(server.server_address[1])
            webbrowser.open(f"http://127.0.0.1:{port}/api")
        except Exception as error:  # noqa: BLE001
            self._show_message("Python API Docs", f"Could not open the API reference:\n{error}")

    def open_website(self) -> None:
        webbrowser.open("https://axdeshwid.github.io/bibo/")

    def show_about(self) -> None:
        tk_version = "?"
        try:
            tk_version = str(self.root.tk.call("info", "patchlevel"))
        except Exception:  # noqa: BLE001
            pass
        message = (
            f"A Visual Studio-inspired editor, terminal, runner and debugger for Bibo.\n\n"
            f"Bibo {__version__}\nPython {platform.python_version()}\nTk {tk_version}\n\n"
            "F5 run / continue · Ctrl+F5 run on VM · Shift+F5 stop\n"
            "F8 debug · F9 breakpoint · F10 step over · F11 step into\n"
            "F6 check · F7 format · Ctrl+P quick open · Ctrl+F find"
        )
        ui.show_dialog(
            self.root,
            self.tk,
            "About Bibo IDE",
            message,
            buttons=[("Close", "close", True)],
            font=self.ui_font,
            image=self.assets.logo(48),
            default_key="close",
            cancel_key="close",
            width=430,
        )

    # --- status/title updates ----------------------------------------------
    def _update_title(self) -> None:
        doc = self.doc
        if doc is None:
            self.root.title("Bibo IDE")
        else:
            self.root.title(f"{doc.title}{'*' if doc.dirty else ''} - Bibo IDE")

    def _update_status(self) -> None:
        doc = self.doc
        if doc is None:
            self.status_var.set("Ln 1, Col 1")
            return
        try:
            line, col = doc.text.index("insert").split(".")
        except Exception:  # noqa: BLE001
            line, col = "1", "0"
        self.status_var.set(f"Ln {line}, Col {int(col) + 1}")

    # --- cleanup ------------------------------------------------------------
    @staticmethod
    def _close_streams(process: Optional[subprocess.Popen[bytes]]) -> None:
        if process is None:
            return
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass

    @classmethod
    def _terminate(cls, process: Optional[subprocess.Popen[bytes]]) -> None:
        if process is None:
            return
        if process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
            else:
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try:
                        process.kill()
                        process.wait(timeout=2)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
        cls._close_streams(process)

    def _on_close(self) -> None:
        for doc_id in list(self.doc_order):
            doc = self.documents.get(doc_id)
            if doc is None or not doc.dirty:
                continue
            self._activate_document(doc_id)
            choice = self._confirm_save(doc)
            if choice == "cancel":
                return
            if choice == "save" and not self.save_file(doc=doc):
                return
        self.close()

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        for job_name in ("_poll_job",):
            job = getattr(self, job_name, None)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except Exception:  # noqa: BLE001
                    pass
                setattr(self, job_name, None)
        for doc in self.documents.values():
            for job_name in ("_refresh_job", "_activate_job", "_click_job"):
                job = getattr(doc, job_name, None)
                if job is not None:
                    try:
                        self.root.after_cancel(job)
                    except Exception:  # noqa: BLE001
                        pass
                    setattr(doc, job_name, None)
        self._save_state()
        for process in (self.run_process, self.shell_process, self.debug_process):
            self._terminate(process)
        self.run_process = None
        self.shell_process = None
        self.debug_process = None
        for server_name in ("_manual_server", "_api_server"):
            server = getattr(self, server_name, None)
            setattr(self, server_name, None)
            if server is not None:
                try:
                    server.shutdown()
                    server.server_close()
                except Exception:  # noqa: BLE001
                    pass
        try:
            self.popup_menu.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            if getattr(self, "quick_open", None) is not None:
                self.quick_open.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.root.destroy()
        except Exception:  # noqa: BLE001
            pass


def doc_text_line(text: Any, line: int) -> str:
    return str(text.get(f"{line}.0", f"{line}.end"))


def _print_error(message: str) -> None:
    stream = sys.stderr if sys.stderr is not None else sys.stdout
    if stream is not None:
        print(message, file=stream)


def run_ide(arguments: list[str]) -> int:
    """Entry point for ``bibo ide [file.bibo] [--folder DIR]``."""
    if any(token in ("-h", "--help") for token in arguments):
        print(IDE_USAGE, end="")
        return 0
    initial: Optional[Path] = None
    folder: Optional[Path] = None
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if token in ("--folder", "-d"):
            if index + 1 >= len(arguments):
                _print_error("Error: --folder needs a folder.")
                return 2
            folder = Path(arguments[index + 1])
            index += 2
            continue
        if token.startswith("-"):
            _print_error(f"Error: unknown option for 'bibo ide': {token}")
            _print_error(IDE_USAGE)
            return 2
        if initial is not None:
            _print_error("Error: bibo ide takes at most one file name.")
            _print_error(IDE_USAGE)
            return 2
        initial = Path(token)
        index += 1
    if initial is not None and not initial.is_file():
        _print_error(f"Error: file not found: {initial}")
        return 2
    if folder is not None and not folder.is_dir():
        _print_error(f"Error: folder not found: {folder}")
        return 2
    if sys.platform == "win32":
        try:
            import ctypes

            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:  # noqa: BLE001
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass
    try:
        import tkinter as tk
        import tkinter.filedialog as filedialog
        import tkinter.messagebox as messagebox
        from tkinter import ttk
    except Exception as error:  # noqa: BLE001
        _print_error(f"Error: bibo ide needs Tkinter: {error}")
        return 2
    try:
        root = tk.Tk()
    except Exception as error:  # noqa: BLE001
        _print_error(
            "Error: bibo ide needs a graphical display (Tk could not start: "
            f"{error}). Use 'bibo debug', 'bibo repl' or the VS Code extension in a terminal-only session."
        )
        return 2
    state_path = Path.home() / ".bibo-ide.json"
    try:
        ide = BiboIDE(
            root,
            tk,
            ttk,
            filedialog,
            messagebox,
            initial_path=initial,
            state_path=state_path,
            initial_folder=folder,
        )
    except Exception as error:  # noqa: BLE001
        try:
            root.destroy()
        except Exception:  # noqa: BLE001
            pass
        _print_error(f"Error: could not start the Bibo IDE: {error}")
        return 1
    root.mainloop()
    ide.close()
    return 0
