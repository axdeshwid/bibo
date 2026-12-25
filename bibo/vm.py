"""Bibo virtual machine: executes the bytecode produced by compiler.py.

The VM is a stack machine. Values are plain Python objects (numbers, strings,
booleans, None, lists, dicts for maps, function objects and modules). Each
function call gets a frame with a list of local slots; nested functions keep a
link to the frame where they were created, which is how closures work. Calls
are handled inside one loop with an explicit call stack, so the Python stack
is not used up. try/catch handlers are recorded on a small handler stack and
restore the frame, operand stack and call stack when a runtime error happens.

Modules are .bibo files loaded once per VM. Importing looks in the standard
library (bibo/lib) first and then next to the program file. Each module runs in
its own globals and exports the names that do not start with '_'. Module
functions keep that globals dict, so they can still read and change the
module's own state after the import has finished.

Bibo's operators are friendly rather than strict:
- '+' adds numbers, joins lists, and turns the other side into text when
  either side is a string: "age: " + 18  ->  "age: 18"
- '*' multiplies numbers and can repeat a string or list: "ab" * 3  ->  "ababab"
- 'in' checks list items, pieces of text and map keys
- any value can be used as a condition: 0, "", [], {}, null and false are
  false, everything else is true.
"""

from __future__ import annotations

import difflib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, TextIO

from . import ast_nodes as ast
from . import bytecode as bc
from .bytecode import (
    ADD,
    BUILD_LIST,
    BUILD_MAP,
    CALL,
    CALL_GLOBAL,
    DIV,
    DUP_TWO,
    ECHO,
    EQ,
    FOR_ITER,
    GET_ITER,
    GET_RANGE_ITER,
    IN,
    LOAD_SLICE,
    NOT_IN,
    POP_TRY,
    POW,
    ROT3,
    SETUP_TRY,
    UNPACK,
    GLOBAL_CONST_BINOP,
    GLOBAL_CONST_UPDATE,
    GLOBAL_GLOBAL_BINOP,
    GLOBAL_GLOBAL_UPDATE,
    GT,
    GE,
    HALT,
    IMPORT,
    IMPORT_FROM,
    JUMP,
    JUMP_IF_FALSE,
    JUMP_IF_TRUE,
    LE,
    LOAD_ATTR,
    LOAD_CONST,
    LOAD_FREE,
    LOAD_GLOBAL_CALL,
    LOAD_LOCAL,
    LOAD_INDEX,
    LOAD_GLOBAL,
    LOCAL_CONST_BINOP,
    LOCAL_CONST_UPDATE,
    LOCAL_LOCAL_BINOP,
    LOCAL_LOCAL_UPDATE,
    LT,
    MAKE_FUNCTION,
    MOD,
    MUL,
    NE,
    NEG,
    NOT,
    POP_JUMP_IF_FALSE,
    POP_TOP,
    RETURN,
    STORE_GLOBAL,
    STORE_LOCAL,
    STORE_INDEX,
    SUB,
    Code,
)
from .compiler import compile_program
from .errors import BiboError, BiboExit, BiboRuntimeError
from .lexer import Lexer
from .parser import Parser

UNBOUND = object()  # marks a local slot that has not been assigned yet
MAX_CALL_DEPTH = 1000  # Bibo function calls can be nested this many times


# ---------------------------------------------------------------------------
# Runtime values
# ---------------------------------------------------------------------------

def is_number(value: Any) -> bool:
    """True for int/float but not bool (in Python, bool is a subclass of int)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class Frame:
    """One function call: local slots plus a link to the enclosing frame."""

    __slots__ = ("locals", "parent")

    def __init__(self, locals_: list[Any], parent: "Frame | None") -> None:
        self.locals = locals_
        self.parent = parent


class Function:
    """A function defined with 'fn' in Bibo code."""

    __slots__ = ("name", "params", "code", "closure", "globals", "defaults")

    def __init__(
        self, code: Code, closure: "Frame | None", globals_: dict[str, Any], defaults: tuple[Any, ...] = ()
    ) -> None:
        self.name = code.name
        self.params = code.params
        self.code = code
        self.closure = closure
        # The global names of the module where this function was defined.
        self.globals = globals_
        # Values for the last len(defaults) parameters.
        self.defaults = tuple(defaults)


class Module:
    """A loaded Bibo module: its public top-level names and its file."""

    __slots__ = ("name", "members", "path")

    def __init__(self, name: str, members: dict[str, Any], path: Path) -> None:
        self.name = name
        self.members = members
        self.path = path

    def get_member(self, name: str, line: int, col: int) -> Any:
        if name in self.members:
            return self.members[name]
        available = ", ".join(sorted(self.members))
        hint = f" Available: {available}." if available else ""
        suggestion = ""
        if name.startswith("_"):
            hint = " Names starting with '_' are private to the module."
        else:
            close = difflib.get_close_matches(name, list(self.members), n=1, cutoff=0.7)
            if close:
                suggestion = f" Did you mean '{close[0]}'?"
        raise BiboRuntimeError(f"Module '{self.name}' has no member '{name}'.{suggestion}{hint}", line, col)


@dataclass
class BuiltinFunction:
    """A function built into the language (print, input, ...)."""

    name: str
    func: Callable[["VM", list[Any], int, int, str], Any]


def type_label(value: Any) -> str:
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
    if isinstance(value, (BuiltinFunction, Function)):
        return "a function"
    if isinstance(value, Module):
        return "a module"
    return "an unknown value"


def format_number(value: int | float) -> str:
    if isinstance(value, float):
        # Show 6 / 2 as 3 instead of 3.0, but keep 2.5 as 2.5.
        if value.is_integer() and abs(value) < 1e16:
            return str(int(value))
        return str(value)
    return str(value)


def format_value(value: Any) -> str:
    """How a value looks on screen. Used by 'print' and 'str()'."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if is_number(value):
        return format_number(value)
    if isinstance(value, str):
        return value
    if isinstance(value, (list, dict)):
        return format_repr(value)
    if isinstance(value, BuiltinFunction):
        return f"<function {value.name}>"
    if isinstance(value, Function):
        return f"<function {value.name}({', '.join(value.params)})>"
    if isinstance(value, Module):
        return f"<module {value.name}>"
    return str(value)


def format_repr(value: Any) -> str:
    """How a value looks inside a list or map, or as a REPL result: strings get quotes."""
    if isinstance(value, str):
        return quote_string(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_repr(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{quote_string(k)}: {format_repr(v)}" for k, v in value.items()) + "}"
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


def echo_value(value: Any) -> str:
    """How the REPL echoes a value. Strings are shown in quotes."""
    if isinstance(value, str):
        return quote_string(value)
    return format_value(value)


def values_equal(a: Any, b: Any) -> bool:
    """Equality in Bibo: values of different types are never equal (1 == true is false)."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if is_number(a) and is_number(b):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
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
    if isinstance(a, (BuiltinFunction, Function, Module)) or isinstance(
        b, (BuiltinFunction, Function, Module)
    ):
        return a is b
    return False


# ---------------------------------------------------------------------------
# Operators with Bibo's friendly rules
# ---------------------------------------------------------------------------
# (line and col are 0 here; the VM fills them in when an error reaches it)

def add_values(left: Any, right: Any, line: int, col: int) -> Any:
    """Numbers add, lists join, and if either side is a string both become text."""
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


def mul_values(left: Any, right: Any, line: int, col: int) -> Any:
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


def sub_values(left: Any, right: Any, line: int, col: int) -> Any:
    if is_number(left) and is_number(right):
        return left - right
    raise BiboRuntimeError(
        f"'-' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
    )


def div_values(left: Any, right: Any, line: int, col: int) -> Any:
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'/' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    if right == 0:
        raise BiboRuntimeError("Division by zero is not allowed.", line, col)
    return left / right


def mod_values(left: Any, right: Any, line: int, col: int) -> Any:
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'%' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    if right == 0:
        raise BiboRuntimeError("Cannot take a modulo (%) with a divisor of 0.", line, col)
    return left % right


def compare_values(op: str, left: Any, right: Any, line: int, col: int) -> bool:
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


def neg_value(value: Any, line: int, col: int) -> Any:
    if not is_number(value):
        raise BiboRuntimeError(f"Unary '-' works only on numbers, but got {type_label(value)}.", line, col)
    return -value


def resolve_index(index: Any, length: int, kind: str, line: int, col: int) -> int:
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


def map_key(key: Any, line: int, col: int) -> str:
    """Map keys in Bibo are always strings."""
    if not isinstance(key, str):
        raise BiboRuntimeError(f"Map keys must be strings, but got {type_label(key)}.", line, col)
    return key


def index_value(target: Any, index: Any, line: int, col: int) -> Any:
    if isinstance(target, list):
        return target[resolve_index(index, len(target), "List", line, col)]
    if isinstance(target, str):
        return target[resolve_index(index, len(target), "String", line, col)]
    if isinstance(target, dict):
        key = map_key(index, line, col)
        if key not in target:
            raise BiboRuntimeError(f"Key '{key}' was not found in the map.", line, col)
        return target[key]
    raise BiboRuntimeError(
        f"Cannot index {type_label(target)}. Only lists, strings and maps can be indexed.", line, col
    )


def store_index(target: Any, index: Any, value: Any, line: int, col: int) -> None:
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


def _slice_bound(value: Any, line: int, col: int) -> int | None:
    if value is None:
        return None
    if not is_number(value):
        raise BiboRuntimeError(f"Slice bounds must be whole numbers, but got {type_label(value)}.", line, col)
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(f"Slice bounds must be whole numbers, but got {format_number(value)}.", line, col)
        return int(value)
    return value


def slice_value(target: Any, start: Any, end: Any, line: int, col: int) -> Any:
    """Return target[start:end] for a list or a string (negative positions allowed)."""
    if not isinstance(target, (list, str)):
        raise BiboRuntimeError(
            f"Cannot slice {type_label(target)}. Only lists and strings can be sliced.", line, col
        )
    start_index = _slice_bound(start, line, col)
    end_index = _slice_bound(end, line, col)
    return target[start_index:end_index]


def power_values(left: Any, right: Any, line: int, col: int) -> Any:
    if not (is_number(left) and is_number(right)):
        raise BiboRuntimeError(
            f"'**' needs two numbers, but got {type_label(left)} and {type_label(right)}.", line, col
        )
    try:
        result = left ** right
    except ZeroDivisionError:
        raise BiboRuntimeError("Cannot raise 0 to a negative power.", line, col) from None
    if isinstance(result, complex):
        raise BiboRuntimeError("'**' cannot take a negative number to a fractional power.", line, col)
    return result


def contains_values(left: Any, right: Any, line: int, col: int, op_label: str = "in") -> bool:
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
    raise BiboRuntimeError(
        f"'{op_label}' needs a list, a string or a map on the right, but got {type_label(right)}.", line, col
    )


def _suggestion(name: str, candidates: Any) -> str:
    close = difflib.get_close_matches(name, [c for c in candidates if not c.startswith("_")], n=1, cutoff=0.7)
    return f" Did you mean '{close[0]}'?" if close else ""


def undefined_variable_message(name: str, global_values: dict[str, Any]) -> str:
    return (
        f"Variable '{name}' is not defined. Create it first with '{name} = ...'."
        + _suggestion(name, global_values.keys())
    )


def undefined_function_message(name: str, global_values: dict[str, Any]) -> str:
    public = [b for b in BUILTINS if not b.startswith("_")]
    return (
        f"Function '{name}' is not defined. Built-in functions: {', '.join(public)}"
        + _suggestion(name, global_values.keys())
    )


# Fast paths for the fused superinstructions. Each one handles plain integers
# directly (the common case) and falls back to the general rules above.

def op_add(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left + right
    return add_values(left, right, 0, 0)


def op_sub(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left - right
    return sub_values(left, right, 0, 0)


def op_mul(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left * right
    return mul_values(left, right, 0, 0)


def op_eq(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left == right
    return values_equal(left, right)


def op_ne(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left != right
    return not values_equal(left, right)


def op_lt(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left < right
    return compare_values("<", left, right, 0, 0)


def op_le(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left <= right
    return compare_values("<=", left, right, 0, 0)


def op_gt(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left > right
    return compare_values(">", left, right, 0, 0)


def op_ge(left: Any, right: Any) -> Any:
    if type(left) is int and type(right) is int:
        return left >= right
    return compare_values(">=", left, right, 0, 0)


_BINOP_FUNCS: dict[int, Callable[[Any, Any], Any]] = {
    bc.ADD: op_add,
    bc.SUB: op_sub,
    bc.MUL: op_mul,
    bc.EQ: op_eq,
    bc.NE: op_ne,
    bc.LT: op_lt,
    bc.LE: op_le,
    bc.GT: op_gt,
    bc.GE: op_ge,
}


# ---------------------------------------------------------------------------
# Built-in functions
# ---------------------------------------------------------------------------

def _check_argc(name: str, args: list[Any], line: int, col: int, count: int) -> None:
    if len(args) != count:
        plural = "" if count == 1 else "s"
        raise BiboRuntimeError(
            f"'{name}' expects exactly {count} argument{plural}, but got {len(args)}.", line, col
        )


def builtin_print(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """print(...) -> write the arguments separated by spaces, then a newline."""
    vm.write(" ".join(format_value(arg) for arg in args) + "\n")
    return None


def builtin_input(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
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


def builtin_len(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """len(text, list or map) -> number of characters, items or keys."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if isinstance(value, (str, list, dict)):
        return len(value)
    raise BiboRuntimeError(f"'len' expects a string, a list or a map, but got {type_label(value)}.", line, col)


def builtin_type(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """type(value) -> 'number', 'string', 'bool', 'null', 'list', 'map', 'function' or 'module'."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if is_number(value):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "map"
    if isinstance(value, (BuiltinFunction, Function)):
        return "function"
    if isinstance(value, Module):
        return "module"
    return "unknown"


def builtin_str(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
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


def builtin_num(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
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


def builtin_is_number(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """is_number(value) -> true if value is a number or a string that num() accepts."""
    _check_argc(name, args, line, col, 1)
    value = args[0]
    if is_number(value):
        return True
    if isinstance(value, str):
        return _parse_number_text(value) is not None
    return False


def builtin_exit(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """exit(code?) -> stop the program with the given exit code (0 by default)."""
    if len(args) > 1:
        raise BiboRuntimeError(f"'exit' accepts at most 1 argument, but got {len(args)}.", line, col)
    code = 0
    if args:
        code = _whole_number(args[0], "exit", line, col)
    raise BiboExit(code)


def builtin_append(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """append(list, value) -> add value to the end of the list (changes the list in place)."""
    _check_argc(name, args, line, col, 2)
    target, value = args
    if not isinstance(target, list):
        raise BiboRuntimeError(
            f"'append' expects a list as its first argument, but got {type_label(target)}.", line, col
        )
    target.append(value)
    return None


def builtin_pop(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """pop(list) -> remove the last item from the list and return it."""
    _check_argc(name, args, line, col, 1)
    target = args[0]
    if not isinstance(target, list):
        raise BiboRuntimeError(f"'pop' expects a list, but got {type_label(target)}.", line, col)
    if not target:
        raise BiboRuntimeError("Cannot pop from an empty list.", line, col)
    return target.pop()


def _whole_number(value: Any, func_name: str, line: int, col: int) -> int:
    if not is_number(value):
        raise BiboRuntimeError(f"'{func_name}' expects numbers, but got {type_label(value)}.", line, col)
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(
                f"'{func_name}' expects whole numbers, but got {format_number(value)}.", line, col
            )
        return int(value)
    return value


def _range_triple(args: list[Any], line: int, col: int) -> tuple[int, int, int]:
    if not (1 <= len(args) <= 3):
        raise BiboRuntimeError(f"'range' expects 1 to 3 arguments, but got {len(args)}.", line, col)
    numbers = [_whole_number(arg, "range", line, col) for arg in args]
    if len(numbers) == 1:
        start, stop, step = 0, numbers[0], 1
    elif len(numbers) == 2:
        start, stop, step = numbers[0], numbers[1], 1
    else:
        start, stop, step = numbers
    if step == 0:
        raise BiboRuntimeError("'range' step cannot be 0.", line, col)
    return start, stop, step


def builtin_range(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """range(stop), range(start, stop) or range(start, stop, step) -> a list of numbers."""
    start, stop, step = _range_triple(args, line, col)
    return list(range(start, stop, step))


def builtin_error(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """error(message) -> stop the program with a RuntimeError that shows message."""
    _check_argc(name, args, line, col, 1)
    raise BiboRuntimeError(format_value(args[0]), line, col)


# --- File helpers used by the files module ----------------------------------

def _path_arg(value: Any, name: str, line: int, col: int) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(
            f"'{name}' expects a file path as a string, but got {type_label(value)}.", line, col
        )
    return value


def builtin_read_file(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """_read_file(path) -> the whole file as text (UTF-8)."""
    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.read", line, col)
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise BiboRuntimeError(f"File '{path}' was not found.", line, col) from None
    except UnicodeDecodeError:
        raise BiboRuntimeError(f"File '{path}' is not valid UTF-8 text.", line, col) from None
    except OSError as error:
        raise BiboRuntimeError(
            f"Could not read file '{path}': {error.strerror or error}.", line, col
        ) from None


def _write_file_text(args: list[Any], name: str, line: int, col: int) -> tuple[str, str]:
    _check_argc(name, args, line, col, 2)
    path = _path_arg(args[0], name, line, col)
    if not isinstance(args[1], str):
        raise BiboRuntimeError(
            f"'{name}' expects text as a string, but got {type_label(args[1])}.", line, col
        )
    return path, args[1]


def builtin_write_file(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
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


def builtin_append_file(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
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


def builtin_file_exists(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    """_file_exists(path) -> true when the path exists."""
    _check_argc(name, args, line, col, 1)
    path = _path_arg(args[0], "files.exists", line, col)
    try:
        return Path(path).exists()
    except OSError:
        return False


# --- Map helpers used by the maps module ------------------------------------

def _map_arg(value: Any, name: str, line: int, col: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BiboRuntimeError(f"'{name}' expects a map, but got {type_label(value)}.", line, col)
    return value


def builtin_map_keys(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    _check_argc(name, args, line, col, 1)
    return list(_map_arg(args[0], "maps.keys", line, col).keys())


def builtin_map_values(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    _check_argc(name, args, line, col, 1)
    return list(_map_arg(args[0], "maps.values", line, col).values())


def builtin_map_items(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    _check_argc(name, args, line, col, 1)
    return [[key, value] for key, value in _map_arg(args[0], "maps.items", line, col).items()]


def builtin_map_remove(vm: "VM", args: list[Any], line: int, col: int, name: str) -> Any:
    _check_argc(name, args, line, col, 2)
    target = _map_arg(args[0], "maps.remove", line, col)
    key = map_key(args[1], line, col)
    if key not in target:
        raise BiboRuntimeError(f"Key '{key}' was not found in the map.", line, col)
    return target.pop(key)


BUILTINS: dict[str, Callable[["VM", list[Any], int, int, str], Any]] = {
    "print": builtin_print,
    "input": builtin_input,
    "len": builtin_len,
    "type": builtin_type,
    "str": builtin_str,
    "num": builtin_num,
    "is_number": builtin_is_number,
    "append": builtin_append,
    "pop": builtin_pop,
    "range": builtin_range,
    "error": builtin_error,
    "exit": builtin_exit,
    # Private helpers for the standard library modules.
    "_read_file": builtin_read_file,
    "_write_file": builtin_write_file,
    "_append_file": builtin_append_file,
    "_file_exists": builtin_file_exists,
    "_map_keys": builtin_map_keys,
    "_map_values": builtin_map_values,
    "_map_items": builtin_map_items,
    "_map_remove": builtin_map_remove,
}


# ---------------------------------------------------------------------------
# The virtual machine
# ---------------------------------------------------------------------------

def check_user_args(func: Function, args: list[Any], line: int, col: int) -> list[Any]:
    """Check a call to a Bibo function and fill in default parameter values."""
    max_args = len(func.params)
    min_args = max_args - len(func.defaults)
    got = len(args)
    if got < min_args or got > max_args:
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
    if got < max_args:
        args = list(args) + list(func.defaults[got - min_args :])
    return args


class VM:
    def __init__(
        self,
        stdout: TextIO | None = None,
        stdin: TextIO | None = None,
        echo: bool = False,
        base_dir: str | Path | None = None,
        argv: list[str] | None = None,
    ) -> None:
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stdin = stdin if stdin is not None else sys.stdin
        self.echo = echo
        # Where local modules are looked for. The command line passes the
        # folder of the running program; the REPL uses the current folder.
        self.base_dir = Path(base_dir) if base_dir is not None else Path.cwd()
        self.stdlib_dir = Path(__file__).resolve().parent / "lib"
        self.argv = list(argv or [])
        self.builtins: dict[str, Any] = {
            name: BuiltinFunction(name, func) for name, func in BUILTINS.items()
        }
        self.globals: dict[str, Any] = dict(self.builtins)
        # Command-line arguments passed to the script: bibo prog.bibo a b
        self.globals["args"] = list(self.argv)
        # Imported modules are cached by file path, so each module runs once.
        self.modules: dict[Path, Module] = {}
        self.loading: list[tuple[Path, str]] = []
        # The Code object that is running right now, used to report the right
        # file when an error comes from an imported module.
        self._active_code: Code | None = None

    # --- output helpers -----------------------------------------------------
    def write(self, text: str) -> None:
        self.stdout.write(text)

    def flush(self) -> None:
        self.stdout.flush()

    # --- modules --------------------------------------------------------------
    def find_module(self, name: str, line: int, col: int) -> Path:
        """Find name.bibo in the standard library first, then in the program folder.

        Standard library names are reserved: a local file called math.bibo does
        not replace the built-in math module.
        """
        candidates = [self.stdlib_dir / f"{name}.bibo", self.base_dir / f"{name}.bibo"]
        seen: set[Path] = set()
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            if resolved.is_file():
                return resolved
        available = sorted(path.stem for path in self.stdlib_dir.glob("*.bibo"))
        listing = ", ".join(available) if available else "none"
        raise BiboRuntimeError(
            f"Module '{name}' was not found. Use a standard library module ({listing}) "
            f"or put {name}.bibo in the program folder.",
            line,
            col,
        )

    @staticmethod
    def _attach_module_source(error: BiboError, path: Path, source: str) -> None:
        if error.filename is None:
            error.filename = str(path)
            error.source = source

    @staticmethod
    def _set_code_source(code: Code, filename: str, source: str) -> None:
        """Remember the module file on the module's code and all its functions."""
        code.filename = filename
        code.source = source
        for child in code.functions:
            VM._set_code_source(child, filename, source)

    def load_module(self, name: str, line: int, col: int) -> Module:
        """Load a module once, run its top-level code, and return its public names."""
        path = self.find_module(name, line, col)
        cached = self.modules.get(path)
        if cached is not None:
            return cached
        for index, (loading_path, _) in enumerate(self.loading):
            if loading_path == path:
                chain = " -> ".join([loaded for _, loaded in self.loading[index:]] + [name])
                raise BiboRuntimeError(f"Circular import: {chain}.", line, col)

        try:
            source = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            raise BiboRuntimeError(
                f"Module file '{path}' is not valid UTF-8. Save it with UTF-8 encoding.", line, col
            ) from None
        except OSError as error:
            raise BiboRuntimeError(f"Could not read module '{path}': {error}", line, col) from None

        self.loading.append((path, name))
        try:
            try:
                program = Parser(Lexer(source).tokenize()).parse()
            except BiboError as error:
                self._attach_module_source(error, path, source)
                raise

            # A module has its own global names. Built-ins are copied in so its
            # functions can call print, len, and so on.
            module_globals: dict[str, Any] = dict(self.builtins)
            code = compile_program(program, echo=False)
            self._set_code_source(code, str(path), source)
            try:
                self.run_code(code, None, module_globals)
            except BiboError as error:
                self._attach_module_source(error, path, source)
                raise
        finally:
            self.loading.pop()

        # Top-level names are public unless they start with '_'. Names that
        # still hold the built-in value are not exported; a module may define
        # its own function with a built-in name (files.append, for example).
        members = {
            key: value
            for key, value in module_globals.items()
            if not key.startswith("_")
            and (key not in self.builtins or value is not self.builtins[key])
        }
        module = Module(name, members, path)
        self.modules[path] = module
        return module

    def read_member(self, target: Any, name: str, line: int, col: int) -> Any:
        """Read target.name; for now only modules have members."""
        if isinstance(target, Module):
            return target.get_member(name, line, col)
        raise BiboRuntimeError(
            f"Cannot read member '{name}' from {type_label(target)}. Only modules have members.",
            line,
            col,
        )

    # --- running code ---------------------------------------------------------
    def run(self, program: ast.Program) -> Any:
        """Compile and execute a parsed program. Globals persist between calls (REPL)."""
        code = compile_program(program, echo=self.echo)
        return self.run_code(code, None)

    def call_function(self, func: Function, args: list[Any], line: int, col: int) -> Any:
        """Call a Bibo function directly from Python (not used by the VM loop)."""
        args = check_user_args(func, args, line, col)
        code = func.code
        local_values: list[Any] = [UNBOUND] * code.nlocals
        local_values[: len(args)] = args
        frame = Frame(local_values, func.closure)
        return self.run_code(code, frame, func.globals)

    def run_code(
        self, code: Code, frame: Frame | None, globals_dict: dict[str, Any] | None = None
    ) -> Any:
        """Run code and remember which module's file it came from if it fails."""
        previous_code = self._active_code
        self._active_code = code
        try:
            return self._run_loop(code, frame, globals_dict)
        except BiboError as error:
            active = self._active_code
            if error.filename is None and active is not None and active.filename is not None:
                error.filename = active.filename
                error.source = active.source
            raise
        finally:
            self._active_code = previous_code

    def _run_loop(
        self, code: Code, frame: Frame | None, globals_dict: dict[str, Any] | None = None
    ) -> Any:
        ops = code.ops
        positions = code.positions
        consts = code.consts
        functions = code.functions
        local_names = code.local_names
        global_values = self.globals if globals_dict is None else globals_dict
        if frame is None:
            # Top-level code normally uses globals, but the compiler may keep a
            # few hidden temporary values in local slots (chained comparisons).
            local_values: list[Any] = [UNBOUND] * code.nlocals
            parent_frame: Frame | None = None
        else:
            local_values = frame.locals
            parent_frame = frame.parent

        stack: list[Any] = []
        append = stack.append
        pop = stack.pop
        binops = _BINOP_FUNCS
        call_stack: list[tuple[Any, ...]] = []
        ip = 0
        total = len(ops)
        stack_base = 0

        try_handlers: list[tuple[Any, ...]] = []
        while ip < total:
            try:
                op, arg = ops[ip]
                ip += 1

                # --- hot instructions first ---------------------------------------
                if op == LOCAL_CONST_BINOP:
                    sub, slot, k = arg
                    left = local_values[slot]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    try:
                        append(binops[sub](left, consts[k]))
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == POP_JUMP_IF_FALSE:
                    if not pop():
                        ip = arg
                elif op == GLOBAL_CONST_BINOP:
                    sub, name, k = arg
                    try:
                        left = global_values[name]
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *positions[ip - 1],
                        ) from None
                    try:
                        append(binops[sub](left, consts[k]))
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == GLOBAL_GLOBAL_UPDATE:
                    sub, target, other = arg
                    try:
                        left = global_values[target]
                        right = global_values[other]
                    except KeyError as missing:
                        name = missing.args[0]
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *positions[ip - 1],
                        ) from None
                    try:
                        global_values[target] = binops[sub](left, right)
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == GLOBAL_CONST_UPDATE:
                    sub, name, k = arg
                    try:
                        left = global_values[name]
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *positions[ip - 1],
                        ) from None
                    try:
                        global_values[name] = binops[sub](left, consts[k])
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == CALL or op == CALL_GLOBAL:
                    line, col = positions[ip - 1]
                    if op == CALL:
                        argc, call_name = arg
                        if argc == 0:
                            args = []
                        elif argc == 1:
                            args = [pop()]
                        else:
                            args = stack[-argc:]
                            del stack[-argc:]
                        callee = pop()
                    else:
                        call_name, kind, data = arg
                        try:
                            callee = global_values[call_name]
                        except KeyError:
                            raise BiboRuntimeError(
                                undefined_function_message(call_name, global_values),
                                line,
                                col,
                            ) from None
                        if kind == 0:
                            args = []
                        elif kind == 1:
                            args = [consts[data]]
                        elif kind == 2:
                            value = local_values[data]
                            if value is UNBOUND:
                                raise BiboRuntimeError(
                                    f"Variable '{local_names[data]}' is not defined yet. "
                                    "Assign it before reading it.",
                                    line,
                                    col,
                                )
                            args = [value]
                        elif kind == 4:
                            try:
                                value = global_values[data]
                            except KeyError:
                                raise BiboRuntimeError(
                                    undefined_variable_message(data, global_values),
                                    line,
                                    col,
                                ) from None
                            args = [value]
                        else:  # kind == 3: the argument is 'local OP constant'
                            sub, slot, k = data
                            left = local_values[slot]
                            if left is UNBOUND:
                                raise BiboRuntimeError(
                                    f"Variable '{local_names[slot]}' is not defined yet. "
                                    "Assign it before reading it.",
                                    line,
                                    col,
                                )
                            try:
                                args = [binops[sub](left, consts[k])]
                            except BiboRuntimeError as error:
                                error.line, error.col = line, col
                                raise
                    if type(callee) is Function:
                        if len(call_stack) >= MAX_CALL_DEPTH:
                            raise BiboRuntimeError(
                                "Maximum recursion depth exceeded. Check that your function has a base case "
                                "that stops the recursion.",
                                line,
                                col,
                            )
                        callee_code = callee.code
                        args = check_user_args(callee, args, line, col)
                        new_locals: list[Any] = [UNBOUND] * callee_code.nlocals
                        new_locals[: len(args)] = args
                        # Everything currently on the operand stack belongs to the
                        # caller. The callee gets its own empty area on top; when it
                        # returns, leftovers (such as a 'for' iterator when returning
                        # from inside a loop) are removed before the result is pushed.
                        stack_base = len(stack)
                        call_stack.append(
                            (ops, positions, consts, functions, local_names, local_values,
                             frame, parent_frame, ip, total, stack_base, global_values,
                             self._active_code)
                        )
                        frame = Frame(new_locals, callee.closure)
                        parent_frame = callee.closure
                        local_values = new_locals
                        local_names = callee_code.local_names
                        ops = callee_code.ops
                        positions = callee_code.positions
                        consts = callee_code.consts
                        functions = callee_code.functions
                        global_values = callee.globals
                        self._active_code = callee_code
                        total = len(ops)
                        ip = 0
                    elif isinstance(callee, BuiltinFunction):
                        append(callee.func(self, args, line, col, call_name or callee.name))
                    else:
                        target = f"'{call_name}'" if call_name else "This value"
                        raise BiboRuntimeError(
                            f"{target} is not a function (it is {type_label(callee)}). "
                            "Only functions can be called.",
                            line,
                            col,
                        )
                elif op == RETURN:
                    result = pop()
                    if not call_stack:
                        return result
                    (
                        ops, positions, consts, functions, local_names, local_values,
                        frame, parent_frame, ip, total, stack_base, global_values,
                        self._active_code,
                    ) = call_stack.pop()
                    if len(stack) > stack_base:
                        del stack[stack_base:]
                    append(result)
                elif op == LOAD_LOCAL:
                    value = local_values[arg]
                    if value is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[arg]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    append(value)
                elif op == POW:
                    right = pop()
                    left = pop()
                    append(power_values(left, right, *positions[ip - 1]))
                elif op == IN:
                    right = pop()
                    left = pop()
                    append(contains_values(left, right, *positions[ip - 1], "in"))
                elif op == NOT_IN:
                    right = pop()
                    left = pop()
                    append(not contains_values(left, right, *positions[ip - 1], "not in"))
                elif op == BUILD_MAP:
                    line, col = positions[ip - 1]
                    new_map: dict[str, Any] = {}
                    if arg:
                        items = stack[-2 * arg:]
                        del stack[-2 * arg:]
                        for item_index in range(0, len(items), 2):
                            key = map_key(items[item_index], line, col)
                            new_map[key] = items[item_index + 1]
                    append(new_map)
                elif op == LOAD_SLICE:
                    end_value = pop()
                    start_value = pop()
                    target = pop()
                    append(slice_value(target, start_value, end_value, *positions[ip - 1]))
                elif op == DUP_TWO:
                    first = stack[-2]
                    second = stack[-1]
                    append(first)
                    append(second)
                elif op == ROT3:
                    third = pop()
                    second = pop()
                    first = pop()
                    append(third)
                    append(first)
                    append(second)
                elif op == UNPACK:
                    value = pop()
                    line, col = positions[ip - 1]
                    if not isinstance(value, list):
                        raise BiboRuntimeError(
                            f"Only a list can be unpacked into variables, but got {type_label(value)}.",
                            line,
                            col,
                        )
                    if len(value) != arg:
                        raise BiboRuntimeError(
                            f"Cannot unpack a list of {len(value)} items into {arg} variables.",
                            line,
                            col,
                        )
                    for item in reversed(value):
                        append(item)
                elif op == SETUP_TRY:
                    try_handlers.append(
                        (
                            arg, ops, positions, consts, functions, local_names, local_values,
                            frame, parent_frame, total, stack_base, global_values, self._active_code,
                            len(call_stack), len(stack),
                        )
                    )
                elif op == POP_TRY:
                    try_handlers.pop()
                elif op == GET_RANGE_ITER:
                    line, col = positions[ip - 1]
                    if arg == 0:
                        range_args: list[Any] = []
                    else:
                        range_args = stack[-arg:]
                        del stack[-arg:]
                    start, stop, step = _range_triple(range_args, line, col)
                    append(iter(range(start, stop, step)))
                elif op == JUMP:
                    ip = arg
                elif op == LOAD_CONST:
                    append(consts[arg])
                elif op == ADD:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left + right)
                    else:
                        append(add_values(left, right, *positions[ip - 1]))
                elif op == LOAD_GLOBAL:
                    try:
                        append(global_values[arg])
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(arg, global_values),
                            *positions[ip - 1],
                        ) from None
                elif op == STORE_LOCAL:
                    local_values[arg] = pop()
                elif op == STORE_GLOBAL:
                    global_values[arg] = pop()
                elif op == LOCAL_CONST_UPDATE:
                    sub, slot, k = arg
                    left = local_values[slot]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    try:
                        local_values[slot] = binops[sub](left, consts[k])
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == LOCAL_LOCAL_UPDATE:
                    sub, target, other = arg
                    left = local_values[target]
                    right = local_values[other]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[target]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    if right is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[other]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    try:
                        local_values[target] = binops[sub](left, right)
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == LOCAL_LOCAL_BINOP:
                    sub, slot_a, slot_b = arg
                    left = local_values[slot_a]
                    right = local_values[slot_b]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot_a]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    if right is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot_b]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    try:
                        append(binops[sub](left, right))
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == GLOBAL_GLOBAL_BINOP:
                    sub, name_a, name_b = arg
                    try:
                        left = global_values[name_a]
                        right = global_values[name_b]
                    except KeyError as missing:
                        name = missing.args[0]
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *positions[ip - 1],
                        ) from None
                    try:
                        append(binops[sub](left, right))
                    except BiboRuntimeError as error:
                        error.line, error.col = positions[ip - 1]
                        raise
                elif op == SUB:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left - right)
                    else:
                        append(sub_values(left, right, *positions[ip - 1]))
                elif op == LT:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left < right)
                    else:
                        append(compare_values("<", left, right, *positions[ip - 1]))
                elif op == LE:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left <= right)
                    else:
                        append(compare_values("<=", left, right, *positions[ip - 1]))
                elif op == GT:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left > right)
                    else:
                        append(compare_values(">", left, right, *positions[ip - 1]))
                elif op == GE:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left >= right)
                    else:
                        append(compare_values(">=", left, right, *positions[ip - 1]))
                elif op == EQ:
                    right = pop()
                    left = pop()
                    append(values_equal(left, right))
                elif op == NE:
                    right = pop()
                    left = pop()
                    append(not values_equal(left, right))
                elif op == JUMP_IF_FALSE:
                    if not stack[-1]:
                        ip = arg
                elif op == JUMP_IF_TRUE:
                    if stack[-1]:
                        ip = arg
                elif op == POP_TOP:
                    pop()
                elif op == ECHO:
                    value = pop()
                    if value is not None:
                        self.write(echo_value(value) + "\n")
                elif op == LOAD_FREE:
                    hops, slot, name = arg
                    holder = parent_frame
                    for _ in range(hops - 1):
                        holder = holder.parent
                    value = holder.locals[slot]
                    if value is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{name}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    append(value)
                elif op == LOAD_GLOBAL_CALL:
                    try:
                        append(global_values[arg])
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_function_message(arg, global_values),
                            *positions[ip - 1],
                        ) from None
                elif op == MUL:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left * right)
                    else:
                        append(mul_values(left, right, *positions[ip - 1]))
                elif op == DIV:
                    right = pop()
                    left = pop()
                    append(div_values(left, right, *positions[ip - 1]))
                elif op == MOD:
                    right = pop()
                    left = pop()
                    append(mod_values(left, right, *positions[ip - 1]))
                elif op == NEG:
                    append(neg_value(pop(), *positions[ip - 1]))
                elif op == NOT:
                    append(not pop())
                elif op == BUILD_LIST:
                    if arg:
                        items = stack[-arg:]
                        del stack[-arg:]
                        append(items)
                    else:
                        append([])
                elif op == LOAD_INDEX:
                    index = pop()
                    target = pop()
                    append(index_value(target, index, *positions[ip - 1]))
                elif op == STORE_INDEX:
                    index = pop()
                    target = pop()
                    value = pop()
                    store_index(target, index, value, *positions[ip - 1])
                elif op == GET_ITER:
                    value = pop()
                    if isinstance(value, (list, str, dict)):
                        append(iter(value))
                    else:
                        raise BiboRuntimeError(
                            f"'for' can only loop over a list, a string or a map, but got {type_label(value)}.",
                            *positions[ip - 1],
                        )
                elif op == FOR_ITER:
                    try:
                        append(next(stack[-1]))
                    except StopIteration:
                        pop()
                        ip = arg
                elif op == MAKE_FUNCTION:
                    index, default_count = arg
                    defaults: tuple[Any, ...] = ()
                    if default_count:
                        defaults = tuple(stack[-default_count:])
                        del stack[-default_count:]
                    append(Function(functions[index], frame, global_values, defaults))
                elif op == LOAD_ATTR:
                    target = pop()
                    append(self.read_member(target, arg, *positions[ip - 1]))
                elif op == IMPORT:
                    append(self.load_module(arg, *positions[ip - 1]))
                elif op == IMPORT_FROM:
                    module_name, member_name = arg
                    line, col = positions[ip - 1]
                    loaded = self.load_module(module_name, line, col)
                    append(loaded.get_member(member_name, line, col))
                elif op == HALT:
                    return pop() if stack else None
                else:
                    raise BiboRuntimeError(f"Unknown instruction: {op}", *positions[ip - 1])

            except BiboRuntimeError as error:
                if not try_handlers:
                    for saved in reversed(call_stack):
                        caller_code = saved[12]
                        caller_positions = saved[1]
                        saved_ip = saved[8]
                        call_line = caller_positions[saved_ip - 1][0]
                        caller_name = (
                            "main"
                            if caller_code is None or caller_code.name == "<module>"
                            else caller_code.name
                        )
                        error.trace.append((caller_name, call_line, 0))
                    raise
                (
                    handler_ip, ops, positions, consts, functions, local_names, local_values,
                    frame, parent_frame, total, stack_base, global_values, self._active_code,
                    saved_call_depth, saved_stack_len,
                ) = try_handlers.pop()
                del call_stack[saved_call_depth:]
                del stack[saved_stack_len:]
                append(error.message)
                ip = handler_ip
        return None
