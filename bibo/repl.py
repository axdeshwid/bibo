"""Bibo interactive shell (REPL)."""

from __future__ import annotations

import sys

from . import __version__
from .errors import BiboError, BiboSyntaxError, format_error
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .tokens import Token, TokenType

BANNER = (
    f"Bibo {__version__} - interactive shell\n"
    "Press Ctrl+D (on Windows: Ctrl+Z, then Enter) to exit.\n"
    'Try: print("Hello!")   or   2 + 3 * 4\n'
    "Tip: keep 'else' on the same line as '}':  } else {\n"
)


def _open_delimiters(tokens: list[Token]) -> int:
    """Count unclosed '{', '(' and '[' tokens. Greater than zero means the input continues."""
    depth = 0
    for token in tokens:
        if token.type == TokenType.OP and token.value in ("{", "(", "["):
            depth += 1
        elif token.type == TokenType.OP and token.value in ("}", ")", "]"):
            depth -= 1
    return depth


def run_repl(stdin=None, stdout=None) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    interpreter = Interpreter(stdout=stdout, stdin=stdin, echo=True)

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

        if _open_delimiters(tokens) > 0:
            continue  # Wait for the rest of the block, call or list.

        try:
            program = Parser(tokens).parse()
            interpreter.run(program)
        except BiboError as error:
            stdout.write(format_error(error, source, "<stdin>") + "\n")
        except KeyboardInterrupt:
            stdout.write("\nStopped (Ctrl+C).\n")
        buffer.clear()
    return 0
