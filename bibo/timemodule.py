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
    _time.sleep(float(value))
    return None
