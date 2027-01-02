"""Runtime values and shared operations for Bibo.

Both execution engines use this module:

- the reference stack VM in vm.py
- the CPython code generator in pybackend.py

The helpers here implement Bibo's friendly rules (for example, adding a number
to a string joins them as text) and keep error messages in one place.
"""

# Type-only names such as Any are written as quoted strings below. That keeps
# `from __future__ import annotations` and `typing` off the fast startup path;
# both cost milliseconds that a small program should not pay for.
if False:  # pragma: no cover - imports for type checkers only
    from pathlib import Path
    from typing import Any, Callable

    from .bytecode import Code
    from .vm import VM

from .errors import BiboErrorValue, BiboExit, BiboRuntimeError, error_from_value

UNBOUND = object()  # marks a local slot that has not been assigned yet
MAX_CALL_DEPTH = 1000  # Bibo function calls can be nested this many times
RECURSION_MESSAGE = (
    "Maximum recursion depth exceeded. Check that your function has a base case "
    "that stops the recursion."
)
# The Python function type, without importing the types module on startup.
_PyFunctionType = type(lambda: None)


# ---------------------------------------------------------------------------
# Runtime values
# ---------------------------------------------------------------------------

def is_number(value: 'Any') -> bool:
    """True for int/float but not bool (in Python, bool is a subclass of int)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class Frame:
    """One function call: local slots plus a link to the enclosing frame."""

    __slots__ = ("locals", "parent")

    def __init__(self, locals_: 'list[Any]', parent: "Frame | None") -> None:
        self.locals = locals_
        self.parent = parent


class Function:
    """A function defined with 'fn' in Bibo code."""

    __slots__ = ("name", "params", "code", "closure", "globals", "defaults", "min_args", "max_args")

    def __init__(
        self, code: 'Code', closure: "Frame | None", globals_: 'dict[str, Any]', defaults: 'tuple[Any, ...]' = ()
    ) -> None:
        self.name = code.name
        self.params = code.params
        self.code = code
        self.closure = closure
        # The global names of the module where this function was defined.
        self.globals = globals_
        # Values for the last len(defaults) parameters.
        self.defaults = tuple(defaults)
        self.max_args = len(code.params)
        self.min_args = self.max_args - len(self.defaults)


class Module:
    """A loaded Bibo module: its public top-level names and its file."""

    __slots__ = ("name", "members", "path")

    def __init__(self, name: str, members: 'dict[str, Any]', path: 'Path') -> None:
        self.name = name
        self.members = members
        self.path = path

    def get_member(self, name: str, line: int, col: int) -> 'Any':
        if name in self.members:
            return self.members[name]
        available = ", ".join(sorted(self.members))
        hint = f" Available: {available}." if available else ""
        suggestion = ""
        if name.startswith("_"):
            hint = " Names starting with '_' are private to the module."
        else:
            import difflib

            close = difflib.get_close_matches(name, list(self.members), n=1, cutoff=0.7)
            if close:
                suggestion = f" Did you mean '{close[0]}'?"
        raise BiboRuntimeError(f"Module '{self.name}' has no member '{name}'.{suggestion}{hint}", line, col)


class BuiltinFunction:
    """A function built into the language (print, input, ...)."""

    __slots__ = ("name", "func")

    def __init__(self, name, func) -> None:
        self.name = name
        self.func = func


_FUNCTION_CLASSES = (BuiltinFunction, Function, _PyFunctionType)


def type_label(value: 'Any') -> str:
    """Human-readable type name used in error messages."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "a boolean"
    if is_number(value):
        return "a number"
    if isinstance(value, str):
        return "a string"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "a map"
    if isinstance(value, BiboSet):
        return "a set"
    if isinstance(value, _FUNCTION_CLASSES):
        return "a function"
    if isinstance(value, Module):
        return "a module"
    if isinstance(value, range):
        return "a range"
    return "an unknown value"


def format_number(value: int | float) -> str:
    if isinstance(value, float):
        # Show 6 / 2 as 3 instead of 3.0, but keep 2.5 as 2.5.
        if value.is_integer() and abs(value) < 1e16:
            return str(int(value))
        return str(value)
    return str(value)


def format_value(value: 'Any') -> str:
    """How a value looks on screen. Used by 'print' and 'str()'."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if is_number(value):
        return format_number(value)
    if isinstance(value, str):
        return value
    if isinstance(value, (list, dict, BiboSet)):
        return format_repr(value)
    if isinstance(value, BuiltinFunction):
        return f"<function {value.name}>"
    if type(value) is _PyFunctionType:
        # Generated Bibo functions carry their Bibo name and parameter list
        # as attributes (set by make_function) so calls are plain Python calls.
        return f"<function {getattr(value, 'name', value.__name__)}({', '.join(getattr(value, 'params', []))})>"
    if isinstance(value, Function):
        return f"<function {value.name}({', '.join(value.params)})>"
    if isinstance(value, Module):
        return f"<module {value.name}>"
    if isinstance(value, range):
        return f"lazy_range({value.start}, {value.stop}, {value.step})"
    return str(value)


def format_repr(value: 'Any') -> str:
    """How a value looks inside a list or map, or as a REPL result: strings get quotes."""
    if isinstance(value, str):
        return quote_string(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_repr(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{quote_string(k)}: {format_repr(v)}" for k, v in value.items()) + "}"
    if isinstance(value, BiboSet):
        if not value.items:
            return "set()"
        return "{" + ", ".join(format_repr(item) for item in value) + "}"
    return format_value(value)


def quote_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\t", "\\t")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


def echo_value(value: 'Any') -> str:
    """How the REPL echoes a value. Strings are shown in quotes."""
    if isinstance(value, str):
        return quote_string(value)
    return format_value(value)


def values_equal(a: 'Any', b: 'Any') -> bool:
    """Equality in Bibo: values of different types are never equal (1 == true is false)."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if is_number(a) and is_number(b):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if isinstance(a, range) or isinstance(b, range):
        return a == b
    if isinstance(a, list) or isinstance(b, list):
        if not (isinstance(a, list) and isinstance(b, list)):
            return False
        if len(a) != len(b):
            return False
        return all(values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) or isinstance(b, dict):
        if not (isinstance(a, dict) and isinstance(b, dict)):
            return False
        if len(a) != len(b) or a.keys() != b.keys():
            return False
        return all(values_equal(a[key], b[key]) for key in a)
    if isinstance(a, BiboSet) or isinstance(b, BiboSet):
        return isinstance(a, BiboSet) and isinstance(b, BiboSet) and a == b
    if isinstance(a, (*_FUNCTION_CLASSES, Module)) or isinstance(b, (*_FUNCTION_CLASSES, Module)):
        return a is b
    return False


# ---------------------------------------------------------------------------
# Sets (v0.11)
# ---------------------------------------------------------------------------

def set_key(value: 'Any', line: int, col: int) -> 'tuple':
    """Hashable key for a set item using Bibo equality (1 == 1.0, true != 1)."""
    if value is None:
        return (0, 0)
    if isinstance(value, bool):
        return (1, value)
    if is_number(value):
        return (2, value)
    if isinstance(value, str):
        return (3, value)
    raise BiboRuntimeError(
        f"Sets can contain only numbers, text, booleans and null, but got {type_label(value)}.",
        line,
        col,
    )


class BiboSet:
    """An ordered set of Bibo values.

    items maps a type-tagged key to the original value, so insertion order is
    kept (for printing and for loops) and Bibo's equality rules apply: 1 and
    1.0 are the same item, while true and 1 are different.
    """

    __slots__ = ("items",)

    def __init__(self, items: 'Any' = None) -> None:
        self.items: dict = {}
        if items is not None:
            for value in items:
                self.add(value, 0, 0)

    def add(self, value: 'Any', line: int = 0, col: int = 0) -> None:
        self.items[set_key(value, line, col)] = value

    def discard(self, value: 'Any', line: int = 0, col: int = 0) -> None:
        self.items.pop(set_key(value, line, col), None)

    def remove(self, value: 'Any', line: int, col: int) -> None:
        key = set_key(value, line, col)
        if key not in self.items:
            raise BiboRuntimeError(f"Value {format_repr(value)} was not found in the set.", line, col)
        del self.items[key]

    def contains(self, value: 'Any') -> bool:
        try:
            key = set_key(value, 0, 0)
        except BiboRuntimeError:
            return False
        return key in self.items

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self):
        return iter(self.items.values())

    def __contains__(self, value: 'Any') -> bool:
        return self.contains(value)

    def __bool__(self) -> bool:
        return bool(self.items)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BiboSet):
            return False
        return self.items.keys() == other.items.keys()


def _set_operation(op: str, left: BiboSet, right: BiboSet, line: int, col: int) -> BiboSet:
    """Return the union, intersection, difference or symmetric difference of two sets."""
    if op == "|":
        result = BiboSet()
        for value in left:
            result.add(value, line, col)
        for value in right:
            result.add(value, line, col)
        return result
    if op == "&":
        result = BiboSet()
        for value in left:
            if right.contains(value):
                result.add(value, line, col)
        return result
    if op == "-":
        result = BiboSet()
        for value in left:
            if not right.contains(value):
                result.add(value, line, col)
        return result
    result = BiboSet()
    for value in left:
        if not right.contains(value):
            result.add(value, line, col)
    for value in right:
        if not left.contains(value):
            result.add(value, line, col)
    return result


# ---------------------------------------------------------------------------
# Operators with Bibo's friendly rules
# ---------------------------------------------------------------------------
# (line and col are 0 here; the VM fills them in when an error reaches it)

def add_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    """Numbers add, lists join, and if either side is a string both become text."""
    # The plain cases are checked first: they are by far the most common and
    # keep '+', '+=' and string building fast on both engines.
    if type(left) is int and type(right) is int:
        return left + right
    if type(left) is str:
        if type(right) is str:
            return left + right
        if type(right) is int:
            return left + str(right)
    elif type(left) is int and type(right) is str:
        return str(left) + right
    if is_number(left) and is_number(right):
        return left + right
    if isinstance(left, str) or isinstance(right, str):
        return format_value(left) + format_value(right)
    if isinstance(left, list) and isinstance(right, list):
        return left + right
    raise BiboRuntimeError(
        f"'+' cannot combine {type_label(left)} and {type_label(right)}. "
        "Use two numbers, two lists, or a string to join values as text.",
        line,
        col,
    )


def repeat_count(value: int | float, line: int, col: int) -> int:
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(
                f"'*' cannot repeat a value {format_number(value)} times. Use a whole number.",
                line,
                col,
            )
        return int(value)
    return value


def mul_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    """Numbers multiply; strings and lists can be repeated with a whole number."""
    if is_number(left) and is_number(right):
        return left * right
    if isinstance(left, str) and is_number(right):
        return left * repeat_count(right, line, col)
    if is_number(left) and isinstance(right, str):
        return right * repeat_count(left, line, col)
    if isinstance(left, list) and is_number(right):
        return left * repeat_count(right, line, col)
    if is_number(left) and isinstance(right, list):
        return right * repeat_count(left, line, col)
    raise BiboRuntimeError(
        f"'*' needs two numbers, or a string or list and a whole number, "
        f"but got {type_label(left)} and {type_label(right)}.",
        line,
        col,
    )


def sub_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    if is_number(left) and is_number(right):
        return left - right
    if isinstance(left, BiboSet) and isinstance(right, BiboSet):
        return _set_operation("-", left, right, line, col)
    if isinstance(left, BiboSet) or isinstance(right, BiboSet):
        raise BiboRuntimeError(
            f"'-' needs two numbers or two sets, but got {type_label(left)} and {type_label(right)}.",
            line,
            col,
        )
    raise BiboRuntimeError(
        f"'-' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
    )


def div_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'/' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    if right == 0:
        raise BiboRuntimeError("Division by zero is not allowed.", line, col)
    return left / right


def mod_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'%' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    if right == 0:
        raise BiboRuntimeError("Cannot take a modulo (%) with a divisor of 0.", line, col)
    return left % right


def compare_values(op: str, left: 'Any', right: 'Any', line: int, col: int) -> bool:
    both_numbers = is_number(left) and is_number(right)
    both_strings = isinstance(left, str) and isinstance(right, str)
    if not (both_numbers or both_strings):
        hint = ""
        if isinstance(left, str) or isinstance(right, str):
            hint = " To join values as text, use '+'."
        raise BiboRuntimeError(
            f"'{op}' needs two numbers or two strings to compare, "
            f"but got {type_label(left)} and {type_label(right)}.{hint}",
            line,
            col,
        )
    if op == "<":
        return left < right
    if op == "<=":
        return left <= right
    if op == ">":
        return left > right
    return left >= right


def neg_value(value: 'Any', line: int, col: int) -> 'Any':
    if not is_number(value):
        raise BiboRuntimeError(f"Unary '-' works only on numbers, but got {type_label(value)}.", line, col)
    return -value


def bitwise_values(op: str, left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    """Bitwise operators for whole numbers, or set operations on two sets."""
    if type(left) is int and type(right) is int:
        if op == "&":
            return left & right
        if op == "|":
            return left | right
        if op == "^":
            return left ^ right
        if right < 0:
            raise BiboRuntimeError("Cannot shift by a negative number.", line, col)
        if op == "<<":
            return left << right
        return left >> right
    if isinstance(left, BiboSet) and isinstance(right, BiboSet) and op in ("&", "|", "^"):
        return _set_operation(op, left, right, line, col)
    if isinstance(left, BiboSet) or isinstance(right, BiboSet):
        raise BiboRuntimeError(
            f"'{op}' needs two whole numbers or two sets, but got {type_label(left)} and {type_label(right)}.",
            line,
            col,
        )
    raise BiboRuntimeError(
        f"'{op}' needs two whole numbers, but got {type_label(left)} and {type_label(right)}.",
        line,
        col,
    )


def invert_value(value: 'Any', line: int, col: int) -> 'Any':
    if type(value) is int:
        return ~value
    raise BiboRuntimeError(f"'~' works only on whole numbers, but got {type_label(value)}.", line, col)


def resolve_index(index: 'Any', length: int, kind: str, line: int, col: int) -> int:
    """Check an index against a list or string and turn negative indices positive."""
    if not is_number(index):
        raise BiboRuntimeError(f"{kind} indices must be numbers, but got {type_label(index)}.", line, col)
    if isinstance(index, float):
        if not index.is_integer():
            raise BiboRuntimeError(
                f"{kind} indices must be whole numbers, but got {format_number(index)}.", line, col
            )
        index = int(index)
    original = index
    if index < 0:
        index += length
    if index < 0 or index >= length:
        raise BiboRuntimeError(
            f"{kind} index {original} is out of range for a {kind.lower()} of length {length}.", line, col
        )
    return index


def map_key(key: 'Any', line: int, col: int) -> str:
    """Map keys in Bibo are always strings."""
    if type(key) is str:
        return key
    if not isinstance(key, str):
        raise BiboRuntimeError(f"Map keys must be strings, but got {type_label(key)}.", line, col)
    return key


def index_value(target: 'Any', index: 'Any', line: int, col: int) -> 'Any':
    # Fast paths for the common exact types: an in-range integer list index or
    # a string map key. Everything else goes through the full checks below.
    if type(target) is list:
        if type(index) is int and 0 <= index < len(target):
            return target[index]
        return target[resolve_index(index, len(target), "List", line, col)]
    if type(target) is dict:
        if type(index) is str:
            try:
                return target[index]
            except KeyError:
                raise BiboRuntimeError(f"Key '{index}' was not found in the map.", line, col) from None
        key = map_key(index, line, col)
        try:
            return target[key]
        except KeyError:
            raise BiboRuntimeError(f"Key '{key}' was not found in the map.", line, col) from None
    if type(target) is range:
        return target[resolve_index(index, len(target), "Range", line, col)]
    if type(target) is str:
        return target[resolve_index(index, len(target), "String", line, col)]
    if isinstance(target, list):
        return target[resolve_index(index, len(target), "List", line, col)]
    if isinstance(target, str):
        return target[resolve_index(index, len(target), "String", line, col)]
    if isinstance(target, dict):
        key = map_key(index, line, col)
        try:
            return target[key]
        except KeyError:
            raise BiboRuntimeError(f"Key '{key}' was not found in the map.", line, col) from None
    raise BiboRuntimeError(
        f"Cannot index {type_label(target)}. Only lists, strings and maps can be indexed.", line, col
    )


def store_index(target: 'Any', index: 'Any', value: 'Any', line: int, col: int) -> None:
    if type(target) is dict:
        if type(index) is str:
            target[index] = value
            return
        target[map_key(index, line, col)] = value
        return
    if type(target) is list:
        if type(index) is int and 0 <= index < len(target):
            target[index] = value
            return
        target[resolve_index(index, len(target), "List", line, col)] = value
        return
    if isinstance(target, list):
        target[resolve_index(index, len(target), "List", line, col)] = value
        return
    if isinstance(target, dict):
        target[map_key(index, line, col)] = value
        return
    if isinstance(target, str):
        raise BiboRuntimeError(
            "Strings cannot be changed. Index assignment works only on lists and maps.", line, col
        )
    raise BiboRuntimeError(
        f"Cannot assign to an index of {type_label(target)}. Only lists and maps support index assignment.",
        line,
        col,
    )


def store_index_ordered(value: 'Any', target: 'Any', index: 'Any', line: int, col: int) -> None:
    """Like store_index, but takes arguments in Bibo's evaluation order (value first)."""
    if type(target) is dict and type(index) is str:
        target[index] = value
        return
    if type(target) is list and type(index) is int and 0 <= index < len(target):
        target[index] = value
        return
    store_index(target, index, value, line, col)


def _slice_bound(value: 'Any', line: int, col: int) -> int | None:
    if value is None:
        return None
    if not is_number(value):
        raise BiboRuntimeError(f"Slice bounds must be whole numbers, but got {type_label(value)}.", line, col)
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(f"Slice bounds must be whole numbers, but got {format_number(value)}.", line, col)
        return int(value)
    return value


def slice_value(target: 'Any', start: 'Any', end: 'Any', line: int, col: int, step: 'Any' = None) -> 'Any':
    """Return target[start:end] or target[start:end:step] for a list or a string."""
    if not isinstance(target, (list, str, range)):
        raise BiboRuntimeError(
            f"Cannot slice {type_label(target)}. Only lists and strings can be sliced.", line, col
        )
    start_index = _slice_bound(start, line, col)
    end_index = _slice_bound(end, line, col)
    if step is None:
        return target[start_index:end_index]
    if not is_number(step):
        raise BiboRuntimeError(
            f"Slice step must be a whole number, but got {type_label(step)}.", line, col
        )
    if isinstance(step, float):
        if not step.is_integer():
            raise BiboRuntimeError(
                f"Slice step must be a whole number, but got {format_number(step)}.", line, col
            )
        step = int(step)
    if step == 0:
        raise BiboRuntimeError("Slice step cannot be 0.", line, col)
    return target[start_index:end_index:step]


def power_values(left: 'Any', right: 'Any', line: int, col: int) -> 'Any':
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'**' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    try:
        result = left ** right
    except OverflowError:
        raise BiboRuntimeError("Power is outside the supported numeric range.", line, col) from None
    except ZeroDivisionError:
        raise BiboRuntimeError("Cannot raise 0 to a negative power.", line, col) from None
    if isinstance(result, complex):
        raise BiboRuntimeError("'**' cannot take a negative number to a fractional power.", line, col)
    return result


def contains_values(left: 'Any', right: 'Any', line: int, col: int, op_label: str = "in") -> bool:
    """Check left in right for lists, strings and maps."""
    if isinstance(right, list):
        return any(values_equal(item, left) for item in right)
    if isinstance(right, str):
        if not isinstance(left, str):
            raise BiboRuntimeError(
                f"'{op_label}' needs a string on the left when the right side is a string, "
                f"but got {type_label(left)}.",
                line,
                col,
            )
        return left in right
    if isinstance(right, dict):
        return isinstance(left, str) and left in right
    if isinstance(right, range):
        if type(left) is float and left.is_integer():
            left = int(left)
        return type(left) is int and left in right
    if isinstance(right, BiboSet):
        return right.contains(left)
    raise BiboRuntimeError(
        f"'{op_label}' needs a list, a string or a map on the right, but got {type_label(right)}.",
        line,
        col,
    )


def _suggestion(name: str, candidates: 'Any') -> str:
    import difflib

    names = candidates.keys() if isinstance(candidates, dict) else candidates
    close = difflib.get_close_matches(
        name, [c for c in names if not c.startswith("_") and c != name], n=1, cutoff=0.7
    )
    return f" Did you mean '{close[0]}'?" if close else ""


def undefined_variable_message(name: str, global_values: 'Any') -> str:
    return (
        f"Variable '{name}' is not defined. Create it first with '{name} = ...'."
        + _suggestion(name, global_values)
    )


def undefined_function_message(name: str, global_values: 'Any') -> str:
    public = [b for b in BUILTINS if not b.startswith("_")]
    return (
        f"Function '{name}' is not defined. Built-in functions: {', '.join(public)}"
        + _suggestion(name, global_values)
    )


# Fast paths for the fused superinstructions. Each one handles plain integers
# directly (the common case) and falls back to the general rules above.

def op_add(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    left_type = type(left)
    if left_type is int and type(right) is int:
        return left + right
    if left_type is str:
        if type(right) is str:
            return left + right
        if type(right) is int:
            return left + str(right)
    elif left_type is int and type(right) is str:
        return str(left) + right
    return add_values(left, right, line, col)


def op_sub(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left - right
    return sub_values(left, right, line, col)


def op_mul(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left * right
    return mul_values(left, right, line, col)


def op_div(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int and right != 0:
        return left / right
    return div_values(left, right, line, col)


def op_mod(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int and right != 0:
        return left % right
    return mod_values(left, right, line, col)


def op_pow(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int and right >= 0:
        return left ** right
    return power_values(left, right, line, col)


def op_neg(value: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(value) is int:
        return -value
    return neg_value(value, line, col)


def op_eq(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left == right
    if type(left) is str and type(right) is str:
        return left == right
    if type(left) is bool and type(right) is bool:
        return left is right
    return values_equal(left, right)


def op_ne(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left != right
    if type(left) is str and type(right) is str:
        return left != right
    if type(left) is bool and type(right) is bool:
        return left is not right
    return not values_equal(left, right)


def op_lt(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left < right
    return compare_values("<", left, right, line, col)


def op_le(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left <= right
    return compare_values("<=", left, right, line, col)


def op_gt(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left > right
    return compare_values(">", left, right, line, col)


def op_ge(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left >= right
    return compare_values(">=", left, right, line, col)


def op_bit_and(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left & right
    return bitwise_values("&", left, right, line, col)


def op_bit_or(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left | right
    return bitwise_values("|", left, right, line, col)


def op_bit_xor(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int:
        return left ^ right
    return bitwise_values("^", left, right, line, col)


def op_lshift(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int and right >= 0:
        return left << right
    return bitwise_values("<<", left, right, line, col)


def op_rshift(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if type(left) is int and type(right) is int and right >= 0:
        return left >> right
    return bitwise_values(">>", left, right, line, col)


def op_in(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if isinstance(right, list):
        return any(values_equal(item, left) for item in right)
    return contains_values(left, right, line, col, "in")


def op_not_in(left: 'Any', right: 'Any', line: int = 0, col: int = 0) -> 'Any':
    if isinstance(right, list):
        return not any(values_equal(item, left) for item in right)
    return not contains_values(left, right, line, col, "not in")


# ---------------------------------------------------------------------------
# Built-in functions
# ---------------------------------------------------------------------------

def _check_argc(name: str, args: 'list[Any]', line: int, col: int, count: int) -> None:
    if len(args) != count:
        plural = "" if count == 1 else "s"
        raise BiboRuntimeError(
            f"'{name}' expects exactly {count} argument{plural}, but got {len(args)}.", line, col
        )


def builtin_print(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """print(...) -> write the arguments separated by spaces, then a newline."""
    vm.write(" ".join(format_value(arg) for arg in args) + "\n")
    return None


def builtin_input(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """input(prompt?) -> read one line from the user and return it as a string."""
    if len(args) > 1:
        raise BiboRuntimeError(f"'{name}' accepts at most 1 argument, but got {len(args)}.", line, col)
    if args:
        vm.write(format_value(args[0]))
        vm.flush()
    text = vm.stdin.readline()
    if text == "":
        raise BiboRuntimeError(
            "'input()' expected a line of text, but the input ended (EOF).", line, col
        )
    return text.rstrip("\r\n")


def builtin_len(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """len(text, list, map or set) -> number of characters, items or keys."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if isinstance(value, (str, list, dict, BiboSet, range)):
        return len(value)
    raise BiboRuntimeError(
        f"'len' expects a string, a list or a map, but got {type_label(value)}.", line, col
    )


def bibo_type_name(value: 'Any') -> str:
    """Fast Bibo type name for values (used by the generated type() fast path)."""
    kind = type(value)
    if kind is str:
        return "string"
    if kind is int or kind is float:
        return "number"
    if kind is bool:
        return "bool"
    if kind is list:
        return "list"
    if kind is range:
        return "range"
    if kind is dict:
        return "map"
    if value is None:
        return "null"
    if isinstance(value, BiboSet):
        return "set"
    if isinstance(value, _FUNCTION_CLASSES):
        return "function"
    if isinstance(value, Module):
        return "module"
    if is_number(value):
        return "number"
    return "unknown"


def builtin_type(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """type(value) -> 'number', 'string', 'bool', 'null', 'list', 'map', 'set', 'function' or 'module'."""
    _check_argc(name, args, line, col, 1)
    return bibo_type_name(args[0])


def builtin_str(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """str(value) -> the printed form of a value, as a string."""
    _check_argc(name, args, line, col, 1)
    return format_value(args[0])


def _parse_number_text(value: str) -> int | float | None:
    """Parse a string the same way num() does, or return None when it is not a number."""
    text = value.strip()
    try:
        if any(ch in text for ch in ".eE"):
            return float(text)
        return int(text)
    except ValueError:
        return None


def builtin_num(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """num(value) -> convert a string (or number) to a number."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if is_number(value):
        return value
    if isinstance(value, str):
        parsed = _parse_number_text(value)
        if parsed is not None:
            return parsed
        raise BiboRuntimeError(
            f"Cannot convert {quote_string(value)} to a number. Examples: num(\"42\") or num(\"3.14\")",
            line,
            col,
        )
    raise BiboRuntimeError(
        f"'num' can only convert numbers and strings, but got {type_label(value)}.", line, col
    )


def builtin_is_number(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """is_number(value) -> true if value is a number or a string that num() accepts."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if is_number(value):
        return True
    if isinstance(value, str):
        return _parse_number_text(value) is not None
    return False


def builtin_exit(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """exit(code?) -> stop the program with the given exit code (0 by default)."""
    if len(args) > 1:
        raise BiboRuntimeError(f"'exit' accepts at most 1 argument, but got {len(args)}.", line, col)
    code = 0
    if args:
        code = _whole_number(args[0], "exit", line, col)
    raise BiboExit(code)


def builtin_append(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """append(list, value) -> add value to the end of the list (changes the list in place)."""
    _check_argc(name, args, line, col, 2)
    target, value = args
    if not isinstance(target, list):
        raise BiboRuntimeError(
            f"'append' expects a list as its first argument, but got {type_label(target)}.", line, col
        )
    target.append(value)
    return None


def builtin_pop(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """pop(list) -> remove the last item from the list and return it."""
    _check_argc(name, args, line, col, 1)
    target = args[0]
    if not isinstance(target, list):
        raise BiboRuntimeError(f"'pop' expects a list, but got {type_label(target)}.", line, col)
    if not target:
        raise BiboRuntimeError("Cannot pop from an empty list.", line, col)
    return target.pop()


def builtin_set(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """set() -> empty set; set(list, string or set) -> a new set of its values."""
    if len(args) > 1:
        raise BiboRuntimeError(f"'{name}' accepts at most 1 argument, but got {len(args)}.", line, col)
    result = BiboSet()
    if args:
        source = args[0]
        if isinstance(source, (list, BiboSet)):
            items = list(source)
        elif isinstance(source, str):
            items = list(source)
        else:
            raise BiboRuntimeError(
                f"'set' expects a list, a string or a set, but got {type_label(source)}.", line, col
            )
        for item in items:
            result.add(item, line, col)
    return result


def _set_target(args: 'list[Any]', func_name: str, line: int, col: int) -> BiboSet:
    _check_argc(func_name, args, line, col, 2)
    target = args[0]
    if not isinstance(target, BiboSet):
        raise BiboRuntimeError(
            f"'{func_name}' expects a set as its first argument, but got {type_label(target)}.", line, col
        )
    return target


def builtin_add_set(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """add(set, value) -> add value to the set (changes the set in place)."""
    target = _set_target(args, "add", line, col)
    target.add(args[1], line, col)
    return None


def builtin_remove_set(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """remove(set, value) -> remove value from the set; error when it is missing."""
    target = _set_target(args, "remove", line, col)
    target.remove(args[1], line, col)
    return None


def builtin_discard_set(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """discard(set, value) -> remove value from the set if it is there."""
    target = _set_target(args, "discard", line, col)
    target.discard(args[1], line, col)
    return None


def _whole_number(value: 'Any', func_name: str, line: int, col: int) -> int:
    if not is_number(value):
        raise BiboRuntimeError(f"'{func_name}' expects numbers, but got {type_label(value)}.", line, col)
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(
                f"'{func_name}' expects whole numbers, but got {format_number(value)}.", line, col
            )
        return int(value)
    return value


def _range_triple(args: 'list[Any]', line: int, col: int, label: str = "range") -> tuple[int, int, int]:
    if not (1 <= len(args) <= 3):
        raise BiboRuntimeError(f"'{label}' expects 1 to 3 arguments, but got {len(args)}.", line, col)
    numbers = [_whole_number(arg, label, line, col) for arg in args]
    if len(numbers) == 1:
        start, stop, step = 0, numbers[0], 1
    elif len(numbers) == 2:
        start, stop, step = numbers[0], numbers[1], 1
    else:
        start, stop, step = numbers
    if step == 0:
        raise BiboRuntimeError(f"'{label}' step cannot be 0.", line, col)
    return start, stop, step


def builtin_lazy_range(vm: "VM", args: "list[Any]", line: int, col: int, name: str) -> range:
    """Create an immutable, reusable integer progression with constant storage."""
    result = range(*_range_triple(args, line, col, "lazy_range"))
    try:
        len(result)
    except OverflowError:
        raise BiboRuntimeError("'lazy_range' has too many elements.", line, col) from None
    return result


def builtin_range(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """range(stop), range(start, stop) or range(start, stop, step) -> a list of numbers."""
    start, stop, step = _range_triple(args, line, col)
    return list(range(start, stop, step))


def builtin_error(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """error(message) -> stop the program with a RuntimeError that shows message."""
    _check_argc(name, args, line, col, 1)
    raise BiboRuntimeError(format_value(args[0]), line, col)


def _optional_message(args: 'list[Any]', start: int) -> str | None:
    if len(args) > start:
        return format_value(args[start])
    return None


def _check_optional_argc(name: str, args: 'list[Any]', line: int, col: int, minimum: int, maximum: int) -> None:
    if not (minimum <= len(args) <= maximum):
        if minimum == maximum:
            plural = "" if minimum == 1 else "s"
            raise BiboRuntimeError(
                f"'{name}' expects exactly {minimum} argument{plural}, but got {len(args)}.", line, col
            )
        raise BiboRuntimeError(
            f"'{name}' expects {minimum} to {maximum} arguments, but got {len(args)}.", line, col
        )


def builtin_assert(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """assert(condition, message?) -> raise a test failure when condition is false."""
    _check_optional_argc(name, args, line, col, 1, 2)
    if not args[0]:
        raise BiboRuntimeError(_optional_message(args, 1) or "Assertion failed.", line, col)
    return None


def builtin_assert_true(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """assert_true(condition, message?) -> require a truthy value."""
    _check_optional_argc(name, args, line, col, 1, 2)
    if not args[0]:
        raise BiboRuntimeError(
            _optional_message(args, 1) or "Assertion failed: expected a true value, but got a false value.", line, col
        )
    return None


def builtin_assert_false(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """assert_false(condition, message?) -> require a falsey value."""
    _check_optional_argc(name, args, line, col, 1, 2)
    if args[0]:
        raise BiboRuntimeError(
            _optional_message(args, 1) or "Assertion failed: expected a false value, but got a true value.", line, col
        )
    return None


def builtin_assert_equal(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """assert_equal(actual, expected, message?) -> compare two Bibo values."""
    _check_optional_argc(name, args, line, col, 2, 3)
    if not values_equal(args[0], args[1]):
        message = _optional_message(args, 2) or (
            f"Assertion failed: expected {format_repr(args[1])}, got {format_repr(args[0])}."
        )
        raise BiboRuntimeError(message, line, col)
    return None


def builtin_assert_not_equal(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """assert_not_equal(actual, unexpected, message?) -> require two different values."""
    _check_optional_argc(name, args, line, col, 2, 3)
    if values_equal(args[0], args[1]):
        message = _optional_message(args, 2) or (
            f"Assertion failed: expected values to differ, but both are {format_repr(args[0])}."
        )
        raise BiboRuntimeError(message, line, col)
    return None


def builtin_fail(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """fail(message?) -> stop the current test as failed."""
    _check_optional_argc(name, args, line, col, 0, 1)
    raise BiboRuntimeError(_optional_message(args, 0) or "Test failed.", line, col)


def builtin_test(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """test(name, function) -> register a named test for 'bibo test'."""
    _check_argc(name, args, line, col, 2)
    if not isinstance(args[0], str):
        raise BiboRuntimeError(f"'test' expects a test name as a string, but got {type_label(args[0])}.", line, col)
    if not isinstance(args[1], _FUNCTION_CLASSES):
        raise BiboRuntimeError(f"'test' expects a function as its second argument, but got {type_label(args[1])}.", line, col)
    registry = getattr(vm, "test_registry", None)
    if registry is None:
        raise BiboRuntimeError(
            "'test' can only be used in test files run with 'bibo test'.", line, col
        )
    registry.append((args[0], args[1], line, col))
    return None


def raised_error(value: 'Any', line: int, col: int) -> BiboRuntimeError:
    """Build the error raised by a raise statement or the raise() built-in."""
    return error_from_value(value, line, col)


def builtin_raise(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """raise(value) -> stop or re-raise a caught error value."""
    _check_argc(name, args, line, col, 1)
    raise raised_error(args[0], line, col)


def error_member(target: BiboErrorValue, name: str, line: int, col: int) -> 'Any':
    """Read a structured field from a caught error value."""
    if name == "kind":
        return target.kind
    if name == "message":
        return target.message
    if name == "line":
        return target.line
    if name == "col":
        return target.col
    if name == "filename":
        return target.filename
    if name == "trace":
        return [
            {"function": function, "line": trace_line, "column": trace_col}
            for function, trace_line, trace_col in target.trace
        ]
    raise BiboRuntimeError(
        f"Error value has no member '{name}'. Available: kind, message, line, col, filename, trace.",
        line,
        col,
    )


# --- File helpers used by the files module ----------------------------------

def _path_arg(value: 'Any', name: str, line: int, col: int) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(
            f"'{name}' expects a file path as a string, but got {type_label(value)}.", line, col
        )
    return value


_ASCII_LOWER = "abcdefghijklmnopqrstuvwxyz"
_ASCII_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_TEXT_CASE = {
    "upper": str.maketrans(_ASCII_LOWER, _ASCII_UPPER),
    "lower": str.maketrans(_ASCII_UPPER, _ASCII_LOWER),
}


def builtin_text_op(vm, args, line, col, name):
    """Linear-time assembly and C-level searches for validated text wrappers."""
    if len(args) == 2 and isinstance(args[0], str) and isinstance(args[1], str):
        if args[0] in _TEXT_CASE:
            return args[1].translate(_TEXT_CASE[args[0]])
        op, source = args
        if op == "trim":
            return source.strip(" \t\n\r")
        if op == "trim_left":
            return source.lstrip(" \t\n\r")
        if op == "trim_right":
            return source.rstrip(" \t\n\r")
        if op == "words":
            import re
            return re.findall(r"[^ \t\r\n]+", source)
        if op == "reverse":
            return source[::-1]
        if op == "lines":
            parts = source.split("\n")
            if not parts[-1]:
                parts.pop()
            return [part.removesuffix("\r") for part in parts]
        if op == "casefold":
            return source.casefold()
        if op == "title":
            # Preserve the ASCII-only word boundaries and digit rule.
            import re
            return re.sub(r"[a-zA-Z]+", lambda m: (
                m[0].lower() if m.start() and source[m.start()-1] in "0123456789" else m[0].capitalize()
            ), source)
    if len(args) in (3, 4) and isinstance(args[1], str):
        op, source, value = args[:3]
        if op == "join" and isinstance(value, list):
            return source.join(item if isinstance(item, str) else format_value(item) for item in value)
        if isinstance(value, str):
            if op == "starts_with":
                return source.startswith(value)
            if op == "ends_with":
                return source.endswith(value)
            if op == "normalize":
                if value not in ("NFC", "NFD", "NFKC", "NFKD"):
                    raise BiboRuntimeError("text.normalize needs NFC, NFD, NFKC or NFKD.", line, col)
                import unicodedata
                return unicodedata.normalize(value, source)
            if op == "find":
                return source.find(value)
            if op == "count":
                return source.count(value)
            if op == "split" and value:
                return source.split(value)
            if op == "replace" and len(args) == 4 and isinstance(args[3], str):
                return source.replace(value, args[3])
    raise BiboRuntimeError("Invalid text operation.", line, col)


def builtin_game_mat4(vm, args, line, col, name):
    """Row-major 4x4 product. Keep the original accumulation order."""
    _check_argc(name, args, line, col, 2)
    a, b = args
    if not all(isinstance(m, list) and len(m) == 16 and all(is_number(x) for x in m) for m in args):
        raise BiboRuntimeError("game.mat4_multiply needs two 4x4 numeric matrices.", line, col)
    try:
        return [
            a[i] * b[j] + a[i+1] * b[4+j] + a[i+2] * b[8+j] + a[i+3] * b[12+j]
            for i in (0, 4, 8, 12) for j in range(4)
        ]
    except OverflowError:
        raise BiboRuntimeError("game.mat4_multiply numeric overflow.", line, col) from None


def builtin_unique(vm: "VM", args: "list[Any]", line: int, col: int, name: str) -> list:
    """Stable deduplication with Bibo equality, including true != 1."""
    _check_argc(name, args, line, col, 1)
    if not isinstance(args[0], list):
        raise BiboRuntimeError("lists.unique needs a list.", line, col)
    result = []
    scalars: set = set()
    complex_values: list = []
    for value in args[0]:
        kind = type(value)
        if kind is float and value != value:
            # Even the same NaN does not compare equal under values_equal.
            pass
        elif kind is int or kind is float or isinstance(value, str) or value is None or kind is bool:
            key = (bool, value) if kind is bool else value
            if key in scalars:
                continue
            scalars.add(key)
        else:
            if any(values_equal(prev, value) for prev in complex_values):
                continue
            complex_values.append(value)
        result.append(value)
    return result


def builtin_lists_reverse(vm, args, line, col, name):
    _check_argc(name, args, line, col, 1)
    if not isinstance(args[0], list):
        raise BiboRuntimeError("lists.reverse needs a list.", line, col)
    return args[0][::-1]


def builtin_maps_merge(vm, args, line, col, name):
    _check_argc(name, args, line, col, 2)
    return _map_arg(args[0], name, line, col) | _map_arg(args[1], name, line, col)


def stream_records(vm, records, callback, line, col, name):
    """Run one Bibo callback per record and stop on explicit false only."""
    if not isinstance(callback, _FUNCTION_CLASSES):
        raise BiboRuntimeError(f"{name} needs a callback function.", line, col)
    count = 0
    for item in records:
        count += 1
        if isinstance(callback, BuiltinFunction):
            result = callback.func(vm, [item], line, col, callback.name)
        else:
            result = vm.call_function(callback, [item], line, col)
        if result is False:
            break
    return count


def builtin_each_line(vm: "VM", args: "list[Any]", line: int, col: int, name: str) -> int:
    """Yield UTF-8 lines without terminators. Only an explicit false stops early."""
    _check_argc(name, args, line, col, 2)
    path = _path_arg(args[0], "files.each_line", line, col)
    callback = args[1]
    if not isinstance(callback, _FUNCTION_CLASSES):
        raise BiboRuntimeError("files.each_line needs a callback function.", line, col)
    try:
        with open(path, encoding="utf-8") as handle:
            records = (text.removesuffix("\n") for text in handle)
            return stream_records(vm, records, callback, line, col, "files.each_line")
    except UnicodeDecodeError:
        raise BiboRuntimeError(f"File '{path}' is not valid UTF-8 text.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(f"Could not read file '{path}': {error}.", line, col) from None


def builtin_read_file(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_read_file(path) -> the whole file as text (UTF-8)."""
    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.read", line, col)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        raise BiboRuntimeError(f"File '{path}' was not found.", line, col) from None
    except UnicodeDecodeError:
        raise BiboRuntimeError(f"File '{path}' is not valid UTF-8 text.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not read file '{path}': {error.strerror or error}.", line, col
        ) from None


def _write_file_text(args: 'list[Any]', name: str, line: int, col: int) -> tuple[str, str]:
    _check_argc(name, args, line, col, 2)
    path = _path_arg(args[0], name, line, col)
    if not isinstance(args[1], str):
        raise BiboRuntimeError(
            f"'{name}' expects text as a string, but got {type_label(args[1])}.", line, col
        )
    return path, args[1]


def builtin_write_file(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_write_file(path, text) -> create or replace a file with the given text (UTF-8)."""
    path, text = _write_file_text(args, "files.write", line, col)
    try:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not write file '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_read_file_bytes(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_read_file_bytes(path) -> the whole file as a list of byte values 0-255."""
    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.read_bytes", line, col)
    try:
        with open(path, "rb") as handle:
            return list(handle.read())
    except FileNotFoundError:
        raise BiboRuntimeError(f"File '{path}' was not found.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not read file '{path}': {error.strerror or error}.", line, col
        ) from None


def _bytes_arg(args: 'list[Any]', name: str, line: int, col: int, index: int = 1) -> bytes:
    value = args[index]
    if not isinstance(value, list):
        raise BiboRuntimeError(
            f"'{name}' expects a list of byte values (0-255), but got {type_label(value)}.", line, col
        )
    result = bytearray()
    for position, item in enumerate(value):
        if isinstance(item, bool) or not isinstance(item, int):
            raise BiboRuntimeError(
                f"'{name}' expects byte values (whole numbers 0-255), but item {position} is {type_label(item)}.",
                line,
                col,
            )
        if item < 0 or item > 255:
            raise BiboRuntimeError(
                f"'{name}' needs byte values between 0 and 255, but item {position} is {item}.",
                line,
                col,
            )
        result.append(item)
    return bytes(result)


def builtin_write_file_bytes(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_write_file_bytes(path, values) -> create or replace a file with raw bytes."""
    _check_argc(name, args, line, col, 2)
    path = _path_arg(args[0], "files.write_bytes", line, col)
    data = _bytes_arg(args, "files.write_bytes", line, col)
    try:
        with open(path, "wb") as handle:
            handle.write(data)
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not write file '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_append_file_bytes(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_append_file_bytes(path, values) -> append raw bytes to a file."""
    _check_argc(name, args, line, col, 2)
    path = _path_arg(args[0], "files.append_bytes", line, col)
    data = _bytes_arg(args, "files.append_bytes", line, col)
    try:
        with open(path, "ab") as handle:
            handle.write(data)
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not write file '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_append_file(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_append_file(path, text) -> add text to the end of a file, creating it if needed."""
    path, text = _write_file_text(args, "files.append", line, col)
    try:
        with open(path, "a", encoding="utf-8", newline="") as handle:
            handle.write(text)
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not write file '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_file_exists(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_file_exists(path) -> true when the path exists."""
    import os

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.exists", line, col)
    try:
        return os.path.exists(path)
    except OSError:
        return False


def builtin_is_file(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_is_file(path) -> true when the path is an existing file."""
    import os

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.is_file", line, col)
    try:
        return os.path.isfile(path)
    except OSError:
        return False


def builtin_is_dir(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_is_dir(path) -> true when the path is an existing folder."""
    import os

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.is_dir", line, col)
    try:
        return os.path.isdir(path)
    except OSError:
        return False


def builtin_make_dir(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_make_dir(path) -> create a folder and any missing parent folders."""
    import os

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.make_dir", line, col)
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not create folder '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_remove_path(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_remove_path(path) -> remove a file or a folder with everything inside it."""
    import os
    import shutil

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.remove", line, col)
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
    except FileNotFoundError:
        raise BiboRuntimeError(f"Path '{path}' was not found.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not remove '{path}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_copy_file(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_copy_file(source, target) -> copy a file, creating the target folder if needed."""
    import os
    import shutil

    _check_argc(name, args, line, col, 2)
    source = _path_arg(args[0], "files.copy", line, col)
    target = _path_arg(args[1], "files.copy", line, col)
    try:
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        shutil.copyfile(source, target)
    except FileNotFoundError:
        raise BiboRuntimeError(f"File '{source}' was not found.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not copy '{source}' to '{target}': {error.strerror or error}.", line, col
        ) from None
    return None


def builtin_list_dir(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    """_list_dir(path) -> sorted names of the files and folders inside a folder."""
    import os

    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.list_dir", line, col)
    try:
        return sorted(os.listdir(path))
    except FileNotFoundError:
        raise BiboRuntimeError(f"Folder '{path}' was not found.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not list folder '{path}': {error.strerror or error}.", line, col
        ) from None


# --- Map helpers used by the maps module ------------------------------------

def _map_arg(value: 'Any', name: str, line: int, col: int) -> 'dict[str, Any]':
    if not isinstance(value, dict):
        raise BiboRuntimeError(f"'{name}' expects a map, but got {type_label(value)}.", line, col)
    return value


def builtin_map_keys(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    _check_argc(name, args, line, col, 1)
    return list(_map_arg(args[0], "maps.keys", line, col).keys())


def builtin_map_values(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    _check_argc(name, args, line, col, 1)
    return list(_map_arg(args[0], "maps.values", line, col).values())


def builtin_map_items(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    _check_argc(name, args, line, col, 1)
    return [[key, value] for key, value in _map_arg(args[0], "maps.items", line, col).items()]


def builtin_map_remove(vm: "VM", args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
    _check_argc(name, args, line, col, 2)
    target = _map_arg(args[0], "maps.remove", line, col)
    key = map_key(args[1], line, col)
    if key not in target:
        raise BiboRuntimeError(f"Key '{key}' was not found in the map.", line, col)
    return target.pop(key)


def _lazy_module_builtin(module_name: str, function_name: str) -> 'Callable[..., Any]':
    """Load standard-library helper modules only when a program uses them."""
    module = None

    def call(vm: 'Any', args: 'list[Any]', line: int, col: int, name: str) -> 'Any':
        nonlocal module
        if module is None:
            module = __import__("bibo." + module_name, fromlist=[function_name])
        return getattr(module, function_name)(vm, args, line, col, name)

    return call


def _lazy_web_builtin(function_name: str) -> 'Callable[..., Any]':
    """Load the web helpers only when a program actually imports `web`."""
    return _lazy_module_builtin("websupport", function_name)


BUILTINS: 'dict[str, Callable[["VM", list[Any], int, int, str], Any]]' = {
    "print": builtin_print,
    "input": builtin_input,
    "len": builtin_len,
    "type": builtin_type,
    "str": builtin_str,
    "num": builtin_num,
    "is_number": builtin_is_number,
    "append": builtin_append,
    "pop": builtin_pop,
    "set": builtin_set,
    "add": builtin_add_set,
    "remove": builtin_remove_set,
    "discard": builtin_discard_set,
    "range": builtin_range,
    "lazy_range": builtin_lazy_range,
    "error": builtin_error,
    "raise": builtin_raise,
    "assert": builtin_assert,
    "assert_true": builtin_assert_true,
    "assert_false": builtin_assert_false,
    "assert_equal": builtin_assert_equal,
    "assert_not_equal": builtin_assert_not_equal,
    "fail": builtin_fail,
    "test": builtin_test,
    "exit": builtin_exit,
    # Private helpers for the standard library modules.
    "_read_file": builtin_read_file,
    "_lists_reverse": builtin_lists_reverse,
    "_maps_merge": builtin_maps_merge,
    "_paths_join": _lazy_module_builtin("pathsmodule", "builtin_paths_join"),
    "_paths_normalize": _lazy_module_builtin("pathsmodule", "builtin_paths_normalize"),
    "_paths_name": _lazy_module_builtin("pathsmodule", "builtin_paths_name"),
    "_paths_parent": _lazy_module_builtin("pathsmodule", "builtin_paths_parent"),
    "_paths_extension": _lazy_module_builtin("pathsmodule", "builtin_paths_extension"),
    "_paths_stem": _lazy_module_builtin("pathsmodule", "builtin_paths_stem"),
    "_paths_is_absolute": _lazy_module_builtin("pathsmodule", "builtin_paths_is_absolute"),
    "_file_lines": _lazy_module_builtin("pathsmodule", "builtin_file_lines"),
    "_file_size": _lazy_module_builtin("pathsmodule", "builtin_file_size"),
    "_csv_parse": _lazy_module_builtin("csvmodule", "builtin_parse"),
    "_csv_stringify": _lazy_module_builtin("csvmodule", "builtin_stringify"),
    "_csv_each_row": _lazy_module_builtin("csvmodule", "builtin_each_row"),
    "_json_each_line": _lazy_module_builtin("jsonmodule", "builtin_each_line"),
    "_time_utc_iso": _lazy_module_builtin("timemodule", "builtin_utc_iso"),
    "_time_parse_iso": _lazy_module_builtin("timemodule", "builtin_parse_iso"),
    "_math_idiv": _lazy_module_builtin("mathmodule", "builtin_idiv"),
    "_math_hypot": _lazy_module_builtin("mathmodule", "builtin_hypot"),
    "_math_is_close": _lazy_module_builtin("mathmodule", "builtin_is_close"),
    "_net_recv_exact": _lazy_module_builtin("netmodule", "builtin_recv_exact"),
    "_lists_unique": builtin_unique,
    "_text_op": builtin_text_op,
    "_game_mat4": builtin_game_mat4,
    "_web_resolve": _lazy_web_builtin("builtin_resolve"),
    "_web_query_string": _lazy_web_builtin("builtin_query_string"),
    "_each_line": builtin_each_line,
    "_write_file": builtin_write_file,
    "_append_file": builtin_append_file,
    "_read_file_bytes": builtin_read_file_bytes,
    "_write_file_bytes": builtin_write_file_bytes,
    "_append_file_bytes": builtin_append_file_bytes,
    "_file_exists": builtin_file_exists,
    "_is_file": builtin_is_file,
    "_is_dir": builtin_is_dir,
    "_make_dir": builtin_make_dir,
    "_remove_path": builtin_remove_path,
    "_copy_file": builtin_copy_file,
    "_list_dir": builtin_list_dir,
    "_map_keys": builtin_map_keys,
    "_map_values": builtin_map_values,
    "_map_items": builtin_map_items,
    "_map_remove": builtin_map_remove,
    # Private helpers for the web module (loaded lazily).
    "_web_escape": _lazy_web_builtin("builtin_escape"),
    "_web_json_encode": _lazy_web_builtin("builtin_json_encode"),
    "_web_json_parse": _lazy_web_builtin("builtin_json_parse"),
    "_web_today": _lazy_web_builtin("builtin_today"),
    "_web_request": _lazy_web_builtin("builtin_request"),
    "_web_fetch": _lazy_web_builtin("builtin_fetch"),
    "_web_serve": _lazy_web_builtin("builtin_serve"),
    "_web_wsgi": _lazy_web_builtin("builtin_wsgi"),
    "_web_render": _lazy_web_builtin("builtin_render"),
    "_web_render_file": _lazy_web_builtin("builtin_render_file"),
    "_web_cookie": _lazy_web_builtin("builtin_cookie"),
    "_web_validate_response": _lazy_web_builtin("builtin_validate_response"),
    "_web_session_load": _lazy_web_builtin("builtin_session_load"),
    "_web_session_save": _lazy_web_builtin("builtin_session_save"),
    "_web_static": _lazy_web_builtin("builtin_static"),
    "_web_save_upload": _lazy_web_builtin("builtin_save_upload"),
    "_web_upload_text": _lazy_web_builtin("builtin_upload_text"),
    "_web_body_size": _lazy_web_builtin("builtin_body_size"),
    "_web_secret_token": _lazy_web_builtin("builtin_secret_token"),
    "_web_tokens_match": _lazy_web_builtin("builtin_tokens_match"),
    "_web_password_hash": _lazy_web_builtin("builtin_password_hash"),
    "_web_verify_password": _lazy_web_builtin("builtin_verify_password"),
    # Private helpers for the json and time modules (loaded lazily).
    "_json_parse": _lazy_module_builtin("jsonmodule", "builtin_parse"),
    "_json_stringify": _lazy_module_builtin("jsonmodule", "builtin_stringify"),
    "_time_timestamp": _lazy_module_builtin("timemodule", "builtin_timestamp"),
    "_time_today": _lazy_module_builtin("timemodule", "builtin_today"),
    "_time_now": _lazy_module_builtin("timemodule", "builtin_now"),
    "_time_clock": _lazy_module_builtin("timemodule", "builtin_clock"),
    "_time_sleep": _lazy_module_builtin("timemodule", "builtin_sleep"),
    # Private helpers for the sqlite module (loaded lazily).
    "_sqlite_open": _lazy_module_builtin("sqlitemodule", "builtin_open"),
    "_sqlite_execute": _lazy_module_builtin("sqlitemodule", "builtin_execute"),
    "_sqlite_execute_many": _lazy_module_builtin("sqlitemodule", "builtin_execute_many"),
    "_sqlite_each_row": _lazy_module_builtin("sqlitemodule", "builtin_each_row"),
    "_sqlite_query": _lazy_module_builtin("sqlitemodule", "builtin_query"),
    "_sqlite_begin": _lazy_module_builtin("sqlitemodule", "builtin_begin"),
    "_sqlite_commit": _lazy_module_builtin("sqlitemodule", "builtin_commit"),
    "_sqlite_rollback": _lazy_module_builtin("sqlitemodule", "builtin_rollback"),
    "_sqlite_busy_timeout": _lazy_module_builtin("sqlitemodule", "builtin_busy_timeout"),
    "_sqlite_last_id": _lazy_module_builtin("sqlitemodule", "builtin_last_id"),
    "_sqlite_close": _lazy_module_builtin("sqlitemodule", "builtin_close"),
    # Private helpers for the py module (loaded lazily).
    "_py_import": _lazy_module_builtin("pymodule", "builtin_import"),
    "_py_available": _lazy_module_builtin("pymodule", "builtin_available"),
    "_py_attr": _lazy_module_builtin("pymodule", "builtin_attr"),
    "_py_set_attr": _lazy_module_builtin("pymodule", "builtin_set_attr"),
    "_py_call": _lazy_module_builtin("pymodule", "builtin_call"),
    "_py_invoke": _lazy_module_builtin("pymodule", "builtin_invoke"),
    "_py_item": _lazy_module_builtin("pymodule", "builtin_item"),
    "_py_set_item": _lazy_module_builtin("pymodule", "builtin_set_item"),
    "_py_callback": _lazy_module_builtin("pymodule", "builtin_callback"),
    "_py_release": _lazy_module_builtin("pymodule", "builtin_release"),
    "_py_describe": _lazy_module_builtin("pymodule", "builtin_describe"),
    "_py_bytes": _lazy_module_builtin("pymodule", "builtin_bytes"),
    "_py_tuple": _lazy_module_builtin("pymodule", "builtin_tuple"),
    # Private helpers for the process module (loaded lazily).
    "_process_run": _lazy_module_builtin("processmodule", "builtin_run"),
    "_process_start": _lazy_module_builtin("processmodule", "builtin_start"),
    "_process_wait": _lazy_module_builtin("processmodule", "builtin_wait"),
    "_process_poll": _lazy_module_builtin("processmodule", "builtin_poll"),
    "_process_kill": _lazy_module_builtin("processmodule", "builtin_kill"),
    "_process_pid": _lazy_module_builtin("processmodule", "builtin_pid"),
    "_process_release": _lazy_module_builtin("processmodule", "builtin_release"),
    "_process_which": _lazy_module_builtin("processmodule", "builtin_which"),
    # Private helpers for the net module (loaded lazily).
    "_net_tcp_listen": _lazy_module_builtin("netmodule", "builtin_tcp_listen"),
    "_net_tcp_accept": _lazy_module_builtin("netmodule", "builtin_tcp_accept"),
    "_net_tcp_connect": _lazy_module_builtin("netmodule", "builtin_tcp_connect"),
    "_net_local_port": _lazy_module_builtin("netmodule", "builtin_local_port"),
    "_net_send": _lazy_module_builtin("netmodule", "builtin_send"),
    "_net_recv": _lazy_module_builtin("netmodule", "builtin_recv"),
    "_net_recv_text": _lazy_module_builtin("netmodule", "builtin_recv_text"),
    "_net_set_timeout": _lazy_module_builtin("netmodule", "builtin_set_timeout"),
    "_net_close": _lazy_module_builtin("netmodule", "builtin_close"),
    "_net_tls_context": _lazy_module_builtin("netmodule", "builtin_tls_context"),
    "_net_tls_wrap": _lazy_module_builtin("netmodule", "builtin_tls_wrap"),
    "_net_tls_accept": _lazy_module_builtin("netmodule", "builtin_tls_accept"),
    "_net_tls_connect": _lazy_module_builtin("netmodule", "builtin_tls_connect"),
    "_net_udp_socket": _lazy_module_builtin("netmodule", "builtin_udp_socket"),
    "_net_udp_send": _lazy_module_builtin("netmodule", "builtin_udp_send"),
    "_net_udp_recv": _lazy_module_builtin("netmodule", "builtin_udp_recv"),
    # Private helpers for the native module (loaded lazily).
    "_native_load": _lazy_module_builtin("nativemodule", "builtin_load"),
    "_native_function": _lazy_module_builtin("nativemodule", "builtin_function"),
    "_native_call": _lazy_module_builtin("nativemodule", "builtin_call"),
    "_native_struct": _lazy_module_builtin("nativemodule", "builtin_struct"),
    "_native_pointer": _lazy_module_builtin("nativemodule", "builtin_pointer"),
    "_native_array": _lazy_module_builtin("nativemodule", "builtin_array"),
    "_native_new": _lazy_module_builtin("nativemodule", "builtin_new"),
    "_native_get": _lazy_module_builtin("nativemodule", "builtin_get"),
    "_native_set": _lazy_module_builtin("nativemodule", "builtin_set"),
    "_native_item": _lazy_module_builtin("nativemodule", "builtin_item"),
    "_native_set_item": _lazy_module_builtin("nativemodule", "builtin_set_item"),
    "_native_address": _lazy_module_builtin("nativemodule", "builtin_address"),
    "_native_buffer": _lazy_module_builtin("nativemodule", "builtin_buffer"),
    "_native_bytes": _lazy_module_builtin("nativemodule", "builtin_bytes"),
    "_native_write": _lazy_module_builtin("nativemodule", "builtin_write"),
    "_native_read_value": _lazy_module_builtin("nativemodule", "builtin_read_value"),
    "_native_write_value": _lazy_module_builtin("nativemodule", "builtin_write_value"),
    "_native_callback": _lazy_module_builtin("nativemodule", "builtin_callback"),
    "_native_errno": _lazy_module_builtin("nativemodule", "builtin_errno"),
    "_native_set_errno": _lazy_module_builtin("nativemodule", "builtin_set_errno"),
    "_native_release": _lazy_module_builtin("nativemodule", "builtin_release"),
    # Private helpers for the media module (loaded lazily).
    "_media_wav_write": _lazy_module_builtin("mediamodule", "builtin_wav_write"),
    "_media_wav_info": _lazy_module_builtin("mediamodule", "builtin_wav_info"),
    "_media_wav_read": _lazy_module_builtin("mediamodule", "builtin_wav_read"),
    "_media_wav_tone": _lazy_module_builtin("mediamodule", "builtin_wav_tone"),
    "_media_parse_probe": _lazy_module_builtin("mediamodule", "builtin_parse_probe"),
    # Private helpers for the numeric module (loaded lazily).
    "_numeric_backend": _lazy_module_builtin("numericmodule", "builtin_backend"),
    "_numeric_release": _lazy_module_builtin("numericmodule", "builtin_release"),
    "_numeric_backends": _lazy_module_builtin("numericmodule", "builtin_backends"),
    "_numeric_available": _lazy_module_builtin("numericmodule", "builtin_available"),
    "_numeric_array": _lazy_module_builtin("numericmodule", "builtin_array"),
    "_numeric_zeros": _lazy_module_builtin("numericmodule", "builtin_zeros"),
    "_numeric_ones": _lazy_module_builtin("numericmodule", "builtin_ones"),
    "_numeric_shape": _lazy_module_builtin("numericmodule", "builtin_shape"),
    "_numeric_dtype": _lazy_module_builtin("numericmodule", "builtin_dtype"),
    "_numeric_tolist": _lazy_module_builtin("numericmodule", "builtin_tolist"),
    "_numeric_item": _lazy_module_builtin("numericmodule", "builtin_item"),
    "_numeric_matmul": _lazy_module_builtin("numericmodule", "builtin_matmul"),
    "_numeric_dot": _lazy_module_builtin("numericmodule", "builtin_dot"),
    "_numeric_add": _lazy_module_builtin("numericmodule", "builtin_add"),
    "_numeric_subtract": _lazy_module_builtin("numericmodule", "builtin_subtract"),
    "_numeric_multiply": _lazy_module_builtin("numericmodule", "builtin_multiply"),
    "_numeric_scale": _lazy_module_builtin("numericmodule", "builtin_scale"),
    "_numeric_transpose": _lazy_module_builtin("numericmodule", "builtin_transpose"),
    "_numeric_sum": _lazy_module_builtin("numericmodule", "builtin_sum"),
    "_numeric_mean": _lazy_module_builtin("numericmodule", "builtin_mean"),
    "_numeric_softmax": _lazy_module_builtin("numericmodule", "builtin_softmax"),
    "_numeric_gradient_step": _lazy_module_builtin("numericmodule", "builtin_gradient_step"),
    # Private helpers for the math module trigonometry (loaded lazily).
    "_math_sin": _lazy_module_builtin("mathmodule", "builtin_sin"),
    "_math_cos": _lazy_module_builtin("mathmodule", "builtin_cos"),
    "_math_tan": _lazy_module_builtin("mathmodule", "builtin_tan"),
    "_math_asin": _lazy_module_builtin("mathmodule", "builtin_asin"),
    "_math_acos": _lazy_module_builtin("mathmodule", "builtin_acos"),
    "_math_atan": _lazy_module_builtin("mathmodule", "builtin_atan"),
    "_math_atan2": _lazy_module_builtin("mathmodule", "builtin_atan2"),
    "_math_degrees": _lazy_module_builtin("mathmodule", "builtin_degrees"),
    "_math_radians": _lazy_module_builtin("mathmodule", "builtin_radians"),
}


# ---------------------------------------------------------------------------
# The virtual machine
# ---------------------------------------------------------------------------

def _arity_error(func: Function, got: int, line: int, col: int) -> None:
    """Raise the Bibo error for a function called with the wrong number of arguments."""
    min_args = func.min_args
    max_args = func.max_args
    if min_args == max_args:
        plural = "" if max_args == 1 else "s"
        raise BiboRuntimeError(
            f"Function '{func.name}' expects {max_args} argument{plural}, but got {got}.",
            line,
            col,
        )
    if got < min_args:
        plural = "" if min_args == 1 else "s"
        raise BiboRuntimeError(
            f"Function '{func.name}' expects at least {min_args} argument{plural}, but got {got}.",
            line,
            col,
        )
    plural = "" if max_args == 1 else "s"
    raise BiboRuntimeError(
        f"Function '{func.name}' expects at most {max_args} argument{plural}, but got {got}.",
        line,
        col,
    )


def check_user_args(func: Function, args: 'list[Any]', line: int, col: int) -> 'list[Any]':
    """Check a call to a Bibo function and fill in default parameter values."""
    got = len(args)
    if got < func.min_args or got > func.max_args:
        _arity_error(func, got, line, col)
    if got < func.max_args:
        args = list(args) + list(func.defaults[got - func.min_args :])
    return args


# ---------------------------------------------------------------------------
# Helpers used by the generated Python code (pybackend.py)
# ---------------------------------------------------------------------------

def make_function(func: 'Callable[..., Any]', name: str, params: list[str], min_args: int) -> 'Any':
    """Mark a generated Python function as a first-class Bibo function.

    The function object itself is returned (no wrapper), so generated call
    sites can call it directly. Its Bibo name, parameters and arity limits
    live as attributes on the function.
    """
    func.name = name
    func.params = list(params)
    func.min_args = min_args
    func.max_args = len(params)
    return func


def depth_error(line: int, col: int) -> 'Any':
    """Raise Bibo's recursion-limit error (used by specialized int functions)."""
    raise BiboRuntimeError(RECURSION_MESSAGE, line, col)


def call_value(
    engine: 'Any', callee: 'Any', args: 'tuple[Any, ...]', call_name: str | None, line: int, col: int
) -> 'Any':
    """Call any Bibo value from generated Python code."""
    if type(callee) is _PyFunctionType:
        nargs = len(args)
        if nargs < callee.min_args or nargs > callee.max_args:
            _arity_error(callee, nargs, line, col)
        depth = engine.depth + 1
        if depth > MAX_CALL_DEPTH:
            raise BiboRuntimeError(RECURSION_MESSAGE, line, col)
        engine.depth = depth
        try:
            return callee(*args)
        finally:
            engine.depth = depth - 1
    if isinstance(callee, BuiltinFunction):
        return callee.func(engine, args, line, col, call_name or callee.name)  # type: ignore[arg-type]
    target = f"'{call_name}'" if call_name else "This value"
    raise BiboRuntimeError(
        f"{target} is not a function (it is {type_label(callee)}). Only functions can be called.",
        line,
        col,
    )


def iter_for(value: 'Any', line: int, col: int) -> 'Any':
    """Iterator for a Bibo for loop over a list, string, map or set."""
    if isinstance(value, (list, str, dict, BiboSet, range)):
        return iter(value)
    raise BiboRuntimeError(
        f"'for' can only loop over a list, a string or a map, but got {type_label(value)}.",
        line,
        col,
    )


def range_iter(line: int, col: int, *args: 'Any') -> 'Any':
    """Lazy range iterator for the optimized 'for n in range(...)' path."""
    start, stop, step = _range_triple(list(args), line, col)
    return iter(range(start, stop, step))


def unpack(value: 'Any', count: int, line: int, col: int) -> 'Any':
    if not isinstance(value, list):
        raise BiboRuntimeError(
            f"Only a list can be unpacked into variables, but got {type_label(value)}.",
            line,
            col,
        )
    if len(value) != count:
        raise BiboRuntimeError(
            f"Cannot unpack a list of {len(value)} items into {count} variables.",
            line,
            col,
        )
    return value


def build_map(pairs: 'tuple[tuple[Any, Any], ...]', line: int, col: int) -> 'dict[str, Any]':
    new_map: 'dict[str, Any]' = {}
    for key, value in pairs:
        new_map[map_key(key, line, col)] = value
    return new_map


def build_set(items: 'tuple[Any, ...]', line: int, col: int) -> BiboSet:
    """Build a set literal; values that cannot be set items give a friendly error."""
    new_set = BiboSet()
    for item in items:
        new_set.add(item, line, col)
    return new_set
