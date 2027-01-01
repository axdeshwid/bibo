"""Bibo IDE: a Visual Studio Code-inspired Tkinter editor, shell, runner and debugger.

``bibo ide [file.bibo] [--folder DIR]`` opens a dark, multi-tab workspace built
for Bibo:

- command center, editor actions, activity bar, Explorer, Search, Run/Debug and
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

IDE_USAGE = """Open the Bibo IDE (Visual Studio Code-inspired editor, shell, runner and debugger).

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
  Ctrl+Shift+P  Command Palette (also F1)
  Ctrl+Shift+O  Go to Symbol in Editor
  Ctrl+Alt+O    Open Folder
  Ctrl+Space    Trigger suggestions
  F12           Go to Definition (also Ctrl+click)
  Ctrl+\\        Split or join two editors
  Alt+Z         Toggle word wrap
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
                if word in KEYWORDS:
                    tag = "kw"
                elif spans and spans[-1].line == line_number and line[spans[-1].start:spans[-1].end] == "fn":
                    tag = "fn"
                elif word in _PUBLIC_BUILTINS:
                    tag = "bi"
                else:
                    tag = "fn" if re.compile(r"\s*\(").match(line, end) else "var"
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


def language_query(source: str, path: Optional[Path], line: int, before: str, feature: str) -> Any:
    """Ask the Bibo language server about this exact unsaved buffer, without a subprocess."""
    from .lsp import BiboLanguageServer

    server = BiboLanguageServer()
    uri = path.as_uri() if path else "untitled:bibo"
    server.documents[uri] = source
    position = {"line": line - 1, "character": len(before.encode("utf-16-le")) // 2}
    params = {"textDocument": {"uri": uri}, "position": position}
    try:
        result = server.handle({"id": 1, "method": f"textDocument/{feature}", "params": params})
        return result[0].get("result")
    except (OSError, ValueError, RecursionError):
        return None


def completion_items(source: str, path: Optional[Path], line: int, before: str) -> tuple[str, list[dict]]:
    """Narrow LSP proposals, keeping member completion separate from local names."""
    match = re.search(r"\w+$", before)
    prefix = match.group() if match else ""
    result = language_query(source, path, line, before, "completion") or {}
    items = {item["label"]: item for item in result.get("items", [])}
    if not before.removesuffix(prefix).endswith("."):
        for name, params in re.findall(r"(?m)^\s*fn\s+(\w+)\s*\(([^)\n]*)\)", source):
            items[name] = {"label": name, "kind": 3, "detail": f"fn {name}({params})", "sortText": "0"}
    matches = [item for name, item in items.items() if name.casefold().startswith(prefix.casefold()) and name != prefix]
    matches.sort(key=lambda item: (item.get("sortText", ""), item["label"]))
    return prefix, matches[:80]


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
        self.map_height = 1
        self.spans: list[HighlightSpan] = []
        self._gutter_lines: list[tuple[int, int, int]] = []
        self._suppress_modified = False
        self._refresh_job: Optional[str] = None
        self._activate_job: Optional[str] = None
        self._click_job: Optional[str] = None
        self._closing = False

        tk = ide.tk
        self.frame = tk.Frame(ide.editor_stack, bg=COLORS["bg_editor"])
        self.crumb = tk.Label(self.frame, font=ide.ui_small, bg=COLORS["bg_editor"], fg=COLORS["fg_muted"],
                              anchor="w", padx=14, pady=4, cursor="hand2")
        self.crumb.grid(row=0, column=0, columnspan=4, sticky="ew")
        self.crumb.bind("<Button-1>", lambda _e: ide._open_crumb(self))
        ui.Tooltip(self.crumb, tk, "Go to Symbol (Ctrl+Shift+O) or Quick Open")
        self.frame.rowconfigure(1, weight=1)
        self.frame.columnconfigure(1, weight=1)
        self.gutter = tk.Canvas(
            self.frame,
            width=72,
            bg=COLORS["bg_editor"],
            highlightthickness=0,
            bd=0,
            takefocus=0,
        )
        self.gutter.grid(row=1, column=0, sticky="ns")
        self.text = tk.Text(
            self.frame,
            wrap="word" if ide.word_wrap else "none",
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
            pady=5,
            spacing1=2,
            spacing3=2,
            relief="flat",
            bd=0,
            highlightthickness=0,
            yscrollcommand=self._on_scroll,
        )
        self.text.grid(row=1, column=1, sticky="nsew")
        self.minimap = tk.Canvas(
            self.frame,
            width=88,
            bg=COLORS["bg_editor"],
            highlightthickness=0,
            bd=0,
            takefocus=0,
        )
        self.minimap.grid(row=1, column=2, sticky="ns")
        self.vscroll = ide.ttk.Scrollbar(
            self.frame,
            orient="vertical",
            command=self.text.yview,
            style="Bibo.Vertical.TScrollbar",
        )
        self.vscroll.grid(row=1, column=3, sticky="ns")
        self.text.bind("<Alt-Up>", lambda _e: ide._move_lines(self, -1))
        self.text.bind("<Alt-Down>", lambda _e: ide._move_lines(self, 1))
        self.text.bind("<Alt-Shift-Up>", lambda _e: ide._move_lines(self, -1, copy=True))
        self.text.bind("<Alt-Shift-Down>", lambda _e: ide._move_lines(self, 1, copy=True))
        self.text.bind("<Control-Tab>", lambda _e: ide._cycle_tab(1))
        self.text.bind("<Control-Shift-Tab>", lambda _e: ide._cycle_tab(-1))
        self.text.bind("<FocusIn>", lambda _e: ide._focus_editor(self))
        self.text.bind("<Button-3>", lambda e: ide._editor_menu(self, e))
        self.hscroll = ide.ttk.Scrollbar(self.frame, orient="horizontal", command=self.text.xview,
                                          style="Bibo.Horizontal.TScrollbar")
        self.text.configure(xscrollcommand=self._xscroll)
        ide._configure_text_tags(self.text)

        self.text.bind("<<Modified>>", lambda _e: ide._on_document_modified(self))
        self.text.bind("<KeyRelease>", lambda e: ide._on_document_key(self, e), add="+")
        self.text.bind("<Control-space>", lambda _e: ide.suggest())
        self.text.bind("<Control-Button-1>", lambda e: ide.go_definition(self, f"@{e.x},{e.y}"))
        self.text.bind("<KeyPress>", lambda e: ide._pair_key(self, e))
        self.text.bind("<BackSpace>", lambda _e: ide._erase_pair(self))
        self.text.bind("<Motion>", lambda e: ide._schedule_hover(self, e))
        self.text.bind("<Leave>", lambda _e: ide._leave_text())
        self.text.bind("<FocusOut>", lambda _e: ide._hide_help())
        self.text.bind("<Escape>", lambda _e: ide._hide_help())
        self.text.bind("<Down>", lambda _e: ide.assist.move(1))
        self.text.bind("<Up>", lambda _e: ide.assist.move(-1))
        self.text.bind("<Button-1>", self._on_click, add="+")
        self.text.bind("<Return>", lambda _e: ide._accept_suggestion() or ide._on_return(self))
        self.text.bind("<Tab>", lambda _e: ide._accept_suggestion() or ide._indent_selection(False, self))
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
        self.ide._hide_help()
        if self._click_job:
            self.text.after_cancel(self._click_job)
        self._click_job = self.text.after_idle(self._click_refresh)

    def _click_refresh(self) -> None:
        self._click_job = None
        self.ide._on_document_click(self)

    def _xscroll(self, first: str, last: str) -> None:
        if float(first) <= 0 and float(last) >= 1:
            self.hscroll.grid_remove()
        else:
            self.hscroll.grid(row=2, column=1, sticky="ew")
            self.hscroll.set(first, last)

    def _on_scroll(self, first: str, last: str) -> None:
        self.vscroll.set(first, last)
        self.ide._update_minimap_viewport(self)
        self.ide._redraw_gutter(self)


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

        self.sidebar_width = 258
        self.panel_height = 254
        self.word_wrap = False
        self.show_minimap = True
        self.auto_suggest = True
        self.live_check = True
        self.split_ids: list[str] = []
        self.split_ratio = 0.5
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
        width = min(1440, int(root.winfo_screenwidth() * 0.92))
        height = min(900, int(root.winfo_screenheight() * 0.86))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(840, 540)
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
            for key in ("show_minimap", "auto_suggest", "live_check", "sidebar_visible", "word_wrap"):
                if isinstance(data.get(key), bool):
                    setattr(self, key, data[key])
            for key, low, high in (("sidebar_width", 220, 600), ("panel_height", 130, 750)):
                if type(data.get(key)) is int:
                    setattr(self, key, min(high, max(low, data[key])))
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
            "sidebar_visible": self.sidebar_visible,
            "sidebar_width": self.sidebar_width,
            "panel_height": self.panel_height,
            "auto_suggest": self.auto_suggest,
            "live_check": self.live_check,
            "show_minimap": self.show_minimap,
            "word_wrap": self.word_wrap,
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
        self.ui_font = tkfont.Font(root=self.root, family=ui_family, size=10)
        self.ui_bold = tkfont.Font(root=self.root, family=ui_family, size=10, weight="bold")
        self.ui_small = tkfont.Font(root=self.root, family=ui_family, size=9)
        self.ui_small_bold = tkfont.Font(root=self.root, family=ui_family, size=8, weight="bold")
        self.ui_title = tkfont.Font(root=self.root, family=ui_family, size=28)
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
        style.configure("Bibo.Horizontal.TScrollbar", background=COLORS["border_light"],
                        troughcolor=COLORS["bg_editor"], borderwidth=0, arrowsize=10,
                        darkcolor=COLORS["border_light"], lightcolor=COLORS["border_light"])
        style.configure(
            "Bibo.Treeview",
            background=COLORS["bg_sidebar"],
            fieldbackground=COLORS["bg_sidebar"],
            foreground=COLORS["fg"],
            borderwidth=0,
            relief="flat",
            rowheight=max(24, self.ui_font.metrics("linespace") + 4),
            font=self.ui_font,
            indent=14,
        )
        style.map(
            "Bibo.Treeview",
            background=[("selected", COLORS["bg_selected"])],
            foreground=[("selected", COLORS["fg_bright"])],
        )
        try:
            style.layout("Bibo.Vertical.TScrollbar", [
                ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
                    ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})
                ]})
            ])
            style.layout("Bibo.Horizontal.TScrollbar", [
                ("Horizontal.Scrollbar.trough", {"sticky": "we", "children": [
                    ("Horizontal.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})
                ]})
            ])
            style.layout("Bibo.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        except Exception:  # noqa: BLE001
            pass
        style.configure(
            "Bibo.Treeview.Heading",
            background=COLORS["bg_input"],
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
        self._build_workbench()
        self._build_statusbar()
        self._refresh_explorer()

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
                item("Open Folder...", self.open_folder, "Ctrl+Alt+O"),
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
        if name == "Go":
            return [
                item("Go to File...", self.show_quick_open, "Ctrl+P"),
                item("Go to Symbol in Editor...", self.show_symbols, "Ctrl+Shift+O", has_doc),
                item("Go to Definition", self.go_definition, "F12", has_doc),
                item("Go to Line...", self.go_to_line, "Ctrl+G", has_doc),
                item("Next Editor", lambda: self._cycle_tab(1), "Ctrl+Tab", has_doc),
                item("Previous Editor", lambda: self._cycle_tab(-1), "Ctrl+Shift+Tab", has_doc),
            ]
        if name == "Editor":
            return [
                item("Save", self.save_file, "Ctrl+S", has_doc),
                item("Check", self.check_problems, "F6", has_doc),
                item("Format Document", self.format_code, "F7", has_doc),
                item("Find / Replace...", self.show_find_dialog, "Ctrl+F", has_doc),
                item("Trigger Suggestions", self.suggest, "Ctrl+Space", has_doc),
                item("Toggle Minimap", lambda: self._preference("show_minimap"), check=self.show_minimap),
                item("Close Other Editors", lambda: self._close_others(self.active_id), enabled=len(self.doc_order)>1),
            ]
        if name == "Settings":
            return [
                item("Command Palette...", self.show_commands, "Ctrl+Shift+P"),
                item("Toggle Minimap", lambda: self._preference("show_minimap"), check=self.show_minimap),
                item("Automatic Suggestions", lambda: self._preference("auto_suggest"), check=self.auto_suggest),
                item("Live Diagnostics", lambda: self._preference("live_check"), check=self.live_check),
                item("Reset Layout", self._reset_layout),
                item("About Bibo IDE", self.show_about),
            ]
        if name == "View":
            return [
                item("Command Palette...", self.show_commands, "Ctrl+Shift+P"),
                item("Word Wrap", lambda: self._preference("word_wrap"), "Alt+Z", check=self.word_wrap),
                item("Split Editor", self.toggle_split, "Ctrl+\\", has_doc, check=bool(self.split_ids)),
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

    def _settings_menu(self) -> None:
        self.popup_menu.show(self.settings_button, self._make_menu_items("Settings"))

    def _preference(self, name: str) -> None:
        setattr(self, name, not getattr(self, name))
        if name == "word_wrap":
            for doc in self.documents.values():
                doc.text.configure(wrap="word" if self.word_wrap else "none")
        elif name == "show_minimap":
            self._place_documents()
            if self.doc:
                self._draw_minimap(self.doc)
        elif name == "live_check":
            self._refresh_all_documents()

    def _reset_layout(self) -> None:
        self.sidebar_width, self.panel_height = 258, 254
        self.show_minimap = True
        self.split_ids.clear()
        self.split_ratio = .5
        self.show_sidebar_view("explorer")
        self.hide_panel()
        self._resize_workspace()
        self._place_documents()

    def _cycle_tab(self, delta: int) -> str:
        if self.active_id:
            index = (self.doc_order.index(self.active_id) + delta) % len(self.doc_order)
            self._activate_document(self.doc_order[index])
        return "break"

    def _close_others(self, keep: Optional[str]) -> None:
        for key in self.doc_order.copy():
            if key != keep and not self.close_document(key):
                return

    def _tab_menu(self, key: str, x: int, y: int) -> None:
        if key not in self.documents:
            return
        doc = self.documents[key]
        self.popup_menu.show_at(x, y, [
            ui.PopupItem("Close", lambda: self.close_document(key)),
            ui.PopupItem("Close Others", lambda: self._close_others(key), enabled=len(self.doc_order)>1),
            ui.PopupItem("Save", lambda: self.save_file(doc=doc)),
            ui.PopupItem("Copy Path", lambda: self.copy_path_to_clipboard(doc.path), enabled=doc.path is not None),
            ui.PopupItem("Reveal in File Explorer", lambda: self.reveal_in_explorer(doc.path), enabled=doc.path is not None),
        ])

    def _editor_menu(self, doc: EditorDocument, event: Any) -> str:
        self._focus_editor(doc)
        if not doc.text.tag_ranges("sel"):
            doc.text.mark_set("insert", f"@{event.x},{event.y}")
            self._update_cursor(doc)
        self.popup_menu.show_at(event.x_root, event.y_root, [
            ui.PopupItem("Go to Definition", self.go_definition, "F12"),
            ui.PopupItem("Trigger Suggestions", self.suggest, "Ctrl+Space"),
            ui.PopupItem(separator=True),
            *[item for item in self._make_menu_items("Edit") if item.label in
              ("Cut", "Copy", "Paste", "Toggle Comment", "Format Document")],
        ])
        return "break"

    def _open_menu(self, name: str, button: Any) -> None:
        self.popup_menu.show(button.widget, self._make_menu_items(name))

    def _build_topbar(self) -> None:
        tk = self.tk
        bg = COLORS["bg_topbar"]
        bar = self.topbar = tk.Frame(self.root, bg=bg, height=max(40, self.ui_font.metrics("linespace") + 19))
        bar.grid(row=0, column=0, sticky="ew")
        bar.pack_propagate(False)
        tk.Frame(bar, height=1, bg=COLORS["border"]).pack(side="bottom", fill="x")
        tk.Label(bar, image=self.assets.logo(24), bg=bg, bd=0).pack(side="left", padx=(11, 7))
        self.popup_menu = ui.PopupMenu(self.root, tk, self.ui_font, mono_font=self.ui_small)
        self.menu_buttons: dict[str, ui.FlatButton] = {}
        for name in ("File", "Edit", "View", "Go", "Run", "Terminal", "Help"):
            button = ui.FlatButton(
                bar, tk, name, lambda n=name: self._open_menu(n, self.menu_buttons[n]),
                bg=bg, fg=COLORS["fg"], hover_bg=COLORS["bg_hover"], font=self.ui_font, padx=7, pady=4,
            )
            button.pack(side="left")
            self.menu_buttons[name] = button
        tools = tk.Frame(bar, bg=bg)
        tools.pack(side="right", padx=9)
        for icon, action, tip in [
            ("sidebar", self.toggle_sidebar, "Toggle Primary Side Bar (Ctrl+B)"),
            ("panel", self.toggle_panel, "Toggle Panel (Ctrl+J)"),
            ("terminal", lambda: self.show_panel("terminal"), "Focus Terminal (Ctrl+`)"),
            ("command", self.show_commands, "Show All Commands (Ctrl+Shift+P)"),
        ]:
            ui.line_button(tools, tk, icon, action, tip, bg, 30).pack(side="left")
        center = tk.Frame(bar, bg=bg)
        center.pack(side="left", fill="both", expand=True)
        self.quick_open_button = ui.FlatButton(
            center, tk, "Search files and commands", self.show_quick_open,
            bg=COLORS["bg_input"], fg=COLORS["fg"], hover_bg=COLORS["bg_hover"],
            font=self.ui_small, image=self.assets.icon("search"), border=COLORS["border_light"],
            padx=9, pady=2, tooltip="Quick Open (Ctrl+P)   ·   Commands (Ctrl+Shift+P)",
        )

        def position(event: Any) -> None:
            width = min(event.width - 14, max(210, int(bar.winfo_width() * .34)))
            x = max(7, (bar.winfo_width() - width) // 2 - center.winfo_x())
            self.quick_open_button.place(x=x, rely=.5, anchor="w", width=width, height=event.height-11)

        center.bind("<Configure>", position)

    def _build_editor_actions(self) -> None:
        tk = self.tk
        bg = COLORS["bg_tabs"]
        row = self.editor_actions = tk.Frame(self.editor_container, bg=bg)
        row.grid(row=0, column=1, sticky="ns")
        tk.Frame(row, bg=COLORS["border"], height=1).pack(side="bottom", fill="x")
        self.tool_buttons: dict[str, ui.FlatButton] = {}
        for key, icon, action, tip in [
            ("run", "run", self._f5, "Run or Continue (F5)"),
            ("options", "chevron-down", lambda: self._open_menu("Run", self.tool_buttons["options"]), "Run Options"),
            ("stop", "stop", self.stop_active, "Stop (Shift+F5)"),
        ]:
            button = ui.FlatButton(row, tk, command=action, image=self.assets.icon(icon), bg=bg,
                                   hover_bg=COLORS["bg_hover"], tooltip=tip)
            button.widget.configure(width=22, height=26)
            button.pack(side="left")
            self.tool_buttons[key] = button
        self.split_button = ui.line_button(row, tk, "split", self.toggle_split, "Toggle Split Editor (Ctrl+\\)", bg, 30)
        self.split_button.pack(side="left", padx=(4, 0))
        more = ui.FlatButton(row, tk, "•••", lambda: self._open_menu("Editor", more), font=self.ui_font,
                             bg=bg, hover_bg=COLORS["bg_hover"], tooltip="More Editor Actions", padx=6)
        more.pack(side="left", padx=(0, 6))

    def _resize_workspace(self, _event: Any = None) -> None:
        width = min(self.sidebar_width, max(220, self.main_area.winfo_width() - 540))
        height = min(self.panel_height, max(130, self.main_area.winfo_height() - 248))
        self.sidebar.configure(width=width)
        self.bottom_container.configure(height=height)

    def _resize_handle(self, parent: Any, kind: str) -> Any:
        vertical = kind != "panel"
        sash = self.tk.Frame(parent, bg=COLORS["bg_editor"], cursor="sb_h_double_arrow" if vertical else "sb_v_double_arrow")
        line = self.tk.Frame(sash, bg=COLORS["border"])
        if vertical:
            line.place(x=1, width=1, relheight=1)
        else:
            line.place(y=1, height=1, relwidth=1)

        def move(event: Any) -> None:
            if kind == "sidebar":
                width = event.x_root - self.sidebar.winfo_rootx()
                self.sidebar_width = max(220, min(600, width, self.main_area.winfo_width() - 540))
            elif kind == "panel":
                height = self.editor_area.winfo_rooty() + self.editor_area.winfo_height() - event.y_root
                self.panel_height = max(130, min(750, height, self.main_area.winfo_height() - 248))
            else:
                ratio = (event.x_root - parent.winfo_rootx()) / max(1, parent.winfo_width())
                self.split_ratio = min(.68, max(.32, ratio))
                self._place_documents()
                return
            self._resize_workspace()

        for widget in (sash, line):
            widget.bind("<B1-Motion>", move)
            widget.bind("<Enter>", lambda _e: line.configure(bg=COLORS["accent_bright"]))
            widget.bind("<Leave>", lambda _e: line.configure(bg=COLORS["border"]))
        return sash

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
        bg = COLORS["bg_activity"]
        self.activity_bar = tk.Frame(main, bg=bg, width=50)
        self.activity_bar.grid(row=0, column=0, sticky="ns")
        self.activity_bar.grid_propagate(False)
        self.activity_bar.columnconfigure(0, weight=1)
        self.activity_bar.grid_rowconfigure(10, weight=1)
        self._activity: dict[str, tuple[Any, Any, Any]] = {}
        for position, (key, tooltip) in enumerate((
            ("explorer", "Explorer (Ctrl+Shift+E)"),
            ("search", "Search (Ctrl+Shift+F)"),
            ("run", "Run and Debug (Ctrl+Shift+D)"),
            ("docs", "Bibo Docs"),
        )):
            frame = tk.Frame(self.activity_bar, bg=bg)
            frame.grid(row=position, column=0, sticky="ew")
            indicator = tk.Frame(frame, width=2, bg=bg)
            indicator.pack(side="left", fill="y")
            label = ui.line_button(frame, tk, key, lambda k=key: self._activity_clicked(k), tooltip, bg, 48)
            label.pack(side="left")
            label.bind("<Leave>", lambda _e, k=key: self._activity_hover(k, False), add="+")
            self._activity[key] = (frame, indicator, label)
        gear = ui.line_button(self.activity_bar, tk, "settings", self._settings_menu, "Manage", bg, 48)
        gear.grid(row=11, column=0, pady=3)
        self.settings_button = gear

        # Sidebar
        self.sidebar = tk.Frame(main, bg=COLORS["bg_sidebar"], width=self.sidebar_width)
        self.sidebar.grid(row=0, column=1, sticky="ns")
        self.sidebar.pack_propagate(False)
        handle = self._resize_handle(self.sidebar, "sidebar")
        handle.configure(width=4)
        handle.pack(side="right", fill="y")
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
            height=37,
            bg=COLORS["bg_tabs"],
            active_bg=COLORS["bg_editor"],
            inactive_bg=COLORS["bg_tabs"],
            fg=COLORS["fg_muted"],
            active_fg=COLORS["fg_bright"],
            indicator="top",
            closable=True,
            on_select=self._on_editor_tab_selected,
            on_close=self.close_document,
            on_context=self._tab_menu,
            on_move=self._move_tab,
        )
        self.editor_tabs.canvas.grid(row=0, column=0, sticky="ew")
        self._build_editor_actions()
        self.editor_stack = tk.Frame(self.editor_container, bg=COLORS["bg_editor"])
        self.editor_stack.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.split_handle = self._resize_handle(self.editor_stack, "editors")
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
        self.assist = ui.CodeHelp(self.editor_stack, tk, self.ui_font, self.mono_font, self._accept_suggestion)
        self._help_job: Optional[str] = None

        # Bottom panel
        self._build_bottom_panel(editor_area)
        self.panel_handle = self._resize_handle(self.bottom_container, "panel")
        self.panel_handle.place(relwidth=1, height=4)
        main.bind("<Configure>", self._resize_workspace)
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
        self.open_section = tk.Frame(view, bg=COLORS["bg_sidebar"])
        self.open_section.pack(fill="x")
        self.open_heading = ui.FlatButton(self.open_section, tk, "›    OPEN EDITORS", self._toggle_open_editors,
                                          font=self.ui_small_bold, bg=COLORS["bg_sidebar"], anchor="w", padx=16,
                                          fg=COLORS["fg"], hover_bg=COLORS["bg_hover"], pady=4)
        self.open_heading.pack(fill="x")
        self.open_list = tk.Listbox(self.open_section, bd=0, highlightthickness=0, activestyle="none",
                                    exportselection=False, font=self.ui_font, bg=COLORS["bg_sidebar"],
                                    fg=COLORS["fg"], selectbackground=COLORS["bg_selected"],
                                    selectforeground=COLORS["fg_bright"])
        self.open_list.bind("<ButtonRelease-1>", self._open_selected_editor)
        self.open_list.bind("<Return>", self._open_selected_editor)
        self.open_expanded = False
        tk.Frame(self.open_section, bg=COLORS["border"], height=1).pack(side="bottom", fill="x")
        self.outline_frame = tk.Frame(view, bg=COLORS["bg_sidebar"])
        self.outline_frame.pack(side="bottom", fill="x")
        tk.Frame(self.outline_frame, bg=COLORS["border"], height=1).pack(fill="x")
        self.outline_expanded = True
        outline_header = tk.Frame(self.outline_frame, bg=COLORS["bg_sidebar"], height=28)
        outline_header.pack(fill="x")
        outline_header.pack_propagate(False)
        self.outline_title = tk.Label(
            outline_header,
            text="⌄   OUTLINE",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small_bold,
            anchor="w",
            padx=16,
        )
        self.outline_title.pack(side="left", fill="y")
        self.outline_count_label = tk.Label(
            outline_header,
            text="",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg_muted"],
            font=self.ui_small,
            padx=12,
        )
        self.outline_count_label.pack(side="right", fill="y")
        for widget in (outline_header, self.outline_title, self.outline_count_label):
            widget.configure(cursor="hand2")
            widget.bind("<Button-1>", self._toggle_outline)
        outline_body = self.outline_body = tk.Frame(self.outline_frame, bg=COLORS["bg_sidebar"])
        self.outline_list = tk.Listbox(
            outline_body,
            height=6,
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
        self.outline_list.bind("<ButtonRelease-1>", self._on_outline_activate)
        self.outline_list.bind("<Return>", self._on_outline_activate)
        self.explorer_body = tk.Frame(view, bg=COLORS["bg_sidebar"])
        self.explorer_body.pack(fill="both", expand=True)
        self.explorer_placeholder = tk.Frame(self.explorer_body, bg=COLORS["bg_sidebar"])
        placeholder_title = tk.Label(
            self.explorer_placeholder,
            text="NO FOLDER OPENED",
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
        open_button.pack(fill="x", padx=9, pady=7)
        placeholder_help = tk.Label(
            self.explorer_placeholder,
            text="Open a folder to explore files, search your project and run Bibo programs.",
            bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_font, wraplength=180, justify="left",
        )
        placeholder_help.pack(pady=(8, 0))
        for widget in (placeholder_title, placeholder_help):
            widget.bind("<Double-Button-1>", lambda _e: self.open_folder())
        self.explorer_tree_frame = tk.Frame(self.explorer_body, bg=COLORS["bg_sidebar"])
        self.project_tree = ttk.Treeview(
            self.explorer_tree_frame,
            show="tree",
            style="Bibo.Treeview",
            selectmode="browse",
        )
        self.project_tree.column("#0", width=160, minwidth=70)
        self.project_tree.tag_configure("workspace", font=self.ui_bold, foreground=COLORS["fg_bright"])
        self.project_tree.pack(side="left", fill="both", expand=True)
        self.project_tree.bind("<ButtonRelease-1>", self._open_tree_file)
        tree_scroll = ttk.Scrollbar(self.explorer_tree_frame, orient="vertical", command=self.project_tree.yview, style="Bibo.Vertical.TScrollbar")
        tree_scroll.pack(side="right", fill="y")
        self.project_tree.configure(yscrollcommand=tree_scroll.set)
        self.project_tree.bind("<Map>", self._reveal_selection)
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
            bg=COLORS["bg_hover"],
            fg=COLORS["fg_bright"],
            hover_bg=COLORS["bg_active"],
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
        self._sidebar_header(view, "BIBO DOCS")
        body = tk.Frame(view, bg=COLORS["bg_sidebar"])
        body.pack(fill="both", expand=True, padx=20, pady=(10, 12))
        logo = self.assets.logo(64)
        if logo is not None:
            tk.Label(body, image=logo, bg=COLORS["bg_sidebar"]).pack(pady=(6, 8))
        tk.Label(body, text="Bibo IDE", bg=COLORS["bg_sidebar"], fg=COLORS["fg_bright"], font=self.ui_heading).pack()
        tk.Label(body, text=f"Version {__version__}  ·  Python {platform.python_version()}", bg=COLORS["bg_sidebar"], fg=COLORS["fg_muted"], font=self.ui_small).pack(pady=(2, 8))
        description = tk.Label(
            body,
            text="A small language you can read, with a focused editor, shell and debugger.",
            bg=COLORS["bg_sidebar"],
            fg=COLORS["fg"],
            font=self.ui_font,
            wraplength=220,
            justify="center",
        )
        description.pack(pady=(0, 14))
        links = tk.Frame(body, bg=COLORS["bg_sidebar"])
        links.pack(fill="x")

        def docs_button(label: str, icon: str, command: Any) -> None:
            ui.FlatButton(
                links,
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
        def fit_help(event: Any) -> None:
            if event.height < body.winfo_reqheight() and description.winfo_manager():
                description.pack_forget()
            elif (not description.winfo_manager() and
                  event.height >= body.winfo_reqheight() + description.winfo_reqheight() + 14):
                description.pack(before=links, pady=(0, 14))
            description.configure(wraplength=max(120, event.width - 8))

        body.bind("<Configure>", fit_help)

    def _build_welcome(self) -> None:
        tk = self.tk
        bg = COLORS["bg_editor"]
        frame = self.welcome_frame = tk.Frame(self.editor_stack, bg=bg)
        scroll = tk.Canvas(frame, bg=bg, highlightthickness=0)
        scroll.pack(fill="both", expand=True)
        body = tk.Frame(scroll, bg=bg)
        window = scroll.create_window(0, 0, anchor="n", window=body)
        head = tk.Frame(body, bg=bg)
        head.pack(fill="x", pady=(0, 26))
        tk.Label(head, image=self.assets.logo(64), bg=bg, bd=0).pack(side="left", padx=(0, 18))
        tk.Label(head, text="Bibo IDE", font=self.ui_title, fg=COLORS["fg_bright"], bg=bg).pack(anchor="w")
        tk.Label(head, text=f"Version {__version__}    /    Python {platform.python_version()}    /    Tk {tk.TkVersion}",
                 font=self.ui_font, fg=COLORS["fg_muted"], bg=bg).pack(anchor="w")
        columns = tk.Frame(body, bg=bg)
        columns.pack(fill="x")
        columns.columnconfigure((0, 1), weight=1, uniform="welcome")
        left, right = (tk.Frame(columns, bg=bg) for _ in range(2))
        left.grid(row=0, column=0, sticky="new", padx=(0, 16))
        right.grid(row=0, column=1, sticky="new", padx=(16, 0))

        def heading(parent: Any, title: str, pad: int = 0) -> None:
            tk.Label(parent, text=title, fg=COLORS["fg_bright"], font=self.ui_heading, bg=bg).pack(
                anchor="w", pady=(pad, 8))

        heading(left, "Start")
        for caption, icon, action in [
            ("New Project...", "new-folder", self.new_project),
            ("New File", "new-file", self.new_file),
            ("Open File...", "open-file", self.open_file),
            ("Open Folder...", "open-folder", self.open_folder),
        ]:
            ui.FlatButton(left, tk, caption, action, image=self.assets.icon(icon), font=self.ui_font, bg=bg,
                          fg=COLORS["accent_bright"], hover_bg=COLORS["bg_hover"], padx=8, pady=5,
                          anchor="w").pack(fill="x")
        heading(left, "Recent", 19)
        self.welcome_recent_frame = tk.Frame(left, bg=bg)
        self.welcome_recent_frame.pack(fill="x")
        heading(right, "Get started")
        for title, icon, action in [
            ("Explore the Bibo language", "file-bibo", self.open_language_guide),
            ("Open offline manual", "docs", self.open_manual),
            ("Browse Python API", "symbol", self.open_api_docs),
        ]:
            ui.FlatButton(right, tk, title, action, image=self.assets.icon(icon), font=self.ui_font,
                          anchor="w", bg=COLORS["bg_input"], fg=COLORS["fg"], hover_bg=COLORS["bg_hover"],
                          padx=12, pady=9).pack(fill="x", pady=(0, 5))
        heading(right, "Quick access", 17)
        for label, shortcut, action in [
            ("Show All Commands", "Ctrl+Shift+P", self.show_commands),
            ("Go to File", "Ctrl+P", self.show_quick_open),
            ("Focus Terminal", "Ctrl+`", lambda: self.show_panel("terminal")),
            ("Search in Files", "Ctrl+Shift+F", lambda: self.show_sidebar_view("search")),
        ]:
            row = tk.Frame(right, bg=bg)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=shortcut, bg=COLORS["bg_input"], fg=COLORS["fg"], padx=5,
                     font=self.ui_small).pack(side="right")
            ui.FlatButton(row, tk, label, action, bg=bg, fg=COLORS["accent_bright"], font=self.ui_font,
                          hover_bg=COLORS["bg_hover"], padx=2, pady=2).pack(side="left")

        def arrange(_event: Any) -> None:
            w, h = scroll.winfo_width(), scroll.winfo_height()
            width = min(760, max(300, w - 54))
            if width < 560:
                left.grid_configure(columnspan=2, padx=0)
                right.grid_configure(row=1, column=0, columnspan=2, padx=0, pady=(16, 0))
            else:
                left.grid_configure(columnspan=1, padx=(0, 16))
                right.grid_configure(row=0, column=1, columnspan=1, padx=(16, 0), pady=0)
            scroll.itemconfigure(window, width=width)
            scroll.coords(window, w // 2, max(20, (h - body.winfo_reqheight()) // 2 - 16))
            scroll.configure(scrollregion=(0, 0, w, max(h, body.winfo_reqheight() + 42)))

        scroll.bind("<Configure>", arrange)
        body.bind("<Configure>", arrange)
        self.root.bind("<MouseWheel>", lambda e: scroll.yview_scroll(-1 if e.delta > 0 else 1, "units")
                       if not self.doc and str(e.widget).startswith(str(frame)) else None, add="+")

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
            self.ui_small,
            height=35,
            bg=COLORS["bg_panel"],
            active_bg=COLORS["bg_panel"],
            inactive_bg=COLORS["bg_panel"],
            hover_bg="#2a2d2e",
            fg=COLORS["fg_muted"],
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
        for console in (self.shell_text, self.output_text, self.debug_text):
            console.configure(bg=COLORS["bg_panel"], padx=15, pady=6)
        self._show_panel_frame("output")
        self._set_debug_enabled(False)

    def _build_statusbar(self) -> None:
        tk = self.tk
        bar = tk.Frame(self.root, bg=COLORS["bg_status"], height=24)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_propagate(False)
        self.status_bar = bar
        bar.pack_propagate(False)
        tk.Frame(bar, bg=COLORS["border"], height=1).pack(side="top", fill="x")
        ui.FlatButton(bar, tk, "  >_  ", lambda: self.show_panel("terminal"), bg=COLORS["accent"],
                      hover_bg=COLORS["accent_hover"], font=self.ui_bold, padx=4, pady=0,
                      tooltip="Focus Bibo Terminal").pack(side="left", fill="y")
        tk.Label(bar, textvariable=self.status_left_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=10, anchor="w").pack(side="left", fill="both", expand=True)
        self.status_debug_label = tk.Label(bar, textvariable=self.status_debug_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small_bold, padx=8)
        self.status_debug_label.pack(side="left", fill="y")
        for var in (self.status_language_var, self.status_eol_var, self.status_encoding_var, self.status_indent_var):
            tk.Label(bar, textvariable=var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8).pack(side="right", fill="y")
        position = tk.Label(bar, textvariable=self.status_var, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8, cursor="hand2")
        position.pack(side="right", fill="y")
        position.bind("<Button-1>", lambda _e: self.go_to_line())
        self.status_position_label = position
        self.status_counts = tk.StringVar(value="⊗  0    △  0")
        problems = tk.Label(bar, textvariable=self.status_counts, bg=COLORS["bg_status"], fg=COLORS["fg_bright"], font=self.ui_small, padx=8, cursor="hand2")
        problems.pack(side="right", fill="y")
        problems.bind("<Button-1>", lambda _e: self.show_panel("problems"))
        self.status_problems_label = problems
        ui.Tooltip(problems, tk, "Errors and warnings (Ctrl+Shift+M)", font=self.ui_small)

    def _bind_shortcuts(self) -> None:
        bindings = {
            "<Alt-z>": lambda _e: self._preference("word_wrap"),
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
            "<Control-Alt-o>": lambda _e: self.open_folder(),
            "<Control-Shift-O>": lambda _e: self.show_symbols(),
            "<Control-Shift-P>": lambda _e: self.show_commands(),
            "<F1>": lambda _e: self.show_commands(),
            "<F12>": lambda _e: self.go_definition(),
            "<Control-backslash>": lambda _e: self.toggle_split(),
            "<Control-Tab>": lambda _e: self._cycle_tab(1),
            "<Control-Shift-Tab>": lambda _e: self._cycle_tab(-1),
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
        self.show_sidebar_view(key)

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
            indicator.configure(bg=COLORS["accent_bright"] if active else COLORS["bg_activity"])
            label.itemconfigure("line", fill=COLORS["fg_bright"] if active else COLORS["fg_muted"])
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
        if self.doc:
            self.doc.text.focus_set()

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
        bg = COLORS["bg_editor"]
        paths = [Path(p) for p in self.recent_folders if Path(p).is_dir()][:2]
        paths += [Path(p) for p in self.recent_files if Path(p).is_file()]
        if not paths:
            tk.Label(frame, text="Open a file or folder to see it here.", bg=bg, fg=COLORS["fg_muted"],
                     anchor="w", font=self.ui_small).pack(fill="x")
        for path in paths[:5]:
            folder = path.is_dir()
            action = (lambda p=path: self.set_project_folder(p)) if folder else (lambda p=path: self.load_file(p))
            icon = "folder" if folder else ("file-bibo" if path.suffix == ".bibo" else "file")
            ui.FlatButton(frame, tk, f"{path.name}    {path.parent.name}", action, bg=bg, fg=COLORS["fg"],
                          hover_bg=COLORS["bg_hover"], font=self.ui_font, padx=7, pady=4,
                          tooltip=str(path), image=self.assets.icon(icon), anchor="w").pack(fill="x")

    def _show_welcome(self) -> None:
        self._hide_help()
        self.status_language_var.set("Bibo")
        self.split_ids.clear()
        self.split_handle.place_forget()
        for doc in self.documents.values():
            doc.frame.place_forget()
        self.welcome_frame.pack(fill="both", expand=True)
        self.find_bar.hide()
        self._refresh_welcome()
        self._rebuild_tabs()
        self._update_title()
        self._update_status()
        self._update_command_states()
        self._refresh_outline_panel()
        self._refresh_breakpoints_view()
        self._populate_problems_panel(None)

    def show_welcome_tab(self) -> None:
        for doc_id in list(self.doc_order):
            if not self.close_document(doc_id):
                break
        if not self.documents:
            self._show_welcome()

    # --- tabs ---------------------------------------------------------------
    def _open_selected_editor(self, _event: Any = None) -> None:
        selection = self.open_list.curselection()
        if selection and self.doc_order:
            self._activate_document(self.doc_order[selection[0]])

    def _toggle_open_editors(self) -> None:
        self.open_expanded = not self.open_expanded
        self._refresh_open_editors()

    def _refresh_open_editors(self) -> None:
        count = len(self.doc_order)
        unsaved = sum(d.dirty for d in self.documents.values())
        suffix = f"     {unsaved} unsaved" if unsaved else ""
        self.open_heading.set_text(("⌄" if self.open_expanded else "›") + "    OPEN EDITORS" + suffix)
        self.open_list.delete(0, "end")
        if not count or not self.open_expanded:
            self.open_list.pack_forget()
            return
        self.open_list.configure(height=min(count, 6))
        self.open_list.pack(fill="x", pady=(1, 6))
        for index, key in enumerate(self.doc_order):
            doc = self.documents[key]
            marker = "●" if doc.dirty else " "
            parent = "    " + doc.path.parent.name if doc.path else ""
            self.open_list.insert("end", f"    {marker}   {doc.title}{parent}")
            if key == self.active_id:
                self.open_list.selection_set(index)
                self.open_list.see(index)

    def _move_tab(self, key: str, other: str) -> None:
        if key in self.doc_order and other in self.doc_order and key != other:
            index = self.doc_order.index(other)
            self.doc_order.remove(key)
            self.doc_order.insert(index, key)
            self._rebuild_tabs()

    def _rebuild_tabs(self) -> None:
        self._refresh_open_editors()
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
        self._refresh_open_editors()
        self._update_crumb(doc)
        icon = self.assets.icon("file-bibo" if doc.path and doc.path.suffix.lower() == ".bibo" else "file")
        self.editor_tabs.update_item(doc.id, label=doc.title, dirty=doc.dirty, icon=icon, set_icon=True)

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

    def _focus_editor(self, doc: EditorDocument) -> None:
        if doc.id != self.active_id and doc.id in self.split_ids and not self._closing:
            self._activate_document(doc.id)

    def toggle_split(self) -> None:
        if self.doc is None:
            return
        self._hide_help()
        if self.split_ids:
            self.split_ids.clear()
        else:
            first = self.doc.id
            if len(self.doc_order) == 1:
                self.new_file()
            other = self.doc_order[(self.doc_order.index(first) + 1) % len(self.doc_order)]
            self.split_ids = [first, other]
            self._activate_document(other)
        self._place_documents()
        self._update_status()

    def _place_documents(self) -> None:
        visible = self.split_ids or ([self.active_id] if self.active_id else [])
        for doc in self.documents.values():
            if doc.id not in visible:
                doc.frame.place_forget()
                continue
            if self.split_ids:
                right = self.split_ids[1] == doc.id
                doc.frame.place(relx=self.split_ratio if right else 0, x=2 if right else 0,
                                relwidth=1-self.split_ratio if right else self.split_ratio, width=-2, relheight=1)
            else:
                doc.frame.place(relx=0, x=0, relwidth=1, width=0, relheight=1)
            if self.show_minimap and not self.split_ids:
                doc.minimap.grid()
            else:
                doc.minimap.grid_remove()
            self._update_crumb(doc)
        if self.split_ids:
            self.split_handle.place(relx=self.split_ratio, x=-2, width=4, relheight=1)
        else:
            self.split_handle.place_forget()

    def _update_crumb(self, doc: EditorDocument) -> None:
        parts = [doc.title]
        if doc.path and self.project_folder:
            try:
                relative = doc.path.relative_to(self.project_folder)
                parts = [self.project_folder.name, *relative.parts][-4:]
            except ValueError:
                parts = [doc.path.parent.name, doc.title]
        line = int(doc.text.index("insert").split(".")[0])
        symbol = next((item for item in reversed(doc.outline_items) if item.line <= line), None)
        if symbol and not any(row.startswith("}") for row in doc.text.get(f"{symbol.line}.0", f"{line}.0").splitlines()):
            parts.append(f"ƒ  {symbol.name}({symbol.detail})")
        doc.crumb.configure(text="   ›   ".join(parts),
                            fg=COLORS["accent_bright"] if self.split_ids and doc.id == self.active_id else COLORS["fg_muted"])

    def _open_crumb(self, doc: EditorDocument) -> None:
        self._activate_document(doc.id)
        if doc.outline_items:
            self.show_symbols()
        else:
            self.show_quick_open()

    def _activate_document(self, doc_id: str) -> None:
        doc = self.documents.get(doc_id)
        if doc is None:
            return
        if self.split_ids and doc_id not in self.split_ids:
            side = self.split_ids.index(self.active_id) if self.active_id in self.split_ids else 1
            self.split_ids[side] = doc_id
        self._hide_help()
        self.welcome_frame.pack_forget()
        self.active_id = doc_id
        self._place_documents()
        if doc.path and not self._inline_state:
            self._expand_tree_to_path(doc.path)
            if self.project_tree.exists(str(doc.path)):
                self.project_tree.selection_set(str(doc.path))
                self.project_tree.focus(str(doc.path))
        self.find_bar.hide()
        self.editor_tabs.set_active(doc_id)
        self._refresh_open_editors()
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
        if self.project_folder and not self.project_tree.exists(str(target_doc.path)):
            self._refresh_explorer()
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
        if doc_id in self.split_ids:
            self.split_ids.remove(doc_id)
            self.active_id = self.split_ids[0]
            self.split_ids.clear()
        if self.active_id in self.documents:
            self._activate_document(self.active_id)
        elif self.doc_order:
            index = min(len(self.doc_order) - 1, max(0, getattr(self, "_removed_index", 0)))
            self._activate_document(self.doc_order[index])
        else:
            self.active_id = None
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
        text.tag_configure("currentline", background="#262a31")
        text.tag_configure("debugline", background="#3a3418")
        text.tag_configure("warnline", background="#332f1c")
        text.tag_configure("errline", background="#3a1d1d")
        text.tag_configure("match", background="#3a3d41", foreground=COLORS["fg_bright"])
        text.tag_configure("searchhit", background="#515c6a")
        for tag in ("errline", "warnline", "debugline", "currentline", "searchhit", "match"):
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
        if (not self.live_check or not self._supports_assist(doc)) and doc.problems:
            doc.problems.clear()
            doc.problem_lines.clear()
            if doc is self.doc:
                self._populate_problems_panel(doc)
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

    def _hide_help(self) -> str:
        if self._help_job:
            self.root.after_cancel(self._help_job)
            self._help_job = None
        self.assist.hide()
        return "break"

    def _leave_text(self) -> None:
        if not self.assist.items:
            self._hide_help()

    def _schedule_hover(self, doc: EditorDocument, event: Any) -> None:
        if self.assist.items or doc is not self.doc:
            return
        self._hide_help()
        index = doc.text.index(f"@{event.x},{event.y}")
        box = doc.text.bbox(index)
        if box and event.x <= box[0] + box[2]:
            self._help_job = self.root.after(480, self._show_hover, doc, index)

    def _show_hover(self, doc: EditorDocument, index: str) -> None:
        self._help_job = None
        if self.doc is not doc or self._closing or self.find_bar.visible:
            return
        line = int(index.split(".")[0])
        problem = next((p for p in doc.problems if p.line == line), None)
        if problem:
            message = f"{problem.code}   {problem.message}"
        else:
            if not self._supports_assist(doc) or not re.match(r"\w", doc.text.get(index)):
                return
            before = doc.text.get(f"{line}.0", index)
            result = language_query(doc.get_text(), doc.path, line, before, "hover")
            if not result:
                return
            message = result["contents"]["value"].replace("\x60\x60\x60bibo\n", "").replace("\x60", "").replace("**", "")
        self.assist.show(doc, index, message.strip())

    def go_definition(self, doc: Optional[EditorDocument] = None, index: str = "insert") -> str:
        from .lsp import _uri_to_path

        self._hide_help()
        target = doc or self.doc
        if not target:
            return "break"
        self._focus_editor(target)
        text = target.text
        line = int(text.index(index).split(".")[0])
        before = text.get(f"{line}.0", index)
        tail = re.match(r"\w+", text.get(index, f"{line}.end"))
        if tail:
            before += tail.group()
        found = language_query(target.get_text(), target.path, line, before, "definition")
        if found:
            uri = found[0]["uri"]
            start = found[0]["range"]["start"]
            if uri.startswith("untitled:") or self.load_file(_uri_to_path(uri)):
                self.jump_to(start["line"] + 1, start["character"] + 1)
        else:
            self.status_left_var.set("No definition found at this position")
        return "break"

    def _supports_assist(self, doc: EditorDocument) -> bool:
        return (not doc.path or doc.path.suffix.lower() == ".bibo") and len(doc.get_text()) <= 120_000

    def suggest(self, automatic: bool = False) -> str:
        self._hide_help()
        doc = self.doc
        if not doc or (automatic and not self._supports_assist(doc)):
            return "break"
        text = doc.text
        before = text.get("insert linestart", "insert")
        if automatic:
            if not re.search(r"(?:[^\W\d]\w+|\w+\.\w*)$", before):
                return "break"
            if any(span.tag in ("str", "com") and span.end == len(before) for span in highlight_source(before)):
                return "break"
        line = int(text.index("insert").split(".")[0])
        prefix, items = completion_items(doc.get_text(), doc.path, line, before)
        if items:
            self.assist.show(doc, "insert", "", items, prefix)
        elif not automatic:
            self.status_left_var.set("No matching suggestions")
        return "break"

    def _accept_suggestion(self) -> Optional[str]:
        if not self.assist.items or self.doc is None:
            return None
        text = self.doc.text
        start = f"insert-{len(self.assist.prefix)}c"
        if self.assist.index == text.index("insert") and text.get(start, "insert") == self.assist.prefix:
            proposal = self.assist.selected()["label"]
            tail = re.match(r"\w*", text.get("insert", "insert lineend"))
            count = len(tail.group()) if tail else 0
            text.edit_separator()
            text.replace(start, f"insert+{count}c", proposal)
            text.edit_separator()
            text.see("insert")
            self._update_cursor()
        return self._hide_help()

    def _pair_key(self, doc: EditorDocument, event: Any) -> Optional[str]:
        key = event.char
        pairs = {**_PAIRS, '"': '"', "'": "'"}
        if not key or (key not in pairs and key not in pairs.values()):
            return None
        text = doc.text
        if key in pairs and text.tag_ranges("sel"):
            selected = text.get("sel.first", "sel.last")
            text.replace("sel.first", "sel.last", key + selected + pairs[key])
            return "break"
        if text.tag_ranges("sel"):
            return None
        before = text.get("insert linestart", "insert")
        after = text.get("insert")
        if before.endswith("\\"):
            return None
        if key in pairs.values() and key == after:
            text.mark_set("insert", "insert+1c")
            return "break"
        if key not in pairs or (after and not after.isspace() and after not in ")]},:"):
            return None
        if any(span.tag in ("str", "com") and span.end == len(before) for span in highlight_source(before)):
            return None
        text.insert("insert", key + pairs[key])
        text.mark_set("insert", "insert-1c")
        text.see("insert")
        return "break"

    def _erase_pair(self, doc: EditorDocument) -> Optional[str]:
        text = doc.text
        pair = text.get("insert-1c", "insert+1c")
        if not text.tag_ranges("sel") and pair in ("()", "[]", "{}", '""', "''"):
            text.delete("insert-1c", "insert+1c")
            return "break"
        return None

    def _on_document_key(self, doc: EditorDocument, event: Any = None) -> None:
        if doc.id != self.active_id:
            return
        self._update_cursor(doc)
        if event and event.keysym in ("Up", "Down", "Control_L", "Control_R", "Shift_L", "Shift_R"):
            return
        if event and event.state & 4 and event.keysym == "space":
            return
        if event and event.keysym in ("F12", "F1"):
            return
        self._hide_help()
        if event and self.auto_suggest and event.char and (event.char.isalnum() or event.char in "_."):
            self._help_job = self.root.after(125, self.suggest, True)

    def _on_document_click(self, doc: EditorDocument) -> None:
        if doc.id == self.active_id:
            self._update_cursor(doc)

    def _refresh_analysis(self, doc: Optional[EditorDocument] = None) -> None:
        target = doc or self.doc
        if target is None or self._closing:
            return
        if target._refresh_job is not None:
            self.root.after_cancel(target._refresh_job)
            target._refresh_job = None
        self._highlight_syntax(target)
        self._refresh_outline(target)
        if self.live_check and self._supports_assist(target):
            try:
                problems = lint_diagnostics(target.get_text(), str(target.path or target.title))
            except (RecursionError, ValueError):
                problems = []
            if problems != target.problems:
                target.problems = problems
                target.problem_lines = {p.line: p.severity for p in problems}
                if target is self.doc:
                    self._populate_problems_panel(target)
        self._apply_line_tags(target)
        self._redraw_gutter(target)
        self._draw_minimap(target)
        if target.id == self.active_id:
            self._refresh_outline_panel()
            self._update_status()

    def _refresh_all_documents(self) -> None:
        for doc in self.documents.values():
            self._refresh_analysis(doc)

    def _highlight_syntax(self, doc: EditorDocument) -> None:
        content = doc.get_text()
        for tag in SYNTAX_COLORS:
            doc.text.tag_remove(tag, "1.0", "end")
        doc.spans = highlight_source(content)
        for span in doc.spans:
            doc.text.tag_add(span.tag, f"{span.line}.{span.start}", f"{span.line}.{span.end}")

    def _refresh_outline(self, doc: EditorDocument) -> None:
        source = doc.get_text()
        doc.outline_items = outline_source(source)
        if not doc.outline_items:
            # Keep navigation usable while an incomplete statement prevents a full parse.
            for number, row in enumerate(source.splitlines(), 1):
                match = re.match(r"^fn\s+(\w+)\s*\(([^)]*)\)", row)
                if match:
                    doc.outline_items.append(OutlineItem(match[1], number, match[2]))

    def _toggle_outline(self, _event: Any = None) -> None:
        self.outline_expanded = not self.outline_expanded
        self._refresh_outline_panel()

    def _refresh_outline_panel(self) -> None:
        doc = self.doc
        self.outline_list.delete(0, "end")
        opened = self.outline_expanded and doc is not None and bool(doc.outline_items)
        self.outline_title.configure(text=("⌄" if opened else "›") + "    OUTLINE")
        if opened:
            self.outline_body.pack(fill="both", expand=True, padx=(12, 3), pady=(0, 6))
        else:
            self.outline_body.pack_forget()
        if doc is None:
            self.outline_count_label.configure(text="")
            return
        for item in doc.outline_items:
            self.outline_list.insert("end", f"  ƒ    {item.name}({item.detail})")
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
        if (doc.id == self.active_id or doc.id in self.split_ids) and not self._closing:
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
        if not self.show_minimap or self.split_ids or width < 10 or height < 10 or doc.id != self.active_id:
            return
        content = doc.get_text()
        lines = content.split("\n")
        total = max(1, len(lines))
        padding = 4
        usable = min(max(1, height - 2 * padding), total * 3)
        doc.map_height = usable
        step = usable / total
        stride = max(1, (total + usable - 1) // usable)
        drawn = 0
        for span in doc.spans:
            if (span.line - 1) % stride or span.start >= width - 8:
                continue
            y = padding + (span.line - 1) * step
            color = SYNTAX_COLORS.get(span.tag, COLORS["fg_muted"])
            canvas.create_line(padding + span.start, y, min(width - 4, padding + span.end), y,
                               fill=color, width=1, tags="code")
            drawn += 1
            if drawn >= 5000:
                break
        self._update_minimap_viewport(doc)

    def _update_minimap_viewport(self, doc: EditorDocument) -> None:
        canvas = doc.minimap
        canvas.delete("viewport")
        if not self.show_minimap or self.split_ids or doc.id != self.active_id:
            return
        try:
            height = max(1, canvas.winfo_height())
            width = int(float(canvas.cget("width")))
            first, last = doc.text.yview()
        except Exception:  # noqa: BLE001
            return
        padding = 4
        usable = min(max(1, height - 2 * padding), doc.map_height)
        y1 = padding + float(first) * usable
        y2 = padding + float(last) * usable
        if y2 - y1 < 10:
            y2 = min(height - padding, y1 + 10)
        canvas.create_rectangle(1, y1, width - 1, y2, outline="", fill="#292d33", tags="viewport")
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
        fraction = max(0.0, min(1.0, (event.y - 4) / min(doc.map_height, max(1, height - 8))))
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

    def _move_lines(self, doc: EditorDocument, direction: int, copy: bool = False) -> str:
        text = doc.text
        first, last = self._selected_line_range(doc)
        total = int(text.index("end-1c").split(".")[0])
        selected = bool(text.tag_ranges("sel"))
        col = int(text.index("insert").split(".")[1])
        block = text.get(f"{first}.0", f"{last}.end")
        begin, end = first, last
        if copy:
            offset = last - first + 1 if direction > 0 else 0
            replacement = block + "\n" + block
        else:
            if (direction < 0 and first == 1) or (direction > 0 and last == total):
                return "break"
            offset = direction
            if direction < 0:
                begin -= 1
                replacement = block + "\n" + self.get_line(begin, doc)
            else:
                end += 1
                replacement = self.get_line(end, doc) + "\n" + block
        text.edit_separator()
        text.replace(f"{begin}.0", f"{end}.end", replacement)
        text.edit_separator()
        text.tag_remove("sel", "1.0", "end")
        if selected:
            text.tag_add("sel", f"{first + offset}.0", f"{last + offset}.end")
        text.mark_set("insert", f"{first + offset}.{col}")
        text.see("insert")
        self._update_cursor(doc)
        return "break"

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
        if remember:
            self.show_sidebar_view("explorer")
        if self.project_folder.name:
            self.quick_open_button.set_text(self.project_folder.name[:35] + "    ·    Ctrl+P")
            self.status_left_var.set(f"Bibo {__version__}  ·  {self.project_folder.name}")
        self._refresh_welcome()
        self._place_documents()

    def _refresh_explorer(self) -> None:
        if self._inline_state is not None:
            self._cancel_inline_entry(refresh=False)
        tree = self.project_tree
        for item in tree.get_children():
            tree.delete(item)
        self._tree_nodes = {}
        if self.project_folder is None:
            self.explorer_tree_frame.pack_forget()
            self.explorer_placeholder.pack(fill="both", expand=True, padx=12, pady=20)
            return
        self.explorer_placeholder.pack_forget()
        if not self.explorer_tree_frame.winfo_manager():
            self.explorer_tree_frame.pack(fill="both", expand=True)
        root_path = self.project_folder
        iid = str(root_path)
        self._tree_nodes[iid] = root_path
        tree.insert("", "end", iid=iid, text=root_path.name, tags=("workspace",), image=self.assets.icon("folder-open"), open=True)
        self._populate_tree_node(iid, root_path)
        tree.item(iid, open=True)
        self._expand_root(iid)
        if self.doc and self.doc.path and not self._inline_state:
            self._expand_tree_to_path(self.doc.path)
            if tree.exists(str(self.doc.path)):
                tree.selection_set(str(self.doc.path))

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

    def _open_tree_file(self, event: Any) -> None:
        iid = self.project_tree.identify_row(event.y)
        path = self._tree_nodes.get(iid)
        if path and path.is_file() and not self._inline_state and iid in self.project_tree.selection():
            self.load_file(path)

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
        if tree.exists(target_iid) and tree.winfo_height() > 1:
            tree.see(target_iid)

    def _reveal_selection(self, _event: Any = None) -> None:
        selection = self.project_tree.selection()
        if selection:
            self.project_tree.see(selection[0])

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
        self._place_documents()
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
    def show_commands(self) -> None:
        self._palette(">")

    def show_symbols(self) -> None:
        if self.doc:
            self._palette("@")

    def show_quick_open(self) -> None:
        self._palette("")

    def _palette(self, prefix: str) -> None:
        if self.quick_open and self.quick_open.is_open:
            self.quick_open.close()
        actions: dict[str, Any] = {}
        groups: dict[str, list[tuple[str, str]]] = {"": [], ">": [], "@": []}

        def add(group: str, label: str, command: Any) -> None:
            key = str(len(actions))
            actions[key] = command
            groups[group].append((label, key))

        seen = set()
        for group in (*self.menu_buttons, "Settings", "Editor"):
            for item in self._make_menu_items(group):
                if item.command and item.enabled and item.label not in seen:
                    seen.add(item.label)
                    key = "      " + item.accelerator if item.accelerator else ""
                    add(">", f"{group}: {item.label}{key}", item.command)
        if self.doc:
            if prefix == "@":
                self._refresh_outline(self.doc)
            for symbol in self.doc.outline_items:
                add("@", f"ƒ   {symbol.name}({symbol.detail})    ·    {symbol.line}",
                    lambda line=symbol.line: self.jump_to(line))
        if not self.project_folder:
            for path in self.recent_files:
                if Path(path).is_file():
                    add("", path, lambda p=path: self.load_file(Path(p)))
            add("", "Open File...", self.open_file)
            add("", "Open Folder...", self.open_folder)
            add("", "New Project...", self.new_project)

        def provider(mode: str) -> list[tuple[str, str]]:
            if mode == "" and not groups[""] and self.project_folder:
                for name in quick_open_files(self.project_folder):
                    add("", name, lambda path=self.project_folder/name: self.load_file(path))
            return groups[mode]

        self.quick_open = ui.QuickOpenPalette(self.root, self.tk, self.ui_font, self.mono_font,
                                              provider, lambda value: actions[value]())
        self.quick_open.show(prefix)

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
        widget.see("end-1c")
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
        self._append_output(f"> bibo {'--vm' if use_vm else '--python'} {path.name}   ({backend})\n", "header")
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
        self.tool_buttons["run"].set_enabled(has_doc and not running and (not debugging or self._debug_waiting))
        if has_doc:
            self.editor_actions.grid()
        else:
            self.editor_actions.grid_remove()
        stop = self.tool_buttons["stop"].widget
        if running or debugging:
            if not stop.winfo_manager():
                stop.pack(side="left", before=self.split_button)
        else:
            stop.pack_forget()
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
        self.status_left_var.set("Debugger stopped")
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
        if self.debug_process is not None:
            self.tool_buttons["run"].set_enabled(enabled)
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
        issues = doc.problems if doc else []
        errors = sum(issue.severity == "error" for issue in issues)
        self.status_counts.set(f"⊗  {errors}    △  {len(issues)-errors}")
        self.status_problems_label.configure(fg=COLORS["red"] if errors else COLORS["fg_bright"])
        if doc is None:
            self.status_problems_var.set("0 problems")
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
            f"A Visual Studio Code-inspired editor, terminal, runner and debugger for Bibo.\n\n"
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
        self._update_crumb(doc)
        suffix = doc.path.suffix.lower() if doc.path else ".bibo"
        language = {".bibo": "Bibo", ".md": "Markdown", ".json": "JSON", ".py": "Python"}
        self.status_language_var.set(language.get(suffix, "Plain Text"))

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
        for job_name in ("_poll_job", "_help_job"):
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
