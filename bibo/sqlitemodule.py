"""SQLite helpers behind Bibo's `sqlite` standard library module.

Uses Python's built-in sqlite3 module and is imported lazily. Database
handles are small wrapper objects; queries return lists of maps keyed by
column name.
"""

from __future__ import annotations

import sqlite3

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_value


class Database:
    __slots__ = ("connection", "last_id")

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.last_id = 0


def _database(value, line: int, col: int) -> Database:
    if not isinstance(value, Database):
        raise BiboRuntimeError("sqlite functions need a database created by sqlite.open.", line, col)
    return value


def _params(value, line: int, col: int) -> list:
    if not isinstance(value, list):
        raise BiboRuntimeError("sqlite query parameters must be a list.", line, col)
    return value


def builtin_open(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    path = args[0]
    if not isinstance(path, str):
        raise BiboRuntimeError("sqlite.open needs a file path as a string.", line, col)
    try:
        connection = sqlite3.connect(path, check_same_thread=False)
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite.open could not open '{path}': {error}.", line, col) from None
    return Database(connection)


def builtin_execute(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    database = _database(args[0], line, col)
    sql = args[1]
    if not isinstance(sql, str):
        raise BiboRuntimeError("sqlite.execute needs SQL as a string.", line, col)
    params = _params(args[2], line, col)
    try:
        cursor = database.connection.execute(sql, params)
        database.connection.commit()
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    database.last_id = cursor.lastrowid or 0
    return None


def builtin_query(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    database = _database(args[0], line, col)
    sql = args[1]
    if not isinstance(sql, str):
        raise BiboRuntimeError("sqlite.query needs SQL as a string.", line, col)
    params = _params(args[2], line, col)
    try:
        cursor = database.connection.execute(sql, params)
        rows = cursor.fetchall()
        columns = [description[0] for description in (cursor.description or [])]
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    result = []
    for row in rows:
        item = {}
        for column, value in zip(columns, row):
            if isinstance(value, (bytes, bytearray)):
                value = bytes(value).decode("utf-8", errors="replace")
            elif isinstance(value, bool):
                value = int(value)
            item[column] = value
        result.append(item)
    return result


def builtin_last_id(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    return _database(args[0], line, col).last_id


def builtin_close(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    try:
        database.connection.close()
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite.close failed: {error}.", line, col) from None
    return None
