"""Python interoperability behind Bibo's ``py`` standard library module.

The user-facing API lives in ``bibo/lib/py.bibo``: ``py.load``, ``py.available``,
``py.attr``, ``py.set_attr``, ``py.call``, ``py.invoke``, ``py.item``,
``py.set_item``, ``py.callback``, ``py.release`` and ``py.describe``.

Modules, classes, instances and callables that cannot be represented directly
as Bibo values are kept in a process-wide, thread-safe handle registry and
represented in Bibo as ``{"__py_handle__": id}`` maps. ``py`` code has the full
permissions of the running Python process and is meant for trusted programs.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
import threading
import types
from typing import Any

from .errors import BiboRuntimeError
from .runtime import (
    BiboSet,
    _FUNCTION_CLASSES,
    _check_argc,
    is_number,
    type_label,
)

_HANDLE_KEY = "__py_handle__"
_MAX_CONVERSION_DEPTH = 100

_registry_lock = threading.RLock()
_handles: "dict[int, Any]" = {}
_next_handle = 0
_site_lock = threading.Lock()
_site_ready = False


def _ensure_site_packages() -> None:
    """Make installed packages visible when Bibo runs with ``python -S``.

    ``bibo.cmd`` and the launcher use ``python -S`` to skip site startup for
    fast ordinary programs. Programs that explicitly import ``py`` want the
    installed Python ecosystem, so site-packages are enabled lazily here.
    """
    global _site_ready
    if _site_ready:
        return
    with _site_lock:
        if _site_ready:
            return
        if "site" not in sys.modules:
            try:
                import site

                site.main()
            except Exception:  # pragma: no cover - a broken site.py must not break py
                pass
        _site_ready = True


# ---------------------------------------------------------------------------
# Argument and handle helpers
# ---------------------------------------------------------------------------

def _need_string(value: Any, what: str, line: int, col: int, name: str) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as text, but got {type_label(value)}.", line, col
        )
    return value


def _need_list(value: Any, what: str, line: int, col: int, name: str) -> list:
    if not isinstance(value, list):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as a list, but got {type_label(value)}.", line, col
        )
    return value


def _need_kwargs(value: Any, line: int, col: int, name: str) -> dict:
    if not isinstance(value, dict):
        raise BiboRuntimeError(
            f"'{name}' needs keyword arguments as a map, but got {type_label(value)}.", line, col
        )
    for key in value:
        if not isinstance(key, str):
            raise BiboRuntimeError(
                f"'{name}' needs keyword argument names as text, but got {type_label(key)}.",
                line,
                col,
            )
    return value


def _register(obj: Any) -> dict:
    global _next_handle
    with _registry_lock:
        _next_handle += 1
        handle_id = _next_handle
        _handles[handle_id] = obj
    return {_HANDLE_KEY: handle_id}


def _is_handle(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    )


def _require_handle(value: Any, line: int, col: int, name: str) -> Any:
    if not _is_handle(value):
        raise BiboRuntimeError(
            f"'{name}' needs a Python object handle, but got {type_label(value)}. "
            "Create one with py.load, py.attr or py.callback.",
            line,
            col,
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        if handle_id not in _handles:
            raise BiboRuntimeError(
                f"'{name}' received a Python handle that was already released or is not valid.",
                line,
                col,
            )
        return _handles[handle_id]


def _operation_error(operation: str, error: BaseException, line: int, col: int) -> BiboRuntimeError:
    detail = str(error)
    suffix = f": {detail}" if detail else ""
    return BiboRuntimeError(f"{operation} failed: {type(error).__name__}{suffix}", line, col)


def _describe_object(obj: Any) -> str:
    if isinstance(obj, types.ModuleType):
        return f"module '{obj.__name__}'"
    if isinstance(obj, type):
        return f"class '{obj.__module__}.{obj.__qualname__}'"
    return f"'{type(obj).__module__}.{type(obj).__qualname__}'"


def _call_bibo_function(engine: Any, function_value: Any, args: list, line: int, col: int) -> Any:
    from .runtime import Function, call_value

    if isinstance(function_value, Function):
        return engine.call_function(function_value, args, line, col)
    return call_value(
        engine,
        function_value,
        tuple(args),
        getattr(function_value, "name", None),
        line,
        col,
    )


# ---------------------------------------------------------------------------
# Value conversion
# ---------------------------------------------------------------------------

def _wrap_bibo_callable(engine: Any, function_value: Any):
    """Return a Python callable that calls a Bibo function with converted values."""

    def wrapper(*args, **kwargs):
        if kwargs:
            raise TypeError("Bibo callbacks do not accept keyword arguments.")
        bibo_args = [
            _from_python(value, 0, 0, "py callback") for value in args
        ]
        result = _call_bibo_function(engine, function_value, bibo_args, 0, 0)
        return _to_python(engine, result, 0, 0, "py callback")

    wrapper.__name__ = getattr(function_value, "name", "bibo_callback")
    wrapper.__doc__ = "Bibo function exposed to Python by the py module."
    return wrapper


def _to_python(engine: Any, value: Any, line: int, col: int, name: str, active: "set[int] | None" = None) -> Any:
    """Convert a Bibo value into a Python value for a Python API call."""
    if value is None or isinstance(value, (bool, str)) or is_number(value):
        return value
    if isinstance(value, BiboSet):
        return {
            _to_python(engine, item, line, col, name, active)
            for item in value
        }
    if isinstance(value, list):
        if active is None:
            active = set()
        if id(value) in active:
            raise BiboRuntimeError(
                f"'{name}' cannot pass a list that contains itself to Python.", line, col
            )
        active.add(id(value))
        try:
            return [_to_python(engine, item, line, col, name, active) for item in value]
        finally:
            active.discard(id(value))
    if isinstance(value, dict):
        if _is_handle(value):
            return _require_handle(value, line, col, name)
        if active is None:
            active = set()
        if id(value) in active:
            raise BiboRuntimeError(
                f"'{name}' cannot pass a map that contains itself to Python.", line, col
            )
        active.add(id(value))
        try:
            return {
                key: _to_python(engine, item, line, col, name, active)
                for key, item in value.items()
            }
        finally:
            active.discard(id(value))
    if isinstance(value, _FUNCTION_CLASSES):
        return _wrap_bibo_callable(engine, value)
    raise BiboRuntimeError(
        f"'{name}' cannot convert {type_label(value)} to a Python value.", line, col
    )


def _from_python(
    value: Any,
    line: int,
    col: int,
    name: str,
    active: "set[int] | None" = None,
    depth: int = 0,
) -> Any:
    """Convert a Python result into a Bibo value; opaque objects become handles."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return int(value) if type(value) is not int else value
    if isinstance(value, float):
        return float(value) if type(value) is not float else value
    if isinstance(value, (bytes, bytearray, memoryview)):
        return list(bytes(value))
    if isinstance(value, (list, tuple)):
        if depth >= _MAX_CONVERSION_DEPTH:
            return _register(value)
        if active is None:
            active = set()
        if id(value) in active:
            return _register(value)
        active.add(id(value))
        try:
            return [
                _from_python(item, line, col, name, active, depth + 1)
                for item in value
            ]
        finally:
            active.discard(id(value))
    if isinstance(value, (set, frozenset)):
        converted = BiboSet()
        try:
            for item in value:
                converted.add(_from_python(item, line, col, name, active, depth + 1), line, col)
        except BiboRuntimeError:
            return _register(value)
        return converted
    if isinstance(value, dict):
        if depth >= _MAX_CONVERSION_DEPTH or not all(isinstance(key, str) for key in value):
            return _register(value)
        if active is None:
            active = set()
        if id(value) in active:
            return _register(value)
        active.add(id(value))
        try:
            return {
                key: _from_python(item, line, col, name, active, depth + 1)
                for key, item in value.items()
            }
        finally:
            active.discard(id(value))
    return _register(value)


# ---------------------------------------------------------------------------
# Builtins called by bibo/lib/py.bibo
# ---------------------------------------------------------------------------

_PUBLIC_NAMES = {
    "_py_import": "py.load",
    "_py_available": "py.available",
    "_py_attr": "py.attr",
    "_py_set_attr": "py.set_attr",
    "_py_call": "py.call",
    "_py_invoke": "py.invoke",
    "_py_item": "py.item",
    "_py_set_item": "py.set_item",
    "_py_callback": "py.callback",
    "_py_release": "py.release",
    "_py_describe": "py.describe",
    "_py_bytes": "py.bytes",
    "_py_tuple": "py.tuple",
}


def _public(name: str) -> str:
    return _PUBLIC_NAMES.get(name, name)


def builtin_import(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    module_name = _need_string(args[0], "a module name", line, col, name).strip()
    if not module_name:
        raise BiboRuntimeError("py.load needs a non-empty Python module name.", line, col)
    if module_name.startswith("."):
        raise BiboRuntimeError(
            "py.load needs an absolute module name such as 'tkinter' or 'numpy.linalg'.",
            line,
            col,
        )
    _ensure_site_packages()
    try:
        module = importlib.import_module(module_name)
    except ImportError as error:
        detail = str(error) or f"No module named '{module_name}'"
        raise BiboRuntimeError(
            f"py.load could not import '{module_name}': {detail}. "
            "Install the optional package or check the name.",
            line,
            col,
        ) from None
    except Exception as error:  # noqa: BLE001 - surface any import failure as a Bibo error
        raise _operation_error(f"py.load('{module_name}')", error, line, col) from None
    return _register(module)


def builtin_available(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    module_name = _need_string(args[0], "a module name", line, col, name).strip()
    if not module_name or module_name.startswith("."):
        return False
    _ensure_site_packages()
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


def builtin_attr(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    target = _require_handle(args[0], line, col, name)
    attribute = _need_string(args[1], "an attribute name", line, col, name)
    try:
        value = getattr(target, attribute)
    except AttributeError:
        raise BiboRuntimeError(
            f"py.attr: {_describe_object(target)} has no attribute '{attribute}'.", line, col
        ) from None
    except Exception as error:  # noqa: BLE001
        raise _operation_error(f"py.attr('{attribute}')", error, line, col) from None
    return _from_python(value, line, col, name)


def builtin_set_attr(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    target = _require_handle(args[0], line, col, name)
    attribute = _need_string(args[1], "an attribute name", line, col, name)
    value = _to_python(engine, args[2], line, col, name)
    try:
        setattr(target, attribute, value)
    except Exception as error:  # noqa: BLE001
        raise _operation_error(f"py.set_attr('{attribute}')", error, line, col) from None
    return None


def builtin_call(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 4)
    target = _require_handle(args[0], line, col, name)
    method_name = _need_string(args[1], "a method or function name", line, col, name)
    call_args = _need_list(args[2], "positional arguments", line, col, name)
    call_kwargs = _need_kwargs(args[3], line, col, name)
    try:
        method = getattr(target, method_name)
    except AttributeError:
        raise BiboRuntimeError(
            f"py.call: {_describe_object(target)} has no attribute '{method_name}'.", line, col
        ) from None
    except Exception as error:  # noqa: BLE001
        raise _operation_error(f"py.call('{method_name}')", error, line, col) from None
    if not callable(method):
        raise BiboRuntimeError(
            f"py.call: attribute '{method_name}' of {_describe_object(target)} is not callable.",
            line,
            col,
        )
    python_args = [_to_python(engine, value, line, col, name) for value in call_args]
    python_kwargs = {
        key: _to_python(engine, value, line, col, name) for key, value in call_kwargs.items()
    }
    try:
        result = method(*python_args, **python_kwargs)
    except Exception as error:  # noqa: BLE001
        raise _operation_error(f"py.call('{method_name}')", error, line, col) from None
    return _from_python(result, line, col, name)


def builtin_invoke(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    call_args = _need_list(args[1], "positional arguments", line, col, name)
    call_kwargs = _need_kwargs(args[2], line, col, name)
    try:
        target = _to_python(engine, args[0], line, col, name)
    except BiboRuntimeError:
        raise
    if not callable(target):
        raise BiboRuntimeError(
            f"py.invoke needs a callable value, but got {type_label(args[0])}.", line, col
        )
    python_args = [_to_python(engine, value, line, col, name) for value in call_args]
    python_kwargs = {
        key: _to_python(engine, value, line, col, name) for key, value in call_kwargs.items()
    }
    try:
        result = target(*python_args, **python_kwargs)
    except Exception as error:  # noqa: BLE001
        raise _operation_error("py.invoke", error, line, col) from None
    return _from_python(result, line, col, name)


def builtin_item(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    target = _require_handle(args[0], line, col, name)
    key = _to_python(engine, args[1], line, col, name)
    try:
        value = target[key]
    except Exception as error:  # noqa: BLE001
        raise _operation_error("py.item", error, line, col) from None
    return _from_python(value, line, col, name)


def builtin_set_item(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    target = _require_handle(args[0], line, col, name)
    key = _to_python(engine, args[1], line, col, name)
    value = _to_python(engine, args[2], line, col, name)
    try:
        target[key] = value
    except Exception as error:  # noqa: BLE001
        raise _operation_error("py.set_item", error, line, col) from None
    return None


def builtin_callback(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    function_value = args[0]
    if not isinstance(function_value, _FUNCTION_CLASSES):
        raise BiboRuntimeError(
            f"py.callback needs a Bibo function, but got {type_label(function_value)}.", line, col
        )
    return _register(_wrap_bibo_callable(engine, function_value))


def builtin_release(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    _require_handle(args[0], line, col, name)
    handle_id = args[0][_HANDLE_KEY]
    with _registry_lock:
        _handles.pop(handle_id, None)
    return None


def builtin_describe(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    target = _require_handle(args[0], line, col, name)
    return _describe_object(target)


def builtin_bytes(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    items = _need_list(args[0], "a list of byte values from 0 to 255", line, col, name)
    values = bytearray()
    for item in items:
        if type(item) is not int or not (0 <= item <= 255):
            raise BiboRuntimeError(
                "py.bytes needs whole numbers from 0 to 255, but got "
                f"{type_label(item)}.",
                line,
                col,
            )
        values.append(item)
    return _register(bytes(values))


def builtin_tuple(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    items = _need_list(args[0], "a list of values", line, col, name)
    return _register(tuple(_to_python(engine, item, line, col, name) for item in items))
