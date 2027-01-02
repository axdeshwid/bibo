"""Python helpers behind Bibo's ``time`` standard library module.

The user-facing API lives in ``bibo/lib/time.bibo``: ``time.timestamp``,
``time.today``, ``time.now``, ``time.clock`` and ``time.sleep``.
"""

from __future__ import annotations

import datetime
import time as _time

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_number, is_number, type_label


def builtin_timestamp(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    return _time.time()


def builtin_today(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    return datetime.date.today().isoformat()


def builtin_now(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    current = datetime.datetime.now()
    return {
        "date": current.date().isoformat(),
        "time": current.strftime("%H:%M:%S"),
        "year": current.year,
        "month": current.month,
        "day": current.day,
        "hour": current.hour,
        "minute": current.minute,
        "second": current.second,
    }


def builtin_clock(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    return _time.perf_counter()


def builtin_sleep(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if not is_number(value):
        raise BiboRuntimeError(
            f"'time.sleep' needs a number of seconds, but got {type_label(value)}.", line, col
        )
    if value < 0:
        raise BiboRuntimeError(
            f"'time.sleep' cannot wait a negative time: {format_number(value)}.", line, col
        )
    try:
        _time.sleep(float(value))
    except (OverflowError, ValueError):
        raise BiboRuntimeError("time.sleep duration is out of range.", line, col) from None
    return None


def builtin_utc_iso(engine, args, line, col, name):
    _check_argc("time.utc_iso", args, line, col, 1)
    value = _time.time() if args[0] is None else args[0]
    if not is_number(value):
        raise BiboRuntimeError("time.utc_iso needs Unix seconds.", line, col)
    try:
        date = datetime.datetime.fromtimestamp(value, datetime.timezone.utc)
        return date.isoformat().removesuffix("+00:00") + "Z"
    except (OverflowError, OSError, ValueError):
        raise BiboRuntimeError("time.utc_iso timestamp is out of range.", line, col) from None


def builtin_parse_iso(engine, args, line, col, name):
    import re
    _check_argc("time.parse_iso", args, line, col, 1)
    value = args[0]
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
    if isinstance(value, str) and re.fullmatch(pattern, value):
        try:
            # Python 3.10 accepts fractions of exactly three or six digits.
            source = value.replace("Z", "+00:00")
            if "." in source:
                source = source[:20] + source[20:-6].ljust(6, "0") + source[-6:]
            return datetime.datetime.fromisoformat(source).timestamp()
        except (ValueError, OverflowError, OSError):
            pass
    raise BiboRuntimeError("time.parse_iso needs an ISO timestamp with Z or an offset.", line, col)
