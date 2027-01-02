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
    try:
        return float(value)
    except OverflowError:
        raise BiboRuntimeError(f"'{name}' number is out of range.", line, col) from None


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


def builtin_idiv(engine, args, line, col, name):
    _check_argc("math.idiv", args, line, col, 2)
    a, b = args
    if not is_number(a) or not is_number(b) or b == 0:
        raise BiboRuntimeError("math.idiv needs numbers and a non-zero divisor.", line, col)
    if isinstance(a, int) and isinstance(b, int):
        return a // b
    try:
        # Keep the existing decimal division semantics, e.g. 1 / 0.1.
        return _math.floor(a / b)
    except (ValueError, OverflowError):
        raise BiboRuntimeError("math.idiv result is out of range.", line, col) from None


def builtin_hypot(engine, args, line, col, name):
    _check_argc("math.hypot", args, line, col, 2)
    return _math.hypot(*(_number(x, "math.hypot", line, col) for x in args))


def builtin_is_close(engine, args, line, col, name):
    _check_argc("math.is_close", args, line, col, 4)
    a, b, rel, absolute = (_number(x, "math.is_close", line, col) for x in args)
    if not (0 <= rel < _math.inf and 0 <= absolute < _math.inf):
        raise BiboRuntimeError("math.is_close needs finite non-negative tolerances.", line, col)
    return _math.isclose(a, b, rel_tol=rel, abs_tol=absolute)
