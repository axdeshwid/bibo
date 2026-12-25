"""Command-line interface for Bibo.

Usage:
    bibo file.bibo
    bibo
    python -m bibo file.bibo   (from the source folder, without installing)
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import __version__
from .errors import BiboError, BiboExit, format_error
from .lexer import Lexer
from .parser import Parser
from .repl import run_repl
from .vm import VM

USAGE = f"""Bibo {__version__} - a small, beginner-friendly programming language

Usage:
  bibo <file.bibo> [arguments...]   Run a Bibo program ('args' holds the arguments)
  bibo                              Start the interactive shell (REPL)
  bibo --version                    Show the version
  bibo --help                       Show this help message

From the source folder without installing, use 'python -m bibo' instead of 'bibo'.

Example:
  bibo examples/hello.bibo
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

    script_args = args[1:]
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
        # Local modules are looked for next to the program file.
        VM(base_dir=path.parent, argv=script_args).run(program)
    except BiboExit as stop:
        return stop.code
    except BiboError as error:
        # Errors inside an imported module carry that module's file and source.
        error_source = error.source if error.source is not None else source
        error_file = error.filename if error.filename is not None else first
        print(format_error(error, error_source, error_file), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped (Ctrl+C).", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
