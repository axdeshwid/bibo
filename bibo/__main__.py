"""Command-line interface for Bibo.

Usage:
    bibo file.bibo
    bibo
    python -m bibo file.bibo   (from the source folder, without installing)
"""

from __future__ import annotations

import os
import sys

from . import __version__
from .errors import BiboError, BiboExit, format_error

USAGE = f"""Bibo {__version__} - a small, beginner-friendly programming language

Usage:
  bibo <file.bibo> [arguments...]   Run a Bibo program ('args' holds the arguments)
  bibo --vm <file.bibo> [arguments...]  Run with the reference stack VM
  bibo --emit-python <file.bibo>    Print the generated Python code and exit
  bibo                              Start the interactive shell (REPL)
  bibo --version                    Show the version
  bibo --help                       Show this help message

Options (place them before the file name):
  --python          Use the fast Python backend (the default)
  --vm              Use the reference bytecode VM instead
  --emit-python     Show what the fast backend compiles the program to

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
        from .repl import run_repl

        try:
            return run_repl()
        except KeyboardInterrupt:
            print()
            return 0

    backend = "python"
    emit_python_code = False
    index = 0
    while index < len(args):
        token = args[index]
        if token in ("--version", "-v"):
            print(f"Bibo {__version__}")
            return 0
        if token in ("--help", "-h"):
            print(USAGE)
            return 0
        if token == "--vm":
            backend = "vm"
            index += 1
            continue
        if token in ("--python", "--fast"):
            backend = "python"
            index += 1
            continue
        if token == "--emit-python":
            emit_python_code = True
            index += 1
            continue
        if token.startswith("-"):
            print(f"Error: unknown option: {token}\n", file=sys.stderr)
            print(USAGE, file=sys.stderr)
            return 2
        break

    if index >= len(args):
        print("Error: missing file name.\n", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2

    first = args[index]
    script_args = args[index + 1:]
    if not os.path.isfile(first):
        print(f"Error: file not found: {first}", file=sys.stderr)
        return 2
    try:
        with open(first, "r", encoding="utf-8-sig") as handle:
            source = handle.read()
    except UnicodeDecodeError:
        print(f"Error: '{first}' is not valid UTF-8. Save the file with UTF-8 encoding.", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"Error: could not read '{first}': {error}", file=sys.stderr)
        return 2

    try:
        from .lexer import Lexer
        from .parser import Parser

        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse()
        if emit_python_code:
            from .pybackend import generate_python

            sys.stdout.write(generate_python(program, echo=False).source)
            return 0
        program_dir = os.path.dirname(os.path.abspath(first))
        if backend == "vm":
            from .vm import VM

            # Local modules are looked for next to the program file.
            VM(base_dir=program_dir, argv=script_args).run(program)
        else:
            from .pybackend import PyBackend

            PyBackend(base_dir=program_dir, argv=script_args).run(program, source)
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
