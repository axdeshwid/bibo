"""Native C ABI access behind Bibo's ``native`` standard library module.

The user-facing API lives in ``bibo/lib/native.bibo``: ``load``, ``function``,
``call``, ``struct``, ``pointer``, ``array``, ``new``, ``get``, ``set``,
``item``, ``set_item``, ``address``, ``buffer``, ``bytes``, ``write``,
``read_value``, ``write_value``, ``callback``, ``errno``, ``set_errno`` and
``release``.

The module wraps ``ctypes`` from the Python standard library. Native calls run
with full process permissions; a bad address or signature can crash the
interpreter, so declarations must match the C library being called.
"""

from __future__ import annotations

import ctypes
import re
import threading
from typing import Any

from .errors import BiboRuntimeError
from .runtime import (
    _FUNCTION_CLASSES,
    _check_argc,
    is_number,
    type_label,
)

_HANDLE_KEY = "__native_handle__"
_MAX_ARRAY_COUNT = 1_000_000
_FIELD_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_PRIMITIVES: "dict[str, Any]" = {
    "void": None,
    "none": None,
    "int": ctypes.c_int,
    "int32": ctypes.c_int,
    "uint": ctypes.c_uint,
    "uint32": ctypes.c_uint,
    "short": ctypes.c_short,
    "int16": ctypes.c_short,
    "ushort": ctypes.c_ushort,
    "uint16": ctypes.c_ushort,
    "long": ctypes.c_long,
    "ulong": ctypes.c_ulong,
    "longlong": ctypes.c_longlong,
    "int64": ctypes.c_longlong,
    "ulonglong": ctypes.c_ulonglong,
    "uint64": ctypes.c_ulonglong,
    "int8": ctypes.c_int8,
    "schar": ctypes.c_byte,
    "uint8": ctypes.c_uint8,
    "byte": ctypes.c_ubyte,
    "uchar": ctypes.c_ubyte,
    "char": ctypes.c_char,
    "float": ctypes.c_float,
    "double": ctypes.c_double,
    "bool": ctypes.c_bool,
    "size_t": ctypes.c_size_t,
    "ssize_t": ctypes.c_ssize_t,
    "string": ctypes.c_char_p,
    "cstring": ctypes.c_char_p,
    "pointer": ctypes.c_void_p,
    "voidp": ctypes.c_void_p,
}

_INT_TYPES = {
    ctypes.c_int,
    ctypes.c_uint,
    ctypes.c_short,
    ctypes.c_ushort,
    ctypes.c_long,
    ctypes.c_ulong,
    ctypes.c_longlong,
    ctypes.c_ulonglong,
    ctypes.c_int8,
    ctypes.c_uint8,
    ctypes.c_byte,
    ctypes.c_ubyte,
    ctypes.c_size_t,
    ctypes.c_ssize_t,
}
_FLOAT_TYPES = {ctypes.c_float, ctypes.c_double}

_PUBLIC_NAMES = {
    "_native_load": "native.load",
    "_native_function": "native.function",
    "_native_call": "native.call",
    "_native_struct": "native.struct",
    "_native_pointer": "native.pointer",
    "_native_array": "native.array",
    "_native_new": "native.new",
    "_native_get": "native.get",
    "_native_set": "native.set",
    "_native_item": "native.item",
    "_native_set_item": "native.set_item",
    "_native_address": "native.address",
    "_native_buffer": "native.buffer",
    "_native_bytes": "native.bytes",
    "_native_write": "native.write",
    "_native_read_value": "native.read_value",
    "_native_write_value": "native.write_value",
    "_native_callback": "native.callback",
    "_native_errno": "native.errno",
    "_native_set_errno": "native.set_errno",
    "_native_release": "native.release",
}

_registry_lock = threading.RLock()
_handles: "dict[int, _Entry]" = {}
_next_handle = 0


class _Entry:
    __slots__ = ("kind", "obj")

    def __init__(self, kind: str, obj: Any) -> None:
        self.kind = kind
        self.obj = obj


def _public(name: str) -> str:
    return _PUBLIC_NAMES.get(name, name)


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


def _need_int(value: Any, what: str, line: int, col: int, name: str) -> int:
    if type(value) is not int:
        raise BiboRuntimeError(
            f"'{name}' needs {what} as a whole number, but got {type_label(value)}.", line, col
        )
    return value


def _register(kind: str, obj: Any) -> dict:
    global _next_handle
    with _registry_lock:
        _next_handle += 1
        handle_id = _next_handle
        _handles[handle_id] = _Entry(kind, obj)
    return {_HANDLE_KEY: handle_id}


def _is_handle(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    )


def _lookup(value: Any, name: str, line: int, col: int, kinds: "tuple[str, ...] | None" = None) -> _Entry:
    if not _is_handle(value):
        raise BiboRuntimeError(
            f"'{name}' needs a native handle, but got {type_label(value)}.", line, col
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        entry = _handles.get(handle_id)
    if entry is None:
        raise BiboRuntimeError(
            f"'{name}' received a native handle that was already released or is not valid.",
            line,
            col,
        )
    if kinds is not None and entry.kind not in kinds:
        expected = " or ".join(kinds)
        raise BiboRuntimeError(
            f"'{name}' needs a {expected} handle, but got a {entry.kind} handle.", line, col
        )
    return entry


def _is_pointer_type(ctype: Any) -> bool:
    pointer_base = getattr(ctypes, "_Pointer", None)
    return isinstance(ctype, type) and pointer_base is not None and issubclass(ctype, pointer_base)


def _is_struct_type(ctype: Any) -> bool:
    return isinstance(ctype, type) and issubclass(ctype, ctypes.Structure)


def _is_array_type(ctype: Any) -> bool:
    return isinstance(ctype, type) and issubclass(ctype, ctypes.Array)


def _resolve_type(spec: Any, operation: str, line: int, col: int, allow_void: bool) -> Any:
    if isinstance(spec, str):
        if spec not in _PRIMITIVES:
            names = ", ".join(sorted(name for name in _PRIMITIVES if name != "none"))
            raise BiboRuntimeError(
                f"{operation}: unknown type '{spec}'. Supported types: {names}, or a struct, pointer or array handle.",
                line,
                col,
            )
        ctype = _PRIMITIVES[spec]
        if ctype is None and not allow_void:
            raise BiboRuntimeError(
                f"{operation} needs a concrete type for arguments and fields, not '{spec}'.",
                line,
                col,
            )
        return ctype
    if _is_handle(spec):
        entry = _lookup(spec, operation, line, col)
        if entry.kind in ("struct_type", "pointer_type", "array_type"):
            return entry.obj
        raise BiboRuntimeError(
            f"{operation} needs a type handle from native.struct, native.pointer or native.array.",
            line,
            col,
        )
    raise BiboRuntimeError(
        f"{operation} needs a type name or a type handle, but got {type_label(spec)}.", line, col
    )


def _from_c_value(value: Any, ctype: Any) -> Any:
    if ctype is None:
        return None
    if ctype is ctypes.c_char_p:
        if value is None:
            return None
        if isinstance(value, (bytes, bytearray)):
            return bytes(value).decode("utf-8", errors="replace")
        return str(value)
    if ctype is ctypes.c_void_p:
        return 0 if value is None else int(value)
    if _is_pointer_type(ctype):
        if not value:
            return 0
        return int(ctypes.cast(value, ctypes.c_void_p).value or 0)
    if _is_struct_type(ctype):
        return _register("struct", value) if isinstance(value, ctypes.Structure) else value
    if _is_array_type(ctype):
        return _register("array", value)
    if ctype is ctypes.c_bool:
        return bool(value)
    if ctype is ctypes.c_char:
        if isinstance(value, (bytes, bytearray)):
            return bytes(value).decode("latin-1")
        return value
    if ctype in _FLOAT_TYPES:
        return float(value)
    if ctype in _INT_TYPES:
        return int(value)
    return value


def _address_of_entry(entry: _Entry, operation: str, line: int, col: int) -> int:
    if entry.kind in ("buffer", "struct", "array"):
        return int(ctypes.addressof(entry.obj))
    if entry.kind == "callback":
        return int(ctypes.cast(entry.obj, ctypes.c_void_p).value or 0)
    if entry.kind == "function":
        return int(ctypes.cast(entry.obj["fn"], ctypes.c_void_p).value or 0)
    if entry.kind == "library":
        return int(entry.obj._handle)
    raise BiboRuntimeError(
        f"{operation} needs a buffer, struct, array, callback or function handle to compute an address.",
        line,
        col,
    )


def _to_c_arg(value: Any, ctype: Any, operation: str, line: int, col: int) -> Any:
    if ctype is ctypes.c_char_p:
        if value is None:
            return None
        if isinstance(value, str):
            if "\x00" in value:
                raise BiboRuntimeError(
                    f"{operation}: C strings cannot contain null characters.", line, col
                )
            return value.encode("utf-8")
        raise BiboRuntimeError(
            f"{operation} needs text or null for a string argument, but got {type_label(value)}.",
            line,
            col,
        )
    if ctype is ctypes.c_void_p:
        if value is None:
            return None
        if type(value) is int:
            if value < 0:
                raise BiboRuntimeError(
                    f"{operation}: pointer addresses cannot be negative.", line, col
                )
            return ctypes.c_void_p(value)
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            return ctypes.c_void_p(_address_of_entry(entry, operation, line, col))
        raise BiboRuntimeError(
            f"{operation} needs an address, a buffer/struct/array/callback handle or null for a pointer argument.",
            line,
            col,
        )
    if _is_pointer_type(ctype):
        if value is None:
            return None
        if type(value) is int:
            if value < 0:
                raise BiboRuntimeError(
                    f"{operation}: pointer addresses cannot be negative.", line, col
                )
            return ctypes.cast(value, ctype)
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            if entry.kind in ("buffer", "struct", "array", "callback"):
                return ctypes.cast(_address_of_entry(entry, operation, line, col), ctype)
        raise BiboRuntimeError(
            f"{operation} needs an address, a struct/buffer/array handle or null for a pointer argument.",
            line,
            col,
        )
    if _is_struct_type(ctype):
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            if entry.kind == "struct" and isinstance(entry.obj, ctype):
                return entry.obj
        raise BiboRuntimeError(
            f"{operation} needs a struct handle matching this C structure type.", line, col
        )
    if _is_array_type(ctype):
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            if entry.kind in ("array", "buffer") and isinstance(entry.obj, ctype):
                return entry.obj
        raise BiboRuntimeError(
            f"{operation} needs an array handle matching this C array type.", line, col
        )
    if ctype is ctypes.c_bool:
        if not isinstance(value, bool):
            raise BiboRuntimeError(
                f"{operation} needs true or false for a bool argument, but got {type_label(value)}.",
                line,
                col,
            )
        return ctypes.c_bool(value)
    if ctype is ctypes.c_char:
        if isinstance(value, str):
            encoded = value.encode("latin-1", errors="strict") if len(value) == 1 else b""
            if len(encoded) == 1:
                return ctypes.c_char(encoded)
        if type(value) is int and 0 <= value <= 255:
            return ctypes.c_char(bytes([value]))
        raise BiboRuntimeError(
            f"{operation} needs a one-character text or a byte value 0-255 for a char argument.",
            line,
            col,
        )
    if ctype in _FLOAT_TYPES:
        if not is_number(value):
            raise BiboRuntimeError(
                f"{operation} needs a number for a floating point argument, but got {type_label(value)}.",
                line,
                col,
            )
        return ctype(float(value))
    if ctype in _INT_TYPES:
        if type(value) is not int:
            raise BiboRuntimeError(
                f"{operation} needs a whole number for an integer argument, but got {type_label(value)}.",
                line,
                col,
            )
        try:
            return ctype(value)
        except (OverflowError, TypeError, ValueError) as error:
            raise BiboRuntimeError(f"{operation}: {error}", line, col) from None
    raise BiboRuntimeError(f"{operation}: unsupported argument type.", line, col)


def _bytes_from_bibo(value: Any, what: str, line: int, col: int, name: str) -> bytes:
    if isinstance(value, str):
        return value.encode("utf-8")
    if isinstance(value, list):
        data = bytearray()
        for item in value:
            if type(item) is not int or not (0 <= item <= 255):
                raise BiboRuntimeError(
                    f"'{name}' needs {what} as text or a list of byte values from 0 to 255.", line, col
                )
            data.append(item)
        return bytes(data)
    raise BiboRuntimeError(
        f"'{name}' needs {what} as text or a list of byte values from 0 to 255, "
        f"but got {type_label(value)}.",
        line,
        col,
    )


def _call_bibo_function(engine: Any, function_value: Any, args: list, line: int, col: int) -> Any:
    from .runtime import Function, call_value

    if isinstance(function_value, Function):
        return engine.call_function(function_value, args, line, col)
    return call_value(
        engine, function_value, tuple(args), getattr(function_value, "name", None), line, col
    )


def _callback_return(value: Any, ctype: Any, operation: str, line: int, col: int) -> Any:
    if ctype is None:
        return None
    if ctype is ctypes.c_void_p:
        if value is None:
            return None
        if type(value) is int:
            return value
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            return _address_of_entry(entry, operation, line, col)
        raise BiboRuntimeError(f"{operation}: callback must return an address, a handle or null.", line, col)
    if _is_pointer_type(ctype):
        if value is None:
            return None
        if type(value) is int:
            return ctypes.cast(value, ctypes.c_void_p)
        if _is_handle(value):
            entry = _lookup(value, operation, line, col)
            return ctypes.cast(_address_of_entry(entry, operation, line, col), ctypes.c_void_p)
        raise BiboRuntimeError(f"{operation}: callback must return an address, a handle or null.", line, col)
    converted = _to_c_arg(value, ctype, operation, line, col)
    if ctype is ctypes.c_char_p:
        return converted
    if ctype is ctypes.c_bool:
        return bool(value)
    if ctype in _FLOAT_TYPES:
        return float(value)
    if ctype in _INT_TYPES:
        return int(value)
    if ctype is ctypes.c_char:
        return bytes(converted)
    return converted


# ---------------------------------------------------------------------------
# Library and function handles
# ---------------------------------------------------------------------------

def builtin_load(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    path = args[0]
    if path is not None:
        path = _need_string(path, "a library name or path", line, col, name).strip()
        if not path:
            raise BiboRuntimeError("native.load needs a library name, a path or null.", line, col)
    try:
        library = ctypes.CDLL(path, use_errno=True)
    except (OSError, TypeError, ValueError) as error:
        label = path if path is not None else "current process"
        raise BiboRuntimeError(f"native.load could not open '{label}': {error}", line, col) from None
    return _register("library", library)


def builtin_function(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 4)
    library = _lookup(args[0], name, line, col, ("library",)).obj
    symbol = _need_string(args[1], "a function name", line, col, name).strip()
    if not symbol:
        raise BiboRuntimeError("native.function needs a non-empty function name.", line, col)
    restype = _resolve_type(args[2], name, line, col, allow_void=True)
    arg_specs = _need_list(args[3], "argument types", line, col, name)
    argtypes = []
    for spec in arg_specs:
        ctype = _resolve_type(spec, name, line, col, allow_void=False)
        argtypes.append(ctype)
    try:
        function = getattr(library, symbol)
    except AttributeError:
        raise BiboRuntimeError(
            f"native.function: the library has no symbol '{symbol}'.", line, col
        ) from None
    try:
        function.restype = restype
        function.argtypes = argtypes
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"native.function('{symbol}') failed: {error}", line, col) from None
    return _register(
        "function",
        {
            "fn": function,
            "symbol": symbol,
            "restype": restype,
            "argtypes": argtypes,
        },
    )


def builtin_call(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    entry = _lookup(args[0], name, line, col, ("function",))
    info = entry.obj
    call_args = _need_list(args[1], "function arguments", line, col, name)
    argtypes = info["argtypes"]
    if len(call_args) != len(argtypes):
        plural = "" if len(argtypes) == 1 else "s"
        raise BiboRuntimeError(
            f"native.call: '{info['symbol']}' expects {len(argtypes)} argument{plural}, but got {len(call_args)}.",
            line,
            col,
        )
    operation = f"native.call('{info['symbol']}')"
    converted = [
        _to_c_arg(value, ctype, operation, line, col)
        for value, ctype in zip(call_args, argtypes)
    ]
    try:
        result = info["fn"](*converted)
    except (ctypes.ArgumentError, OSError, ValueError, TypeError, OverflowError) as error:
        raise BiboRuntimeError(f"{operation} failed: {type(error).__name__}: {error}", line, col) from None
    return _from_c_value(result, info["restype"])


# ---------------------------------------------------------------------------
# Structs, pointers, arrays and buffers
# ---------------------------------------------------------------------------

def builtin_struct(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    fields = args[0]
    if not isinstance(fields, dict) or not fields:
        raise BiboRuntimeError("native.struct needs a non-empty map of field names to types.", line, col)
    field_list = []
    for field, spec in fields.items():
        if not isinstance(field, str) or not _FIELD_NAME.match(field):
            raise BiboRuntimeError(
                f"native.struct field names must be identifiers, but got {field!r}.", line, col
            )
        field_list.append((field, _resolve_type(spec, name, line, col, allow_void=False)))

    class BiboStruct(ctypes.Structure):
        _fields_ = field_list

    return _register("struct_type", BiboStruct)


def builtin_pointer(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    ctype = _resolve_type(args[0], name, line, col, allow_void=True)
    pointer_type = ctypes.c_void_p if ctype is None else ctypes.POINTER(ctype)
    return _register("pointer_type", pointer_type)


def builtin_array(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    ctype = _resolve_type(args[0], name, line, col, allow_void=False)
    count = _need_int(args[1], "an element count", line, col, name)
    if not (1 <= count <= _MAX_ARRAY_COUNT):
        raise BiboRuntimeError(
            f"native.array needs an element count from 1 to {_MAX_ARRAY_COUNT}.", line, col
        )
    return _register("array_type", ctype * count)


def builtin_new(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    entry = _lookup(args[0], name, line, col, ("struct_type", "array_type"))
    ctype = entry.obj
    try:
        instance = ctype()
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"native.new failed: {error}", line, col) from None
    kind = "struct" if _is_struct_type(ctype) else "array"
    return _register(kind, instance)


def _struct_field(obj: ctypes.Structure, field: str, name: str, line: int, col: int):
    fields = dict(getattr(obj, "_fields_", []))
    if field not in fields:
        available = ", ".join(fields) if fields else "none"
        raise BiboRuntimeError(
            f"'{name}': struct has no field '{field}'. Fields: {available}.", line, col
        )
    return fields[field]


def builtin_get(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    obj = _lookup(args[0], name, line, col, ("struct",)).obj
    field = _need_string(args[1], "a field name", line, col, name)
    ctype = _struct_field(obj, field, name, line, col)
    return _from_c_value(getattr(obj, field), ctype)


def builtin_set(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    obj = _lookup(args[0], name, line, col, ("struct",)).obj
    field = _need_string(args[1], "a field name", line, col, name)
    ctype = _struct_field(obj, field, name, line, col)
    value = args[2]
    try:
        if _is_array_type(ctype):
            items = _need_list(value, "an array field value", line, col, name)
            target = getattr(obj, field)
            if len(items) != len(target):
                raise BiboRuntimeError(
                    f"'{name}' needs {len(target)} items for field '{field}', but got {len(items)}.",
                    line,
                    col,
                )
            for index, item in enumerate(items):
                target[index] = _to_c_arg(item, ctype._type_, name, line, col)
        else:
            setattr(obj, field, _to_c_arg(value, ctype, name, line, col))
    except BiboRuntimeError:
        raise
    except (TypeError, ValueError, OverflowError) as error:
        raise BiboRuntimeError(f"{name} failed for field '{field}': {error}", line, col) from None
    return None


def builtin_item(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    obj = _lookup(args[0], name, line, col, ("array", "buffer")).obj
    index = _need_int(args[1], "an index", line, col, name)
    if not (0 <= index < len(obj)):
        raise BiboRuntimeError(f"{name}: index {index} is outside the array.", line, col)
    return _from_c_value(obj[index], getattr(obj, "_type_", ctypes.c_ubyte))


def builtin_set_item(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    obj = _lookup(args[0], name, line, col, ("array", "buffer")).obj
    index = _need_int(args[1], "an index", line, col, name)
    if not (0 <= index < len(obj)):
        raise BiboRuntimeError(f"{name}: index {index} is outside the array.", line, col)
    ctype = getattr(obj, "_type_", ctypes.c_ubyte)
    try:
        obj[index] = _to_c_arg(args[2], ctype, name, line, col)
    except BiboRuntimeError:
        raise
    except (TypeError, ValueError, OverflowError) as error:
        raise BiboRuntimeError(f"{name} failed: {error}", line, col) from None
    return None


def builtin_address(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    entry = _lookup(args[0], name, line, col)
    return _address_of_entry(entry, name, line, col)


def builtin_buffer(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if type(value) is int:
        if value < 1:
            raise BiboRuntimeError("native.buffer needs a positive byte count.", line, col)
        return _register("buffer", (ctypes.c_ubyte * value)())
    data = _bytes_from_bibo(value, "buffer contents", line, col, name)
    if not data:
        raise BiboRuntimeError("native.buffer needs at least one byte.", line, col)
    return _register("buffer", (ctypes.c_ubyte * len(data)).from_buffer_copy(data))


def _buffer_size(entry: _Entry) -> int:
    return int(ctypes.sizeof(entry.obj))


def builtin_bytes(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    entry = _lookup(args[0], name, line, col, ("buffer", "array"))
    total = _buffer_size(entry)
    length = args[1]
    if length is None:
        length = total
    else:
        length = _need_int(length, "a byte count", line, col, name)
        if not (0 <= length <= total):
            raise BiboRuntimeError(
                f"native.bytes length must be between 0 and {total}.", line, col
            )
    return list(ctypes.string_at(ctypes.addressof(entry.obj), length))


def builtin_write(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    entry = _lookup(args[0], name, line, col, ("buffer", "array", "struct"))
    offset = _need_int(args[1], "a byte offset", line, col, name)
    data = _bytes_from_bibo(args[2], "data", line, col, name)
    total = _buffer_size(entry)
    if offset < 0 or offset + len(data) > total:
        raise BiboRuntimeError(
            f"native.write range {offset}..{offset + len(data)} is outside the {total} byte object.",
            line,
            col,
        )
    if data:
        ctypes.memmove(ctypes.addressof(entry.obj) + offset, data, len(data))
    return len(data)


# ---------------------------------------------------------------------------
# Raw values, callbacks and errno
# ---------------------------------------------------------------------------

def _address_arg(value: Any, name: str, line: int, col: int) -> int:
    address = _need_int(value, "a memory address", line, col, name)
    if address <= 0:
        raise BiboRuntimeError(f"'{name}' needs a positive memory address.", line, col)
    return address


def _read_write_type(spec: Any, name: str, line: int, col: int) -> Any:
    ctype = _resolve_type(spec, name, line, col, allow_void=False)
    if (
        ctype is ctypes.c_char_p
        or _is_pointer_type(ctype)
        or _is_struct_type(ctype)
        or _is_array_type(ctype)
    ):
        raise BiboRuntimeError(
            f"'{name}' supports numeric, bool, char and pointer types for raw memory access.",
            line,
            col,
        )
    return ctype


def builtin_read_value(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 2)
    ctype = _read_write_type(args[0], name, line, col)
    address = _address_arg(args[1], name, line, col)
    try:
        value = ctypes.cast(address, ctypes.POINTER(ctype)).contents.value
    except (ValueError, OSError, ctypes.ArgumentError) as error:
        raise BiboRuntimeError(f"native.read_value failed: {error}", line, col) from None
    return _from_c_value(value, ctype)


def builtin_write_value(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    ctype = _read_write_type(args[0], name, line, col)
    address = _address_arg(args[1], name, line, col)
    value = args[2]
    try:
        target = ctypes.cast(address, ctypes.POINTER(ctype)).contents
        if ctype is ctypes.c_void_p:
            if value is None:
                target.value = None
            elif type(value) is int:
                target.value = value
            elif _is_handle(value):
                entry = _lookup(value, name, line, col)
                target.value = _address_of_entry(entry, name, line, col)
            else:
                raise BiboRuntimeError(
                    f"'{name}' needs an address, a handle or null for a pointer value.", line, col
                )
        else:
            converted = _to_c_arg(value, ctype, name, line, col)
            target.value = getattr(converted, "value", converted)
    except BiboRuntimeError:
        raise
    except (TypeError, ValueError, OverflowError, OSError) as error:
        raise BiboRuntimeError(f"native.write_value failed: {error}", line, col) from None
    return None


def builtin_callback(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 3)
    restype = _resolve_type(args[0], name, line, col, allow_void=True)
    arg_specs = _need_list(args[1], "callback argument types", line, col, name)
    argtypes = [
        _resolve_type(spec, name, line, col, allow_void=False) for spec in arg_specs
    ]
    function_value = args[2]
    if not isinstance(function_value, _FUNCTION_CLASSES):
        raise BiboRuntimeError(
            f"native.callback needs a Bibo function, but got {type_label(function_value)}.",
            line,
            col,
        )
    callback_type = ctypes.CFUNCTYPE(restype, *argtypes)

    def wrapper(*c_args):
        bibo_args = [
            _from_c_value(value, ctype) for value, ctype in zip(c_args, argtypes)
        ]
        result = _call_bibo_function(engine, function_value, bibo_args, line, col)
        return _callback_return(result, restype, "native callback", line, col)

    try:
        callback = callback_type(wrapper)
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"native.callback failed: {error}", line, col) from None
    wrapper.__name__ = getattr(function_value, "name", "bibo_callback")
    return _register("callback", callback)


def builtin_errno(engine, args, line: int, col: int, name: str):
    _check_argc("native.errno", args, line, col, 0)
    return int(ctypes.get_errno())


def builtin_set_errno(engine, args, line: int, col: int, name: str):
    _check_argc("native.set_errno", args, line, col, 1)
    value = _need_int(args[0], "an error number", line, col, "native.set_errno")
    ctypes.set_errno(value)
    return None


def builtin_release(engine, args, line: int, col: int, name: str):
    name = _public(name)
    _check_argc(name, args, line, col, 1)
    _lookup(args[0], name, line, col)
    handle_id = args[0][_HANDLE_KEY]
    with _registry_lock:
        _handles.pop(handle_id, None)
    return None
