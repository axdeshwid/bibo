"""Array and machine-learning helpers behind Bibo's ``numeric`` module.

The user-facing API lives in ``bibo/lib/numeric.bibo``. Three backends are
supported: ``python`` (a small pure-Python fallback for 1D and 2D arrays),
``numpy`` and ``torch`` (optional packages). Arrays are opaque handles; data
stays in the backend and only summaries cross into Bibo unless ``tolist`` or
``item`` is called.
"""

from __future__ import annotations

import importlib
import importlib.util
import math
from array import array
import threading
from typing import Any

from . import pymodule
from .errors import BiboRuntimeError
from .runtime import _check_argc, is_number, type_label

_HANDLE_KEY = "__numeric_handle__"
_ARRAY_OPTIONS = ("backend", "dtype")
_OP_OPTIONS: "tuple[str, ...]" = ()
_BACKENDS = ("python", "numpy", "torch")
_DTYPE_ALIASES = {
    "float64": "float64",
    "float": "float64",
    "double": "float64",
    "float32": "float32",
    "int64": "int64",
    "int": "int64",
    "long": "int64",
    "int32": "int32",
}
_MAX_ELEMENTS = 10_000_000

_registry_lock = threading.RLock()
_handles: "dict[int, _Entry]" = {}
_next_handle = 0


class _Entry:
    __slots__ = ("backend", "obj", "dtype")

    def __init__(self, backend: str, obj: Any, dtype: str) -> None:
        self.backend = backend
        self.obj = obj
        self.dtype = dtype


class _PyArray:
    __slots__ = ("shape", "data")

    def __init__(self, shape: "list[int]", data: "list[Any]") -> None:
        self.shape = list(shape)
        # Producers own their flat lists. Keep Python precision for values
        # outside int64, and avoid a second list copy for a small array.
        self.data: Any = data
        if len(data) >= 64:
            try:
                self.data = array("q" if type(data[0]) is int else "d", data)
            except (TypeError, OverflowError):
                pass


def _module_available(name: str) -> bool:
    pymodule._ensure_site_packages()
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


def _default_backend() -> str:
    if _module_available("numpy"):
        return "numpy"
    return "python"


def _register(backend: str, obj: Any, dtype: str) -> dict:
    global _next_handle
    with _registry_lock:
        _next_handle += 1
        handle_id = _next_handle
        _handles[handle_id] = _Entry(backend, obj, dtype)
    return {_HANDLE_KEY: handle_id}


def _is_handle(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    )


def _require(value: Any, name: str, line: int, col: int) -> _Entry:
    if not _is_handle(value):
        raise BiboRuntimeError(
            f"'{name}' needs a numeric array handle, but got {type_label(value)}.", line, col
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        entry = _handles.get(handle_id)
    if entry is None:
        raise BiboRuntimeError(
            f"'{name}' received a numeric array handle that was already released or is not valid.",
            line,
            col,
        )
    return entry


def _need_options(value: Any, allowed: "tuple[str, ...]", name: str, line: int, col: int) -> dict:
    if not isinstance(value, dict):
        raise BiboRuntimeError(
            f"'{name}' needs options as a map, but got {type_label(value)}.", line, col
        )
    for key in value:
        if not isinstance(key, str) or key not in allowed:
            choices = ", ".join(allowed) if allowed else "none"
            raise BiboRuntimeError(
                f"{name} does not recognize option '{key}'. Supported options: {choices}.",
                line,
                col,
            )
    return value


def _resolve_backend(options: dict, name: str, line: int, col: int) -> str:
    backend = options.get("backend", None)
    if backend is None:
        return _default_backend()
    if not isinstance(backend, str) or backend not in _BACKENDS:
        raise BiboRuntimeError(
            f"'{name}' backend must be 'python', 'numpy' or 'torch'.", line, col
        )
    if backend != "python" and not _module_available(backend):
        package = "numpy" if backend == "numpy" else "torch"
        raise BiboRuntimeError(
            f"numeric backend '{backend}' is not installed. Install it with: python -m pip install {package}",
            line,
            col,
        )
    return backend


def _resolve_dtype(options: dict, name: str, line: int, col: int) -> str:
    value = options.get("dtype", "float64")
    if not isinstance(value, str) or value not in _DTYPE_ALIASES:
        raise BiboRuntimeError(
            f"'{name}' dtype must be float64, float32, int64 or int32.", line, col
        )
    return _DTYPE_ALIASES[value]


def _result_dtype(dtype_a: str, dtype_b: str) -> str:
    if dtype_a.startswith("int") and dtype_b.startswith("int"):
        return "int64" if "64" in (dtype_a, dtype_b) else "int32"
    if dtype_a == "float64" or dtype_b == "float64":
        return "float64"
    return "float32"


def _prepare_data(data: Any, name: str, line: int, col: int) -> "tuple[list[int], list[Any]]":
    if not isinstance(data, list) or not data:
        raise BiboRuntimeError(
            f"'{name}' needs data as a non-empty list or nested list of numbers.", line, col
        )
    shape: "list[int]" = []
    flat: "list[Any]" = []
    state = {"leaf_depth": None}

    def walk(node: Any, depth: int) -> None:
        if isinstance(node, list):
            if state["leaf_depth"] is not None and depth >= state["leaf_depth"]:
                raise BiboRuntimeError(
                    f"'{name}' data must be regular nested lists with the same depth.", line, col
                )
            if not node:
                raise BiboRuntimeError(
                    f"'{name}' nested lists cannot be empty.", line, col
                )
            if depth == len(shape):
                shape.append(len(node))
            elif shape[depth] != len(node):
                raise BiboRuntimeError(
                    f"'{name}' data has rows of different lengths; every nested list must have the same length.",
                    line,
                    col,
                )
            for item in node:
                walk(item, depth + 1)
            return
        if state["leaf_depth"] is None:
            state["leaf_depth"] = depth
        elif state["leaf_depth"] != depth or len(shape) != depth:
            raise BiboRuntimeError(
                f"'{name}' data must be regular nested lists with the same depth.", line, col
            )
        if not is_number(node):
            raise BiboRuntimeError(
                f"'{name}' data must contain numbers, but got {type_label(node)}.", line, col
            )
        value = float(node)
        if math.isnan(value) or math.isinf(value):
            raise BiboRuntimeError(f"'{name}' data cannot contain NaN or infinity.", line, col)
        flat.append(node)

    walk(data, 0)
    return shape, flat


def _need_shape(value: Any, backend: str, name: str, line: int, col: int) -> "list[int]":
    if not isinstance(value, list) or not value:
        raise BiboRuntimeError(
            f"'{name}' needs shape as a non-empty list of positive whole numbers.", line, col
        )
    shape = []
    total = 1
    for item in value:
        if type(item) is not int or item < 1:
            raise BiboRuntimeError(
                f"'{name}' shape items must be positive whole numbers.", line, col
            )
        shape.append(item)
        total *= item
        if total > _MAX_ELEMENTS:
            raise BiboRuntimeError(
                f"'{name}' would allocate more than {_MAX_ELEMENTS} elements.", line, col
            )
    if backend == "python" and len(shape) > 2:
        raise BiboRuntimeError(
            f"{name}: the python backend supports 1D and 2D arrays; use the numpy backend for {len(shape)}D arrays.",
            line,
            col,
        )
    return shape


def _shape_of(entry: _Entry) -> "list[int]":
    return list(entry.obj.shape)


def _py_array(data: Any, dtype: str, name: str, line: int, col: int) -> _Entry:
    shape, flat = _prepare_data(data, name, line, col)
    if len(shape) > 2:
        raise BiboRuntimeError(
            f"{name}: the python backend supports 1D and 2D arrays; use the numpy backend for {len(shape)}D arrays.",
            line,
            col,
        )
    if len(flat) > _MAX_ELEMENTS:
        raise BiboRuntimeError(
            f"'{name}' would allocate more than {_MAX_ELEMENTS} elements.", line, col
        )
    if dtype.startswith("int"):
        values = []
        for item in flat:
            if type(item) is int:
                values.append(item)
                continue
            number = float(item)
            if not number.is_integer():
                raise BiboRuntimeError(
                    f"'{name}' needs whole numbers for dtype '{dtype}', but got {item}.", line, col
                )
            values.append(int(number))
    else:
        values = [float(item) for item in flat]
    return _Entry("python", _PyArray(shape, values), dtype)


def _py_tolist(arr: _PyArray):
    if len(arr.shape) == 1:
        return list(arr.data)
    cols = arr.shape[1]
    return [list(arr.data[row * cols:(row + 1) * cols]) for row in range(arr.shape[0])]


def _np_dtype(name: str):
    import numpy as np

    return {
        "float64": np.float64,
        "float32": np.float32,
        "int64": np.int64,
        "int32": np.int32,
    }[name]


def _torch_dtype(name: str):
    import torch

    return {
        "float64": torch.float64,
        "float32": torch.float32,
        "int64": torch.int64,
        "int32": torch.int32,
    }[name]


def _backend_error(name: str, error: BaseException, line: int, col: int) -> BiboRuntimeError:
    detail = str(error)
    suffix = f": {detail}" if detail else ""
    return BiboRuntimeError(f"{name} failed: {type(error).__name__}{suffix}", line, col)


# ---------------------------------------------------------------------------
# Array creation and inspection
# ---------------------------------------------------------------------------

def builtin_release(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    with _registry_lock:
        _require(args[0], "numeric.release", line, col)
        del _handles[args[0][_HANDLE_KEY]]
    return None


def builtin_backend(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.backend", args, line, col, 0)
    return _default_backend()


def builtin_backends(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.backends", args, line, col, 0)
    return [backend for backend in _BACKENDS if backend == "python" or _module_available(backend)]


def builtin_available(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.available", args, line, col, 1)
    backend = args[0]
    if not isinstance(backend, str) or backend not in _BACKENDS:
        raise BiboRuntimeError(
            "'numeric.available' needs 'python', 'numpy' or 'torch'.", line, col
        )
    return backend == "python" or _module_available(backend)


def builtin_array(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.array", args, line, col, 2)
    name = "numeric.array"
    options = _need_options(args[1], _ARRAY_OPTIONS, name, line, col)
    backend = _resolve_backend(options, name, line, col)
    dtype = _resolve_dtype(options, name, line, col)
    data = args[0]
    if backend == "python":
        return _register(backend, _py_array(data, dtype, name, line, col).obj, dtype)
    shape, _flat = _prepare_data(data, name, line, col)
    if len(shape) > 8:
        raise BiboRuntimeError("numeric.array supports at most 8 dimensions.", line, col)
    total = 1
    for item in shape:
        total *= item
    if total > _MAX_ELEMENTS:
        raise BiboRuntimeError(
            f"'{name}' would allocate more than {_MAX_ELEMENTS} elements.", line, col
        )
    try:
        if backend == "numpy":
            import numpy as np

            array = np.array(data, dtype=_np_dtype(dtype))
        else:
            import torch

            array = torch.tensor(data, dtype=_torch_dtype(dtype))
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(backend, array, dtype)


def _constant_array(args, fill: int, name: str, line: int, col: int):
    _check_argc(name, args, line, col, 2)
    options = _need_options(args[1], _ARRAY_OPTIONS, name, line, col)
    backend = _resolve_backend(options, name, line, col)
    dtype = _resolve_dtype(options, name, line, col)
    shape = _need_shape(args[0], backend, name, line, col)
    total = 1
    for item in shape:
        total *= item
    value = fill if dtype.startswith("int") else float(fill)
    if backend == "python":
        return _register(backend, _PyArray(shape, [value] * total), dtype)
    try:
        if backend == "numpy":
            import numpy as np

            array = np.full(tuple(shape), fill, dtype=_np_dtype(dtype))
        else:
            import torch

            dtype_value = _torch_dtype(dtype)
            array = torch.ones(shape, dtype=dtype_value) if fill == 1 else torch.zeros(shape, dtype=dtype_value)
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(backend, array, dtype)


def builtin_zeros(engine, args, line: int, col: int, name: str):
    return _constant_array(args, 0, "numeric.zeros", line, col)


def builtin_ones(engine, args, line: int, col: int, name: str):
    return _constant_array(args, 1, "numeric.ones", line, col)


def builtin_shape(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.shape", args, line, col, 1)
    entry = _require(args[0], "numeric.shape", line, col)
    return _shape_of(entry)


def builtin_dtype(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.dtype", args, line, col, 1)
    entry = _require(args[0], "numeric.dtype", line, col)
    return entry.dtype


def builtin_tolist(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.tolist", args, line, col, 1)
    entry = _require(args[0], "numeric.tolist", line, col)
    try:
        if entry.backend == "python":
            return _py_tolist(entry.obj)
        if entry.backend == "numpy":
            return entry.obj.tolist()
        return entry.obj.detach().cpu().tolist()
    except Exception as error:  # noqa: BLE001
        raise _backend_error("numeric.tolist", error, line, col) from None


def builtin_item(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.item", args, line, col, 1)
    entry = _require(args[0], "numeric.item", line, col)
    if entry.backend == "python":
        if len(entry.obj.data) != 1:
            raise BiboRuntimeError(
                f"'numeric.item' needs a single-element array, but the array has {len(entry.obj.data)} elements.",
                line,
                col,
            )
        return entry.obj.data[0]
    try:
        if entry.backend == "numpy":
            if entry.obj.size != 1:
                raise BiboRuntimeError(
                    f"'numeric.item' needs a single-element array, but the array has {int(entry.obj.size)} elements.",
                    line,
                    col,
                )
            return entry.obj.item()
        if entry.obj.numel() != 1:
            raise BiboRuntimeError(
                f"'numeric.item' needs a single-element array, but the array has {int(entry.obj.numel())} elements.",
                line,
                col,
            )
        return entry.obj.item()
    except BiboRuntimeError:
        raise
    except Exception as error:  # noqa: BLE001
        raise _backend_error("numeric.item", error, line, col) from None


# ---------------------------------------------------------------------------
# Arithmetic and linear algebra
# ---------------------------------------------------------------------------

def _pair(args, name: str, line: int, col: int) -> "tuple[_Entry, _Entry]":
    _check_argc(name, args, line, col, 2)
    left = _require(args[0], name, line, col)
    right = _require(args[1], name, line, col)
    if left.backend != right.backend:
        raise BiboRuntimeError(
            f"'{name}' needs both arrays from the same backend, but got {left.backend} and {right.backend}.",
            line,
            col,
        )
    return left, right


def _same_shape(left: _Entry, right: _Entry, name: str, line: int, col: int) -> "list[int]":
    left_shape = _shape_of(left)
    right_shape = _shape_of(right)
    if left_shape != right_shape:
        raise BiboRuntimeError(
            f"'{name}' needs arrays with the same shape, but got {left_shape} and {right_shape}.",
            line,
            col,
        )
    return left_shape


def _binary_op(args, operation: str, name: str, line: int, col: int):
    left, right = _pair(args, name, line, col)
    shape = _same_shape(left, right, name, line, col)
    out_dtype = _result_dtype(left.dtype, right.dtype)
    try:
        if left.backend == "python":
            a = left.obj
            b = right.obj
            if operation == "add":
                values = [x + y for x, y in zip(a.data, b.data)]
            elif operation == "subtract":
                values = [x - y for x, y in zip(a.data, b.data)]
            else:
                values = [x * y for x, y in zip(a.data, b.data)]
            if out_dtype.startswith("int"):
                values = [int(value) for value in values]
            else:
                values = [float(value) for value in values]
            return _register("python", _PyArray(shape, values), out_dtype)
        if left.backend == "numpy":
            if operation == "add":
                result = left.obj + right.obj
            elif operation == "subtract":
                result = left.obj - right.obj
            else:
                result = left.obj * right.obj
        else:
            if operation == "add":
                result = left.obj + right.obj
            elif operation == "subtract":
                result = left.obj - right.obj
            else:
                result = left.obj * right.obj
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(left.backend, result, out_dtype)


def builtin_add(engine, args, line: int, col: int, name: str):
    return _binary_op(args, "add", "numeric.add", line, col)


def builtin_subtract(engine, args, line: int, col: int, name: str):
    return _binary_op(args, "subtract", "numeric.subtract", line, col)


def builtin_multiply(engine, args, line: int, col: int, name: str):
    return _binary_op(args, "multiply", "numeric.multiply", line, col)


def builtin_scale(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.scale", args, line, col, 2)
    entry = _require(args[0], "numeric.scale", line, col)
    factor = args[1]
    if not is_number(factor):
        raise BiboRuntimeError(
            f"'numeric.scale' needs a number factor, but got {type_label(factor)}.", line, col
        )
    out_dtype = entry.dtype if entry.dtype.startswith("int") and type(factor) is int else "float64"
    try:
        if entry.backend == "python":
            values = [value * factor for value in entry.obj.data]
            values = [int(value) if out_dtype.startswith("int") else float(value) for value in values]
            return _register("python", _PyArray(entry.obj.shape, values), out_dtype)
        result = entry.obj * factor
    except Exception as error:  # noqa: BLE001
        raise _backend_error("numeric.scale", error, line, col) from None
    return _register(entry.backend, result, out_dtype)


def builtin_matmul(engine, args, line: int, col: int, name: str):
    name = "numeric.matmul"
    left, right = _pair(args, name, line, col)
    a_shape = _shape_of(left)
    b_shape = _shape_of(right)
    if len(a_shape) != 2 or len(b_shape) != 2:
        raise BiboRuntimeError(
            f"'{name}' needs two 2D matrices; use numeric.dot for 1D vectors.", line, col
        )
    if a_shape[1] != b_shape[0]:
        raise BiboRuntimeError(
            f"'{name}' inner dimensions do not match: {a_shape} and {b_shape}.", line, col
        )
    out_dtype = _result_dtype(left.dtype, right.dtype)
    try:
        if left.backend == "python":
            a = left.obj
            b = right.obj
            rows, inner, cols = a_shape[0], a_shape[1], b_shape[1]
            values = []
            row = 0
            while row < rows:
                column = 0
                while column < cols:
                    total = 0
                    k = 0
                    while k < inner:
                        total += a.data[row * inner + k] * b.data[k * cols + column]
                        k += 1
                    values.append(int(total) if out_dtype.startswith("int") else float(total))
                    column += 1
                row += 1
            return _register("python", _PyArray([rows, cols], values), out_dtype)
        if left.backend == "numpy":
            import numpy as np

            result = np.matmul(left.obj, right.obj)
        else:
            import torch

            result = torch.matmul(left.obj, right.obj)
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(left.backend, result, out_dtype)


def builtin_dot(engine, args, line: int, col: int, name: str):
    name = "numeric.dot"
    left, right = _pair(args, name, line, col)
    a_shape = _shape_of(left)
    b_shape = _shape_of(right)
    if len(a_shape) != 1 or len(b_shape) != 1:
        raise BiboRuntimeError(f"'{name}' needs two 1D vectors; use numeric.matmul for matrices.", line, col)
    if a_shape[0] != b_shape[0]:
        raise BiboRuntimeError(
            f"'{name}' needs vectors of the same length, but got {a_shape[0]} and {b_shape[0]}.", line, col
        )
    try:
        if left.backend == "python":
            total = sum(x * y for x, y in zip(left.obj.data, right.obj.data))
            return int(total) if _result_dtype(left.dtype, right.dtype).startswith("int") else float(total)
        if left.backend == "numpy":
            import numpy as np

            return np.dot(left.obj, right.obj).item()
        import torch

        return torch.dot(left.obj, right.obj).item()
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None


def builtin_transpose(engine, args, line: int, col: int, name: str):
    _check_argc("numeric.transpose", args, line, col, 1)
    entry = _require(args[0], "numeric.transpose", line, col)
    shape = _shape_of(entry)
    if len(shape) != 2:
        raise BiboRuntimeError("'numeric.transpose' needs a 2D matrix.", line, col)
    try:
        if entry.backend == "python":
            rows, cols = shape
            values = []
            column = 0
            while column < cols:
                row = 0
                while row < rows:
                    values.append(entry.obj.data[row * cols + column])
                    row += 1
                column += 1
            return _register("python", _PyArray([cols, rows], values), entry.dtype)
        if entry.backend == "numpy":
            import numpy as np

            result = np.transpose(entry.obj)
        else:
            result = entry.obj.transpose(0, 1)
    except Exception as error:  # noqa: BLE001
        raise _backend_error("numeric.transpose", error, line, col) from None
    return _register(entry.backend, result, entry.dtype)


def _need_axis(axis: Any, ndim: int, name: str, line: int, col: int, default_last: bool = False) -> "int | None":
    if axis is None:
        if default_last:
            return ndim - 1
        return None
    if type(axis) is not int:
        raise BiboRuntimeError(f"'{name}' axis must be a whole number or null.", line, col)
    if not (-ndim <= axis < ndim):
        raise BiboRuntimeError(
            f"'{name}' axis {axis} is outside the {ndim}D array.", line, col
        )
    return axis % ndim


def _reduce(args, operation: str, name: str, line: int, col: int):
    _check_argc(name, args, line, col, 2)
    entry = _require(args[0], name, line, col)
    shape = _shape_of(entry)
    if len(args) == 2:
        pass
    axis = _need_axis(args[1], len(shape), name, line, col)
    try:
        if entry.backend == "python":
            a = entry.obj
            if axis is None or len(shape) == 1:
                total = sum(a.data)
                if operation == "sum":
                    return int(total) if entry.dtype.startswith("int") else float(total)
                return float(total) / len(a.data)
            rows = shape[0]
            cols = shape[1] if len(shape) == 2 else 1
            out_shape = [cols] if axis == 0 else [rows]
            values = []
            if axis == 0:
                for column in range(cols):
                    subtotal = 0
                    for row in range(rows):
                        subtotal += a.data[row * cols + column]
                    if operation == "mean":
                        values.append(float(subtotal) / rows)
                    else:
                        values.append(int(subtotal) if entry.dtype.startswith("int") else float(subtotal))
            else:
                for row in range(rows):
                    subtotal = sum(a.data[row * cols:(row + 1) * cols])
                    if operation == "mean":
                        values.append(float(subtotal) / cols)
                    else:
                        values.append(int(subtotal) if entry.dtype.startswith("int") else float(subtotal))
            out_dtype = "float64" if operation == "mean" else entry.dtype
            return _register("python", _PyArray(out_shape, values), out_dtype)
        if entry.backend == "numpy":
            import numpy as np

            result = (np.sum if operation == "sum" else np.mean)(entry.obj, axis=axis)
            if getattr(result, "ndim", 0) == 0:
                return result.item()
            out_dtype = entry.dtype if operation == "sum" else "float64"
            if operation == "mean":
                result = result.astype(np.float64)
            return _register("numpy", result, out_dtype)
        if operation == "sum":
            result = entry.obj.sum() if axis is None else entry.obj.sum(dim=axis)
            out_dtype = entry.dtype
        else:
            float_values = entry.obj.to(_torch_dtype("float64"))
            result = float_values.mean() if axis is None else float_values.mean(dim=axis)
            out_dtype = "float64"
        if getattr(result, "ndim", 0) == 0:
            return result.item()
        return _register("torch", result, out_dtype)
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None


def builtin_sum(engine, args, line: int, col: int, name: str):
    return _reduce(args, "sum", "numeric.sum", line, col)


def builtin_mean(engine, args, line: int, col: int, name: str):
    return _reduce(args, "mean", "numeric.mean", line, col)


# ---------------------------------------------------------------------------
# Softmax and gradient step
# ---------------------------------------------------------------------------

def builtin_softmax(engine, args, line: int, col: int, name: str):
    name = "numeric.softmax"
    _check_argc(name, args, line, col, 2)
    entry = _require(args[0], name, line, col)
    shape = _shape_of(entry)
    axis = _need_axis(args[1], len(shape), name, line, col, default_last=True)
    try:
        if entry.backend == "python":
            a = entry.obj
            if len(shape) == 1:
                values = [float(value) for value in a.data]
                peak = max(values)
                exps = [math.exp(value - peak) for value in values]
                total = sum(exps)
                return _register("python", _PyArray([len(values)], [value / total for value in exps]), "float64")
            rows, cols = shape
            result = [0.0] * (rows * cols)
            if axis == 1:
                for row in range(rows):
                    start = row * cols
                    values = [float(value) for value in a.data[start:start + cols]]
                    peak = max(values)
                    exps = [math.exp(value - peak) for value in values]
                    total = sum(exps)
                    for column in range(cols):
                        result[start + column] = exps[column] / total
            else:
                for column in range(cols):
                    values = [float(a.data[row * cols + column]) for row in range(rows)]
                    peak = max(values)
                    exps = [math.exp(value - peak) for value in values]
                    total = sum(exps)
                    for row in range(rows):
                        result[row * cols + column] = exps[row] / total
            return _register("python", _PyArray(shape, result), "float64")
        if entry.backend == "numpy":
            import numpy as np

            values = entry.obj.astype(np.float64)
            peak = np.max(values, axis=axis, keepdims=True)
            exps = np.exp(values - peak)
            result = exps / np.sum(exps, axis=axis, keepdims=True)
        else:
            import torch

            values = entry.obj.to(_torch_dtype("float64"))
            peak = torch.max(values, dim=axis, keepdim=True).values
            exps = torch.exp(values - peak)
            result = exps / torch.sum(exps, dim=axis, keepdim=True)
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(entry.backend, result, "float64")


def _gradient_pair(parameters: Any, gradients: Any, learning_rate: Any, name: str, line: int, col: int):
    _check_argc(name, [parameters, gradients, learning_rate], line, col, 3)
    if not is_number(learning_rate) or learning_rate < 0:
        raise BiboRuntimeError(
            f"'{name}' needs learning_rate as a non-negative number.", line, col
        )
    array_param = _is_handle(parameters)
    array_grad = _is_handle(gradients)
    if array_param != array_grad:
        raise BiboRuntimeError(
            f"'{name}' needs either two array handles or two lists of array handles.", line, col
        )
    if not array_param:
        if not isinstance(parameters, list) or not isinstance(gradients, list):
            raise BiboRuntimeError(
                f"'{name}' needs parameters and gradients as array handles or lists of handles.", line, col
            )
        if len(parameters) != len(gradients):
            raise BiboRuntimeError(
                f"'{name}' needs lists of the same length, but got {len(parameters)} and {len(gradients)}.",
                line,
                col,
            )
        if not parameters:
            raise BiboRuntimeError(f"'{name}' needs at least one parameter.", line, col)
    return array_param


def _gradient_update(entry_p: _Entry, entry_g: _Entry, learning_rate: float, name: str, line: int, col: int):
    if entry_p.backend != entry_g.backend:
        raise BiboRuntimeError(
            f"'{name}' needs parameter and gradient arrays from the same backend.", line, col
        )
    shape = _same_shape(entry_p, entry_g, name, line, col)
    out_dtype = "float64"
    try:
        if entry_p.backend == "python":
            values = [p - learning_rate * g for p, g in zip(entry_p.obj.data, entry_g.obj.data)]
            return _register("python", _PyArray(shape, [float(value) for value in values]), out_dtype)
        if entry_p.backend == "numpy":
            import numpy as np

            result = entry_p.obj.astype(np.float64) - (learning_rate * entry_g.obj.astype(np.float64))
        else:
            result = entry_p.obj.to(_torch_dtype("float64")) - (learning_rate * entry_g.obj.to(_torch_dtype("float64")))
    except Exception as error:  # noqa: BLE001
        raise _backend_error(name, error, line, col) from None
    return _register(entry_p.backend, result, out_dtype)


def builtin_gradient_step(engine, args, line: int, col: int, name: str):
    name = "numeric.gradient_step"
    single = _gradient_pair(args[0], args[1], args[2], name, line, col)
    learning_rate = float(args[2])
    if single:
        param = _require(args[0], name, line, col)
        grad = _require(args[1], name, line, col)
        return _gradient_update(param, grad, learning_rate, name, line, col)
    updated = []
    for index, (param_value, grad_value) in enumerate(zip(args[0], args[1])):
        param = _require(param_value, name, line, col)
        grad = _require(grad_value, name, line, col)
        updated.append(_gradient_update(param, grad, learning_rate, name, line, col))
    return updated
