"""CSV rows for Bibo. Preserve quotes, embedded line endings and empty fields."""

import csv
import io

from .errors import BiboRuntimeError
from .runtime import _check_argc, _path_arg, format_value, is_number, stream_records


def _delimiter(value, line, col):
    if not isinstance(value, str) or len(value) != 1 or value in '\r\n"\0':
        raise BiboRuntimeError("CSV needs one delimiter other than a quote, newline or NUL.", line, col)
    return value


def _rows(stream, delimiter, line, col):
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    try:
        yield from reader
    except csv.Error as exc:
        raise BiboRuntimeError(f"Invalid CSV at line {reader.line_num}: {exc}.", line, col) from None


def builtin_parse(engine, args, line, col, name):
    _check_argc("csv.parse", args, line, col, 2)
    if not isinstance(args[0], str):
        raise BiboRuntimeError("csv.parse needs text.", line, col)
    delimiter = _delimiter(args[1], line, col)
    with io.StringIO(args[0].removeprefix("\ufeff"), newline="") as stream:
        return list(_rows(stream, delimiter, line, col))


def builtin_stringify(engine, args, line, col, name):
    _check_argc("csv.stringify", args, line, col, 2)
    rows, sep = args
    if not isinstance(rows, list):
        raise BiboRuntimeError("csv.stringify needs a list of rows.", line, col)
    with io.StringIO(newline="") as stream:
        writer = csv.writer(stream, delimiter=_delimiter(sep, line, col), lineterminator="\r\n")
        for index, row in enumerate(rows, 1):
            if not isinstance(row, list) or not all(
                x is None or isinstance(x, (str, bool)) or is_number(x) for x in row
            ):
                raise BiboRuntimeError(f"CSV row {index} must be a list of scalar values.", line, col)
            writer.writerow("" if x is None else x if isinstance(x, str) else format_value(x) for x in row)
        return stream.getvalue()


def builtin_each_row(engine, args, line, col, name):
    _check_argc("csv.each_row", args, line, col, 3)
    path = _path_arg(args[0], "csv.each_row", line, col)
    delimiter = _delimiter(args[2], line, col)
    try:
        with open(path, encoding="utf-8-sig", newline="") as stream:
            rows = _rows(stream, delimiter, line, col)
            return stream_records(engine, rows, args[1], line, col, "csv.each_row")
    except (OSError, ValueError) as exc:
        raise BiboRuntimeError(f"csv.each_row failed: {exc}.", line, col) from None
