"""Bibo interactive shell (REPL)."""

from __future__ import annotations

import sys
from pathlib import Path

from . import __version__
from .errors import BiboError, BiboExit, BiboSyntaxError, format_error
from .lexer import Lexer
from .parser import Parser
from .tokens import Token, TokenType
from .vm import VM

BANNER = (
    f"Bibo {__version__} - interactive shell\n"
    "Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.\n"
    'Try: print("Hello!")   or   2 + 3 * 4   or   import math\n'
    "Tip: blocks use { }, indentation is free, and a line ending in an\n"
    "     operator such as + or = continues on the next line.\n"
)

# A line that ends with one of these tokens is clearly unfinished. The parser
# already accepts a newline after each of them, so waiting for the next line
# turns multi-line expressions into one piece of code.
_CONTINUE_OPS = {
    "+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">=", "=", "**", "+=", "-=", "*=", "/=", "%=",
    "&", "|", "^", "~", "<<", ">>", "&=", "|=", "^=", "<<=", ">>=",
}
_CONTINUE_KEYWORDS = {"and", "or", "not", "else", "elif", "in", "finally"}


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


def run_repl(stdin=None, stdout=None) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    machine = VM(stdout=stdout, stdin=stdin, echo=True, base_dir=Path.cwd())

    stdout.write(BANNER)
    buffer: list[str] = []

    while True:
        stdout.write("bibo> " if not buffer else "  ... ")
        stdout.flush()
        try:
            line = stdin.readline()
        except KeyboardInterrupt:
            stdout.write("\n")
            buffer.clear()
            continue
        if line == "":
            stdout.write("\n")
            break
        buffer.append(line)
        source = "".join(buffer)

        try:
            tokens = Lexer(source).tokenize()
        except BiboSyntaxError as error:
            stdout.write(format_error(error, source, "<stdin>") + "\n")
            buffer.clear()
            continue

        if _needs_more(tokens):
            continue  # Wait for the rest of the block, call, list or expression.

        try:
            program = Parser(tokens).parse()
        except BiboSyntaxError as error:
            if error.message.startswith("Expected 'catch' after the 'try' block"):
                # The next line may start with catch or finally for this try.
                continue
            stdout.write(format_error(error, source, "<stdin>") + "\n")
            buffer.clear()
            continue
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
        buffer.clear()
    return 0
