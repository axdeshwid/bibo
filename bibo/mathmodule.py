"""Python helpers behind Bibo's trigonometric math functions.

The user-facing API lives in ``bibo/lib/math.bibo``: ``sin``, ``cos``, ``tan``,
``asin``, ``acos``, ``atan``, ``atan2``, ``degrees`` and ``radians``.
"""

from __future__ import annotations

import math as _math

from .errors import BiboRuntimeError
from .runtime import _check_argc, is_number, type_label

_NAMES = {
    "_math_sin": "math.sin",
    "_math_cos": "math.cos",
    "_math_tan": "math.tan",
    "_math_asin": "math.asin",
    "_math_acos": "math.acos",
    "_math_atan": "math.atan",
    "_math_atan2": "math.atan2",
    "_math_degrees": "math.degrees",
    "_math_radians": "math.radians",
}


def _number(value, name: str, line: int, col: int) -> float:
    if not is_number(value):
        raise BiboRuntimeError(
            f"'{name}' needs a number, but got {type_label(value)}.", line, col
        )
    return float(value)


def _unary(function, name: str, args, line: int, col: int):
    public = _NAMES.get(name, name)
    _check_argc(public, args, line, col, 1)
    value = _number(args[0], public, line, col)
    try:
        return function(value)
    except ValueError as error:
        raise BiboRuntimeError(f"'{public}' failed: {error}.", line, col) from None


def builtin_sin(engine, args, line: int, col: int, name: str):
    return _unary(_math.sin, name, args, line, col)


def builtin_cos(engine, args, line: int, col: int, name: str):
    return _unary(_math.cos, name, args, line, col)


def builtin_tan(engine, args, line: int, col: int, name: str):
    return _unary(_math.tan, name, args, line, col)


def builtin_asin(engine, args, line: int, col: int, name: str):
    return _unary(_math.asin, name, args, line, col)


def builtin_acos(engine, args, line: int, col: int, name: str):
    return _unary(_math.acos, name, args, line, col)


def builtin_atan(engine, args, line: int, col: int, name: str):
    return _unary(_math.atan, name, args, line, col)


def builtin_degrees(engine, args, line: int, col: int, name: str):
    return _unary(_math.degrees, name, args, line, col)


def builtin_radians(engine, args, line: int, col: int, name: str):
    return _unary(_math.radians, name, args, line, col)


def builtin_atan2(engine, args, line: int, col: int, name: str):
    public = _NAMES.get(name, name)
    _check_argc(public, args, line, col, 2)
    y = _number(args[0], public, line, col)
    x = _number(args[1], public, line, col)
    return _math.atan2(y, x)
