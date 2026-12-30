"""Bibo interactive shell (REPL)."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Callable, Iterable, Optional

from . import __version__
from . import ast_nodes as ast
from .errors import BiboError, BiboExit, BiboSyntaxError, format_error
from .lexer import KEYWORDS, Lexer
from .parser import Parser
from .runtime import BUILTINS, format_repr
from .tokens import Token, TokenType
from .vm import VM

BANNER = (
    f"Bibo {__version__} - interactive shell\n"
    "Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit, or type :help.\n"
    'Try: print("Hello!")   or   2 + 3 * 4   or   import math\n'
    "Tip: blocks use { }, indentation is free, and a line ending in an\n"
    "     operator such as + or = continues on the next line.\n"
)

REPL_USAGE = """Start the Bibo interactive shell (REPL).

Usage:
  bibo repl
  bibo                         (same as 'bibo repl')

In the REPL:
  :help        show the REPL commands
  :vars        list variables and functions defined in this session
  :quit        leave the shell (also :exit; exit() works too)
  Ctrl+C       cancel the current line or unfinished block
  Ctrl+D       leave (on Windows: Ctrl+Z, then Enter)

Expressions print their value; statements run immediately. Multi-line blocks
use { } and keep reading with the '  ... ' continuation prompt. When Python's
readline module is available, Tab completes keywords, built-ins and session
names, and history is saved to ~/.bibo_history.
"""

REPL_COMMANDS_HELP = (
    "REPL commands:\n"
    "  :help   show this help\n"
    "  :vars   list variables and functions defined in this session\n"
    "  :quit   leave the REPL (also :exit; exit() works too)\n"
    "Press Ctrl+C to cancel the current line or unfinished block.\n"
    "Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.\n"
)


def completion_candidates(text: str, names: Iterable[str]) -> list[str]:
    """Return completion candidates for the identifier prefix at the end of text."""
    match = re.search(r"[A-Za-z_][A-Za-z0-9_]*$", text)
    if match is None:
        return []
    prefix = match.group(0)
    return sorted({str(name) for name in names if str(name).startswith(prefix) and str(name) != prefix})


def _session_names(machine: VM) -> set[str]:
    names = set(KEYWORDS)
    names.update(name for name in BUILTINS if not name.startswith("_"))
    names.update(name for name in machine.globals if not str(name).startswith("_"))
    return names


def _session_variables(machine: VM) -> str:
    rows: list[str] = []
    for name in sorted(machine.globals):
        if str(name).startswith("_") or name == "args":
            continue
        value = machine.globals[name]
        if name in machine.builtins and value is machine.builtins[name]:
            continue
        try:
            shown = format_repr(value)
        except Exception:  # noqa: BLE001
            shown = repr(value)
        rows.append(f"  {name} = {shown}")
    if not rows:
        return "No variables defined yet.\n"
    return "\n".join(rows) + "\n"

# A line that ends with one of these tokens is clearly unfinished. The parser
# already accepts a newline after each of them, so waiting for the next line
# turns multi-line expressions into one piece of code.
_CONTINUE_OPS = {
    "+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">=", "=", "**", "+=", "-=", "*=", "/=", "%=",
    "&", "|", "^", "~", "<<", ">>", "&=", "|=", "^=", "<<=", ">>=",
}
_CONTINUE_KEYWORDS = {"and", "or", "not", "else", "elif", "in", "catch", "finally"}
_CONTINUE_RE = {
    "if": re.compile(r"^(?:elif|else)\b"),
    "try": re.compile(r"^(?:catch|finally)\b"),
}
_HISTORY_FILE = Path.home() / ".bibo_history"


def _open_delimiters(tokens: list[Token]) -> int:
    """Count unclosed '{', '(' and '[' tokens. Greater than zero means the input continues."""
    depth = 0
    for token in tokens:
        if token.type == TokenType.OP and token.value in ("{", "(", "["):
            depth += 1
        elif token.type == TokenType.OP and token.value in ("}", ")", "]"):
            depth -= 1
    return depth


def _needs_more(tokens: list[Token]) -> bool:
    """True when the token stream is not a complete input yet."""
    if _open_delimiters(tokens) > 0:
        return True
    last: Token | None = None
    for token in reversed(tokens):
        if token.type in (TokenType.NEWLINE, TokenType.EOF):
            continue
        last = token
        break
    if last is None:
        return False
    if last.type == TokenType.OP and last.value in _CONTINUE_OPS:
        return True
    if last.type == TokenType.KEYWORD and last.value in _CONTINUE_KEYWORDS:
        return True
    return False


def _has_final_else(node: ast.If) -> bool:
    current = node
    while current.else_branch is not None:
        branch = current.else_branch
        if len(branch) == 1 and isinstance(branch[0], ast.If):
            current = branch[0]
            continue
        return True
    return False


def _pending_kind(program: ast.Program) -> str | None:
    """An if without final else or a try without finally may be extended on the next line."""
    if len(program.statements) != 1:
        return None
    stmt = program.statements[0]
    if isinstance(stmt, ast.If) and not _has_final_else(stmt):
        return "if"
    if isinstance(stmt, ast.Try) and stmt.finally_branch is None:
        return "try"
    return None


def _setup_readline(name_provider: Optional[Callable[[], Iterable[str]]] = None):
    """Return a readline module for interactive terminals, or None."""
    if sys.stdin is None or not hasattr(sys.stdin, "isatty"):
        return None
    try:
        if not sys.stdin.isatty():
            return None
        import readline as _readline
    except (ImportError, AttributeError):
        return None
    try:
        if _HISTORY_FILE.is_file():
            _readline.read_history_file(str(_HISTORY_FILE))
    except OSError:
        pass
    if name_provider is not None:
        def complete(text: str, state: int) -> Optional[str]:
            matches = completion_candidates(text, name_provider())
            return matches[state] if state < len(matches) else None

        try:
            _readline.set_completer(complete)
            _readline.parse_and_bind("tab: complete")
        except (AttributeError, OSError):
            pass
    return _readline


def _save_readline(readline_module) -> None:
    if readline_module is None:
        return
    try:
        readline_module.set_history_length(500)
        readline_module.write_history_file(str(_HISTORY_FILE))
    except OSError:
        pass


def run_repl(stdin=None, stdout=None) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    machine = VM(stdout=stdout, stdin=stdin, echo=True, base_dir=Path.cwd())
    readline_module = _setup_readline(lambda: _session_names(machine)) if stdin is sys.stdin else None

    stdout.write(BANNER)
    buffer: list[str] = []
    pending: dict | None = None

    def execute(program: ast.Program, source: str) -> int | None:
        """Run one program. Returns an exit code when exit() was called."""
        try:
            machine.run(program)
        except BiboExit as stop:
            return stop.code
        except BiboError as error:
            error_source = error.source if error.source is not None else source
            error_file = error.filename if error.filename is not None else "<stdin>"
            stdout.write(format_error(error, error_source, error_file) + "\n")
        except KeyboardInterrupt:
            stdout.write("\nStopped (Ctrl+C).\n")
        return None

    def handle_source(source: str, program: ast.Program) -> tuple[bool, int | None]:
        """Store a complete if/try as pending, or run it now.

        Returns (handled, exit_code). handled is True when the source became a
        pending continuation or finished running.
        """
        nonlocal pending
        kind = _pending_kind(program)
        if kind is not None:
            pending = {"kind": kind, "source": source, "program": program}
            buffer.clear()
            return False, None
        code = execute(program, source)
        buffer.clear()
        return False, code

    def process_buffer() -> tuple[bool, int | None]:
        source = "".join(buffer)
        try:
            tokens = Lexer(source).tokenize()
        except BiboSyntaxError as error:
            stdout.write(format_error(error, source, "<stdin>") + "\n")
            buffer.clear()
            return False, None
        if _needs_more(tokens):
            return False, None
        try:
            program = Parser(tokens).parse()
        except BiboSyntaxError as error:
            if error.message.startswith("Expected 'catch' after the 'try' block"):
                # The next line may start with catch or finally for this try.
                return False, None
            stdout.write(format_error(error, source, "<stdin>") + "\n")
            buffer.clear()
            return False, None
        kind = _pending_kind(program)
        if kind is not None:
            return handle_source(source, program)
        code = execute(program, source)
        buffer.clear()
        return False, code

    while True:
        prompt = "bibo> " if not buffer and pending is None else "  ... "
        stdout.write(prompt)
        stdout.flush()
        try:
            line = stdin.readline()
        except KeyboardInterrupt:
            stdout.write("\n")
            buffer.clear()
            pending = None
            continue
        if line == "":
            if pending is not None:
                source = pending["source"]
                program = pending["program"]
                pending = None
                code = execute(program, source)
                if code is not None:
                    return code
            stdout.write("\n")
            break
        stripped_line = line.strip()
        if stripped_line.startswith(":"):
            command = stripped_line.split()[0].lower()
            if command in (":quit", ":exit", ":q"):
                return 0
            if command in (":help", ":h", ":?"):
                stdout.write(REPL_COMMANDS_HELP)
            elif command == ":vars":
                stdout.write(_session_variables(machine))
            else:
                stdout.write(f"Unknown REPL command '{command}'. Type :help for commands.\n")
            continue
        if readline_module is not None and line.strip():
            try:
                readline_module.add_history(line.rstrip("\n"))
            except (AttributeError, OSError):
                pass

        if pending is not None:
            stripped = line.strip()
            if stripped and _CONTINUE_RE[pending["kind"]].match(stripped):
                combined = pending["source"] + line
                pending = None
                buffer[:] = [combined]
                _handled, code = process_buffer()
                if code is not None:
                    return code
                continue
            # The finished block is not extended: run it before this new line.
            source = pending["source"]
            program = pending["program"]
            pending = None
            code = execute(program, source)
            if code is not None:
                return code
            if not line.strip():
                continue

        buffer.append(line)
        _handled, code = process_buffer()
        if code is not None:
            return code
        # An empty buffer after a statement is the normal case; an unfinished
        # one keeps reading with the continuation prompt.
    _save_readline(readline_module)
    return 0
