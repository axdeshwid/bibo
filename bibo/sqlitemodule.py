"""SQLite helpers behind Bibo's `sqlite` standard library module.

Uses Python's built-in sqlite3 module and is imported lazily. Database
handles are small wrapper objects; queries return lists of maps keyed by
column name. Each handle has a lock so one connection can be shared safely
inside a process, and explicit begin/commit/rollback calls turn off the
automatic commit after each execute.
"""

from __future__ import annotations

import sqlite3
import threading

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_value


class Database:
    __slots__ = ("connection", "last_id", "lock", "explicit_transaction")

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.last_id = 0
        self.lock = threading.RLock()
        self.explicit_transaction = False


def _database(value, line: int, col: int) -> Database:
    if not isinstance(value, Database):
        raise BiboRuntimeError("sqlite functions need a database created by sqlite.open.", line, col)
    return value


def _params(value, line: int, col: int) -> list:
    if not isinstance(value, list):
        raise BiboRuntimeError("sqlite query parameters must be a list.", line, col)
    return value


def builtin_open(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    path = args[0]
    timeout = args[1]
    if not isinstance(path, str):
        raise BiboRuntimeError("sqlite.open needs a file path as a string.", line, col)
    if (
        not isinstance(timeout, (int, float))
        or isinstance(timeout, bool)
        or not (0 <= timeout <= 120)
    ):
        raise BiboRuntimeError("sqlite.open needs a timeout in seconds between 0 and 120.", line, col)
    try:
        connection = sqlite3.connect(path, timeout=float(timeout), check_same_thread=False)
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
        with database.lock:
            cursor = database.connection.execute(sql, params)
            if not database.explicit_transaction:
                database.connection.commit()
            database.last_id = cursor.lastrowid or 0
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_query(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 4)
    database = _database(args[0], line, col)
    sql = args[1]
    if not isinstance(sql, str):
        raise BiboRuntimeError("sqlite.query needs SQL as a string.", line, col)
    params = _params(args[2], line, col)
    limit = args[3]
    if type(limit) is not int or limit < 0:
        raise BiboRuntimeError("sqlite.query needs limit as a whole number (0 for all rows).", line, col)
    try:
        with database.lock:
            cursor = database.connection.execute(sql, params)
            rows = cursor.fetchmany(limit) if limit > 0 else cursor.fetchall()
            columns = [description[0] for description in (cursor.description or [])]
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    result = []
    for row in rows:
        item = {}
        for column, value in zip(columns, row):
            if isinstance(value, bool):
                value = int(value)
            item[column] = value
        result.append(item)
    return result


def _transaction_state(database: Database, expected: bool, line: int, col: int, message: str) -> None:
    if database.explicit_transaction != expected:
        raise BiboRuntimeError(message, line, col)


def builtin_begin(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    with database.lock:
        _transaction_state(database, False, line, col, "A transaction is already open on this database.")
        try:
            database.connection.execute("BEGIN IMMEDIATE")
            database.explicit_transaction = True
        except sqlite3.Error as error:
            raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_commit(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    with database.lock:
        _transaction_state(database, True, line, col, "No transaction is open on this database.")
        try:
            database.connection.commit()
            database.explicit_transaction = False
        except sqlite3.Error as error:
            raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_rollback(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    with database.lock:
        _transaction_state(database, True, line, col, "No transaction is open on this database.")
        try:
            database.connection.rollback()
            database.explicit_transaction = False
        except sqlite3.Error as error:
            raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_busy_timeout(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    database = _database(args[0], line, col)
    milliseconds = args[1]
    if type(milliseconds) is not int or not (0 <= milliseconds <= 600000):
        raise BiboRuntimeError(
            "sqlite.busy_timeout needs a whole number of milliseconds between 0 and 600000.", line, col
        )
    try:
        with database.lock:
            database.connection.execute(f"PRAGMA busy_timeout = {milliseconds}")
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_last_id(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    with database.lock:
        return database.last_id


def builtin_close(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    database = _database(args[0], line, col)
    try:
        with database.lock:
            database.connection.close()
            database.explicit_transaction = False
    except sqlite3.Error as error:
        raise BiboRuntimeError(f"sqlite.close failed: {error}.", line, col) from None
    return None
