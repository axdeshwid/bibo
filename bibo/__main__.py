"""Command-line interface for Bibo.

Usage:
    python -m bibo file.bibo
    python -m bibo
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import __version__
from .errors import BiboError, format_error
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .repl import run_repl

USAGE = f"""Bibo {__version__} - a small, beginner-friendly programming language

Usage:
  python -m bibo <file.bibo>   Run a Bibo program
  python -m bibo               Start the interactive shell (REPL)
  python -m bibo --version     Show the version
  python -m bibo --help        Show this help message

Example:
  python -m bibo examples/hello.bibo
"""


def main(argv: list[str] | None = None) -> int:
    # Make sure Unicode characters never crash output on redirected Windows
    # streams whose encoding may not cover them.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass

    args = sys.argv[1:] if argv is None else argv

    if not args:
        try:
            return run_repl()
        except KeyboardInterrupt:
            print()
            return 0

    first = args[0]
    if first in ("--version", "-v"):
        print(f"Bibo {__version__}")
        return 0
    if first in ("--help", "-h"):
        print(USAGE)
        return 0
    if first.startswith("-"):
        print(f"Error: unknown option: {first}\n", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    if len(args) > 1:
        print("Error: only one file can be run at a time.", file=sys.stderr)
        return 2

    path = Path(first)
    if not path.is_file():
        print(f"Error: file not found: {first}", file=sys.stderr)
        return 2
    try:
        source = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        print(f"Error: '{first}' is not valid UTF-8. Save the file with UTF-8 encoding.", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"Error: could not read '{first}': {error}", file=sys.stderr)
        return 2

    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse()
        Interpreter().run(program)
    except BiboError as error:
        print(format_error(error, source, first), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped (Ctrl+C).", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
