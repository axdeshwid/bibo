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
from .runtime import BuiltinFunction, _FUNCTION_CLASSES, _check_argc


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
    except (sqlite3.Error, OverflowError) as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    return None


def builtin_execute_many(engine, args, line: int, col: int, name: str):
    """Run one parameterized DML statement for every row, including inside begin()."""
    _check_argc(name, args, line, col, 3)
    db = _database(args[0], line, col)
    sql, rows = args[1:]
    if not isinstance(sql, str):
        raise BiboRuntimeError("sqlite.execute_many needs SQL as a string.", line, col)
    if not isinstance(rows, list) or not all(isinstance(row, list) for row in rows):
        raise BiboRuntimeError("sqlite.execute_many needs a list of parameter lists.", line, col)
    if not rows:
        return 0
    with db.lock:
        conn = db.connection
        try:
            conn.execute("SAVEPOINT bibo_batch")
            try:
                cursor = conn.executemany(sql, rows)
                last_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute("RELEASE bibo_batch")
            except BaseException:
                # INSERT OR ROLLBACK can already have ended the whole transaction.
                if conn.in_transaction:
                    conn.execute("ROLLBACK TO bibo_batch")
                    conn.execute("RELEASE bibo_batch")
                else:
                    db.explicit_transaction = False
                raise
            db.last_id = last_id
            return cursor.rowcount
        except (sqlite3.Error, OverflowError) as error:
            raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None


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
            columns = [description[0] for description in (cursor.description or [])]
            # Small queries stay on the one-page path. Avoid holding every
            # tuple alongside the result maps for large or unbounded queries.
            chunk = 512
            rows = cursor.fetchmany(min(limit, chunk) if limit else chunk)
            result = _row_maps(columns, rows)
            while len(rows) == chunk and (not limit or len(result) < limit):
                rows = cursor.fetchmany(min(limit - len(result), chunk) if limit else chunk)
                result.extend(_row_maps(columns, rows))
            return result
    except (sqlite3.Error, OverflowError) as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None


def _row_maps(columns, rows):
    # Avoid temporary zip and pair objects for narrow result sets. Later
    # duplicate columns still replace earlier ones, including for aliases.
    if len(columns) == 1:
        a = columns[0]
        return [{a: row[0]} for row in rows]
    if len(columns) == 2:
        a, b = columns
        return [{a: x, b: y} for x, y in rows]
    if len(columns) == 3:
        a, b, c = columns
        return [{a: x, b: y, c: z} for x, y, z in rows]
    if len(columns) == 4:
        a, b, c, d = columns
        return [{a: x, b: y, c: z, d: w} for x, y, z, w in rows]
    if columns:
        return [dict(zip(columns, row)) for row in rows]
    return [{} for _row in rows]


def builtin_each_row(engine, args, line: int, col: int, name: str):
    """Stream one bounded page at a time. No database lock spans a callback."""
    _check_argc(name, args, line, col, 5)
    db = _database(args[0], line, col)
    sql, callback, params, batch_size = args[1:]
    if not isinstance(sql, str):
        raise BiboRuntimeError("sqlite.each_row needs SQL as a string.", line, col)
    if not isinstance(callback, _FUNCTION_CLASSES):
        raise BiboRuntimeError("sqlite.each_row needs a callback function.", line, col)
    _params(params, line, col)
    if type(batch_size) is not int or not 1 <= batch_size <= 4096:
        raise BiboRuntimeError("sqlite.each_row needs a batch size from 1 to 4096.", line, col)
    count = 0
    cursor = None
    try:
        with db.lock:
            cursor = db.connection.execute(sql, params)
            columns = [field[0] for field in cursor.description or ()]
        while True:
            with db.lock:
                rows = cursor.fetchmany(batch_size)
            if not rows:
                return count
            for row in _row_maps(columns, rows):
                count += 1
                if isinstance(callback, BuiltinFunction):
                    result = callback.func(engine, [row], line, col, callback.name)
                else:
                    result = engine.call_function(callback, [row], line, col)
                if result is False:
                    return count
    except (sqlite3.Error, OverflowError) as error:
        raise BiboRuntimeError(f"sqlite error: {error}.", line, col) from None
    finally:
        if cursor is not None:
            with db.lock:
                try:
                    cursor.close()
                except sqlite3.ProgrammingError:
                    # The callback may have closed the database already.
                    pass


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
