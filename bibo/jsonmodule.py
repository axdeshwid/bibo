"""Python helpers behind Bibo's ``json`` standard library module.

The user-facing API lives in ``bibo/lib/json.bibo``: ``json.parse``,
``json.stringify`` and ``json.pretty``. This module wraps Python's ``json``
with Bibo-friendly errors and rejects values that JSON cannot store.
"""

from __future__ import annotations

import json as _json

from .errors import BiboRuntimeError
from .runtime import BiboSet, _check_argc, type_label


def _need_text(source, line: int, col: int) -> str:
    if not isinstance(source, str):
        raise BiboRuntimeError("json.parse needs JSON text as a string.", line, col)
    return source


def builtin_parse(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    source = _need_text(args[0], line, col)
    try:
        return _json.loads(source)
    except _json.JSONDecodeError as error:
        raise BiboRuntimeError(
            f"json.parse could not read JSON at line {error.lineno}, column {error.colno}: {error.msg}.",
            line,
            col,
        ) from None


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
