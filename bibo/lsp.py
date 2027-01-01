"""Bibo Language Server (LSP over stdio, standard library only).

Run with ``bibo lsp``. The server implements the small, useful subset of LSP
that the VS Code extension uses: diagnostics, completion, hover, document
symbols, go to definition and document formatting.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from . import __version__
from .errors import BiboSyntaxError
from .formatter import format_source
from .lexer import KEYWORDS, Lexer
from .parser import Parser

ROOT = Path(__file__).resolve().parent.parent
STDLIB_DIR = Path(__file__).resolve().parent / "lib"

WORD_RE = re.compile(r"[^\W\d]\w*", re.UNICODE)
DOT_RE = re.compile(r"([^\W\d]\w*)\.([^\W\d]\w*)?$", re.UNICODE)

KEYWORD_DOCS = {
    "if": "Start a conditional block. Use `elif` and `else` for more branches.",
    "elif": "Another condition in an `if` chain.",
    "else": "Fallback branch of an `if` statement, or default branch of a `for` loop.",
    "while": "Repeat a block while the condition is true.",
    "for": "Loop over a list, string, map or range.",
    "in": "Membership test, or part of a `for name in value` loop.",
    "fn": "Define a function: `fn name(a, b = 1) { ... }`.",
    "return": "Return a value from a function.",
    "break": "Leave the innermost loop.",
    "continue": "Skip to the next loop iteration.",
    "import": "Import a standard library or local `.bibo` module.",
    "from": "Import selected names from a module: `from math import sqrt`.",
    "as": "Rename an imported module or member.",
    "try": "Run a block and handle runtime errors with `catch`.",
    "catch": "Handle a runtime error. The catch variable is a string-like error value with `kind`, `message`, `line`, `col`, `filename` and `trace` fields.",
    "finally": "Run a block after `try` / `catch`, even on return or error.",
    "raise": "Raise a runtime error: `raise \"message\"`, `raise err` or `raise(\"message\")`.",
    "true": "Boolean true (alias `True`).",
    "false": "Boolean false (alias `False`).",
    "null": "The empty value (alias `None`).",
    "and": "Logical AND (short-circuiting).",
    "or": "Logical OR (short-circuiting).",
    "not": "Logical NOT.",
    "True": "Boolean true (alias `true`).",
    "False": "Boolean false (alias `false`).",
    "None": "The empty value (alias `null`).",
}

BUILTIN_DOCS = {
    "print": ("print(value, ...)", "Print values separated by spaces, followed by a newline."),
    "input": ("input(prompt?)", "Read one line of text from the user."),
    "len": ("len(value)", "Number of characters, list items or map keys."),
    "type": ("type(value)", "Type name: number, string, bool, null, list, map, set, function or module."),
    "str": ("str(value)", "Convert a value to its printed text form."),
    "num": ("num(value)", "Convert a string or number to a number."),
    "is_number": ("is_number(value)", "True when value is a number (not a boolean)."),
    "append": ("append(list, value)", "Add a value to the end of a list."),
    "pop": ("pop(list, index?)", "Remove and return the last item or the item at index."),
    "set": ("set(value?)", "Create a set from a list, string or set."),
    "add": ("add(set, value)", "Add a value to a set."),
    "remove": ("remove(set, value)", "Remove a value from a set; error when missing."),
    "discard": ("discard(set, value)", "Remove a value from a set when present."),
    "range": ("range(stop) / range(start, stop, step?)", "Mutable list of numbers. Direct for loops avoid materialization."),
    "lazy_range": ("lazy_range(stop) / lazy_range(start, stop, step?)", "Reusable immutable range with constant storage."),
    "error": ("error(message)", "Stop the program with a runtime error showing message."),
    "raise": ("raise(value)", "Raise a string message or re-raise a caught error value."),
    "exit": ("exit(code?)", "Stop the program with an exit code (0 by default)."),
    "args": ("args", "List of command-line arguments passed after the program file."),
}

STDLIB_MODULE_DOCS = {
    "files": "Read, write, copy and remove files and folders (UTF-8 text and raw byte lists).",
    "game": "Vectors, 4x4 matrices and a fixed-timestep loop: vec2, vec3, mat4, accumulate, loop.",
    "gui": "Tkinter desktop widgets: windows, labels, buttons, entries, text, list boxes, canvases, dialogs and timers.",
    "json": "Parse and stringify JSON text.",
    "media": "WAV audio read/write and tones, FFmpeg wrappers: ffmpeg_run, probe, transcode, thumbnail, extract_audio.",
    "lists": "Helpers for lists: sum, min, max, sort, map, filter, reduce, zip and more.",
    "maps": "Helpers for maps: keys, values, items, remove.",
    "math": "Numbers and calculations: sqrt, power, floor, ceil, round, gcd, factorial and more.",
    "native": "Call C libraries with ctypes: function declarations, structs, pointers, arrays, buffers, callbacks and raw memory.",
    "net": "TCP/UDP sockets and TLS: tcp_listen, tcp_accept, tcp_connect, send, recv, tls_connect and related helpers.",
    "numeric": "Arrays and small ML helpers: array, zeros, ones, matmul, dot, add, subtract, multiply, scale, transpose, sum, mean, softmax, gradient_step; python/numpy/torch backends.",
    "process": "Run and manage external programs: run, start, wait, poll, kill, pid, release, which.",
    "py": "Python interoperability: load Python modules, call them with py.call and pass Bibo functions as callbacks.",
    "random": "Random numbers and choices.",
    "sqlite": "SQLite databases with parameterized queries, transactions and BLOB support.",
    "text": "String helpers: upper, lower, trim, split, join, replace and more.",
    "time": "Clock helpers: timestamp, today, now, clock and sleep.",
    "web": "Small websites and JSON APIs: routes, templates, sessions, cookies and SQLite.",
}

_CAPABILITIES = {
    "textDocumentSync": {"openClose": True, "change": 1, "save": {"includeText": True}},
    "completionProvider": {"triggerCharacters": [".", "\""]},
    "hoverProvider": True,
    "documentSymbolProvider": True,
    "definitionProvider": True,
    "documentFormattingProvider": True,
}


def _uri_to_path(uri: str) -> Path:
    parsed = urlparse(uri)
    path = unquote(parsed.path)
    if parsed.scheme == "file" and re.match(r"^/[A-Za-z]:", path):
        path = path[1:]
    return Path(path)


def _path_to_uri(path: Path) -> str:
    posix = path.resolve().as_posix()
    if not posix.startswith("/"):
        posix = "/" + posix
    return "file://" + quote(posix, safe="/:")


def _line_texts(text: str) -> list[str]:
    return text.splitlines()


def _position_to_offset(text: str, line: int, character: int) -> int:
    lines = text.splitlines(keepends=True)
    if line < 0:
        return 0
    if line >= len(lines):
        return len(text)
    offset = sum(len(item) for item in lines[:line])
    line_text = lines[line]
    # LSP character offsets count UTF-16 code units.
    units = 0
    index = 0
    while index < len(line_text) and units < character:
        units += 2 if ord(line_text[index]) > 0xFFFF else 1
        index += 1
    return offset + index


def _offset_to_position(text: str, offset: int) -> dict:
    offset = max(0, min(offset, len(text)))
    before = text[:offset]
    line = before.count("\n")
    last_line = before.rsplit("\n", 1)[-1]
    character = sum(2 if ord(ch) > 0xFFFF else 1 for ch in last_line)
    return {"line": line, "character": character}


def _full_line_range(text: str, line: int) -> dict:
    lines = text.splitlines()
    if 0 <= line < len(lines):
        length = sum(2 if ord(ch) > 0xFFFF else 1 for ch in lines[line])
    else:
        length = 0
    return {
        "start": {"line": line, "character": 0},
        "end": {"line": line, "character": length},
    }


def _clean_comment(line: str) -> str | None:
    stripped = line.strip()
    if stripped.startswith("//"):
        return stripped[2:].strip()
    if stripped.startswith("#"):
        return stripped[1:].strip()
    return None


def _doc_comment(source_lines: list[str], node) -> str:
    """Documentation from comments just before a function or inside its body."""
    start = max(0, node.line - 2)
    before: list[str] = []
    index = start
    while index >= 0:
        cleaned = _clean_comment(source_lines[index])
        if cleaned is None:
            break
        if cleaned:
            before.append(cleaned)
        index -= 1
    if before:
        return " ".join(reversed(before))
    # Many stdlib functions put their doc comment inside the body.
    inside: list[str] = []
    index = node.line  # line after the fn header
    while index < len(source_lines):
        stripped = source_lines[index].strip()
        if stripped in ("", "{"):
            index += 1
            continue
        cleaned = _clean_comment(source_lines[index])
        if cleaned is None:
            break
        if cleaned:
            inside.append(cleaned)
        index += 1
    return " ".join(inside)


def _parse_ast(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


class ModuleSymbols:
    __slots__ = ("name", "path", "members", "source")

    def __init__(self, name: str, path: Path, members: dict, source: str) -> None:
        self.name = name
        self.path = path
        self.members = members
        self.source = source


_module_cache: dict[tuple[str, int, int], ModuleSymbols] = {}


def _module_symbols(path: Path, name: str | None = None) -> ModuleSymbols | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    cached = _module_cache.get(key)
    if cached is not None:
        return cached
    try:
        source = path.read_text(encoding="utf-8-sig")
        program = _parse_ast(source)
    except (OSError, BiboSyntaxError, UnicodeDecodeError):
        return None
    lines = source.splitlines()
    members: dict[str, dict] = {}
    for stmt in program.statements:
        if isinstance(stmt, ast.FunctionDef) and not stmt.name.startswith("_"):
            default_count = len(stmt.defaults)
            params = []
            for index, param in enumerate(stmt.params):
                if index >= len(stmt.params) - default_count:
                    params.append(param + " = ...")
                else:
                    params.append(param)
            members[stmt.name] = {
                "kind": "function",
                "signature": f"fn {stmt.name}({', '.join(params)})",
                "doc": _doc_comment(lines, stmt),
                "path": path,
                "line": stmt.line,
                "col": stmt.col,
            }
        elif isinstance(stmt, ast.Assign) and not stmt.name.startswith("_"):
            members[stmt.name] = {
                "kind": "variable",
                "signature": stmt.name,
                "doc": "",
                "path": path,
                "line": stmt.line,
                "col": stmt.col,
            }
    symbols = ModuleSymbols(name or path.stem, path, members, source)
    _module_cache[key] = symbols
    return symbols


def _local_ast(source: str):
    try:
        return _parse_ast(source), None
    except BiboSyntaxError as error:
        return None, error


def _document_symbols(source: str, program) -> list[dict]:
    result: list[dict] = []
    if program is None:
        return result

    def add(name: str, kind: int, node, detail: str = "", col_offset: int = 0) -> None:
        line = max(0, node.line - 1)
        text_line = source.splitlines()[line] if line < len(source.splitlines()) else ""
        col = max(0, node.col - 1 + col_offset)
        end_col = min(len(text_line), col + len(name))
        result.append(
            {
                "name": name,
                "detail": detail,
                "kind": kind,
                "range": _full_line_range(source, line),
                "selectionRange": {
                    "start": {"line": line, "character": col},
                    "end": {"line": line, "character": end_col},
                },
            }
        )

    def visit(statements, top: bool = True) -> None:
        for stmt in statements:
            if isinstance(stmt, ast.FunctionDef):
                add(stmt.name, 12, stmt, f"fn ({', '.join(stmt.params)})", 3)
                visit(stmt.body, top=False)
            elif isinstance(stmt, ast.Assign):
                if top or True:
                    add(stmt.name, 13, stmt, "variable")
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    add(name, 13, stmt, "variable")
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch, top=False)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch, top=False)
            elif isinstance(stmt, (ast.While, ast.For)):
                visit(stmt.body, top=False)
            elif isinstance(stmt, ast.Try):
                visit(stmt.try_branch, top=False)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch, top=False)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch, top=False)

    visit(program.statements)
    return result


def _collect_definitions(program) -> dict[str, dict]:
    definitions: dict[str, dict] = {}
    if program is None:
        return definitions
    for stmt in program.statements:
        if isinstance(stmt, ast.FunctionDef):
            definitions[stmt.name] = {"kind": "function", "node": stmt, "name": stmt.name}
        elif isinstance(stmt, ast.Assign):
            definitions[stmt.name] = {"kind": "variable", "node": stmt, "name": stmt.name}
        elif isinstance(stmt, ast.UnpackAssign):
            for name in stmt.names:
                definitions[name] = {"kind": "variable", "node": stmt, "name": name}
    return definitions


def _import_aliases(program, text: str = "") -> dict[str, str]:
    aliases: dict[str, str] = {}
    if program is None:
        # Completion often runs while the document has a temporary syntax
        # error (for example while typing `module.`). Scan import lines as a
        # fallback so dot completion still knows the alias.
        for line in text.splitlines():
            import_match = re.match(r"^\s*import\s+(.+?)\s*$", line)
            if import_match:
                for part in import_match.group(1).split(","):
                    pieces = part.strip().split()
                    if pieces and re.match(r"^[^\W\d]\w*(?:\.[^\W\d]\w*)*$", pieces[0]):
                        alias = pieces[2] if len(pieces) >= 3 and pieces[1] == "as" else pieces[0].rsplit(".", 1)[-1]
                        aliases[alias] = pieces[0]
            from_match = re.match(r"^\s*from\s+([^\W\d]\w*(?:\.[^\W\d]\w*)*)\s+import\s+(.+?)\s*$", line)
            if from_match:
                for part in from_match.group(2).split(","):
                    pieces = part.strip().split()
                    if pieces and re.match(r"^[^\W\d]\w*$", pieces[0]):
                        alias = pieces[2] if len(pieces) >= 3 and pieces[1] == "as" else pieces[0]
                        aliases[alias] = from_match.group(1)
        return aliases

    def visit(statements) -> None:
        for stmt in statements:
            if isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    aliases[ast.import_binding(module_name, alias)] = module_name
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    aliases[alias or member_name] = stmt.module
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, (ast.While, ast.For)):
                visit(stmt.body)
            elif isinstance(stmt, ast.Try):
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)

    visit(program.statements)
    return aliases


def _resolve_module(name: str, document_path: Path | None) -> Path | None:
    parts = name.split(".")
    if len(parts) == 1:
        candidates = [STDLIB_DIR / f"{parts[0]}.bibo"]
        if document_path is not None:
            candidates.append(document_path.parent / f"{parts[0]}.bibo")
    else:
        candidates = []
        base = document_path.parent if document_path is not None else Path.cwd()
        # A package is a folder with __init__.bibo and/or module files.
        candidates.append(base.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo")
        candidates.append(base.joinpath(*parts) / "__init__.bibo")
        candidates.append(STDLIB_DIR.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _word_at(text: str, offset: int) -> tuple[str, int, int] | None:
    index = min(max(offset, 0), len(text))
    if index == len(text) or not (text[index].isalnum() or text[index] == "_"):
        if index > 0 and (text[index - 1].isalnum() or text[index - 1] == "_"):
            index -= 1
        else:
            return None
    start = index
    while start > 0 and (text[start - 1].isalnum() or text[start - 1] == "_"):
        start -= 1
    end = index + 1
    while end < len(text) and (text[end].isalnum() or text[end] == "_"):
        end += 1
    return text[start:end], start, end


class BiboLanguageServer:
    """Stateless protocol handler plus the open document store."""

    def __init__(self) -> None:
        self.documents: dict[str, str] = {}
        self.shutdown_requested = False
        self.exit_requested = False

    # --- helpers ---------------------------------------------------------
    def _document_text(self, uri: str) -> str:
        return self.documents.get(uri, "")

    def _diagnostics(self, text: str) -> list[dict]:
        from .linter import lint_source

        try:
            tokens = Lexer(text).tokenize()
            Parser(tokens).parse()
        except BiboSyntaxError as error:
            line = max(0, (error.line or 1) - 1)
            col = max(0, (error.col or 1) - 1)
            lines = text.splitlines()
            line_length = len(lines[line]) if line < len(lines) else 0
            return [
                {
                    "range": {
                        "start": {"line": line, "character": min(col, line_length)},
                        "end": {"line": line, "character": min(col + 1, line_length)},
                    },
                    "severity": 1,
                    "source": "bibo",
                    "code": error.kind,
                    "message": error.message,
                }
            ]
        items = []
        lines = text.splitlines()
        for diagnostic in lint_source(text):
            line = max(0, diagnostic.line - 1)
            col = max(0, diagnostic.col - 1)
            line_length = len(lines[line]) if line < len(lines) else 0
            items.append(
                {
                    "range": {
                        "start": {"line": line, "character": min(col, line_length)},
                        "end": {"line": line, "character": min(col + 1, line_length)},
                    },
                    "severity": 2,
                    "source": "bibo",
                    "code": diagnostic.code,
                    "message": diagnostic.message,
                }
            )
        return items

    def _publish(self, uri: str) -> dict:
        return {
            "jsonrpc": "2.0",
            "method": "textDocument/publishDiagnostics",
            "params": {"uri": uri, "diagnostics": self._diagnostics(self._document_text(uri))},
        }

    # --- protocol --------------------------------------------------------
    def handle(self, message: dict) -> list[dict]:
        responses: list[dict] = []
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params") or {}

        def respond(result=None, error=None) -> None:
            payload = {"jsonrpc": "2.0", "id": request_id}
            if error is not None:
                payload["error"] = error
            else:
                payload["result"] = result
            responses.append(payload)

        if method == "initialize":
            respond(
                {
                    "capabilities": _CAPABILITIES,
                    "serverInfo": {"name": "bibo-lsp", "version": __version__},
                }
            )
            return responses
        if method == "initialized":
            return responses
        if method == "shutdown":
            self.shutdown_requested = True
            respond(None)
            return responses
        if method == "exit":
            self.exit_requested = True
            return responses
        if method == "textDocument/didOpen":
            item = params.get("textDocument") or {}
            uri = item.get("uri", "")
            if uri:
                self.documents[uri] = item.get("text", "")
                responses.append(self._publish(uri))
            return responses
        if method == "textDocument/didChange":
            item = params.get("textDocument") or {}
            uri = item.get("uri", "")
            if uri:
                text = self.documents.get(uri, "")
                for change in params.get("contentChanges") or []:
                    if "range" in change and change["range"] is not None:
                        start = _position_to_offset(
                            text,
                            change["range"]["start"]["line"],
                            change["range"]["start"]["character"],
                        )
                        end = _position_to_offset(
                            text,
                            change["range"]["end"]["line"],
                            change["range"]["end"]["character"],
                        )
                        text = text[:start] + change.get("text", "") + text[end:]
                    elif "text" in change:
                        text = change["text"]
                self.documents[uri] = text
                responses.append(self._publish(uri))
            return responses
        if method == "textDocument/didSave":
            item = params.get("textDocument") or {}
            uri = item.get("uri", "")
            if uri and isinstance(params.get("text"), str):
                self.documents[uri] = params["text"]
            if uri:
                responses.append(self._publish(uri))
            return responses
        if method == "textDocument/didClose":
            item = params.get("textDocument") or {}
            uri = item.get("uri", "")
            self.documents.pop(uri, None)
            if uri:
                responses.append(
                    {
                        "jsonrpc": "2.0",
                        "method": "textDocument/publishDiagnostics",
                        "params": {"uri": uri, "diagnostics": []},
                    }
                )
            return responses

        if method == "textDocument/completion":
            respond(self._complete(params))
            return responses
        if method == "textDocument/hover":
            respond(self._hover(params))
            return responses
        if method == "textDocument/documentSymbol":
            respond(self._document_symbols(params))
            return responses
        if method == "textDocument/definition":
            respond(self._definition(params))
            return responses
        if method == "textDocument/formatting":
            respond(self._formatting(params))
            return responses
        if method in ("$/cancelRequest", "$/setTrace", "workspace/didChangeConfiguration"):
            return responses
        if request_id is not None:
            respond(error={"code": -32601, "message": f"Method not found: {method}"})
        return responses

    # --- features --------------------------------------------------------
    def _complete(self, params: dict) -> dict:
        document = params.get("textDocument") or {}
        uri = document.get("uri", "")
        text = self._document_text(uri)
        position = params.get("position") or {"line": 0, "character": 0}
        offset = _position_to_offset(text, position.get("line", 0), position.get("character", 0))
        before = text[:offset]
        path = _uri_to_path(uri) if uri.startswith("file:") else None
        program, _error = _local_ast(text)

        dot_match = DOT_RE.search(before)
        if dot_match:
            name = dot_match.group(1)
            aliases = _import_aliases(program, text)
            module_name = aliases.get(name, name)
            module_path = _resolve_module(module_name, path)
            symbols = _module_symbols(module_path, module_name) if module_path is not None else None
            if symbols is None:
                return {"isIncomplete": False, "items": []}
            items = []
            for member_name, info in sorted(symbols.members.items()):
                if not member_name.startswith("_"):
                    items.append(
                        {
                            "label": member_name,
                            "kind": 3 if info["kind"] == "function" else 6,
                            "detail": info["signature"],
                            "documentation": info["doc"] or info["signature"],
                            "sortText": member_name,
                        }
                    )
            return {"isIncomplete": False, "items": items}

        items = []
        seen: set[str] = set()
        for keyword in sorted(KEYWORDS | {"raise"}):
            if keyword in seen:
                continue
            seen.add(keyword)
            items.append(
                {
                    "label": keyword,
                    "kind": 14,
                    "detail": "keyword",
                    "documentation": KEYWORD_DOCS.get(keyword, ""),
                    "sortText": "1_" + keyword,
                }
            )
        for name, (signature, doc) in sorted(BUILTIN_DOCS.items()):
            if name in seen:
                continue
            seen.add(name)
            items.append(
                {
                    "label": name,
                    "kind": 3,
                    "detail": signature,
                    "documentation": doc,
                    "sortText": "2_" + name,
                }
            )
        for name, doc in sorted(STDLIB_MODULE_DOCS.items()):
            if name in seen:
                continue
            seen.add(name)
            items.append(
                {
                    "label": name,
                    "kind": 9,
                    "detail": "standard library module",
                    "documentation": doc,
                    "sortText": "3_" + name,
                }
            )
        for match in WORD_RE.finditer(text):
            name = match.group(0)
            if name in seen:
                continue
            seen.add(name)
            items.append({"label": name, "kind": 6, "detail": "from this file", "sortText": "4_" + name})
        return {"isIncomplete": False, "items": items}

    def _hover(self, params: dict) -> dict | None:
        document = params.get("textDocument") or {}
        uri = document.get("uri", "")
        text = self._document_text(uri)
        position = params.get("position") or {"line": 0, "character": 0}
        offset = _position_to_offset(text, position.get("line", 0), position.get("character", 0))
        found = _word_at(text, offset)
        if found is None:
            return None
        name, start, end = found
        value = None
        program, _error = _local_ast(text)
        path = _uri_to_path(uri) if uri.startswith("file:") else None
        definitions = _collect_definitions(program)
        if name in KEYWORD_DOCS:
            value = f"**keyword** `{name}`\n\n{KEYWORD_DOCS[name]}"
        elif name in definitions:
            info = definitions[name]
            node = info["node"]
            if info["kind"] == "function":
                signature = f"fn {name}({', '.join(node.params)})"
                doc = _doc_comment(text.splitlines(), node)
                value = f"```bibo\n{signature}\n```\n\n{doc or 'Function defined in this file.'}"
            else:
                value = f"```bibo\n{name} = ...\n```\n\nVariable defined in this file."
        elif name in BUILTIN_DOCS:
            signature, doc = BUILTIN_DOCS[name]
            value = f"```bibo\n{signature}\n```\n\n{doc}"
        elif name in STDLIB_MODULE_DOCS:
            value = f"**module** `{name}`\n\n{STDLIB_MODULE_DOCS[name]}"
        else:
            aliases = _import_aliases(program, text)
            if name in aliases:
                module_name = aliases[name]
                value = f"**module** `{module_name}`"
                module_path = _resolve_module(module_name, path)
                if module_path is not None:
                    value += f"\n\n{STDLIB_MODULE_DOCS.get(module_name, 'Module file: ' + str(module_path))}"
        if value is None:
            return None
        return {
            "contents": {"kind": "markdown", "value": value},
            "range": {
                "start": _offset_to_position(text, start),
                "end": _offset_to_position(text, end),
            },
        }

    def _document_symbols(self, params: dict) -> list[dict]:
        document = params.get("textDocument") or {}
        text = self._document_text(document.get("uri", ""))
        program, _error = _local_ast(text)
        return _document_symbols(text, program)

    def _definition(self, params: dict) -> dict | list:
        document = params.get("textDocument") or {}
        uri = document.get("uri", "")
        text = self._document_text(uri)
        position = params.get("position") or {"line": 0, "character": 0}
        offset = _position_to_offset(text, position.get("line", 0), position.get("character", 0))
        found = _word_at(text, offset)
        if found is None:
            return []
        name = found[0]
        program, _error = _local_ast(text)
        definitions = _collect_definitions(program)
        path = _uri_to_path(uri) if uri.startswith("file:") else None
        if name in definitions:
            node = definitions[name]["node"]
            line = max(0, node.line - 1)
            col = max(0, node.col - 1)
            return [
                {
                    "uri": uri,
                    "range": {
                        "start": {"line": line, "character": col},
                        "end": {"line": line, "character": col + 1},
                    },
                }
            ]
        # Dotted member: module.member
        prefix = text[:offset]
        dot_match = re.search(r"([^\W\d]\w*)\.([^\W\d]\w*)$", prefix)
        if dot_match:
            module_or_alias = dot_match.group(1)
            member = dot_match.group(2)
            aliases = _import_aliases(program, text)
            module_name = aliases.get(module_or_alias, module_or_alias)
            module_path = _resolve_module(module_name, path)
            if module_path is not None:
                symbols = _module_symbols(module_path, module_name)
                if symbols is not None and member in symbols.members:
                    info = symbols.members[member]
                    line = max(0, info["line"] - 1)
                    col = max(0, info["col"] - 1)
                    return [
                        {
                            "uri": _path_to_uri(module_path),
                            "range": {
                                "start": {"line": line, "character": col},
                                "end": {"line": line, "character": col + len(member)},
                            },
                        }
                    ]
        return []

    def _formatting(self, params: dict) -> list[dict]:
        document = params.get("textDocument") or {}
        uri = document.get("uri", "")
        text = self._document_text(uri)
        try:
            _parse_ast(text)
        except BiboSyntaxError:
            return []
        formatted = format_source(text)
        if formatted == text:
            return []
        return [
            {
                "range": {
                    "start": {"line": 0, "character": 0},
                    "end": _offset_to_position(text, len(text)),
                },
                "newText": formatted,
            }
        ]


def _read_message(stream) -> dict | None:
    headers: dict[str, str] = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        decoded = line.decode("ascii", "replace").strip()
        if ":" in decoded:
            key, value = decoded.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    length_text = headers.get("content-length")
    if length_text is None:
        return None
    try:
        length = int(length_text)
    except ValueError:
        return None
    body = stream.read(length)
    if len(body) < length:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except ValueError:
        return None


def _write_message(stream, message: dict) -> None:
    body = json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    stream.write(header)
    stream.write(body)
    stream.flush()


def run_lsp_stdio(stdin=None, stdout=None) -> int:
    """Run the language server until exit or EOF. Uses binary stdio streams."""
    input_stream = stdin if stdin is not None else sys.stdin.buffer
    output_stream = stdout if stdout is not None else sys.stdout.buffer
    server = BiboLanguageServer()
    try:
        while True:
            message = _read_message(input_stream)
            if message is None:
                break
            try:
                responses = server.handle(message)
            except Exception as error:  # noqa: BLE001
                if isinstance(message, dict) and message.get("id") is not None:
                    _write_message(
                        output_stream,
                        {
                            "jsonrpc": "2.0",
                            "id": message.get("id"),
                            "error": {"code": -32603, "message": f"Internal error: {error}"},
                        },
                    )
                continue
            for response in responses:
                _write_message(output_stream, response)
            if server.exit_requested:
                break
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    return 0


# Avoid a circular import at module import time: ast_nodes is tiny and imported
# lazily by the functions above only after the server module is loaded.
from . import ast_nodes as ast  # noqa: E402
