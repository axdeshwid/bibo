"""Bibo interpreter: walks the AST and runs the program."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Callable, TextIO

from . import ast_nodes as ast
from .errors import BiboRuntimeError

# Values in Bibo are represented with Python objects:
#   number   -> int or float
#   string   -> str
#   boolean  -> bool  (true / false)
#   null     -> None  (null)
#   list     -> list  (changed in place by append/pop and index assignment)
#   function -> BuiltinFunction (written in Python) or Function (written in Bibo)


@dataclass
class BuiltinFunction:
    """A function built into the language (print, input, ...)."""

    name: str
    func: Callable[["Interpreter", list[Any], ast.Call], Any]


@dataclass
class Function:
    """A function defined with 'fn' in Bibo code.

    closure: the scope where the function was defined. When the function is
    called, its local scope's parent is this closure, which is what makes
    reading outer variables and closures work.
    """

    name: str
    params: list[str]
    body: list[ast.Node]
    closure: "Environment"


# Internal signals used to implement return / break / continue.
# They are control flow, not errors, so they never reach the user.
class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


def is_number(value: Any) -> bool:
    """True for int/float but not bool (in Python, bool is a subclass of int)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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
    if isinstance(value, (BuiltinFunction, Function)):
        return "a function"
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
    if isinstance(value, list):
        return format_repr(value)
    if isinstance(value, BuiltinFunction):
        return f"<function {value.name}>"
    if isinstance(value, Function):
        return f"<function {value.name}({', '.join(value.params)})>"
    return str(value)


def format_repr(value: Any) -> str:
    """How a value looks inside a list or as a REPL result: strings get quotes."""
    if isinstance(value, str):
        return quote_string(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_repr(item) for item in value) + "]"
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
        # Lists are equal when both are lists of the same length and every
        # pair of elements is equal (compared with the same rules).
        if not (isinstance(a, list) and isinstance(b, list)):
            return False
        if len(a) != len(b):
            return False
        return all(values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, (BuiltinFunction, Function)) or isinstance(b, (BuiltinFunction, Function)):
        # Functions are equal only when they are the very same function.
        return a is b
    return False


# ---------------------------------------------------------------------------
# Built-in functions
# ---------------------------------------------------------------------------

def _check_argc(node: ast.Call, count: int) -> None:
    if len(node.args) != count:
        plural = "" if count == 1 else "s"
        raise BiboRuntimeError(
            f"'{node.name}' expects exactly {count} argument{plural}, but got {len(node.args)}.",
            node.line,
            node.col,
        )


def builtin_print(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """print(...) -> write the arguments separated by spaces, then a newline."""
    interp.write(" ".join(format_value(arg) for arg in args) + "\n")
    return None


def builtin_input(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """input(prompt?) -> read one line from the user and return it as a string."""
    if len(args) > 1:
        raise BiboRuntimeError(
            f"'{node.name}' accepts at most 1 argument, but got {len(args)}.",
            node.line,
            node.col,
        )
    if args:
        interp.write(format_value(args[0]))
        interp.flush()
    line = interp.stdin.readline()
    if line == "":
        raise BiboRuntimeError(
            "'input()' expected a line of text, but the input ended (EOF).",
            node.line,
            node.col,
        )
    return line.rstrip("\r\n")


def builtin_len(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """len(text or list) -> number of characters in a string, or items in a list."""
    _check_argc(node, 1)
    value = args[0]
    if isinstance(value, (str, list)):
        return len(value)
    raise BiboRuntimeError(
        f"'len' expects a string or a list, but got {type_label(value)}.",
        node.line,
        node.col,
    )


def builtin_type(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """type(value) -> 'number', 'string', 'bool', 'null', 'list' or 'function'."""
    _check_argc(node, 1)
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
    if isinstance(value, (BuiltinFunction, Function)):
        return "function"
    return "unknown"


def builtin_str(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """str(value) -> the printed form of a value, as a string."""
    _check_argc(node, 1)
    return format_value(args[0])


def builtin_num(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """num(value) -> convert a string (or number) to a number."""
    _check_argc(node, 1)
    value = args[0]
    if is_number(value):
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            if any(ch in text for ch in ".eE"):
                return float(text)
            return int(text)
        except ValueError:
            pass
        raise BiboRuntimeError(
            f"Cannot convert {quote_string(value)} to a number. Examples: num(\"42\") or num(\"3.14\")",
            node.line,
            node.col,
        )
    raise BiboRuntimeError(
        f"'num' can only convert numbers and strings, but got {type_label(value)}.",
        node.line,
        node.col,
    )


def builtin_append(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """append(list, value) -> add value to the end of the list (changes the list in place)."""
    _check_argc(node, 2)
    target, value = args
    if not isinstance(target, list):
        raise BiboRuntimeError(
            f"'append' expects a list as its first argument, but got {type_label(target)}.",
            node.line,
            node.col,
        )
    target.append(value)
    return None


def builtin_pop(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """pop(list) -> remove the last item from the list and return it."""
    _check_argc(node, 1)
    target = args[0]
    if not isinstance(target, list):
        raise BiboRuntimeError(
            f"'pop' expects a list, but got {type_label(target)}.",
            node.line,
            node.col,
        )
    if not target:
        raise BiboRuntimeError("Cannot pop from an empty list.", node.line, node.col)
    return target.pop()


def _whole_number(value: Any, func_name: str, node: ast.Call) -> int:
    """Convert a Bibo number to an int; reject non-numbers and decimals with a clear error."""
    if not is_number(value):
        raise BiboRuntimeError(
            f"'{func_name}' expects numbers, but got {type_label(value)}.",
            node.line,
            node.col,
        )
    if isinstance(value, float):
        if not value.is_integer():
            raise BiboRuntimeError(
                f"'{func_name}' expects whole numbers, but got {format_number(value)}.",
                node.line,
                node.col,
            )
        return int(value)
    return value


def builtin_range(interp: "Interpreter", args: list[Any], node: ast.Call) -> Any:
    """range(stop), range(start, stop) or range(start, stop, step) -> a list of numbers."""
    if not (1 <= len(args) <= 3):
        raise BiboRuntimeError(
            f"'range' expects 1 to 3 arguments, but got {len(args)}.",
            node.line,
            node.col,
        )
    numbers = [_whole_number(arg, "range", node) for arg in args]
    if len(numbers) == 1:
        start, stop, step = 0, numbers[0], 1
    elif len(numbers) == 2:
        start, stop, step = numbers[0], numbers[1], 1
    else:
        start, stop, step = numbers
    if step == 0:
        raise BiboRuntimeError("'range' step cannot be 0.", node.line, node.col)
    return list(range(start, stop, step))


BUILTINS: dict[str, Callable[["Interpreter", list[Any], ast.Call], Any]] = {
    "print": builtin_print,
    "input": builtin_input,
    "len": builtin_len,
    "type": builtin_type,
    "str": builtin_str,
    "num": builtin_num,
    "append": builtin_append,
    "pop": builtin_pop,
    "range": builtin_range,
}


# ---------------------------------------------------------------------------
# Scopes and interpreter
# ---------------------------------------------------------------------------

class Environment:
    """A scope: variable names plus a link to the enclosing scope.

    There are two kinds of scopes:
      - the global scope (parent is None),
      - one local scope per function call, whose parent is the scope where the
        function was defined (its closure).

    Blocks (if / while) do not create new scopes; they share the scope of the
    function (or the global scope) they appear in.

    Assignment always writes to the *current* scope. That means a function can
    read variables from outer scopes, but 'x = ...' inside a function creates
    or updates a local variable of that call and never changes an outer 'x'.
    """

    def __init__(self, parent: "Environment | None" = None) -> None:
        self.values: dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        """Create or update a variable in this scope."""
        self.values[name] = value

    def find(self, name: str) -> "Environment | None":
        """Return the nearest scope that contains 'name', or None."""
        env: Environment | None = self
        while env is not None:
            if name in env.values:
                return env
            env = env.parent
        return None

    def get(self, name: str, line: int, col: int) -> Any:
        env = self.find(name)
        if env is None:
            raise BiboRuntimeError(
                f"Variable '{name}' is not defined. Create it first with '{name} = ...'.",
                line,
                col,
            )
        return env.values[name]


class Interpreter:
    def __init__(
        self,
        stdout: TextIO | None = None,
        stdin: TextIO | None = None,
        echo: bool = False,
    ) -> None:
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stdin = stdin if stdin is not None else sys.stdin
        self.echo = echo
        self.global_env = Environment()
        self.env = self.global_env
        for name, func in BUILTINS.items():
            self.global_env.define(name, BuiltinFunction(name, func))

    # --- output helpers -----------------------------------------------------
    def write(self, text: str) -> None:
        self.stdout.write(text)

    def flush(self) -> None:
        self.stdout.flush()

    # --- execution ------------------------------------------------------------
    def run(self, program: ast.Program) -> None:
        for statement in program.statements:
            self.execute(statement)

    def execute(self, node: ast.Node) -> None:
        match node:
            case ast.Assign():
                self.env.define(node.name, self.evaluate(node.value))
            case ast.IndexAssign():
                self.assign_index(node.target, self.evaluate(node.value))
            case ast.ExprStmt():
                value = self.evaluate(node.expr)
                if self.echo and value is not None:
                    self.write(echo_value(value) + "\n")
            case ast.If():
                if self.check_condition(node.condition, "if"):
                    self.execute_block(node.then_branch)
                elif node.else_branch is not None:
                    self.execute_block(node.else_branch)
            case ast.While():
                while self.check_condition(node.condition, "while"):
                    try:
                        self.execute_block(node.body)
                    except _BreakSignal:
                        break
                    except _ContinueSignal:
                        continue
            case ast.For():
                iterable = self.evaluate(node.iterable)
                if not isinstance(iterable, (list, str)):
                    raise BiboRuntimeError(
                        f"'for' can only loop over a list or a string, but got {type_label(iterable)}.",
                        node.iterable.line,
                        node.iterable.col,
                    )
                for item in iterable:
                    self.env.define(node.name, item)
                    try:
                        self.execute_block(node.body)
                    except _BreakSignal:
                        break
                    except _ContinueSignal:
                        continue
            case ast.FunctionDef():
                function = Function(node.name, node.params, node.body, self.env)
                self.env.define(node.name, function)
            case ast.Return():
                value = self.evaluate(node.value) if node.value is not None else None
                raise _ReturnSignal(value)
            case ast.Break():
                raise _BreakSignal()
            case ast.Continue():
                raise _ContinueSignal()
            case _:
                raise BiboRuntimeError(f"Unknown statement: {type(node).__name__}", node.line, node.col)

    def execute_block(self, statements: list[ast.Node]) -> None:
        for statement in statements:
            self.execute(statement)

    def check_condition(self, expr: ast.Node, keyword: str) -> bool:
        value = self.evaluate(expr)
        if not isinstance(value, bool):
            raise BiboRuntimeError(
                f"The '{keyword}' condition must be true or false, but got {type_label(value)}. "
                "Did you mean a comparison, like count < 5?",
                expr.line,
                expr.col,
            )
        return value

    # --- expressions ------------------------------------------------------------
    def evaluate(self, node: ast.Node) -> Any:
        match node:
            case ast.NumberLit():
                return node.value
            case ast.StringLit():
                return node.value
            case ast.BoolLit():
                return node.value
            case ast.NullLit():
                return None
            case ast.ListLit():
                return [self.evaluate(element) for element in node.elements]
            case ast.Index():
                return self.eval_index(node)
            case ast.Var():
                return self.env.get(node.name, node.line, node.col)
            case ast.BinOp():
                return self.eval_binop(node)
            case ast.UnaryOp():
                return self.eval_unary(node)
            case ast.Call():
                return self.eval_call(node)
            case _:
                raise BiboRuntimeError(f"Unknown expression: {type(node).__name__}", node.line, node.col)

    def eval_binop(self, node: ast.BinOp) -> Any:
        op = node.op

        # Short-circuit logic: the right side is only evaluated when needed.
        if op == "and":
            left = self.evaluate(node.left)
            self.require_bool(left, "and", node)
            if left is False:
                return False
            right = self.evaluate(node.right)
            self.require_bool(right, "and", node)
            return right
        if op == "or":
            left = self.evaluate(node.left)
            self.require_bool(left, "or", node)
            if left is True:
                return True
            right = self.evaluate(node.right)
            self.require_bool(right, "or", node)
            return right

        left = self.evaluate(node.left)
        right = self.evaluate(node.right)

        if op == "+":
            if is_number(left) and is_number(right):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            if isinstance(left, list) and isinstance(right, list):
                return left + right  # a new list; the originals are not changed
            hint = ""
            if (is_number(left) and isinstance(right, str)) or (isinstance(left, str) and is_number(right)):
                hint = " Hint: convert the number to a string with str(number)."
            raise BiboRuntimeError(
                f"'+' needs two numbers, two strings or two lists, "
                f"but got {type_label(left)} and {type_label(right)}.{hint}",
                node.line,
                node.col,
            )

        if op in ("-", "*", "/", "%"):
            if not (is_number(left) and is_number(right)):
                raise BiboRuntimeError(
                    f"'{op}' needs two numbers, but got {type_label(left)} and {type_label(right)}.",
                    node.line,
                    node.col,
                )
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if right == 0:
                if op == "/":
                    raise BiboRuntimeError("Division by zero is not allowed.", node.line, node.col)
                raise BiboRuntimeError("Cannot take a modulo (%) with a divisor of 0.", node.line, node.col)
            if op == "/":
                return left / right
            return left % right

        if op in ("<", "<=", ">", ">="):
            both_numbers = is_number(left) and is_number(right)
            both_strings = isinstance(left, str) and isinstance(right, str)
            if not (both_numbers or both_strings):
                raise BiboRuntimeError(
                    f"'{op}' needs two numbers or two strings to compare, "
                    f"but got {type_label(left)} and {type_label(right)}.",
                    node.line,
                    node.col,
                )
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            return left >= right

        if op == "==":
            return values_equal(left, right)
        if op == "!=":
            return not values_equal(left, right)

        raise BiboRuntimeError(f"Unknown operator: {op}", node.line, node.col)

    def resolve_index(self, index: Any, length: int, kind: str, node: ast.Node) -> int:
        """Check an index against a list or string and turn negative indices positive.

        kind is 'List' or 'String' and is used in error messages.
        """
        if not is_number(index):
            raise BiboRuntimeError(
                f"{kind} indices must be numbers, but got {type_label(index)}.",
                node.line,
                node.col,
            )
        if isinstance(index, float):
            if not index.is_integer():
                raise BiboRuntimeError(
                    f"{kind} indices must be whole numbers, but got {format_number(index)}.",
                    node.line,
                    node.col,
                )
            index = int(index)
        original = index
        if index < 0:
            index += length
        if index < 0 or index >= length:
            raise BiboRuntimeError(
                f"{kind} index {original} is out of range for a {kind.lower()} of length {length}.",
                node.line,
                node.col,
            )
        return index

    def eval_index(self, node: ast.Index) -> Any:
        target = self.evaluate(node.obj)
        index = self.evaluate(node.index)
        if isinstance(target, list):
            return target[self.resolve_index(index, len(target), "List", node)]
        if isinstance(target, str):
            return target[self.resolve_index(index, len(target), "String", node)]
        raise BiboRuntimeError(
            f"Cannot index {type_label(target)}. Only lists and strings can be indexed.",
            node.line,
            node.col,
        )

    def assign_index(self, target_node: ast.Index, value: Any) -> None:
        target = self.evaluate(target_node.obj)
        if isinstance(target, list):
            index = self.evaluate(target_node.index)
            position = self.resolve_index(index, len(target), "List", target_node)
            target[position] = value
            return
        if isinstance(target, str):
            raise BiboRuntimeError(
                "Strings cannot be changed. Index assignment works only on lists.",
                target_node.line,
                target_node.col,
            )
        raise BiboRuntimeError(
            f"Cannot assign to an index of {type_label(target)}. Only lists support index assignment.",
            target_node.line,
            target_node.col,
        )

    def require_bool(self, value: Any, op: str, node: ast.BinOp) -> None:
        if not isinstance(value, bool):
            raise BiboRuntimeError(
                f"'{op}' needs true/false values, but got {type_label(value)}.",
                node.line,
                node.col,
            )

    def eval_unary(self, node: ast.UnaryOp) -> Any:
        value = self.evaluate(node.operand)
        if node.op == "-":
            if not is_number(value):
                raise BiboRuntimeError(
                    f"Unary '-' works only on numbers, but got {type_label(value)}.",
                    node.line,
                    node.col,
                )
            return -value
        if node.op == "not":
            if not isinstance(value, bool):
                raise BiboRuntimeError(
                    f"'not' needs a true/false value, but got {type_label(value)}.",
                    node.line,
                    node.col,
                )
            return not value
        raise BiboRuntimeError(f"Unknown operator: {node.op}", node.line, node.col)

    def eval_call(self, node: ast.Call) -> Any:
        scope = self.env.find(node.name)
        if scope is None:
            raise BiboRuntimeError(
                f"Function '{node.name}' is not defined. Built-in functions: {', '.join(BUILTINS)}",
                node.line,
                node.col,
            )
        callee = scope.values[node.name]

        if isinstance(callee, BuiltinFunction):
            args = [self.evaluate(arg) for arg in node.args]
            return callee.func(self, args, node)

        if isinstance(callee, Function):
            args = [self.evaluate(arg) for arg in node.args]
            try:
                return self.call_function(callee, args, node)
            except RecursionError:
                raise BiboRuntimeError(
                    "Maximum recursion depth exceeded. Check that your function has a base case "
                    "that stops the recursion.",
                    node.line,
                    node.col,
                ) from None

        raise BiboRuntimeError(
            f"'{node.name}' is not a function (it is {type_label(callee)}). Only functions can be called.",
            node.line,
            node.col,
        )

    def call_function(self, func: Function, args: list[Any], node: ast.Call) -> Any:
        """Call a user-defined function with already evaluated arguments."""
        if len(args) != len(func.params):
            plural = "" if len(func.params) == 1 else "s"
            raise BiboRuntimeError(
                f"Function '{func.name}' expects {len(func.params)} argument{plural}, but got {len(args)}.",
                node.line,
                node.col,
            )

        # A fresh local scope for this call. Its parent is the closure, so the
        # body can read variables that existed where the function was defined.
        call_env = Environment(parent=func.closure)
        for name, value in zip(func.params, args):
            call_env.define(name, value)

        previous_env = self.env
        self.env = call_env
        try:
            self.execute_block(func.body)
        except _ReturnSignal as signal:
            return signal.value
        finally:
            self.env = previous_env
        return None  # Falling off the end of a function returns null.
