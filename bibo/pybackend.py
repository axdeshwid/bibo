"""Fast backend: compile Bibo straight to CPython bytecode.

The compiler here turns the Bibo AST into Python source and runs it with
``compile`` / ``exec``. Calls, local variables, loops and closures then use
CPython's own bytecode and adaptive specializations, which makes typical Bibo
programs several times faster than the stack VM.

The reference VM in vm.py still defines the exact language rules. The
generated code calls the shared helpers in runtime.py for Bibo's dynamic
operations (adding a number to a string, strict equality, range and indexing
checks) and keeps a source map so runtime errors report the same line, column
and call trace as the VM.

Helper names in the generated Python start with a double underscore. Bibo
names with that prefix are always renamed by py_identifier, so user code can
never shadow a helper. Keeping the generated identifiers plain ASCII also
spares CPython from loading unicodedata during compile().

Type-only names in annotations are quoted strings here and in runtime.py, so
the fast path never imports `__future__` or `typing` just to define functions.
"""

import os
import sys

from . import __version__

if False:  # pragma: no cover - imports for type checkers only
    from pathlib import Path
    from typing import Any

from . import ast_nodes as ast
from .ast_nodes import scope_names
from .errors import BiboError, BiboErrorValue, BiboRuntimeError
from .lexer import Lexer
from .parser import Parser
from .runtime import (
    BUILTINS,
    MAX_CALL_DEPTH,
    BuiltinFunction,
    Module,
    bibo_type_name,
    build_map,
    build_set,
    call_value,
    depth_error,
    echo_value,
    error_member,
    index_value,
    iter_for,
    make_function,
    invert_value,
    op_add,
    op_bit_and,
    op_bit_or,
    op_bit_xor,
    op_div,
    op_eq,
    op_ge,
    op_gt,
    op_in,
    op_le,
    op_lshift,
    op_lt,
    op_mod,
    op_rshift,
    op_mul,
    op_ne,
    op_neg,
    op_not_in,
    op_pow,
    op_sub,
    raised_error,
    range_iter,
    slice_value,
    store_index,
    store_index_ordered,
    type_label,
    undefined_function_message,
    undefined_variable_message,
    unpack,
)

# Deep Bibo recursion needs more CPython frames than the default 1000. Raise
# the process limit once at import time instead of changing it around every
# run: changing and restoring it per call races when two Python threads run
# Bibo programs at the same time.
if sys.getrecursionlimit() < 2500:
    sys.setrecursionlimit(2500)

# Every generated helper and temporary uses the ASCII prefix _RT below. Bibo
# names that start with "__" go through py_identifier and get their own prefix,
# so the two groups cannot collide.
_PY_KEYWORDS = frozenset(
    {
        "False", "None", "True", "and", "as", "assert", "async", "await", "break",
        "class", "continue", "def", "del", "elif", "else", "except", "finally",
        "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
        "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
    }
)

_RT = "__bibo_"
_PY_TYPE = type
_PY_INT = int
_PY_FUNCTION_TYPE = type(lambda: None)
_MISSING = object()  # marks a missing map key in the inlined map lookup


def helper(name: str) -> str:
    """Name of a runtime helper in the generated Python namespace."""
    return _RT + name


_HELPERS = {
    "+": "add",
    "-": "sub",
    "*": "mul",
    "/": "div",
    "%": "mod",
    "**": "pow",
    "==": "eq",
    "!=": "ne",
    "<": "lt",
    "<=": "le",
    ">": "gt",
    ">=": "ge",
    "in": "in",
    "not in": "not_in",
    "&": "bit_and",
    "|": "bit_or",
    "^": "bit_xor",
    "<<": "lshift",
    ">>": "rshift",
}

_RUNTIME_FUNCTIONS = {
    "add": op_add,
    "sub": op_sub,
    "mul": op_mul,
    "div": op_div,
    "mod": op_mod,
    "pow": op_pow,
    "neg": op_neg,
    "eq": op_eq,
    "ne": op_ne,
    "lt": op_lt,
    "le": op_le,
    "gt": op_gt,
    "ge": op_ge,
    "in": op_in,
    "not_in": op_not_in,
    "bit_and": op_bit_and,
    "bit_or": op_bit_or,
    "bit_xor": op_bit_xor,
    "lshift": op_lshift,
    "rshift": op_rshift,
    "invert": invert_value,
    "index": index_value,
    "store_index": store_index,
    "store_index_ordered": store_index_ordered,
    "slice": slice_value,
    "iter_for": iter_for,
    "range_iter": range_iter,
    "unpack": unpack,
    "build_map": build_map,
    "build_set": build_set,
    "type_name": bibo_type_name,
    "make_function": make_function,
    "depth_error": depth_error,
    "raise_error": raised_error,
}


def _call_direct(engine, callee, args, label, line, col):
    """Compact call prologue for calls outside loops and not self-recursive.

    It has exactly the same depth counting, TypeError fallback and error
    parameters as the inline prologue; hot loops keep the inline version.
    """
    if type(callee) is _PY_FUNCTION_TYPE:
        depth = engine.depth + 1
        if depth <= MAX_CALL_DEPTH:
            engine.depth = depth
            try:
                result = callee(*args)
            except TypeError as error:
                if error.__traceback__.tb_next is None:
                    engine.depth = depth - 1
                    return call_value(engine, callee, args, label, line, col)
                engine.depth = depth - 1
                raise
            engine.depth = depth - 1
            return result
    if isinstance(callee, BuiltinFunction):
        return callee.func(engine, args, line, col, label or callee.name)
    return call_value(engine, callee, args, label, line, col)


_RUNTIME_FUNCTIONS["call_direct"] = _call_direct


def py_identifier(name: str) -> str:
    """A safe Python name for a Bibo variable, parameter or function."""
    if (
        name.isascii()
        and name.isidentifier()
        and name not in _PY_KEYWORDS
        and not name.startswith("__")
    ):
        return name
    return _RT + "id_" + name.encode("utf-8").hex()


def _assigns_name(statements: list[ast.Node], name: str) -> bool:
    """True when the program assigns to `name` anywhere (range fast-path check)."""
    for stmt in statements:
        if isinstance(stmt, ast.Assign) and stmt.name == name:
            return True
        if isinstance(stmt, ast.UnpackAssign) and name in stmt.names:
            return True
        if isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Var) and stmt.target.name == name:
            return True
        if isinstance(stmt, ast.For) and stmt.name == name:
            return True
        if isinstance(stmt, ast.FunctionDef) and (stmt.name == name or name in stmt.params):
            return True
        if isinstance(stmt, ast.Import):
            for module_name, alias in stmt.names:
                if (ast.import_binding(module_name, alias)) == name:
                    return True
        if isinstance(stmt, ast.ImportFrom):
            for member_name, alias in stmt.names:
                if (alias or member_name) == name:
                    return True
        if isinstance(stmt, ast.Try) and stmt.catch_name == name:
            return True
    for stmt in statements:
        children: list[list[ast.Node]] = []
        if isinstance(stmt, ast.If):
            children = [stmt.then_branch] + ([stmt.else_branch] if stmt.else_branch else [])
        elif isinstance(stmt, (ast.While, ast.For, ast.FunctionDef)):
            children = [stmt.body]
        elif isinstance(stmt, ast.Try):
            children = [stmt.try_branch]
            if stmt.catch_branch is not None:
                children.append(stmt.catch_branch)
            if stmt.finally_branch is not None:
                children.append(stmt.finally_branch)
        for branch in children:
            if _assigns_name(branch, name):
                return True
    return False


USE_SHARED_BINDINGS = True


def collect_scope_names(statements: list[ast.Node]) -> list[str]:
    if USE_SHARED_BINDINGS:
        return scope_names(statements)
    return _legacy_scope_names(statements)


def _legacy_scope_names(statements: list[ast.Node]) -> list[str]:
    """Every name assigned in this scope, in first-seen order.

    This mirrors what makes a name local inside a Bibo function: plain and
    unpacking assignments, augmented assignments to variables, loop variables,
    nested function names, catch variables, imports and names assigned inside
    branches. Nested function bodies are separate scopes and are not visited.
    """
    names: list[str] = []
    seen: set[str] = set()

    def add(name: str) -> None:
        if name not in seen:
            seen.add(name)
            names.append(name)

    def visit(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                add(stmt.name)
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    add(name)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    add(stmt.target.name)
            elif isinstance(stmt, ast.For):
                add(stmt.name)
                visit(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                add(stmt.name)
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                visit(stmt.body)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    add(stmt.catch_name)
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    add(ast.import_binding(module_name, alias))
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    add(alias or member_name)

    visit(statements)
    return names


def _collect_function_reads(statements: list[ast.Node]) -> set[str]:
    """Names read inside any nested function body.

    Top-level variables whose names are read by a function must stay Python
    globals so the function can see them. Other top-level variables can live
    as fast local variables in the generated main function.
    """
    reads: set[str] = set()
    local_scopes: list[set[str]] = []

    def is_local_somewhere(name: str) -> bool:
        return any(name in scope for scope in local_scopes)

    def visit_expr(node: ast.Node | None) -> None:
        if node is None:
            return
        if isinstance(node, ast.Var):
            if not is_local_somewhere(node.name):
                reads.add(node.name)
        elif isinstance(node, ast.Call):
            visit_expr(node.callee)
            for argument in node.args:
                visit_expr(argument)
        elif isinstance(node, ast.BinOp):
            visit_expr(node.left)
            visit_expr(node.right)
        elif isinstance(node, ast.UnaryOp):
            visit_expr(node.operand)
        elif isinstance(node, ast.Compare):
            for operand in node.operands:
                visit_expr(operand)
        elif isinstance(node, ast.ListLit):
            for element in node.elements:
                visit_expr(element)
        elif isinstance(node, ast.MapLit):
            for key, value in node.entries:
                visit_expr(key)
                visit_expr(value)
        elif isinstance(node, ast.SetLit):
            for element in node.elements:
                visit_expr(element)
        elif isinstance(node, ast.Index):
            visit_expr(node.obj)
            visit_expr(node.index)
        elif isinstance(node, ast.Slice):
            visit_expr(node.obj)
            visit_expr(node.start)
            visit_expr(node.end)
            visit_expr(node.step)
        elif isinstance(node, ast.Attribute):
            visit_expr(node.obj)

    def visit_block(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.IndexAssign):
                visit_expr(stmt.target)
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.AugAssign):
                visit_expr(stmt.target)
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.UnpackAssign):
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.Try):
                visit_block(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit_block(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit_block(stmt.finally_branch)
            elif isinstance(stmt, ast.ExprStmt):
                visit_expr(stmt.expr)
            elif isinstance(stmt, ast.Raise):
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.If):
                visit_expr(stmt.condition)
                visit_block(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit_block(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                visit_expr(stmt.condition)
                visit_block(stmt.body)
            elif isinstance(stmt, ast.For):
                visit_expr(stmt.iterable)
                visit_block(stmt.body)
            elif isinstance(stmt, ast.Return):
                visit_expr(stmt.value)
            elif isinstance(stmt, ast.FunctionDef):
                visit_function(stmt)

    def visit_function(stmt: ast.FunctionDef) -> None:
        # Default values are evaluated in the enclosing scope.
        for default in stmt.defaults:
            visit_expr(default)
        # A name bound inside this function (or an enclosing function) is not
        # a read of the top-level variable with the same name.
        local_scopes.append(set(stmt.params) | set(collect_scope_names(stmt.body)))
        try:
            visit_block(stmt.body)
        finally:
            local_scopes.pop()

    def collect_nested(stmt: ast.Node) -> None:
        if isinstance(stmt, ast.FunctionDef):
            visit_function(stmt)
        elif isinstance(stmt, ast.If):
            for child in stmt.then_branch:
                collect_nested(child)
            if stmt.else_branch is not None:
                for child in stmt.else_branch:
                    collect_nested(child)
        elif isinstance(stmt, (ast.While, ast.For)):
            for child in stmt.body:
                collect_nested(child)
        elif isinstance(stmt, ast.Try):
            for child in stmt.try_branch:
                collect_nested(child)
            if stmt.catch_branch is not None:
                for child in stmt.catch_branch:
                    collect_nested(child)
            if stmt.finally_branch is not None:
                for child in stmt.finally_branch:
                    collect_nested(child)

    for stmt in statements:
        if isinstance(stmt, ast.FunctionDef):
            visit_function(stmt)
        else:
            # Top-level statements are not inside a function. Only look for
            # nested function definitions they may contain.
            collect_nested(stmt)

    return reads


_TYPE_TOP = "top"
_TYPE_BOTTOM = "bottom"
_KNOWN_TYPES = ("int", "str", "list", "dict", "intlist")
_INT_BINOPS = ("+", "-", "*")
_INT_COMPARE_OPS = ("==", "!=", "<", "<=", ">", ">=")


def _int_expr_kind(
    node: ast.Node, int_vars: set[str], func_name: str, arity: int
) -> str | None:
    """Type ('int' or 'bool') of an expression in a pure int function, or None."""
    if isinstance(node, ast.NumberLit):
        return "int" if type(node.value) is int else None
    if isinstance(node, ast.BoolLit):
        return "bool"
    if isinstance(node, ast.Var):
        return "int" if node.name in int_vars else None
    if isinstance(node, ast.UnaryOp):
        inner = _int_expr_kind(node.operand, int_vars, func_name, arity)
        if node.op == "-" and inner == "int":
            return "int"
        if node.op == "not" and inner == "bool":
            return "bool"
        return None
    if isinstance(node, ast.BinOp):
        if node.op in _INT_BINOPS or node.op in _INT_COMPARE_OPS:
            left = _int_expr_kind(node.left, int_vars, func_name, arity)
            right = _int_expr_kind(node.right, int_vars, func_name, arity)
            if left == "int" and right == "int":
                return "int" if node.op in _INT_BINOPS else "bool"
        return None
    if isinstance(node, ast.Compare):
        if len(node.ops) != 1 or node.ops[0] not in _INT_COMPARE_OPS:
            return None
        left = _int_expr_kind(node.operands[0], int_vars, func_name, arity)
        right = _int_expr_kind(node.operands[1], int_vars, func_name, arity)
        return "bool" if left == "int" and right == "int" else None
    if isinstance(node, ast.Call):
        if (
            isinstance(node.callee, ast.Var)
            and node.callee.name == func_name
            and node.callee.name not in int_vars
            and len(node.args) == arity
            and all(
                _int_expr_kind(arg, int_vars, func_name, arity) == "int"
                for arg in node.args
            )
        ):
            # A self-call returns an int as long as every return path does,
            # which _int_specializable checks before accepting the function.
            return "int"
        return None
    return None


def _int_assign_pass(
    block: list[ast.Node], int_vars: set[str], func_name: str, arity: int
) -> bool:
    """Add locals that are assigned int expressions; True when something changed."""
    changed = False
    for stmt in block:
        if isinstance(stmt, ast.Assign):
            if (
                stmt.name not in int_vars
                and _int_expr_kind(stmt.value, int_vars, func_name, arity) == "int"
            ):
                int_vars.add(stmt.name)
                changed = True
        elif isinstance(stmt, ast.If):
            if _int_assign_pass(stmt.then_branch, int_vars, func_name, arity):
                changed = True
            if stmt.else_branch is not None and _int_assign_pass(
                stmt.else_branch, int_vars, func_name, arity
            ):
                changed = True
        elif isinstance(stmt, ast.While):
            if _int_assign_pass(stmt.body, int_vars, func_name, arity):
                changed = True
    return changed


def _int_block_ok(
    block: list[ast.Node], int_vars: set[str], func_name: str, arity: int
) -> bool:
    """True when every statement is plain int work: assignments, if, while, return."""
    for stmt in block:
        if isinstance(stmt, ast.Return):
            if stmt.value is None or _int_expr_kind(stmt.value, int_vars, func_name, arity) != "int":
                return False
        elif isinstance(stmt, ast.Assign):
            if (
                stmt.name not in int_vars
                or _int_expr_kind(stmt.value, int_vars, func_name, arity) != "int"
            ):
                return False
        elif isinstance(stmt, ast.AugAssign):
            if (
                not isinstance(stmt.target, ast.Var)
                or stmt.target.name not in int_vars
                or stmt.op not in ("+=", "-=", "*=")
                or _int_expr_kind(stmt.value, int_vars, func_name, arity) != "int"
            ):
                return False
        elif isinstance(stmt, ast.If):
            if _int_expr_kind(stmt.condition, int_vars, func_name, arity) != "bool":
                return False
            if not _int_block_ok(stmt.then_branch, int_vars, func_name, arity):
                return False
            if stmt.else_branch is not None and not _int_block_ok(
                stmt.else_branch, int_vars, func_name, arity
            ):
                return False
        elif isinstance(stmt, ast.While):
            if _int_expr_kind(stmt.condition, int_vars, func_name, arity) != "bool":
                return False
            if not _int_block_ok(stmt.body, int_vars, func_name, arity):
                return False
        elif isinstance(stmt, (ast.Break, ast.Continue)):
            continue
        else:
            return False
    return True


def _int_block_returns(block: list[ast.Node]) -> bool:
    """True when control cannot fall off the end of the block."""
    for stmt in block:
        if isinstance(stmt, ast.Return):
            return True
        if (
            isinstance(stmt, ast.If)
            and stmt.else_branch is not None
            and _int_block_returns(stmt.then_branch)
            and _int_block_returns(stmt.else_branch)
        ):
            return True
    return False


def _int_features(block: list[ast.Node], func_name: str) -> tuple[bool, bool]:
    """Return (has_self_call, has_loop) for a function body."""
    found = {"call": False, "loop": False}

    def visit(value: 'Any') -> None:
        if isinstance(value, ast.While):
            found["loop"] = True
        if (
            isinstance(value, ast.Call)
            and isinstance(value.callee, ast.Var)
            and value.callee.name == func_name
        ):
            found["call"] = True
        if isinstance(value, ast.Node):
            for slot in value.__slots__:
                child = getattr(value, slot, None)
                if isinstance(child, list):
                    for item in child:
                        if isinstance(item, ast.Node):
                            visit(item)
                elif isinstance(child, ast.Node):
                    visit(child)

    for statement in block:
        visit(statement)
    return found["call"], found["loop"]


def _int_specializable(node: ast.FunctionDef, stable_functions: set[str]) -> dict | None:
    """Info for a pure-integer twin of a function, or None when it has no twin.

    A twin uses plain Python ints with no type guards and calls itself
    directly. It is only generated for functions that either call themselves
    (fib, factorial, countdown) or contain a loop (summing to a limit), where
    the one-time dispatch more than pays for itself. Everything else keeps the
    general body, so language rules and error messages stay in one place.
    """
    if node.name not in stable_functions or node.defaults or not node.params:
        return None
    params = set(node.params)
    if len(params) != len(node.params):
        return None
    local_names = collect_scope_names(node.body)
    if node.name in local_names:
        return None
    arity = len(node.params)
    int_vars = set(params)
    for _ in range(len(local_names) + 2):
        if not _int_assign_pass(node.body, int_vars, node.name, arity):
            break
    has_call, has_loop = _int_features(node.body, node.name)
    if not (has_call or has_loop):
        return None
    if not _int_block_ok(node.body, int_vars, node.name, arity):
        return None
    if has_call and not _int_block_returns(node.body):
        return None
    return {"self_call": has_call, "loop": has_loop}


def _join_types(left: str, right: str) -> str:
    if left == _TYPE_TOP or right == _TYPE_TOP:
        return _TYPE_TOP
    if left == _TYPE_BOTTOM:
        return right
    if right == _TYPE_BOTTOM:
        return left
    return left if left == right else _TYPE_TOP


def _is_nonneg_int_literal(node: ast.Node) -> bool:
    return isinstance(node, ast.NumberLit) and type(node.value) is int and node.value >= 0


def _infer_binop_type(op: str, left: str, right: str) -> str:
    """Result type of +, - or * when both operand types are known."""
    if left == _TYPE_TOP or right == _TYPE_TOP:
        return _TYPE_TOP
    if left == _TYPE_BOTTOM or right == _TYPE_BOTTOM:
        return _TYPE_BOTTOM
    if op == "+":
        if left == "int" and right == "int":
            return "int"
        if left in ("int", "str") and right in ("int", "str"):
            return "str"
        if left == "list" and right == "list":
            return "list"
        return _TYPE_TOP
    if op == "-":
        return "int" if left == "int" and right == "int" else _TYPE_TOP
    if op == "*":
        if left == "int" and right == "int":
            return "int"
        if (left == "str" and right == "int") or (left == "int" and right == "str"):
            return "str"
        return _TYPE_TOP
    return _TYPE_TOP


def _infer_expr_type(node: ast.Node, types: dict[str, str], allowed: 'Any') -> str:
    if isinstance(node, ast.NumberLit):
        return "int" if type(node.value) is int else _TYPE_TOP
    if isinstance(node, ast.StringLit):
        return "str"
    if isinstance(node, ast.Var):
        if node.name in allowed:
            return types.get(node.name, _TYPE_TOP)
        return _TYPE_TOP
    if isinstance(node, ast.ListLit):
        return "list"
    if isinstance(node, ast.MapLit):
        return "dict"
    if isinstance(node, ast.Index):
        # Reading a constant position of a never-escaping int list gives an int.
        obj = node.obj
        if (
            isinstance(obj, ast.Var)
            and obj.name in allowed
            and types.get(obj.name) == "intlist"
            and _is_nonneg_int_literal(node.index)
        ):
            return "int"
        return _TYPE_TOP
    if isinstance(node, ast.UnaryOp):
        if node.op == "-":
            inner = _infer_expr_type(node.operand, types, allowed)
            if inner == "int":
                return "int"
            if inner == _TYPE_BOTTOM:
                return _TYPE_BOTTOM
        return _TYPE_TOP
    if isinstance(node, ast.BinOp):
        if node.op in ("+", "-", "*"):
            left = _infer_expr_type(node.left, types, allowed)
            right = _infer_expr_type(node.right, types, allowed)
            return _infer_binop_type(node.op, left, right)
        return _TYPE_TOP
    return _TYPE_TOP


class _ListUseScanner:
    """Check that a local list is only read and written at constant indexes.

    A list that never escapes and is never resized keeps the same items, so
    when every stored value is an int its reads are ints too. The classic
    example is the ``state = [0]`` list shared by a closure.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self.ok = True
        self.saw_list = False
        self.writes: list[tuple[str, tuple]] = []
        self.lengths: list[int] = []
        self.max_index = -1

    def note_literal_index(self, node: ast.Node) -> None:
        if _is_nonneg_int_literal(node):
            value = node.value  # type: ignore[attr-defined]
            if value > self.max_index:
                self.max_index = value

    def scan_expr(self, node: ast.Node | None, shadowed: 'Any') -> None:
        if node is None or not self.ok:
            return
        if isinstance(node, ast.Var):
            if node.name == self.name and self.name not in shadowed:
                self.ok = False
            return
        if isinstance(node, (ast.NumberLit, ast.StringLit, ast.BoolLit, ast.NullLit)):
            return
        if isinstance(node, ast.Index):
            obj = node.obj
            if isinstance(obj, ast.Var) and obj.name == self.name and self.name not in shadowed:
                if not _is_nonneg_int_literal(node.index):
                    self.ok = False
                    return
                self.note_literal_index(node.index)
                return
            self.scan_expr(obj, shadowed)
            self.scan_expr(node.index, shadowed)
            return
        if isinstance(node, ast.BinOp):
            self.scan_expr(node.left, shadowed)
            self.scan_expr(node.right, shadowed)
            return
        if isinstance(node, ast.UnaryOp):
            self.scan_expr(node.operand, shadowed)
            return
        if isinstance(node, ast.Compare):
            for operand in node.operands:
                self.scan_expr(operand, shadowed)
            return
        if isinstance(node, ast.Call):
            self.scan_expr(node.callee, shadowed)
            for argument in node.args:
                self.scan_expr(argument, shadowed)
            return
        if isinstance(node, ast.Attribute):
            self.scan_expr(node.obj, shadowed)
            return
        if isinstance(node, ast.ListLit):
            for element in node.elements:
                self.scan_expr(element, shadowed)
            return
        if isinstance(node, ast.MapLit):
            for key, value in node.entries:
                self.scan_expr(key, shadowed)
                self.scan_expr(value, shadowed)
            return
        if isinstance(node, ast.SetLit):
            for element in node.elements:
                self.scan_expr(element, shadowed)
            return
        if isinstance(node, ast.Slice):
            self.scan_expr(node.obj, shadowed)
            self.scan_expr(node.start, shadowed)
            self.scan_expr(node.end, shadowed)
            self.scan_expr(node.step, shadowed)
            return

    def scan_block(self, block: list[ast.Node], shadowed: 'Any') -> None:
        for stmt in block:
            if not self.ok:
                return
            if isinstance(stmt, ast.Assign):
                if stmt.name == self.name and self.name not in shadowed:
                    if isinstance(stmt.value, ast.ListLit):
                        self.saw_list = True
                        self.lengths.append(len(stmt.value.elements))
                        self.scan_expr(stmt.value, shadowed)
                    else:
                        self.ok = False
                else:
                    self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.IndexAssign):
                target = stmt.target
                if (
                    isinstance(target.obj, ast.Var)
                    and target.obj.name == self.name
                    and self.name not in shadowed
                ):
                    self.note_literal_index(target.index)
                    self.scan_expr(target.index, shadowed)
                    self.scan_expr(stmt.value, shadowed)
                    self.writes.append(("index_assign", (stmt.value,)))
                else:
                    self.scan_expr(target.obj, shadowed)
                    self.scan_expr(target.index, shadowed)
                    self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.AugAssign):
                target = stmt.target
                if (
                    isinstance(target, ast.Index)
                    and isinstance(target.obj, ast.Var)
                    and target.obj.name == self.name
                    and self.name not in shadowed
                ):
                    self.note_literal_index(target.index)
                    self.scan_expr(target.index, shadowed)
                    self.scan_expr(stmt.value, shadowed)
                    op_char = stmt.op[:-1] if stmt.op.endswith("=") else stmt.op
                    self.writes.append(("index_aug", (op_char, stmt.value)))
                elif isinstance(target, ast.Var) and target.name == self.name and self.name not in shadowed:
                    self.ok = False
                elif isinstance(target, ast.Var):
                    self.scan_expr(stmt.value, shadowed)
                else:
                    self.scan_expr(target.obj, shadowed)
                    self.scan_expr(target.index, shadowed)
                    self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.UnpackAssign):
                if self.name in stmt.names and self.name not in shadowed:
                    self.ok = False
                self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.ExprStmt):
                self.scan_expr(stmt.expr, shadowed)
            elif isinstance(stmt, ast.Raise):
                self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.If):
                self.scan_expr(stmt.condition, shadowed)
                self.scan_block(stmt.then_branch, shadowed)
                if stmt.else_branch is not None:
                    self.scan_block(stmt.else_branch, shadowed)
            elif isinstance(stmt, ast.While):
                self.scan_expr(stmt.condition, shadowed)
                self.scan_block(stmt.body, shadowed)
            elif isinstance(stmt, ast.For):
                if stmt.name == self.name and self.name not in shadowed:
                    self.ok = False
                self.scan_expr(stmt.iterable, shadowed)
                self.scan_block(stmt.body, shadowed)
            elif isinstance(stmt, ast.FunctionDef):
                if stmt.name == self.name and self.name not in shadowed:
                    self.ok = False
                    return
                for default in stmt.defaults:
                    self.scan_expr(default, shadowed)
                inner_shadowed = set(stmt.params) | set(collect_scope_names(stmt.body))
                if self.name in inner_shadowed:
                    continue
                self.scan_block(stmt.body, inner_shadowed)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name == self.name and self.name not in shadowed:
                    self.ok = False
                self.scan_block(stmt.try_branch, shadowed)
                if stmt.catch_branch is not None:
                    self.scan_block(stmt.catch_branch, shadowed)
                if stmt.finally_branch is not None:
                    self.scan_block(stmt.finally_branch, shadowed)
            elif isinstance(stmt, ast.Return):
                self.scan_expr(stmt.value, shadowed)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    if (ast.import_binding(module_name, alias)) == self.name and self.name not in shadowed:
                        self.ok = False
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    if (alias or member_name) == self.name and self.name not in shadowed:
                        self.ok = False


def _scope_type_events(
    statements: list[ast.Node],
    allowed: set[str],
    range_allowed: bool,
    list_candidates: dict[str, list[tuple[str, tuple]]] | None = None,
) -> list[tuple[str, str, tuple]]:
    """Collect (name, kind, payload) events that can change a local's type."""
    candidates = list_candidates or {}
    events: list[tuple[str, str, tuple]] = []

    def add(name: str, kind: str, *payload: 'Any') -> None:
        if name in allowed:
            events.append((name, kind, payload))

    def visit(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                if stmt.name in candidates and isinstance(stmt.value, ast.ListLit):
                    add(stmt.name, "listlit", stmt.value.elements)
                else:
                    add(stmt.name, "expr", stmt.value)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    add(stmt.target.name, "aug", stmt.op, stmt.value)
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    add(name, "type", _TYPE_TOP)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    add(stmt.catch_name, "type", _TYPE_TOP)
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                visit(stmt.body)
            elif isinstance(stmt, ast.For):
                is_range = (
                    range_allowed
                    and isinstance(stmt.iterable, ast.Call)
                    and isinstance(stmt.iterable.callee, ast.Var)
                    and stmt.iterable.callee.name == "range"
                    and 1 <= len(stmt.iterable.args) <= 3
                )
                add(stmt.name, "type", "int" if is_range else _TYPE_TOP)
                visit(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                add(stmt.name, "type", _TYPE_TOP)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    add(ast.import_binding(module_name, alias), "type", _TYPE_TOP)
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    add(alias or member_name, "type", _TYPE_TOP)

    visit(statements)
    # Writes inside nested functions come after the scope's own assignments,
    # so a candidate's list literal is seen before the values stored into it.
    for name, writes in candidates.items():
        if name in allowed:
            for kind, payload in writes:
                events.append((name, kind, payload))
    return events


def infer_scope_types(
    statements: list[ast.Node],
    allowed_names: 'Any',
    params: 'Any' = (),
    range_allowed: bool = False,
    outer_types: dict[str, str] | None = None,
) -> dict[str, str]:
    """Find local variables whose type is known in this scope.

    This is a small static analysis for the Python backend. It tracks locals
    that always hold an ``int``, a ``str``, a ``list``, a ``dict``, or an
    ``intlist`` (a list that never escapes and only holds ints). Generated
    code then uses plain Python operations instead of the guarded dynamic
    ones. Unknown or conflicting assignments give no type, which falls back
    to the general rules. ``outer_types`` carries the types of enclosing
    scopes for free variables read by a nested function.
    """
    own = set(allowed_names)
    if not own:
        return {}
    types = dict(outer_types or {})
    for name in own:
        types[name] = _TYPE_BOTTOM
    for name in params:
        if name in own:
            types[name] = _TYPE_TOP
    # Only literal list assignments can pass _ListUseScanner. Filter from
    # the type event stream, including branches, before scanning for escapes.
    events = _scope_type_events(statements, own, range_allowed)
    possible = {name for name, kind, payload in events
                if kind == "expr" and isinstance(payload[0], ast.ListLit)}
    list_candidates: dict[str, list[tuple[str, tuple]]] = {}
    for name in possible:
        scanner = _ListUseScanner(name)
        scanner.scan_block(statements, frozenset())
        # An int list also needs every list literal to be long enough for the
        # constant indexes used on it, so no bounds check is needed later.
        if (
            scanner.ok
            and scanner.saw_list
            and scanner.lengths
            and min(scanner.lengths) > scanner.max_index
        ):
            list_candidates[name] = scanner.writes
    if list_candidates:
        events = _scope_type_events(statements, own, range_allowed, list_candidates)
    allowed = set(types)
    for _ in range(len(own) + 2):
        changed = False
        for name, kind, payload in events:
            if kind == "expr":
                event_type = _infer_expr_type(payload[0], types, allowed)
            elif kind == "type":
                event_type = payload[0]
            elif kind == "listlit":
                elements = payload[0]
                if all(_infer_expr_type(element, types, allowed) == "int" for element in elements):
                    event_type = "intlist"
                else:
                    event_type = _TYPE_TOP
            elif kind == "index_assign":
                # These events constrain a candidate list's item type; the
                # container stays an intlist when the stored value is an int.
                event_type = (
                    "intlist" if _infer_expr_type(payload[0], types, allowed) == "int" else _TYPE_TOP
                )
            elif kind == "index_aug":
                op_char, value_node = payload
                if op_char in ("+", "-", "*"):
                    result_type = _infer_binop_type(
                        op_char, "int", _infer_expr_type(value_node, types, allowed)
                    )
                    event_type = "intlist" if result_type == "int" else _TYPE_TOP
                else:
                    event_type = _TYPE_TOP
            elif kind == "aug":
                op, value_node = payload
                op_char = op[:-1] if op.endswith("=") else op
                value_type = _infer_expr_type(value_node, types, allowed)
                if op_char in ("+", "-", "*"):
                    event_type = _infer_binop_type(op_char, types.get(name, _TYPE_TOP), value_type)
                else:
                    event_type = _TYPE_TOP
            else:
                event_type = _TYPE_TOP
            old = types.get(name, _TYPE_TOP)
            new = _join_types(old, event_type)
            if new != old:
                types[name] = new
                changed = True
        if not changed:
            break
    return {name: kind for name, kind in types.items() if name in own and kind in _KNOWN_TYPES}


def _binding_counts(statements: list[ast.Node]) -> dict[str, int]:
    """Count how many times each name is bound anywhere in the program."""
    counts: dict[str, int] = {}

    def bump(name: str) -> None:
        counts[name] = counts.get(name, 0) + 1

    def visit(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                bump(stmt.name)
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    bump(name)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    bump(stmt.target.name)
            elif isinstance(stmt, ast.For):
                bump(stmt.name)
                visit(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                bump(stmt.name)
                visit(stmt.body)
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                visit(stmt.body)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    bump(stmt.catch_name)
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    bump(ast.import_binding(module_name, alias))
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    bump(alias or member_name)

    visit(statements)
    return counts


def _assigned_names(statements: list[ast.Node]) -> set[str]:
    """Names assigned directly in this block (and its nested blocks)."""
    names: set[str] = set()

    def visit(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                names.add(stmt.name)
            elif isinstance(stmt, ast.UnpackAssign):
                names.update(stmt.names)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    names.add(stmt.target.name)
            elif isinstance(stmt, ast.For):
                names.add(stmt.name)
                visit(stmt.body)
            elif isinstance(stmt, ast.While):
                visit(stmt.body)
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    names.add(stmt.catch_name)
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)
            elif isinstance(stmt, ast.FunctionDef):
                names.add(stmt.name)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    names.add(ast.import_binding(module_name, alias))
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    names.add(alias or member_name)

    visit(statements)
    return names


def _callee_label(node: ast.Node) -> str | None:
    if isinstance(node, ast.Var):
        return node.name
    if isinstance(node, ast.Attribute):
        return node.name
    return None


def _contains_call(node: ast.Node) -> bool:
    """True when an expression contains a function call (which needs statements)."""
    if isinstance(node, ast.Call):
        return True
    if isinstance(node, ast.BinOp):
        return _contains_call(node.left) or _contains_call(node.right)
    if isinstance(node, ast.UnaryOp):
        return _contains_call(node.operand)
    if isinstance(node, ast.Compare):
        return any(_contains_call(operand) for operand in node.operands)
    if isinstance(node, ast.ListLit):
        return any(_contains_call(element) for element in node.elements)
    if isinstance(node, ast.MapLit):
        return any(_contains_call(key) or _contains_call(value) for key, value in node.entries)
    if isinstance(node, ast.SetLit):
        return any(_contains_call(element) for element in node.elements)
    if isinstance(node, ast.Index):
        return _contains_call(node.obj) or _contains_call(node.index)
    if isinstance(node, ast.Slice):
        return (
            _contains_call(node.obj)
            or (node.start is not None and _contains_call(node.start))
            or (node.end is not None and _contains_call(node.end))
            or (node.step is not None and _contains_call(node.step))
        )
    if isinstance(node, ast.Attribute):
        return _contains_call(node.obj)
    return False


def _top_level_binding_counts(statements: list[ast.Node]) -> dict[str, int]:
    """Count bindings in one scope without entering nested function bodies."""
    counts: dict[str, int] = {}

    def bump(name: str) -> None:
        counts[name] = counts.get(name, 0) + 1

    def visit(block: list[ast.Node]) -> None:
        for stmt in block:
            if isinstance(stmt, ast.Assign):
                bump(stmt.name)
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    bump(name)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    bump(stmt.target.name)
            elif isinstance(stmt, ast.For):
                bump(stmt.name)
                visit(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                bump(stmt.name)
            elif isinstance(stmt, ast.If):
                visit(stmt.then_branch)
                if stmt.else_branch is not None:
                    visit(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                visit(stmt.body)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    bump(stmt.catch_name)
                visit(stmt.try_branch)
                if stmt.catch_branch is not None:
                    visit(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    visit(stmt.finally_branch)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    bump(ast.import_binding(module_name, alias))
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    bump(alias or member_name)

    visit(statements)
    return counts


def _block_has_call(block: list[ast.Node]) -> bool:
    """True when any expression in this block contains a function call."""
    pending: list[Any] = list(block)
    while pending:
        value = pending.pop()
        if isinstance(value, ast.Call):
            return True
        if isinstance(value, ast.Node):
            for slot in value.__slots__:
                child = getattr(value, slot, None)
                if isinstance(child, (ast.Node, list)):
                    pending.append(child)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, (ast.Node, list)):
                    pending.append(item)
    return False


def _factory_return_info(node: ast.FunctionDef) -> tuple[int, bool] | None:
    """(arity, leaf) when a function always returns one of its local functions.

    Only returns of local functions defined directly in the function are
    recognized, and every return must agree on the same parameter count and
    call-free (leaf) body. Anything dynamic or uncertain returns None. Calls
    to a known leaf function can skip the type, argument and recursion checks
    of the general call path while keeping Bibo's depth-limit error.
    """
    local_functions = {
        stmt.name: stmt for stmt in node.body if isinstance(stmt, ast.FunctionDef)
    }
    if not local_functions or not node.body or not isinstance(node.body[-1], ast.Return):
        return None
    params = set(node.params)
    if any(name in params for name in local_functions):
        return None
    outer_counts = _top_level_binding_counts(node.body)
    if any(outer_counts.get(name) != 1 for name in local_functions):
        return None
    returns: list[ast.Return] = []
    failed = False

    def collect(block: list[ast.Node]) -> None:
        nonlocal failed
        for stmt in block:
            if failed:
                return
            if isinstance(stmt, ast.FunctionDef):
                continue
            if isinstance(stmt, ast.Return):
                returns.append(stmt)
            elif isinstance(stmt, ast.If):
                collect(stmt.then_branch)
                if stmt.else_branch is not None:
                    collect(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                collect(stmt.body)
            elif isinstance(stmt, ast.For):
                collect(stmt.body)
            elif isinstance(stmt, ast.Try):
                failed = True
                return

    collect(node.body)
    if failed or not returns:
        return None
    info: tuple[int, bool] | None = None
    for ret in returns:
        if not isinstance(ret.value, ast.Var) or ret.value.name not in local_functions:
            return None
        local = local_functions[ret.value.name]
        if local.defaults:
            return None
        current = (len(local.params), not _block_has_call(local.body))
        if info is None:
            info = current
        elif info != current:
            return None
    return info


class LineRecord:
    """What one generated Python line corresponds to in the Bibo source.

    vars maps Python variable names read on this line to (line, col, bibo_name)
    of their first occurrence. When Python raises NameError we use it to point
    at the exact variable, even inside a longer expression.
    """

    __slots__ = ("line", "col", "func_name", "kind", "name", "is_top", "vars")

    def __init__(
        self, line: int, col: int, func_name: str, kind: str = "stmt", name: str | None = None,
        is_top: bool = False, vars_: dict | None = None,
    ) -> None:
        self.line = line
        self.col = col
        self.func_name = func_name
        self.kind = kind
        self.name = name
        self.is_top = is_top
        self.vars = vars_ if vars_ is not None else {}


class GeneratedCode:
    """Result of compiling one Bibo program with the Python backend."""

    __slots__ = ("source", "line_map", "global_names")

    def __init__(self, source, line_map, global_names) -> None:
        self.source = source
        self.line_map = line_map
        self.global_names = global_names


# Bytecode cache for imported Bibo modules. The key covers the source text,
# the Bibo version, the Python version/cache tag and this schema number; bump
# the schema whenever code generation changes so old cache files are ignored.
_MODULE_CACHE_SCHEMA = 7
_MODULE_CACHE_LIMIT = 512


def _cache_tag() -> str:
    return (
        f"{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}|"
        f"{getattr(sys.implementation, 'cache_tag', '')}"
    )


def _module_cache_dir() -> str:
    override = os.environ.get("BIBO_CACHE_DIR")
    if override:
        return override
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "Bibo", "Cache")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "bibo")


def _module_cache_path(source: str) -> str:
    import hashlib

    head = f"{_MODULE_CACHE_SCHEMA}|{__version__}|{_cache_tag()}|module\0".encode("utf-8")
    digest = hashlib.sha256(head + source.encode("utf-8")).hexdigest()
    return os.path.join(_module_cache_dir(), "mod-" + digest + ".bin")


def _encode_line_map(line_map) -> "list[Any]":
    encoded: "list[Any]" = []
    for record in line_map:
        if record is None:
            encoded.append(None)
        else:
            encoded.append(
                (
                    record.line,
                    record.col,
                    record.func_name,
                    record.kind,
                    record.name,
                    record.is_top,
                    tuple(record.vars.items()),
                )
            )
    return encoded


def _decode_line_map(encoded) -> "list[Any]":
    decoded: "list[Any]" = []
    for item in encoded:
        if item is None:
            decoded.append(None)
        else:
            line, col, func_name, kind, name, is_top, vars_items = item
            decoded.append(LineRecord(line, col, func_name, kind, name, is_top, dict(vars_items)))
    return decoded


def _load_cached_module(source: str):
    import marshal
    import types

    cache_path = _module_cache_path(source)
    try:
        with open(cache_path, "rb") as handle:
            payload = handle.read()
    except OSError:
        return None
    try:
        data = marshal.loads(payload)
        if not isinstance(data, tuple) or len(data) != 6:
            return None
        schema, version, tag, code, encoded_lines, global_names = data
        if schema != _MODULE_CACHE_SCHEMA or version != __version__ or tag != _cache_tag():
            return None
        if not isinstance(code, types.CodeType) or not isinstance(encoded_lines, list):
            return None
        return code, _decode_line_map(encoded_lines), list(global_names)
    except Exception:  # noqa: BLE001 - a corrupt cache file is simply ignored
        return None


def _save_cached_module(source: str, code, line_map, global_names) -> None:
    import marshal

    cache_dir = _module_cache_dir()
    temporary = None
    try:
        os.makedirs(cache_dir, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(cache_dir, 0o700)
            except OSError:
                pass
        cache_path = _module_cache_path(source)
        payload = marshal.dumps(
            (
                _MODULE_CACHE_SCHEMA,
                __version__,
                _cache_tag(),
                code,
                _encode_line_map(line_map),
                tuple(global_names),
            )
        )
        temporary = f"{cache_path}.{os.getpid()}.tmp"
        with open(temporary, "wb") as handle:
            handle.write(payload)
        os.replace(temporary, cache_path)
        temporary = None
        names = [name for name in os.listdir(cache_dir) if name.startswith("mod-") and name.endswith(".bin")]
        if len(names) > _MODULE_CACHE_LIMIT:
            ranked = sorted(
                ((os.path.getmtime(os.path.join(cache_dir, name)), name) for name in names),
                key=lambda pair: pair[0],
            )
            for _mtime, name in ranked[: len(names) - _MODULE_CACHE_LIMIT // 2]:
                try:
                    os.remove(os.path.join(cache_dir, name))
                except OSError:
                    pass
    except OSError:
        if temporary is not None:
            try:
                os.remove(temporary)
            except OSError:
                pass


def _bind_code_filename(code, filename: str):
    """Return a copy of a cached code tree whose co_filename is this module's."""
    import types

    if code.co_filename == filename:
        return code
    consts = tuple(
        _bind_code_filename(item, filename) if isinstance(item, types.CodeType) else item
        for item in code.co_consts
    )
    return code.replace(co_filename=filename, co_consts=consts)


class PythonCodeGen:
    def __init__(self, program: ast.Program, echo: bool = False, module: bool = False) -> None:
        self.program = program
        self.echo = echo
        self.module = module
        self.range_fast = not echo and not _assigns_name(program.statements, "range")
        self.lines: list[str] = ["# Generated by the Bibo Python backend."]
        self.line_map: list[LineRecord | None] = [None]
        self.indent = 0
        self.temp_index = 0
        self.func_scopes: list[set[str]] = []
        self.type_scopes: list[dict[str, str]] = []
        self.loop_type_cache: list[dict[str, str]] = []
        self.current_func = "main"
        self.is_top = True
        self.top_names = collect_scope_names(program.statements)
        function_reads = _collect_function_reads(program.statements)
        # Top-level names that no function reads can be plain Python locals in
        # the generated main function (much faster than globals) and are
        # published back to the module namespace at the end. Built-ins stay
        # globals so assigning to a built-in name later keeps the same rules
        # as before.
        self.localized_top = {
            name for name in self.top_names
            if name not in BUILTINS and name != "args" and name not in function_reads
        }
        self.pending_vars: dict[str, tuple[int, int, str]] = {}
        # Top-level functions whose name is bound exactly once in the whole
        # program. A self-call inside such a function can go straight to the
        # generated Python function instead of looking the name up and
        # checking its type on every call.
        counts = _binding_counts(program.statements)
        self.stable_functions = {
            stmt.name
            for stmt in program.statements
            if isinstance(stmt, ast.FunctionDef)
            and counts.get(stmt.name) == 1
            and stmt.name not in BUILTINS
        }
        # Built-ins that nothing in the program reassigns and that no local
        # scope shadows can use direct Python fast paths instead of the generic
        # builtin call machinery. Local scopes are checked at each call site.
        self.stable_builtins = {
            name for name in ("append", "pop", "len", "str", "type") if counts.get(name, 0) == 0
        }
        self.current_arity: tuple[int, int] | None = None
        self.loop_depth = 0
        self.temp_kinds: dict[str, str] = {}
        self.int_name = ""
        self.int_depth_temp: str | None = None
        self.top_bindings = _top_level_binding_counts(program.statements)
        self.factory_infos: dict[str, tuple[int, bool]] = {}
        for stmt in program.statements:
            if isinstance(stmt, ast.FunctionDef) and stmt.name in self.stable_functions:
                info = _factory_return_info(stmt)
                if info is not None:
                    self.factory_infos[stmt.name] = info
        # Top-level names that hold the local function returned by a known
        # factory. A call to such a leaf function skips the general call path.
        self.known_leaf_functions: dict[str, int] = {}

    # --- emitting ---------------------------------------------------------
    def new_temp(self) -> str:
        self.temp_index += 1
        return f"{_RT}t{self.temp_index}"

    def emit(
        self,
        text: str,
        line: int = 1,
        col: int = 1,
        kind: str = "stmt",
        name: str | None = None,
    ) -> None:
        self.lines.append("    " * self.indent + text)
        self.line_map.append(
            LineRecord(line, col, self.current_func, kind, name, self.is_top, dict(self.pending_vars))
        )
        self.pending_vars.clear()

    def compile(self) -> GeneratedCode:
        main_name = helper("main")
        self.emit(f"def {main_name}():", 1, 1)
        self.indent += 1
        if self.top_names:
            global_names = [name for name in self.top_names if name not in self.localized_top]
            if global_names:
                self.emit("global " + ", ".join(py_identifier(name) for name in global_names), 1, 1)
        self.emit(self.type_aliases(), 1, 1)
        main_types = infer_scope_types(
            self.program.statements, self.localized_top, (), range_allowed=self.range_fast
        )
        self.type_scopes.append(main_types)
        try:
            self.compile_block(self.program.statements, 1, 1)
        finally:
            self.type_scopes.pop()
        if self.localized_top:
            self.emit(f"{helper('publish')}({helper('locals')}())", 1, 1)
        self.emit("return None", 1, 1)
        self.indent -= 1
        self.emit(f"{main_name}()", 1, 1)
        return GeneratedCode("\n".join(self.lines) + "\n", self.line_map, list(self.top_names))

    def compile_block(self, statements: list[ast.Node], line: int, col: int) -> None:
        if not statements:
            self.emit("pass", line, col)
            return
        for stmt in statements:
            self.compile_statement(stmt)

    def is_local_or_free(self, name: str) -> bool:
        return any(name in scope for scope in self.func_scopes)

    def emit_counted_loop(self, node: ast.While, *, integer_body: bool = False) -> bool:
        """Lower a local, unit-step integer loop with a fixed bound to a lazy range.

        Only accept straight-line assignments before the step. This excludes
        early exits, calls, changes to either operand and hidden assignments.
        Keep the original counter visible to a failing statement. On normal
        exit a nonempty loop leaves the first value outside the range.
        """
        condition = node.condition
        if isinstance(condition, ast.Compare) and len(condition.ops) == 1:
            lhs, bound = condition.operands
            op = condition.ops[0]
        elif isinstance(condition, ast.BinOp):
            lhs, bound, op = condition.left, condition.right, condition.op
        else:
            return False
        if op not in ("<", "<=", ">", ">=") or not node.body or not isinstance(lhs, ast.Var):
            return False
        if not isinstance(bound, ast.Var) and not self.is_int_literal(bound):
            return False
        protected = {lhs.name}
        if isinstance(bound, ast.Var):
            protected.add(bound.name)
        if not integer_body:
            if any(not self.is_call_stable(name) for name in protected):
                return False
            if self.known_type(lhs) != "int" or self.known_type(bound) != "int":
                return False

        step = 1 if op in ("<", "<=") else -1
        symbol = "+" if step == 1 else "-"
        last = node.body[-1]
        if isinstance(last, ast.Assign) and last.name == lhs.name and isinstance(last.value, ast.BinOp):
            expr = last.value
            if expr.op != symbol or not isinstance(expr.left, ast.Var) or expr.left.name != lhs.name:
                return False
            delta = expr.right
        elif (isinstance(last, ast.AugAssign) and isinstance(last.target, ast.Var)
              and last.target.name == lhs.name and last.op == symbol + "="):
            delta = last.value
        else:
            return False
        if not isinstance(delta, ast.NumberLit) or type(delta.value) is not int or delta.value != 1:
            return False

        body = node.body[:-1]
        for stmt in body:
            if isinstance(stmt, ast.Assign):
                target = stmt.name
            elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Var):
                target = stmt.target.name
            else:
                return False
            if target in protected or _contains_call(stmt.value):
                return False

        iterator = self.new_temp()
        counter = py_identifier(lhs.name)
        self.note_var(lhs)
        if isinstance(bound, ast.Var):
            self.note_var(bound)
            stop = py_identifier(bound.name)
        else:
            stop = repr(bound.value)
        if op in ("<=", ">="):
            stop = f"({stop} {symbol} 1)"
        self.emit(f"{iterator} = {helper('counted_range')}({counter}, {stop}, {step})",
                  condition.line, condition.col)
        self.emit(f"for {counter} in {iterator}:", node.line, node.col)
        self.indent += 1
        self.loop_depth += 1
        try:
            if integer_body and body:
                self.emit_int_block(body)
            else:
                self.compile_block(body, node.line, node.col)
        finally:
            self.loop_depth -= 1
            self.indent -= 1
        self.emit(f"if {iterator}: {counter} = {iterator}.stop", last.line, last.col)
        return True

    # --- statements -------------------------------------------------------
    def compile_statement(self, node: ast.Node) -> None:
        if isinstance(node, ast.Assign):
            value = self.compile_expr(node.value)
            self.emit(f"{py_identifier(node.name)} = {value}", node.line, node.col)
            if self.is_top and self.indent == 1 and self.top_bindings.get(node.name) == 1:
                self.known_leaf_functions.pop(node.name, None)
                if isinstance(node.value, ast.Call) and isinstance(node.value.callee, ast.Var):
                    info = self.factory_infos.get(node.value.callee.name)
                    if info is not None and info[1]:
                        self.known_leaf_functions[node.name] = info[0]
        elif isinstance(node, ast.IndexAssign):
            # The value is evaluated first, then the target object and its index.
            obj_node = node.target.obj
            index_node = node.target.index
            if not (
                _contains_call(node.value) or _contains_call(obj_node) or _contains_call(index_node)
            ):
                value = self.compile_pure(node.value)
                obj = self.compile_pure(obj_node)
                index = self.compile_pure(index_node)
                obj_kind = self.expr_kind(obj_node) if isinstance(obj_node, ast.Var) else None
                if obj_kind == "dict" and self.expr_kind(index_node) == "str":
                    # Python stores value, object, index in the same order as Bibo.
                    self.emit(f"{obj}[{index}] = {value}", node.line, node.col)
                elif obj_kind == "intlist" and _is_nonneg_int_literal(index_node):
                    # Fixed-size list with a guaranteed in-range index: one
                    # plain store. The value was already evaluated above.
                    tmp = self.lock_value(value, node.value, node.line, node.col)
                    self.note_var(obj_node)
                    self.emit(f"{obj}[{index}] = {tmp}", node.line, node.col)
                elif obj_kind == "list" and _is_nonneg_int_literal(index_node):
                    # The value is evaluated first, as Bibo requires. The guard
                    # inlines the common in-range store; everything else keeps
                    # the helper's checks and error message.
                    tmp = self.lock_value(value, node.value, node.line, node.col)
                    self.note_var(obj_node)
                    self.emit(f"if {index} < {helper('len')}({obj}):", node.line, node.col)
                    self.indent += 1
                    self.emit(f"{obj}[{index}] = {tmp}", node.line, node.col)
                    self.indent -= 1
                    self.emit("else:", node.line, node.col)
                    self.indent += 1
                    self.emit(
                        f"{helper('store_index_ordered')}({tmp}, {obj}, {index}, {node.line}, {node.col})",
                        node.line, node.col,
                    )
                    self.indent -= 1
                else:
                    self.emit(
                        f"{helper('store_index_ordered')}({value}, {obj}, {index}, {node.line}, {node.col})",
                        node.line, node.col,
                    )
            else:
                value = self.compile_expr(node.value)
                if _contains_call(obj_node) or _contains_call(index_node):
                    value = self.lock_value(value, node.value)
                obj = self.compile_expr(obj_node)
                if _contains_call(index_node):
                    obj = self.lock_value(obj, obj_node)
                index = self.compile_expr(index_node)
                self.emit(
                    f"{helper('store_index_ordered')}({value}, {obj}, {index}, {node.line}, {node.col})",
                    node.line, node.col,
                )
        elif isinstance(node, ast.AugAssign):
            self.compile_aug_assign(node)
        elif isinstance(node, ast.UnpackAssign):
            value = self.compile_expr(node.value)
            tmp = self.new_temp()
            self.emit(
                f"{tmp} = {helper('unpack')}({value}, {len(node.names)}, {node.line}, {node.col})",
                node.line, node.col,
            )
            for position, name in enumerate(node.names):
                self.emit(f"{py_identifier(name)} = {tmp}[{position}]", node.line, node.col)
        elif isinstance(node, ast.Try):
            saved_depth = self.new_temp()
            self.emit(f"{saved_depth} = {helper('engine')}.depth", node.line, node.col)
            self.emit("try:", node.line, node.col)
            self.indent += 1
            self.compile_block(node.try_branch, node.line, node.col)
            self.indent -= 1
            if node.catch_branch is not None:
                exc_name = helper("exc")
                self.emit(f"except {helper('CATCH_ERRORS')} as {exc_name}:", node.line, node.col)
                self.indent += 1
                self.emit(f"{helper('engine')}.depth = {saved_depth}", node.line, node.col)
                self.emit(
                    f"{py_identifier(node.catch_name)} = {helper('error_value')}({exc_name})",
                    node.line, node.col,
                )
                self.compile_block(node.catch_branch, node.line, node.col)
                self.indent -= 1
            if node.finally_branch is not None:
                # Python's own finally runs on return, break, continue and
                # errors, which is exactly Bibo's rule; an error inside the
                # finally block replaces the earlier one.
                self.emit("finally:", node.line, node.col)
                self.indent += 1
                self.compile_block(node.finally_branch, node.line, node.col)
                self.indent -= 1
        elif isinstance(node, ast.ExprStmt):
            value = self.compile_expr(node.expr)
            if self.echo:
                self.emit(f"{helper('echo')}({value})", node.line, node.col)
            else:
                # Evaluate the expression for its effects (and errors).
                self.emit(value, node.line, node.col)
        elif isinstance(node, ast.If):
            condition = self.compile_expr(node.condition)
            self.emit(f"if {condition}:", node.condition.line, node.condition.col)
            self.indent += 1
            self.compile_block(node.then_branch, node.line, node.col)
            self.indent -= 1
            if node.else_branch is not None:
                self.emit("else:", node.line, node.col)
                self.indent += 1
                self.compile_block(node.else_branch, node.line, node.col)
                self.indent -= 1
        elif isinstance(node, ast.While):
            if self.emit_counted_loop(node):
                return
            if not _contains_call(node.condition):
                cache: dict[str, str] = {}
                if not self.has_short_circuit(node.condition):
                    assigned = _assigned_names(node.body)
                    candidates: list[tuple[str, ast.Node]] = []
                    self.collect_condition_vars(node.condition, candidates)
                    for name, operand in candidates:
                        if name in assigned or not self.can_cache_in_loop(name):
                            continue
                        if self.lookup_loop_type(name) is not None:
                            continue
                        temp = self.new_temp()
                        self.emit(
                            f"{temp} = {helper('type')}({py_identifier(name)}) is {helper('int')}",
                            operand.line,
                            operand.col,
                            "var",
                            name,
                        )
                        cache[name] = temp
                self.loop_type_cache.append(cache)
                try:
                    condition = self.compile_pure(node.condition)
                finally:
                    self.loop_type_cache.pop()
                self.emit(f"while {condition}:", node.condition.line, node.condition.col)
                self.indent += 1
                self.loop_depth += 1
                try:
                    self.compile_block(node.body, node.line, node.col)
                finally:
                    self.loop_depth -= 1
                self.indent -= 1
            else:
                # A condition with a call may need temporary statements; run
                # them at the top of each iteration.
                self.emit("while True:", node.line, node.col)
                self.indent += 1
                condition = self.compile_expr(node.condition)
                self.emit(f"if not {condition}:", node.condition.line, node.condition.col)
                self.indent += 1
                self.emit("break", node.line, node.col)
                self.indent -= 1
                self.loop_depth += 1
                try:
                    self.compile_block(node.body, node.line, node.col)
                finally:
                    self.loop_depth -= 1
                self.indent -= 1
        elif isinstance(node, ast.For):
            iterable = node.iterable
            use_range = (
                self.range_fast
                and not self.is_local_or_free("range")
                and isinstance(iterable, ast.Call)
                and isinstance(iterable.callee, ast.Var)
                and iterable.callee.name == "range"
                and 1 <= len(iterable.args) <= 3
            )
            iterator = self.new_temp()
            if use_range:
                args = self.compile_ordered_children(
                    list(iterable.args), iterable.line, iterable.col
                )
                self.emit(
                    f"{iterator} = {helper('range_iter')}({iterable.line}, {iterable.col}, {', '.join(args)})",
                    iterable.line, iterable.col,
                )
            else:
                value = self.compile_expr(iterable)
                self.emit(
                    f"{iterator} = {helper('iter_for')}({value}, {iterable.line}, {iterable.col})",
                    iterable.line, iterable.col,
                )
            self.emit(f"for {py_identifier(node.name)} in {iterator}:", node.line, node.col)
            self.indent += 1
            self.loop_depth += 1
            try:
                self.compile_block(node.body, node.line, node.col)
            finally:
                self.loop_depth -= 1
            self.indent -= 1
        elif isinstance(node, ast.FunctionDef):
            self.compile_function_def(node)
        elif isinstance(node, ast.Raise):
            value = self.compile_expr(node.value)
            self.emit(
                f"raise {helper('raise_error')}({value}, {node.line}, {node.col})",
                node.line, node.col,
            )
        elif isinstance(node, ast.Return):
            if node.value is None:
                self.emit("return None", node.line, node.col)
            else:
                value = self.compile_expr(node.value)
                self.emit(f"return {value}", node.line, node.col)
        elif isinstance(node, ast.Break):
            self.emit("break", node.line, node.col)
        elif isinstance(node, ast.Continue):
            self.emit("continue", node.line, node.col)
        elif isinstance(node, ast.Import):
            for module_name, alias in node.names:
                tmp = self.new_temp()
                self.emit(
                    f"{tmp} = {helper('import_module')}({module_name!r}, {node.line}, {node.col})",
                    node.line, node.col,
                )
                self.emit(f"{py_identifier(ast.import_binding(module_name, alias))} = {tmp}", node.line, node.col)
        elif isinstance(node, ast.ImportFrom):
            for member_name, alias in node.names:
                tmp = self.new_temp()
                self.emit(
                    f"{tmp} = {helper('import_from')}({node.module!r}, {member_name!r}, "
                    f"{node.line}, {node.col})",
                    node.line, node.col,
                )
                self.emit(f"{py_identifier(alias or member_name)} = {tmp}", node.line, node.col)
        else:
            raise AssertionError(f"Unknown statement node: {type(node).__name__}")

    def compile_aug_assign(self, node: ast.AugAssign) -> None:
        target = node.target
        op = node.op[:-1]
        line, col = node.line, node.col
        if isinstance(target, ast.Var):
            python_name = py_identifier(target.name)
            if not _contains_call(node.value):
                self.note_var(target)
                value = self.compile_pure(node.value)
                # Reuse the binary expression guards. Indexed writes and
                # effectful right sides still use the single-evaluation path.
                if op in ("+", "-", "*"):
                    expression = self.int_fast_binop(op, target, node.value, python_name, value, line, col)
                else:
                    expression = f"{helper(_HELPERS[op])}({python_name}, {value}, {line}, {col})"
                self.emit(f"{python_name} = {expression}", line, col)
                return
            # The left side is read before the right side runs.
            old = self.lock_value(python_name, target)
            value = self.compile_expr(node.value)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper(_HELPERS[op])}({old}, {value}, {line}, {col})", line, col
            )
            self.emit(f"{python_name} = {result}", line, col)
            return
        # Index target: evaluate object and index once, read the old value,
        # evaluate the right side, then store the result back.
        obj = self.lock_value(self.compile_expr(target.obj), target.obj)
        index = self.lock_value(self.compile_expr(target.index), target.index)
        old = self.new_temp()
        self.emit(f"{old} = {helper('index')}({obj}, {index}, {line}, {col})", line, col)
        value = self.compile_expr(node.value)
        result = self.new_temp()
        self.emit(
            f"{result} = {helper(_HELPERS[op])}({old}, {value}, {line}, {col})", line, col
        )
        self.emit(
            f"{helper('store_index_ordered')}({result}, {obj}, {index}, {line}, {col})",
            line, col,
        )

    def compile_function_def(self, node: ast.FunctionDef) -> None:
        default_values: list[str] = []
        for default_node in node.defaults:
            value = self.compile_expr(default_node)
            tmp = self.new_temp()
            self.emit(f"{tmp} = {value}", default_node.line, default_node.col)
            default_values.append(tmp)

        body_name = helper("fn_" + py_identifier(node.name).lstrip("_"))
        int_spec = _int_specializable(node, self.stable_functions)
        int_name = body_name + "__int" if int_spec else ""
        min_args = len(node.params) - len(node.defaults)
        py_params = [py_identifier(param) for param in node.params]
        first_default = len(node.params) - len(node.defaults)
        header_params: list[str] = []
        for index, param in enumerate(py_params):
            if index >= first_default:
                header_params.append(f"{param}={default_values[index - first_default]}")
            else:
                header_params.append(param)
        self.emit(f"def {body_name}({', '.join(header_params)}):", node.line, node.col)
        self.indent += 1
        body_start = len(self.lines)

        old_func, old_top = self.current_func, self.is_top
        old_arity = self.current_arity
        old_loop_depth = self.loop_depth
        self.current_func = node.name
        self.is_top = False
        self.current_arity = (min_args, len(node.params))
        self.loop_depth = 0
        scope = set(node.params) | set(collect_scope_names(node.body))
        self.func_scopes.append(scope)
        try:
            if int_spec:
                # All-int calls go to the pure integer twin below. The twin
                # counts its own calls with a depth parameter, so the limit
                # and the error trace match the VM.
                conditions = " and ".join(
                    f"{helper('type')}({param}) is {helper('int')}" for param in py_params
                )
                self.emit(f"if {conditions}:", node.line, node.col)
                self.indent += 1
                self.emit(
                    f"return {int_name}({', '.join(py_params)}, {helper('engine')}.depth)",
                    node.line,
                    node.col,
                    "int_dispatch",
                )
                self.indent -= 1
            outer_types: dict[str, str] = {}
            for mapping in self.type_scopes:
                outer_types.update(mapping)
            body_types = infer_scope_types(
                node.body,
                scope,
                node.params,
                range_allowed=self.range_fast and not self.is_local_or_free("range"),
                outer_types=outer_types,
            )
            # The function sees its own locals plus the typed variables of the
            # scopes around it (nested functions can read those, never rebind
            # them). Its own names shadow the outer ones.
            visible_types = dict(outer_types)
            for name in scope:
                visible_types.pop(name, None)
            visible_types.update(body_types)
            self.type_scopes.append(visible_types)
            try:
                self.compile_block(node.body, node.line, node.col)
            finally:
                self.type_scopes.pop()
        finally:
            self.func_scopes.pop()
            self.current_func, self.is_top, self.current_arity = old_func, old_top, old_arity
            self.loop_depth = old_loop_depth
            self.indent -= 1
        # Alias only the helpers this body actually uses. Assigning all three
        # aliases on every call would slow down small hot functions; adding
        # them as default parameters would hide wrong-argument-count errors.
        body_text = "\n".join(self.lines[body_start:])
        aliases: list[str] = []
        if helper("type") in body_text:
            aliases.append(f"{helper('type')} = {helper('pytype')}")
        if helper("int") in body_text:
            aliases.append(f"{helper('int')} = {helper('pyint')}")
        if helper("engine") in body_text:
            aliases.append(f"{helper('engine')} = {helper('engine_obj')}")
        if aliases:
            self.lines.insert(body_start, "    " * (self.indent + 1) + "; ".join(aliases))
            self.line_map.insert(
                body_start, LineRecord(node.line, node.col, node.name, is_top=False)
            )

        self.emit(
            f"{py_identifier(node.name)} = {helper('make_function')}({body_name}, "
            f"{node.name!r}, {node.params!r}, {min_args})",
            node.line, node.col,
        )
        if int_spec:
            self.emit_int_function(node, int_name)

    def emit_int_function(self, node: ast.FunctionDef, int_name: str) -> None:
        """Emit the pure-integer twin of a specialized function."""
        py_params = [py_identifier(param) for param in node.params]
        params = ", ".join(py_params + [helper("depth")])
        old_func, old_top, old_arity = self.current_func, self.is_top, self.current_arity
        old_int = self.int_name
        old_depth_temp = self.int_depth_temp
        self.int_depth_temp = None
        self.current_func = node.name
        self.is_top = False
        self.current_arity = None
        self.int_name = int_name
        try:
            self.emit(f"def {int_name}({params}):", node.line, node.col)
            self.indent += 1
            try:
                self.emit_int_block(node.body)
            finally:
                self.indent -= 1
        finally:
            self.current_func, self.is_top, self.current_arity = old_func, old_top, old_arity
            self.int_name = old_int
            self.int_depth_temp = old_depth_temp

    def emit_int_block(self, block: list[ast.Node]) -> None:
        for stmt in block:
            self.int_depth_temp = None
            if isinstance(stmt, ast.Return):
                value = self.int_expr(stmt.value)
                self.emit(f"return {value}", stmt.line, stmt.col)
            elif isinstance(stmt, ast.Assign):
                value = self.int_expr(stmt.value)
                self.emit(f"{py_identifier(stmt.name)} = {value}", stmt.line, stmt.col)
            elif isinstance(stmt, ast.AugAssign):
                name = py_identifier(stmt.target.name)
                value = self.int_expr(stmt.value)
                op = stmt.op[0]
                self.emit(f"{name} = (({name}) {op} ({value}))", stmt.line, stmt.col)
            elif isinstance(stmt, ast.If):
                condition = self.int_expr(stmt.condition)
                self.emit(f"if {condition}:", stmt.condition.line, stmt.condition.col)
                self.indent += 1
                self.emit_int_block(stmt.then_branch)
                self.indent -= 1
                if stmt.else_branch is not None:
                    self.emit("else:", stmt.line, stmt.col)
                    self.indent += 1
                    self.emit_int_block(stmt.else_branch)
                    self.indent -= 1
            elif isinstance(stmt, ast.While):
                if self.emit_counted_loop(stmt, integer_body=True):
                    continue
                condition = self.int_expr(stmt.condition)
                self.emit(f"while {condition}:", stmt.condition.line, stmt.condition.col)
                self.indent += 1
                self.emit_int_block(stmt.body)
                self.indent -= 1
            elif isinstance(stmt, ast.Break):
                self.emit("break", stmt.line, stmt.col)
            elif isinstance(stmt, ast.Continue):
                self.emit("continue", stmt.line, stmt.col)
            else:
                raise AssertionError(f"Unexpected int function statement: {type(stmt).__name__}")
            self.int_depth_temp = None

    def int_expr(self, node: ast.Node) -> str:
        """Compile an expression of a validated int function (calls emit statements)."""
        if isinstance(node, ast.NumberLit):
            return repr(node.value)
        if isinstance(node, ast.BoolLit):
            return "True" if node.value else "False"
        if isinstance(node, ast.Var):
            return py_identifier(node.name)
        if isinstance(node, ast.UnaryOp):
            inner = self.int_expr(node.operand)
            if node.op == "-":
                return f"(-({inner}))"
            return f"(not ({inner}))"
        if isinstance(node, ast.BinOp):
            left = self.int_expr(node.left)
            right = self.int_expr(node.right)
            return f"(({left}) {node.op} ({right}))"
        if isinstance(node, ast.Compare):
            left = self.int_expr(node.operands[0])
            right = self.int_expr(node.operands[1])
            return f"(({left}) {node.ops[0]} ({right}))"
        if isinstance(node, ast.Call):
            args = [self.int_expr(argument) for argument in node.args]
            return self.int_self_call(node, args)
        raise AssertionError(f"Unexpected int function expression: {type(node).__name__}")

    def int_self_call(self, node: ast.Call, args: list[str]) -> str:
        """Call the int twin directly, checking Bibo's recursion limit at the call site.

        Calls from one invocation all run at the same depth, so once the first
        guarded call in a statement passes, later calls in that statement reuse
        its depth value without another check (fib(n - 1) + fib(n - 2)).
        """
        line, col = node.line, node.col
        tmp = self.new_temp()
        if self.int_depth_temp is not None:
            self.emit(f"{tmp} = {self.int_name}({', '.join(args)}, {self.int_depth_temp})", line, col)
            return tmp
        depth = self.new_temp()
        self.emit(f"{depth} = {helper('depth')} + 1", line, col)
        self.emit(f"if {depth} <= {MAX_CALL_DEPTH}:", line, col)
        self.indent += 1
        self.emit(f"{tmp} = {self.int_name}({', '.join(args)}, {depth})", line, col)
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.emit(f"{helper('depth_error')}({line}, {col})", line, col)
        self.indent -= 1
        self.int_depth_temp = depth
        return tmp

    # --- expression helpers ----------------------------------------------
    def lock_value(self, expression: str, node: ast.Node | None, line: int = 1, col: int = 1) -> str:
        """Store an already-computed expression in a temporary right now."""
        tmp = self.new_temp()
        kind = "stmt"
        name = None
        if isinstance(node, ast.Var):
            kind, name = "var", node.name
        if node is not None:
            line, col = node.line, node.col
        self.emit(f"{tmp} = {expression}", line, col, kind, name)
        return tmp

    def compile_ordered_children(
        self, children: list[ast.Node | None], line: int, col: int
    ) -> list[str]:
        """Compile children left to right, keeping evaluation order exact.

        Pure expressions that appear before a call are stored in temporaries
        before the call runs, so they are evaluated at the right moment.
        """
        parts: list[str] = []
        pending: list[ast.Node | None] = []
        for child in children:
            if child is None or not _contains_call(child):
                pending.append(child)
                continue
            # Compile each operand immediately before emitting its line. This
            # attaches its variable positions to the correct temporary. Even
            # a stable local must be read before a later call if it is unbound.
            for operand in pending:
                if operand is None:
                    parts.append("None")
                else:
                    parts.append(self.lock_value(self.compile_pure(operand), operand, line, col))
            pending.clear()
            parts.append(self.compile_expr(child))
        for operand in pending:
            parts.append("None" if operand is None else self.compile_pure(operand))
        return parts

    # --- expressions ------------------------------------------------------
    def compile_expr(self, node: ast.Node) -> str:
        """Return a Python expression for node. Calls may emit statements first."""
        if _contains_call(node):
            return self.compile_ordered(node)
        return self.compile_pure(node)

    def compile_pure(self, node: ast.Node) -> str:
        """Compile an expression that contains no calls (so no statements needed)."""
        line, col = node.line, node.col
        if isinstance(node, ast.NumberLit):
            return repr(node.value)
        if isinstance(node, ast.StringLit):
            return repr(node.value)
        if isinstance(node, ast.BoolLit):
            return "True" if node.value else "False"
        if isinstance(node, ast.NullLit):
            return "None"
        if isinstance(node, ast.Var):
            self.note_var(node)
            return py_identifier(node.name)
        if isinstance(node, ast.ListLit):
            return "[" + ", ".join(self.compile_pure(element) for element in node.elements) + "]"
        if isinstance(node, ast.MapLit):
            pairs = [
                f"({self.compile_pure(key)}, {self.compile_pure(value)})"
                for key, value in node.entries
            ]
            pair_text = "(" + ", ".join(pairs) + ("," if len(pairs) == 1 else "") + ")"
            return f"{helper('build_map')}({pair_text}, {line}, {col})"
        if isinstance(node, ast.SetLit):
            items = [self.compile_pure(element) for element in node.elements]
            item_text = "(" + ", ".join(items) + ("," if len(items) == 1 else "") + ")"
            return f"{helper('build_set')}({item_text}, {line}, {col})"
        if isinstance(node, ast.Index):
            obj = self.compile_pure(node.obj)
            index = self.compile_pure(node.index)
            fast = self.list_index_fast(node.obj, node.index, obj, index, line, col)
            if fast is not None:
                return fast
            fast = self.map_index_fast(node.obj, node.index, obj, index, line, col)
            if fast is not None:
                return fast
            return f"{helper('index')}({obj}, {index}, {line}, {col})"
        if isinstance(node, ast.Slice):
            obj = self.compile_pure(node.obj)
            start = self.compile_pure(node.start) if node.start is not None else "None"
            end = self.compile_pure(node.end) if node.end is not None else "None"
            if node.step is not None:
                step = self.compile_pure(node.step)
                return f"{helper('slice')}({obj}, {start}, {end}, {line}, {col}, {step})"
            return f"{helper('slice')}({obj}, {start}, {end}, {line}, {col})"
        if isinstance(node, ast.Attribute):
            return (
                f"{helper('attr')}({self.compile_pure(node.obj)}, {node.name!r}, {line}, {col})"
            )
        if isinstance(node, ast.BinOp):
            left = self.compile_pure(node.left)
            right = self.compile_pure(node.right)
            if node.op in ("and", "or"):
                return f"({left} {node.op} {right})"
            if node.op in ("==", "!=", "<", "<=", ">", ">="):
                return self.int_fast_compare(node.op, node.left, node.right, left, right, line, col)
            return self.int_fast_binop(node.op, node.left, node.right, left, right, line, col)
        if isinstance(node, ast.UnaryOp):
            operand_node = node.operand
            if node.op == "-" and isinstance(operand_node, ast.NumberLit):
                return repr(-operand_node.value)
            if node.op == "~" and self.is_int_literal(operand_node):
                return repr(~operand_node.value)  # type: ignore[attr-defined]
            operand = self.compile_pure(operand_node)
            if node.op == "-":
                fallback = f"{helper('neg')}({operand}, {line}, {col})"
                if isinstance(operand_node, ast.Var):
                    return (
                        f"(-{operand} if {self.int_type_check(operand, operand_node)} else {fallback})"
                    )
                return fallback
            if node.op == "~":
                fallback = f"{helper('invert')}({operand}, {line}, {col})"
                if isinstance(operand_node, ast.Var):
                    return (
                        f"(~{operand} if {self.int_type_check(operand, operand_node)} else {fallback})"
                    )
                return fallback
            return f"(not {operand})"
        if isinstance(node, ast.Compare):
            return self.compile_compare_pure(node)
        raise AssertionError(f"Unexpected pure expression node: {type(node).__name__}")

    @staticmethod
    def is_simple_atom(node: ast.Node) -> bool:
        """A variable or literal: safe to read twice in a guarded fast path."""
        return isinstance(node, (ast.Var, ast.NumberLit, ast.StringLit, ast.BoolLit))

    def list_index_fast(
        self, obj_node: ast.Node, index_node: ast.Node, obj: str, index: str, line: int, col: int
    ) -> str | None:
        """Inline list[constant] for a simple target, with the helper as fallback.

        For example the state[0] in a closure counter. A non-negative literal
        index is required, so strings, maps, negative indexes and out-of-range
        errors keep their normal rules. An intlist is a fixed-size local list
        that cannot fail here, so it needs no check at all.
        """
        if not (self.is_simple_atom(obj_node) and self.is_int_literal(index_node)):
            return None
        if isinstance(obj_node, (ast.BoolLit, ast.StringLit, ast.NumberLit)):
            return None
        value = index_node.value  # type: ignore[attr-defined]
        if value < 0:
            return None
        kind = self.expr_kind(obj_node) if isinstance(obj_node, ast.Var) else None
        if kind == "intlist":
            return f"{obj}[{index}]"
        fallback = f"{helper('index')}({obj}, {index}, {line}, {col})"
        if kind == "list":
            # The analysis already knows this local is always a list.
            guard = f"{index} < {helper('len')}({obj})"
        else:
            guard = (
                f"{helper('type')}({obj}) is {helper('list')} "
                f"and {index} < {helper('len')}({obj})"
            )
        return f"({obj}[{index}] if {guard} else {fallback})"

    def map_index_fast(
        self, obj_node: ast.Node, index_node: ast.Node, obj: str, index: str, line: int, col: int
    ) -> str | None:
        """Inline map[string key] for a known map and string key.

        ``dict.get`` with a private sentinel does the lookup in one step. A
        missing key takes the helper path so Bibo's error message, line and
        column stay the same. The sentinel never leaves the runtime, so a
        Bibo map can never contain it.
        """
        if self.expr_kind(obj_node) != "dict" or self.expr_kind(index_node) != "str":
            return None
        found = self.new_temp()
        missing = helper("missing")
        fallback = f"{helper('index')}({obj}, {index}, {line}, {col})"
        return (
            f"({found} if ({found} := {obj}.get({index}, {missing})) is not {missing} "
            f"else {fallback})"
        )

    def expr_kind(self, node: ast.Node) -> str | None:
        """The inferred type of an expression when the analysis knows it."""
        if isinstance(node, ast.NumberLit):
            return "int" if type(node.value) is int else None
        if isinstance(node, ast.StringLit):
            return "str"
        if isinstance(node, ast.BoolLit) or not self.type_scopes:
            return None
        types = self.type_scopes[-1]
        kind = _infer_expr_type(node, types, types)
        return kind if kind in _KNOWN_TYPES else None

    def known_type(self, node: ast.Node) -> str | None:
        """The inferred type ('int' or 'str') of a simple expression, if known."""
        kind = self.expr_kind(node)
        return kind if kind in ("int", "str") else None

    @staticmethod
    def is_int_literal(node: ast.Node) -> bool:
        return isinstance(node, ast.NumberLit) and type(node.value) is int

    def note_var(self, node: ast.Var) -> None:
        """Remember where a variable read on the next emitted line comes from."""
        python_name = py_identifier(node.name)
        if python_name not in self.pending_vars:
            self.pending_vars[python_name] = (node.line, node.col, node.name)

    @staticmethod
    def type_aliases() -> str:
        """Local aliases for Python's type and int, used by integer fast paths."""
        return (
            f"{helper('type')} = {helper('pytype')}; "
            f"{helper('int')} = {helper('pyint')}; "
            f"{helper('engine')} = {helper('engine_obj')}"
        )

    def has_short_circuit(self, node: ast.Node) -> bool:
        """True when a condition uses and/or/not (checks must not be hoisted past them)."""
        if isinstance(node, ast.BinOp):
            if node.op in ("and", "or"):
                return True
            return self.has_short_circuit(node.left) or self.has_short_circuit(node.right)
        if isinstance(node, ast.UnaryOp):
            return node.op == "not" or self.has_short_circuit(node.operand)
        if isinstance(node, ast.Compare):
            return any(self.has_short_circuit(operand) for operand in node.operands)
        return False

    def is_call_stable(self, name: str) -> bool:
        """True when a function call cannot change this variable's binding.

        Function locals and parameters are private to their call, and the
        localized top-level variables are not read by any function. Such a
        read may stay in place across a call in the same expression.
        """
        if self.func_scopes:
            return name in self.func_scopes[-1]
        return name in self.localized_top

    def can_cache_in_loop(self, name: str) -> bool:
        """A local (or localized top-level) variable whose value a loop body cannot rebind."""
        if any(name in scope for scope in self.func_scopes):
            return True
        return not self.func_scopes and name in self.localized_top

    def lookup_loop_type(self, name: str) -> str | None:
        for cache in reversed(self.loop_type_cache):
            temp = cache.get(name)
            if temp is not None:
                return temp
        return None

    def collect_condition_vars(self, node: ast.Node, out: list[tuple[str, ast.Node]]) -> None:
        """Variables whose int type check in a while condition can be hoisted."""
        if isinstance(node, ast.BinOp):
            if node.op in ("+", "-", "*", "/", "%", "**", "==", "!=", "<", "<=", ">", ">="):
                for operand in (node.left, node.right):
                    if isinstance(operand, ast.Var):
                        if self.known_type(operand) is None and all(operand.name != n for n, _ in out):
                            out.append((operand.name, operand))
                    elif isinstance(operand, (ast.BinOp, ast.Compare, ast.UnaryOp)):
                        self.collect_condition_vars(operand, out)
        elif isinstance(node, ast.Compare):
            for operand in node.operands:
                if isinstance(operand, ast.Var):
                    if self.known_type(operand) is None and all(operand.name != n for n, _ in out):
                        out.append((operand.name, operand))
                elif isinstance(operand, (ast.BinOp, ast.Compare, ast.UnaryOp)):
                    self.collect_condition_vars(operand, out)
        elif isinstance(node, ast.UnaryOp):
            if node.op == "-" and isinstance(node.operand, ast.Var):
                if self.known_type(node.operand) is None and all(node.operand.name != n for n, _ in out):
                    out.append((node.operand.name, node.operand))
            else:
                self.collect_condition_vars(node.operand, out)

    def int_type_check(self, expression: str, node: ast.Node | None = None) -> str:
        if isinstance(node, ast.Var):
            cached = self.lookup_loop_type(node.name)
            if cached is not None:
                return cached
        return f"{helper('type')}({expression}) is {helper('int')}"

    def int_fast_binop(
        self, op: str, left_node: ast.Node, right_node: ast.Node, left: str, right: str,
        line: int, col: int,
    ) -> str:
        """Inline plain integer arithmetic, falling back to the shared helper.

        Operands with an inferred type use plain Python operators directly.
        Unknown operands only inline when they are simple atoms, because a
        runtime guard may repeat an operand; evaluation order stays the same.
        """
        fallback = f"{helper(_HELPERS[op])}({left}, {right}, {line}, {col})"
        if op not in ("+", "-", "*", "/", "%", "**"):
            return fallback
        if isinstance(left_node, ast.BoolLit) or isinstance(right_node, ast.BoolLit):
            return fallback
        left_known = self.known_type(left_node)
        right_known = self.known_type(right_node)
        # Both operands have an inferred type: plain Python gives the same
        # result as Bibo's rules, so no runtime type checks are needed. Each
        # operand appears once, so this also works for index reads and other
        # pure expressions, not just variables and literals.
        if left_known == "int" and right_known == "int":
            # Parenthesize both sides: a left operand such as the compiled
            # "-2" of (-2) ** 2 must not be re-parsed as -(2 ** 2).
            if op in ("+", "-", "*"):
                return f"(({left}) {op} ({right}))"
            if op == "**":
                if self.is_int_literal(right_node) and right_node.value >= 0:  # type: ignore[attr-defined]
                    return f"(({left}) ** ({right}))"
            elif op in ("/", "%"):
                if self.is_int_literal(right_node) and right_node.value != 0:  # type: ignore[attr-defined]
                    return f"(({left}) {op} ({right}))"
        elif op == "+":
            if left_known == "str" and right_known == "str":
                return f"(({left}) + ({right}))"
            if left_known == "str" and right_known == "int":
                return f"(({left}) + {helper('text')}({right}))"
            if left_known == "int" and right_known == "str":
                return f"({helper('text')}({left}) + ({right}))"
        if left_known == "str" or right_known == "str":
            return fallback
        if isinstance(left_node, ast.NumberLit) and not self.is_int_literal(left_node):
            return fallback
        if isinstance(right_node, ast.NumberLit) and not self.is_int_literal(right_node):
            return fallback
        # A runtime guard may repeat an operand, so it only handles simple
        # variables and literals; anything else keeps the helper call.
        if not (self.is_simple_atom(left_node) and self.is_simple_atom(right_node)):
            return fallback
        left_lit = self.is_int_literal(left_node)
        right_lit = self.is_int_literal(right_node)
        checks: list[str] = []
        if not left_lit and left_known != "int":
            checks.append(self.int_type_check(left, left_node))
        if not right_lit and right_known != "int":
            checks.append(self.int_type_check(right, right_node))
        if op in ("/", "%"):
            if right_lit:
                if right_node.value == 0:  # type: ignore[attr-defined]
                    return fallback
            else:
                checks.append(f"{right} != 0")
        elif op == "**":
            if right_lit:
                if right_node.value < 0:  # type: ignore[attr-defined]
                    return fallback
            else:
                checks.append(f"{right} >= 0")
        direct = f"({left} {op} {right})"
        guard = " and ".join(checks)
        if not guard:
            return direct
        return f"({direct} if {guard} else {fallback})"

    def int_fast_compare(
        self, op: str, left_node: ast.Node, right_node: ast.Node, left: str, right: str,
        line: int, col: int,
    ) -> str:
        fallback = f"{helper(_HELPERS[op])}({left}, {right}, {line}, {col})"
        if isinstance(left_node, ast.BoolLit) or isinstance(right_node, ast.BoolLit):
            return fallback
        left_known = self.known_type(left_node)
        right_known = self.known_type(right_node)
        if left_known is not None and left_known == right_known:
            return f"(({left}) {op} ({right}))"
        if left_known == "str" or right_known == "str":
            return fallback
        if isinstance(left_node, ast.NumberLit) and not self.is_int_literal(left_node):
            return fallback
        if isinstance(right_node, ast.NumberLit) and not self.is_int_literal(right_node):
            return fallback
        # A runtime guard may repeat an operand, so it only handles simple
        # variables and literals; anything else keeps the helper call.
        if not (self.is_simple_atom(left_node) and self.is_simple_atom(right_node)):
            return fallback
        left_lit = self.is_int_literal(left_node)
        right_lit = self.is_int_literal(right_node)
        checks: list[str] = []
        if not left_lit and left_known != "int":
            checks.append(self.int_type_check(left, left_node))
        if not right_lit and right_known != "int":
            checks.append(self.int_type_check(right, right_node))
        direct = f"({left} {op} {right})"
        guard = " and ".join(checks)
        if not guard:
            return direct
        return f"({direct} if {guard} else {fallback})"

    def compile_compare_pure(self, node: ast.Compare) -> str:
        line, col = node.line, node.col
        temps = [self.new_temp() for _ in range(len(node.ops) + 1)]
        first = self.compile_pure(node.operands[0])
        second = self.compile_pure(node.operands[1])
        parts = [
            f"{helper(_HELPERS[node.ops[0]])}(({temps[0]} := {first}), "
            f"({temps[1]} := {second}), {line}, {col})"
        ]
        for index in range(1, len(node.ops)):
            following = self.compile_pure(node.operands[index + 1])
            parts.append(
                f"{helper(_HELPERS[node.ops[index]])}({temps[index]}, "
                f"({temps[index + 1]} := {following}), {line}, {col})"
            )
        return "(" + " and ".join(parts) + ")"

    def compile_ordered(self, node: ast.Node) -> str:
        """Compile an expression that contains a call, emitting ordered statements."""
        line, col = node.line, node.col
        if isinstance(node, ast.Call):
            return self.compile_call(node)
        if isinstance(node, ast.BinOp):
            if node.op in ("and", "or"):
                left = self.compile_expr(node.left)
                result = self.new_temp()
                self.emit(f"{result} = {left}", line, col)
                test = result if node.op == "and" else f"not {result}"
                self.emit(f"if {test}:", line, col)
                self.indent += 1
                right = self.compile_expr(node.right)
                self.emit(f"{result} = {right}", line, col)
                self.indent -= 1
                return result
            parts = list(self.compile_ordered_children([node.left, node.right], line, col))
            result = self.new_temp()
            value = f"{helper(_HELPERS[node.op])}({parts[0]}, {parts[1]}, {line}, {col})"
            # Call results have already been stored in temporaries, so an
            # inline integer fast path for + is safe for the common case
            # (for example a recursive fib(n - 1) + fib(n - 2)).
            if node.op == "+":
                left_safe = _contains_call(node.left) or self.is_simple_atom(node.left)
                right_safe = _contains_call(node.right) or self.is_simple_atom(node.right)
                if left_safe and not right_safe:
                    # The left side is already a value or temp, so evaluating
                    # the right side into a temp now keeps left-to-right order
                    # and lets an index read join the inline integer path once.
                    locked = self.new_temp()
                    self.emit(f"{locked} = {parts[1]}", node.right.line, node.right.col)
                    parts[1] = locked
                    right_safe = True
                if left_safe and right_safe:
                    value = (
                        f"(({parts[0]} + {parts[1]}) "
                        f"if {helper('type')}({parts[0]}) is {helper('int')} "
                        f"and {helper('type')}({parts[1]}) is {helper('int')} "
                        f"else {value})"
                    )
            self.emit(f"{result} = {value}", line, col)
            return result
        if isinstance(node, ast.UnaryOp):
            parts = self.compile_ordered_children([node.operand], line, col)
            result = self.new_temp()
            if node.op == "-":
                value = f"{helper('neg')}({parts[0]}, {line}, {col})"
            elif node.op == "~":
                value = f"{helper('invert')}({parts[0]}, {line}, {col})"
            else:
                value = f"(not {parts[0]})"
            self.emit(f"{result} = {value}", line, col)
            return result
        if isinstance(node, ast.Compare):
            return self.compile_compare_ordered(node)
        if isinstance(node, ast.ListLit):
            parts = self.compile_ordered_children(list(node.elements), line, col)
            result = self.new_temp()
            self.emit(f"{result} = [{', '.join(parts)}]", line, col)
            return result
        if isinstance(node, ast.MapLit):
            children: list[ast.Node | None] = []
            for key, value in node.entries:
                children.extend([key, value])
            parts = self.compile_ordered_children(children, line, col)
            pairs = [f"({parts[index]}, {parts[index + 1]})" for index in range(0, len(parts), 2)]
            pair_text = "(" + ", ".join(pairs) + ("," if len(pairs) == 1 else "") + ")"
            result = self.new_temp()
            self.emit(f"{result} = {helper('build_map')}({pair_text}, {line}, {col})", line, col)
            return result
        if isinstance(node, ast.SetLit):
            parts = self.compile_ordered_children(list(node.elements), line, col)
            result = self.new_temp()
            item_text = "(" + ", ".join(parts) + ("," if len(parts) == 1 else "") + ")"
            self.emit(f"{result} = {helper('build_set')}({item_text}, {line}, {col})", line, col)
            return result
        if isinstance(node, ast.Index):
            parts = self.compile_ordered_children([node.obj, node.index], line, col)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper('index')}({parts[0]}, {parts[1]}, {line}, {col})", line, col
            )
            return result
        if isinstance(node, ast.Slice):
            parts = self.compile_ordered_children(
                [node.obj, node.start, node.end, node.step], line, col
            )
            result = self.new_temp()
            if node.step is not None:
                call = (
                    f"{helper('slice')}({parts[0]}, {parts[1]}, {parts[2]}, {line}, {col}, {parts[3]})"
                )
            else:
                call = f"{helper('slice')}({parts[0]}, {parts[1]}, {parts[2]}, {line}, {col})"
            self.emit(f"{result} = {call}", line, col)
            return result
        if isinstance(node, ast.Attribute):
            parts = self.compile_ordered_children([node.obj], line, col)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper('attr')}({parts[0]}, {node.name!r}, {line}, {col})",
                line, col,
            )
            return result
        return self.compile_pure(node)

    def expression_kind(self, node: ast.Node, expression: str) -> str | None:
        """Known static kind of a compiled operand, including builtin results."""
        kind = self.temp_kinds.get(expression)
        if kind is not None:
            return kind
        if isinstance(node, ast.StringLit):
            return "str"
        if isinstance(node, ast.NumberLit) and type(node.value) is int:
            return "int"
        if isinstance(node, ast.Var):
            return self.expr_kind(node)
        return None

    def compile_compare_ordered(self, node: ast.Compare) -> str:
        line, col = node.line, node.col
        previous = self.new_temp()
        first = self.compile_expr(node.operands[0])
        previous_kind = self.expression_kind(node.operands[0], first)
        self.emit(f"{previous} = {first}", line, col)
        result = ""
        direct = {"==": "==", "!=": "!=", "<": "<", "<=": "<=", ">": ">", ">=": ">="}
        for index, op in enumerate(node.ops):
            if index > 0:
                self.emit(f"if {result}:", line, col)
                self.indent += 1
            following_expr = self.compile_expr(node.operands[index + 1])
            following_kind = self.expression_kind(node.operands[index + 1], following_expr)
            following = self.new_temp()
            self.emit(f"{following} = {following_expr}", line, col)
            if index == 0:
                result = self.new_temp()
            can_direct = (
                previous_kind is not None
                and previous_kind == following_kind
                and op in direct
                and (previous_kind == "int" or (previous_kind == "str" and op in ("==", "!=")))
            )
            if can_direct:
                self.emit(f"{result} = ({previous} {direct[op]} {following})", line, col)
            else:
                self.emit(
                    f"{result} = {helper(_HELPERS[op])}({previous}, {following}, {line}, {col})",
                    line, col,
                )
            if index > 0:
                self.indent -= 1
            previous = following
            previous_kind = following_kind
        return result

    def compile_builtin_fast(self, node: ast.Call) -> str | None:
        """Inline a few built-ins when they are provably the real built-in.

        The caller has already checked that the name is never rebound anywhere
        in the program and is not shadowed by a local or closure scope. Every
        fast path keeps the exact error behaviour by falling back to the
        generic builtin call for non-matching values.
        """
        name = node.callee.name if isinstance(node.callee, ast.Var) else ""
        line, col = node.line, node.col
        arguments = list(node.args)
        if name == "append" and len(arguments) == 2:
            collection = self.compile_expr(arguments[0])
            target = self.new_temp()
            self.emit(f"{target} = {collection}", arguments[0].line, arguments[0].col)
            value = self.compile_expr(arguments[1])
            value_vars = self.pending_vars.copy()
            self.pending_vars.clear()
            result = self.new_temp()
            self.emit(f"if {helper('type')}({target}) is {helper('list')}:", line, col)
            self.indent += 1
            self.pending_vars.update(value_vars)
            self.emit(f"{target}.append({value})", line, col)
            self.emit(f"{result} = None", line, col)
            self.indent -= 1
            self.emit("else:", line, col)
            self.indent += 1
            self.pending_vars.update(value_vars)
            self.emit(
                f"{result} = {helper('call')}({helper('engine')}, {py_identifier('append')}, "
                f"({target}, {value}), 'append', {line}, {col})",
                line, col,
            )
            self.indent -= 1
            return result
        if name == "pop" and len(arguments) == 1:
            parts = self.compile_ordered_children(arguments, line, col)
            target = self.new_temp()
            self.emit(f"{target} = {parts[0]}", arguments[0].line, arguments[0].col)
            result = self.new_temp()
            self.emit(
                f"if {helper('type')}({target}) is {helper('list')} and {target}:", line, col
            )
            self.indent += 1
            self.emit(f"{result} = {target}.pop()", line, col)
            self.indent -= 1
            self.emit("else:", line, col)
            self.indent += 1
            self.emit(
                f"{result} = {helper('call')}({helper('engine')}, {py_identifier('pop')}, "
                f"({target},), 'pop', {line}, {col})",
                line, col,
            )
            self.indent -= 1
            return result
        if name == "len" and len(arguments) == 1:
            kind = self.expr_kind(arguments[0])
            if kind not in ("list", "intlist", "str", "dict"):
                return None
            value = self.compile_expr(arguments[0])
            result = self.new_temp()
            self.emit(f"{result} = {helper('len')}({value})", line, col)
            self.temp_kinds[result] = "int"
            return result
        if name == "str" and len(arguments) == 1:
            kind = self.expr_kind(arguments[0])
            if kind == "str":
                return self.compile_expr(arguments[0])
            if kind == "int":
                value = self.compile_expr(arguments[0])
                result = self.new_temp()
                self.emit(f"{result} = {helper('text')}({value})", line, col)
                self.temp_kinds[result] = "str"
                return result
            return None
        if name == "type" and len(arguments) == 1:
            value = self.compile_expr(arguments[0])
            result = self.new_temp()
            self.emit(f"{result} = {helper('type_name')}({value})", line, col)
            self.temp_kinds[result] = "str"
            return result
        return None

    def compile_call(self, node: ast.Call) -> str:
        line, col = node.line, node.col
        label = _callee_label(node.callee)
        if (
            isinstance(node.callee, ast.Var)
            and node.callee.name in self.stable_builtins
            and not any(node.callee.name in scope for scope in self.func_scopes)
        ):
            fast = self.compile_builtin_fast(node)
            if fast is not None:
                return fast
        if (
            isinstance(node.callee, ast.Var)
            and self.is_top
            and node.callee.name in self.known_leaf_functions
            and not self.is_local_or_free(node.callee.name)
            and len(node.args) == self.known_leaf_functions[node.callee.name]
        ):
            args = self.compile_ordered_children(list(node.args), line, col)
            tmp = self.new_temp()
            callee_name = py_identifier(node.callee.name)
            if not self.module:
                # Top-level code of the main program always runs at depth 0:
                # a leaf function cannot recurse, so no depth bookkeeping is
                # needed at all.
                self.emit(f"{tmp} = {callee_name}({', '.join(args)})", line, col)
                return tmp
            argument_vars = self.pending_vars.copy()
            self.pending_vars.clear()
            arg_tuple = "(" + ", ".join(args) + ("," if len(args) == 1 else "") + ")"
            self.emit(f"if {helper('engine')}.depth < {MAX_CALL_DEPTH}:", line, col)
            self.indent += 1
            self.pending_vars.update(argument_vars)
            self.emit(f"{tmp} = {callee_name}({', '.join(args)})", line, col)
            self.indent -= 1
            self.emit("else:", line, col)
            self.indent += 1
            self.pending_vars.update(argument_vars)
            self.emit(
                f"{tmp} = {helper('call')}({helper('engine')}, {callee_name}, {arg_tuple}, "
                f"{label!r}, {line}, {col})",
                line, col,
            )
            self.indent -= 1
            return tmp
        self_recursive = (
            isinstance(node.callee, ast.Var)
            and node.callee.name == self.current_func
            and self.current_func in self.stable_functions
            and self.current_arity is not None
            and self.current_arity[0] <= len(node.args) <= self.current_arity[1]
            and not (self.func_scopes and self.current_func in self.func_scopes[-1])
        )
        if isinstance(node.callee, ast.Var):
            name = node.callee.name
            if self_recursive:
                # The call goes straight to the generated function below, so
                # reading the (stable) function name again is dead work.
                callee = ""
            else:
                callee = self.new_temp()
                kind = "var" if self.is_local_or_free(name) else "call_global"
                self.emit(
                    f"{callee} = {py_identifier(name)}",
                    node.callee.line, node.callee.col, kind, name,
                )
        else:
            callee_value = self.compile_expr(node.callee)
            callee = self.lock_value(callee_value, node.callee)
        args = self.compile_ordered_children(list(node.args), line, col)
        arg_tuple = "(" + ", ".join(args) + ("," if len(args) == 1 else "") + ")"
        label_text = repr(label) if label is not None else "None"
        tmp = self.new_temp()
        if self.loop_depth == 0 and not self_recursive:
            self.emit(
                f"{tmp} = {helper('call_direct')}({helper('engine')}, {callee}, "
                f"{arg_tuple}, {label_text}, {line}, {col})",
                line,
                col,
            )
            return tmp
        # Fast path: a Bibo function is a plain Python function carrying its
        # Bibo name, parameters and arity as attributes (see make_function).
        # Calling it directly avoids a wrapper object and attribute lookups.
        # A TypeError from the call itself (wrong number of arguments) is not
        # raised inside the function body, so the fallback handles it without
        # running user code twice. Builtins, non-functions and very deep
        # recursion also use the shared helper for Bibo's error messages.
        # Branch scaffolding consumes pending_vars before Python evaluates
        # the arguments. Attach their locations to each actual call instead.
        argument_vars = self.pending_vars.copy()
        self.pending_vars.clear()
        fast_condition = f"{helper('type')}({callee}) is {helper('PyFunction')}"
        direct_args = ", ".join(args)
        fallback = (
            f"{tmp} = {helper('call')}({helper('engine')}, {callee}, {arg_tuple}, "
            f"{label_text}, {line}, {col})"
        )
        depth = self.new_temp()
        error = self.new_temp()
        if self_recursive:
            body_name = helper("fn_" + py_identifier(self.current_func).lstrip("_"))
            self.emit(f"{depth} = {helper('engine')}.depth + 1", line, col)
            self.emit(f"if {depth} <= {MAX_CALL_DEPTH}:", line, col)
            self.indent += 1
            self.emit(f"{helper('engine')}.depth = {depth}", line, col)
            self.pending_vars.update(argument_vars)
            self.emit(f"{tmp} = {body_name}({direct_args})", line, col)
            self.emit(f"{helper('engine')}.depth = {depth} - 1", line, col)
            self.indent -= 1
            self.emit("else:", line, col)
            self.indent += 1
            self.pending_vars.update(argument_vars)
            self.emit(
                f"{tmp} = {helper('call')}({helper('engine')}, {body_name}, {arg_tuple}, "
                f"{label_text}, {line}, {col})",
                line, col,
            )
            self.indent -= 1
            return tmp
        self.emit(f"if {fast_condition}:", line, col)
        self.indent += 1
        self.emit(f"{depth} = {helper('engine')}.depth + 1", line, col)
        self.emit(f"if {depth} <= {MAX_CALL_DEPTH}:", line, col)
        self.indent += 1
        self.emit(f"{helper('engine')}.depth = {depth}", line, col)
        self.emit("try:", line, col)
        self.indent += 1
        self.pending_vars.update(argument_vars)
        self.emit(f"{tmp} = {callee}({direct_args})", line, col)
        self.indent -= 1
        self.emit(f"except {helper('TypeError')} as {error}:", line, col)
        self.indent += 1
        self.emit(f"if {error}.__traceback__.tb_next is None:", line, col)
        self.indent += 1
        self.emit(f"{helper('engine')}.depth = {depth} - 1", line, col)
        self.pending_vars.update(argument_vars)
        self.emit(fallback, line, col)
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.emit(f"{helper('engine')}.depth = {depth} - 1", line, col)
        self.emit("raise", line, col)
        self.indent -= 1
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.emit(f"{helper('engine')}.depth = {depth} - 1", line, col)
        self.indent -= 1
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.pending_vars.update(argument_vars)
        self.emit(fallback, line, col)
        self.indent -= 1
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.pending_vars.update(argument_vars)
        self.emit(fallback, line, col)
        self.indent -= 1
        return tmp


def generate_python(program: ast.Program, echo: bool = False, module: bool = False) -> GeneratedCode:
    """Compile a parsed Bibo program to Python source plus its source map."""
    return PythonCodeGen(program, echo=echo, module=module).compile()


def emit_python(source: str) -> str:
    """Parse Bibo source and return the generated Python text (for --emit-python)."""
    program = Parser(Lexer(source).tokenize()).parse()
    return generate_python(program).source


# ---------------------------------------------------------------------------
# Engine: runs generated code, loads modules and translates Python errors
# ---------------------------------------------------------------------------

def _quoted_name(text: str) -> str:
    """First single-quoted word in a Python NameError message."""
    start = text.find("'")
    if start == -1:
        return ""
    end = text.find("'", start + 1)
    if end == -1:
        return ""
    return text[start + 1:end]


class ModuleInfo:
    """Information about one compiled Bibo program (main file or module)."""

    __slots__ = (
        "pyfile", "bibo_filename", "source", "is_main", "line_map", "global_names",
        "visible_globals",
    )

    def __init__(
        self,
        pyfile: str,
        bibo_filename: str | None,
        source: str | None,
        is_main: bool,
        line_map: list[LineRecord | None],
        global_names: list[str],
        visible_globals: tuple[str, ...],
    ) -> None:
        self.pyfile = pyfile
        self.bibo_filename = bibo_filename
        self.source = source
        self.is_main = is_main
        self.line_map = line_map
        self.global_names = global_names
        self.visible_globals = visible_globals

    def record(self, lineno: int) -> LineRecord | None:
        index = lineno - 1
        if 0 <= index < len(self.line_map):
            return self.line_map[index]
        return None


def _read_member(target: 'Any', name: str, line: int, col: int) -> 'Any':
    if isinstance(target, Module):
        return target.get_member(name, line, col)
    if isinstance(target, BiboErrorValue):
        return error_member(target, name, line, col)
    raise BiboRuntimeError(
        f"Cannot read member '{name}' from {type_label(target)}. Only modules have members.",
        line,
        col,
    )


# Keep one-shot CLI runs free of the functools/collections import chain.
# Only immutable code is shared. Never retain an engine or its namespace.
_MAIN_CACHE: dict = {}


def _compile_main(source: str, filename: str):
    if len(source) > 65536:
        return compile(source, filename, "exec")
    key = (source, filename)
    code = _MAIN_CACHE.get(key)
    if code is None:
        code = compile(source, filename, "exec")
        if len(_MAIN_CACHE) >= 32:
            _MAIN_CACHE.clear()
        _MAIN_CACHE[key] = code
    return code


# Built-in objects remain private to each engine. Only their source-name
# translations can be reused across executions and module namespaces.
_BUILTIN_NAMES = frozenset(BUILTINS)
_BUILTIN_ALIASES = {name: alias for name in _BUILTIN_NAMES if (alias := py_identifier(name)) != name}


class PyBackend:
    """Engine that executes Bibo programs through generated CPython code."""

    def __init__(
        self,
        stdout: 'Any' = None,
        stdin: 'Any' = None,
        echo: bool = False,
        base_dir: 'str | Path | None' = None,
        argv: list[str] | None = None,
    ) -> None:
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stdin = stdin if stdin is not None else sys.stdin
        self.echo = echo
        self.base_dir = os.fspath(base_dir) if base_dir is not None else os.getcwd()
        self.stdlib_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")
        self.argv = list(argv or [])
        self.builtins: 'dict[str, Any]' = {
            name: BuiltinFunction(name, func) for name, func in BUILTINS.items()
        }
        self.globals: 'dict[str, Any]' = dict(self.builtins)
        self.globals["args"] = list(self.argv)
        self.modules: dict = {}
        self.loading: list = []
        self.depth = 0
        self._infos: dict[str, ModuleInfo] = {}
        self._info_counter = 0
        self._main_namespace: 'dict[str, Any] | None' = None

    # --- output -----------------------------------------------------------
    def write(self, text: str) -> None:
        self.stdout.write(text)

    def flush(self) -> None:
        self.stdout.flush()

    # --- namespace --------------------------------------------------------
    def _new_namespace(self, include_args: bool) -> 'dict[str, Any]':
        ns: 'dict[str, Any]' = self.builtins.copy()
        for name, alias in _BUILTIN_ALIASES.items():
            if name in self.builtins:
                ns[alias] = self.builtins[name]
        # Embedders may have registered additional built-ins.
        if not self.builtins.keys() <= _BUILTIN_NAMES:
            for name in self.builtins.keys() - _BUILTIN_NAMES:
                ns[py_identifier(name)] = self.builtins[name]
        ns["__builtins__"] = {}
        ns[helper("CATCH_ERRORS")] = (BiboRuntimeError, NameError, RecursionError)
        ns[helper("pytype")] = _PY_TYPE
        ns[helper("pyint")] = _PY_INT
        ns[helper("PyFunction")] = _PY_FUNCTION_TYPE
        ns[helper("TypeError")] = TypeError
        ns[helper("counted_range")] = range
        ns[helper("text")] = str
        ns[helper("len")] = len
        ns[helper("list")] = list
        ns[helper("missing")] = _MISSING
        for name, function in _RUNTIME_FUNCTIONS.items():
            ns[helper(name)] = function
        ns[helper("call")] = call_value
        ns[helper("engine")] = self
        ns[helper("engine_obj")] = self
        ns[helper("locals")] = locals
        ns[helper("attr")] = _read_member
        ns[helper("import_module")] = self._helper_import_module
        ns[helper("import_from")] = self._helper_import_from
        ns[helper("echo")] = self._helper_echo
        ns[helper("message")] = self._helper_message
        ns[helper("error_value")] = self._helper_error_value
        if include_args:
            ns["args"] = self.globals["args"]
        return ns

    def _helper_import_module(self, name: str, line: int, col: int) -> 'Any':
        return self.load_module(name, line, col)

    def _helper_import_from(self, module_name: str, member_name: str, line: int, col: int) -> 'Any':
        loaded = self.load_module(module_name, line, col)
        return loaded.get_member(member_name, line, col)

    def _helper_echo(self, value: 'Any') -> None:
        if value is not None:
            self.write(echo_value(value) + "\n")

    def _helper_message(self, exc: BaseException) -> str:
        if isinstance(exc, BiboRuntimeError):
            return exc.message
        return self._python_error(exc).message

    def _helper_error_value(self, exc: BaseException) -> BiboErrorValue:
        if isinstance(exc, BiboRuntimeError):
            if not getattr(exc, "_bibo_finalized", False):
                self._finalize_error(exc, exc.__traceback__)
            return exc.to_value()
        return self._python_error(exc).to_value()

    # --- modules ----------------------------------------------------------
    def find_module(self, name: str, line: int, col: int):
        from pathlib import Path

        stdlib_dir = Path(self.stdlib_dir)
        base = Path(self.base_dir)
        parts = name.split(".")
        if len(parts) == 1:
            candidates = [stdlib_dir / f"{parts[0]}.bibo", base / f"{parts[0]}.bibo", base / parts[0] / "__init__.bibo"]
        else:
            candidates = [
                base.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo",
                base.joinpath(*parts) / "__init__.bibo",
                stdlib_dir.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo",
            ]
        seen: set = set()
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            if resolved.is_file():
                return resolved
        available = sorted(path.stem for path in stdlib_dir.glob("*.bibo"))
        listing = ", ".join(available) if available else "none"
        raise BiboRuntimeError(
            f"Module '{name}' was not found. Use a standard library module ({listing}) "
            f"or put {name}.bibo or a package module (pkg/mod.bibo or pkg/__init__.bibo) in the program folder.",
            line,
            col,
        )

    @staticmethod
    def _attach_module_source(error: BiboError, path: 'Path', source: str) -> None:
        if error.filename is None:
            error.filename = str(path)
            error.source = source

    def _register_info(
        self,
        generated: GeneratedCode,
        source: str | None,
        bibo_filename: str | None,
        is_main: bool,
    ) -> ModuleInfo:
        self._info_counter += 1
        pyfile = f"<bibo:{self._info_counter}>"
        visible = tuple(dict.fromkeys(list(self.builtins) + ["args"] + generated.global_names))
        info = ModuleInfo(
            pyfile, bibo_filename, source, is_main, generated.line_map,
            generated.global_names, visible,
        )
        self._infos[pyfile] = info
        return info

    def load_module(self, name: str, line: int, col: int) -> Module:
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
            cached = _load_cached_module(source)
            if cached is not None:
                code_template, line_map, global_names = cached
                generated = GeneratedCode("", line_map, global_names)
                info = self._register_info(generated, source, str(path), False)
                module_globals = self._new_namespace(include_args=False)
                try:
                    self._execute_code(_bind_code_filename(code_template, info.pyfile), info, module_globals)
                except BiboError as error:
                    self._attach_module_source(error, path, source)
                    raise
            else:
                try:
                    program = Parser(Lexer(source).tokenize()).parse()
                except BiboError as error:
                    self._attach_module_source(error, path, source)
                    raise
                generated = generate_python(program, echo=False, module=True)
                info = self._register_info(generated, source, str(path), False)
                module_globals = self._new_namespace(include_args=False)
                code_template = compile(generated.source, "<bibo-module>", "exec")
                _save_cached_module(source, code_template, generated.line_map, generated.global_names)
                try:
                    self._execute_code(_bind_code_filename(code_template, info.pyfile), info, module_globals)
                except BiboError as error:
                    self._attach_module_source(error, path, source)
                    raise
        finally:
            self.loading.pop()

        members: 'dict[str, Any]' = {}
        for bibo_name in generated.global_names:
            if bibo_name.startswith("_"):
                continue
            python_name = py_identifier(bibo_name)
            if python_name not in module_globals:
                continue
            value = module_globals[python_name]
            if bibo_name in self.builtins and value is self.builtins[bibo_name]:
                continue
            members[bibo_name] = value
        module = Module(name, members, path)
        self.modules[path] = module
        return module

    # --- running ----------------------------------------------------------
    def run(self, program: ast.Program, source: str | None = None) -> 'Any':
        generated = generate_python(program, echo=self.echo)
        return self.run_generated(generated, source)

    def run_generated(self, generated: GeneratedCode, source: str | None = None) -> 'Any':
        """Run code returned by generate_python (used by run() and profiling)."""
        info = self._register_info(generated, source, None, True)
        if self._main_namespace is None:
            self._main_namespace = self._new_namespace(include_args=True)
        self.depth = 0
        try:
            result = self._execute(generated.source, info, self._main_namespace)
        finally:
            self.depth = 0
            self._sync_globals(info, self._main_namespace)
        return result

    def _sync_globals(self, info: ModuleInfo, ns: 'dict[str, Any]') -> None:
        for name in info.global_names:
            python_name = py_identifier(name)
            if python_name in ns:
                self.globals[name] = ns[python_name]

    def call_function(self, func: 'Any', args: 'list[Any]', line: int, col: int) -> 'Any':
        """Call a Bibo function directly from Python."""
        return call_value(self, func, tuple(args), func.name if hasattr(func, "name") else None, line, col)

    def _make_publisher(self, info: ModuleInfo, ns: 'dict[str, Any]'):
        """Return a helper that copies generated main locals into the module namespace."""
        names = [py_identifier(name) for name in info.global_names]

        def publish(values: 'dict[str, Any]') -> None:
            for name in names:
                if name in values:
                    ns[name] = values[name]

        return publish

    def _execute(self, source: str, info: ModuleInfo, ns: 'dict[str, Any]') -> 'Any':
        code = _compile_main(source, info.pyfile)
        return self._execute_code(code, info, ns)

    def _execute_code(self, code, info: ModuleInfo, ns: 'dict[str, Any]') -> 'Any':
        ns[helper("publish")] = self._make_publisher(info, ns)
        try:
            exec(code, ns)
        except BiboError as error:
            self._finalize_error(error, error.__traceback__)
            raise
        except (NameError, RecursionError) as exc:
            converted = self._python_error(exc)
            raise converted from None
        return None

    # --- error translation ------------------------------------------------
    def _generated_frames(self, tb: 'Any') -> list[tuple[ModuleInfo, int]]:
        frames: list[tuple[ModuleInfo, int]] = []
        while tb is not None:
            code = tb.tb_frame.f_code
            info = self._infos.get(code.co_filename)
            # The outer module frame only calls _bibo·main(); it is not a Bibo
            # frame and must not appear in call traces.
            if info is not None and code.co_name != "<module>":
                frames.append((info, tb.tb_lineno))
            tb = tb.tb_next
        return frames

    @staticmethod
    def _bound_globals(info: ModuleInfo, tb: 'Any') -> list[str]:
        """Offer suggestions only for names already bound at the failing instruction."""
        namespace = {}
        main_locals = {}
        while tb is not None:
            frame = tb.tb_frame
            if frame.f_code.co_filename == info.pyfile:
                namespace = frame.f_globals
                if frame.f_code.co_name == helper("main"):
                    main_locals = frame.f_locals
            tb = tb.tb_next
        return [
            name for name in info.visible_globals
            if py_identifier(name) in namespace or py_identifier(name) in main_locals
        ]

    def _python_error(self, exc: BaseException) -> BiboRuntimeError:
        frames = self._generated_frames(exc.__traceback__)
        line, col = 1, 1
        message = str(exc)
        if frames:
            info, lineno = frames[-1]
            record = info.record(lineno)
            if record is not None:
                line, col = record.line, record.col
            if isinstance(exc, RecursionError):
                message = (
                    "Maximum recursion depth exceeded. Check that your function has a base case "
                    "that stops the recursion."
                )
            elif isinstance(exc, NameError):
                raw = str(exc)
                raw_name = _quoted_name(raw)
                name = record.name if record is not None and record.name else ""
                variable = record.vars.get(raw_name) if record is not None and raw_name else None
                if variable is not None:
                    line, col, name = variable
                elif not name:
                    name = raw_name or "?"
                top_level_unbound = (
                    isinstance(exc, UnboundLocalError)
                    and record is not None
                    and record.is_top
                )
                if record is not None and record.kind == "call_global" and variable is None:
                    message = undefined_function_message(name, self._bound_globals(info, exc.__traceback__))
                elif (isinstance(exc, UnboundLocalError) or "free variable" in raw) and not top_level_unbound:
                    message = (
                        f"Variable '{name}' is not defined yet. Assign it before reading it."
                    )
                else:
                    message = undefined_variable_message(name, self._bound_globals(info, exc.__traceback__))
        error = BiboRuntimeError(message, line, col)
        if frames:
            self._apply_error_context(error, frames)
        error._bibo_finalized = True  # type: ignore[attr-defined]
        return error

    def _finalize_error(self, error: BiboError, tb: 'Any') -> None:
        if getattr(error, "_bibo_finalized", False):
            return
        frames = self._generated_frames(tb)
        if frames:
            self._apply_error_context(error, frames)
        error._bibo_finalized = True  # type: ignore[attr-defined]

    def _apply_error_context(self, error: BiboError, frames: list[tuple[ModuleInfo, int]]) -> None:
        inner_info, inner_line = frames[-1]
        inner_record = inner_info.record(inner_line)
        if error.filename is None and not inner_info.is_main and inner_info.bibo_filename is not None:
            error.filename = inner_info.bibo_filename
            error.source = inner_info.source
        if error.line is None and inner_record is not None:
            error.line, error.col = inner_record.line, inner_record.col

        # Code from a loaded module runs in its own top-level call. Like the
        # VM, a trace through a module's top level stops at that module.
        boundary = 0
        for index, (info, lineno) in enumerate(frames):
            record = info.record(lineno)
            if not info.is_main and record is not None and record.is_top:
                boundary = index
        kept = frames[boundary:]
        trace: list[tuple[str, int, int]] = []
        for info, lineno in reversed(kept[:-1]):
            record = info.record(lineno)
            # The wrapper frame that hands an all-int call to its specialized
            # twin is not a Bibo call of its own, so it adds no trace line.
            if record is not None and record.kind != "int_dispatch":
                trace.append((record.func_name, record.line, 0))
        if not error.trace:
            error.trace = trace[:MAX_CALL_DEPTH]
