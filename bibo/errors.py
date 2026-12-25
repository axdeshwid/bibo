"""Bibo error classes and pretty error formatting."""

from __future__ import annotations


class BiboError(Exception):
    """Base class of every error Bibo can raise."""

    kind = "Error"

    def __init__(self, message: str, line: int | None = None, col: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col
        # Set when an error comes from an imported module, so the command line
        # can show that module's file name and source line instead of the
        # main program's.
        self.filename: str | None = None
        self.source: str | None = None
        # Call sites from the innermost caller outwards: (function name, line, col).
        self.trace: list[tuple[str, int, int]] = []


class BiboExit(Exception):
    """Raised by exit(code); not a BiboError, so try/catch does not stop it."""

    def __init__(self, code: int = 0) -> None:
        super().__init__(code)
        self.code = code


class BiboSyntaxError(BiboError):
    """The code is not written correctly, e.g. a missing '}' or an unclosed string."""

    kind = "SyntaxError"


class BiboRuntimeError(BiboError):
    """The code is valid, but something went wrong while running it, e.g. division by zero."""

    kind = "RuntimeError"


def format_error(error: BiboError, source: str | None = None, filename: str | None = None) -> str:
    """Format an error together with the source line and a caret pointing at it.

    Example output:

        RuntimeError: Division by zero is not allowed. (demo.bibo, line 3, column 9)
          3 | print(10 / 0)
            |         ^
    """
    where: list[str] = []
    if filename:
        where.append(filename)
    if error.line is not None:
        where.append(f"line {error.line}")
        if error.col is not None:
            where.append(f"column {error.col}")

    header = f"{error.kind}: {error.message}"
    if where:
        header += f" ({', '.join(where)})"
    output = [header]

    if source is not None and error.line is not None:
        lines = source.splitlines()
        if 1 <= error.line <= len(lines):
            raw_line = lines[error.line - 1]
            shown_line = raw_line.replace("\t", "    ")
            output.append(f"  {error.line} | {shown_line}")
            if error.col is not None and error.col >= 1:
                prefix = raw_line[: error.col - 1].replace("\t", "    ")
                output.append(f"  {' ' * len(str(error.line))} | {' ' * len(prefix)}^")

    for function_name, line, _col in getattr(error, "trace", []):
        output.append(f"  called from line {line}, in {function_name}")

    return "\n".join(output)
