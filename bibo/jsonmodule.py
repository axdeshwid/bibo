"""Python helpers behind Bibo's ``json`` standard library module.

The user-facing API lives in ``bibo/lib/json.bibo``: ``json.parse``,
``json.stringify`` and ``json.pretty``. This module wraps Python's ``json``
with Bibo-friendly errors and rejects values that JSON cannot store.
"""

from __future__ import annotations

import json as _json
import math

from .errors import BiboRuntimeError
from .runtime import BiboSet, _check_argc, _path_arg, stream_records, type_label


def _finite(token):
    number = float(token)
    if not math.isfinite(number):
        raise ValueError("JSON requires finite numbers")
    return number


def parse_text(source, line, col, public="json.parse", offset=0):
    if not isinstance(source, str):
        raise BiboRuntimeError(f"{public} needs JSON text as a string.", line, col)
    try:
        return _json.loads(source, parse_float=_finite, parse_constant=_finite)
    except _json.JSONDecodeError as exc:
        raise BiboRuntimeError(
            f"{public} could not read JSON at line {offset+exc.lineno}, column {exc.colno}: {exc.msg}.",
            line, col,
        ) from None
    except (ValueError, RecursionError, OverflowError) as exc:
        raise BiboRuntimeError(f"{public} cannot parse record {offset+1}: {exc}.", line, col) from None


def builtin_parse(engine, args, line, col, name):
    _check_argc(name, args, line, col, 1)
    return parse_text(args[0], line, col)


def builtin_each_line(engine, args, line, col, name):
    _check_argc("json.each_line", args, line, col, 2)
    path = _path_arg(args[0], "json.each_line", line, col)
    try:
        with open(path, encoding="utf-8-sig") as stream:
            records = (parse_text(row.removesuffix("\n"), line, col, "json.each_line", i)
                       for i, row in enumerate(stream))
            return stream_records(engine, records, args[1], line, col, "json.each_line")
    except (OSError, ValueError) as exc:
        raise BiboRuntimeError(f"json.each_line failed: {exc}.", line, col) from None


def builtin_stringify(engine, args, line: int, col: int, name: str):
    if len(args) not in (1, 2):
        raise BiboRuntimeError(
            f"'{name}' expects 1 or 2 arguments, but got {len(args)}.", line, col
        )
    value = args[0]
    pretty = False
    if len(args) == 2:
        if not isinstance(args[1], bool):
            raise BiboRuntimeError(
                f"json.stringify's pretty argument must be true or false, but got {type_label(args[1])}.",
                line,
                col,
            )
        pretty = args[1]

    def reject(item):
        if isinstance(item, BiboSet):
            raise BiboRuntimeError("JSON cannot store a set. Convert it to a list first.", line, col)
        raise BiboRuntimeError(f"JSON cannot store {type_label(item)}.", line, col)

    try:
        if pretty:
            return _json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2, default=reject)
        return _json.dumps(value, ensure_ascii=False, allow_nan=False, default=reject)
    except BiboRuntimeError:
        raise
    except (TypeError, ValueError, RecursionError) as error:
        message = str(error) or "invalid value"
        raise BiboRuntimeError(f"json.stringify cannot convert this value to JSON: {message}.", line, col) from None
