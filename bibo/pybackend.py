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

Helper names in the generated Python contain a middle dot, a character Bibo
identifiers cannot contain, so user code can never shadow them.
"""

from __future__ import annotations

import keyword
import os
import sys

from . import ast_nodes as ast
from .errors import BiboError, BiboExit, BiboRuntimeError
from .lexer import Lexer
from .parser import Parser
from .runtime import (
    BUILTINS,
    MAX_CALL_DEPTH,
    BuiltinFunction,
    FastFunction,
    Module,
    _arity_error,
    build_map,
    call_value,
    echo_value,
    index_value,
    iter_for,
    make_function,
    op_add,
    op_div,
    op_eq,
    op_ge,
    op_gt,
    op_in,
    op_le,
    op_lt,
    op_mod,
    op_mul,
    op_ne,
    op_neg,
    op_not_in,
    op_pow,
    op_sub,
    range_iter,
    slice_value,
    store_index,
    store_index_ordered,
    type_label,
    undefined_function_message,
    undefined_variable_message,
    unpack,
)

# A middle dot (U+00B7) is valid inside a Python identifier but not in a Bibo
# identifier. Every internal name uses it, which prevents collisions.
_DOT = "\u00b7"
_RT = "_bibo" + _DOT
_PY_TYPE = type
_PY_INT = int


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
    "index": index_value,
    "store_index": store_index,
    "store_index_ordered": store_index_ordered,
    "slice": slice_value,
    "iter_for": iter_for,
    "range_iter": range_iter,
    "unpack": unpack,
    "build_map": build_map,
    "make_function": make_function,
}


def py_identifier(name: str) -> str:
    """A safe Python name for a Bibo variable, parameter or function."""
    if (
        name.isascii()
        and name.isidentifier()
        and not keyword.iskeyword(name)
        and not name.startswith("__")
    ):
        return name
    return _RT + "id" + _DOT + name.encode("utf-8").hex()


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
                if (alias or module_name) == name:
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
            children = [stmt.try_branch, stmt.catch_branch]
        for branch in children:
            if _assigns_name(branch, name):
                return True
    return False


def collect_scope_names(statements: list[ast.Node]) -> list[str]:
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
                add(stmt.catch_name)
                visit(stmt.try_branch)
                visit(stmt.catch_branch)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    add(alias or module_name)
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    add(alias or member_name)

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
    if isinstance(node, ast.Index):
        return _contains_call(node.obj) or _contains_call(node.index)
    if isinstance(node, ast.Slice):
        return (
            _contains_call(node.obj)
            or (node.start is not None and _contains_call(node.start))
            or (node.end is not None and _contains_call(node.end))
        )
    if isinstance(node, ast.Attribute):
        return _contains_call(node.obj)
    return False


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


class PythonCodeGen:
    def __init__(self, program: ast.Program, echo: bool = False) -> None:
        self.program = program
        self.echo = echo
        self.range_fast = not echo and not _assigns_name(program.statements, "range")
        self.lines: list[str] = ["# Generated by the Bibo Python backend."]
        self.line_map: list[LineRecord | None] = [None]
        self.indent = 0
        self.temp_index = 0
        self.func_scopes: list[set[str]] = []
        self.current_func = "main"
        self.is_top = True
        self.top_names = collect_scope_names(program.statements)
        self.pending_vars: dict[str, tuple[int, int, str]] = {}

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
            self.emit("global " + ", ".join(py_identifier(name) for name in self.top_names), 1, 1)
        self.emit(self.type_aliases(), 1, 1)
        self.compile_block(self.program.statements, 1, 1)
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

    # --- statements -------------------------------------------------------
    def compile_statement(self, node: ast.Node) -> None:
        if isinstance(node, ast.Assign):
            value = self.compile_expr(node.value)
            self.emit(f"{py_identifier(node.name)} = {value}", node.line, node.col)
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
            for index, name in enumerate(node.names):
                self.emit(f"{py_identifier(name)} = {tmp}[{index}]", node.line, node.col)
        elif isinstance(node, ast.Try):
            saved_depth = self.new_temp()
            self.emit(f"{saved_depth} = {helper('engine')}.depth", node.line, node.col)
            self.emit("try:", node.line, node.col)
            self.indent += 1
            self.compile_block(node.try_branch, node.line, node.col)
            self.indent -= 1
            exc_name = helper("exc")
            self.emit(f"except {helper('CATCH_ERRORS')} as {exc_name}:", node.line, node.col)
            self.indent += 1
            self.emit(f"{helper('engine')}.depth = {saved_depth}", node.line, node.col)
            self.emit(
                f"{py_identifier(node.catch_name)} = {helper('message')}({exc_name})",
                node.line, node.col,
            )
            self.compile_block(node.catch_branch, node.line, node.col)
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
            if not _contains_call(node.condition):
                condition = self.compile_pure(node.condition)
                self.emit(f"while {condition}:", node.condition.line, node.condition.col)
                self.indent += 1
                self.compile_block(node.body, node.line, node.col)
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
                self.compile_block(node.body, node.line, node.col)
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
            self.compile_block(node.body, node.line, node.col)
            self.indent -= 1
        elif isinstance(node, ast.FunctionDef):
            self.compile_function_def(node)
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
                self.emit(f"{py_identifier(alias or module_name)} = {tmp}", node.line, node.col)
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
                value = self.compile_pure(node.value)
                self.emit(
                    f"{python_name} = {helper(_HELPERS[op])}({python_name}, {value}, {line}, {col})",
                    line, col,
                )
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
        self.emit(self.type_aliases(), node.line, node.col)

        old_func, old_top = self.current_func, self.is_top
        self.current_func = node.name
        self.is_top = False
        scope = set(node.params) | set(collect_scope_names(node.body))
        self.func_scopes.append(scope)
        try:
            self.compile_block(node.body, node.line, node.col)
        finally:
            self.func_scopes.pop()
            self.current_func, self.is_top = old_func, old_top
            self.indent -= 1

        min_args = len(node.params) - len(node.defaults)
        self.emit(
            f"{py_identifier(node.name)} = {helper('make_function')}({body_name}, "
            f"{node.name!r}, {node.params!r}, {min_args})",
            node.line, node.col,
        )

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
        pending: list[tuple[str, ast.Node | None]] = []
        for child in children:
            if child is None:
                pending.append(("None", None))
                continue
            if _contains_call(child):
                for expression, pending_node in pending:
                    parts.append(self.lock_value(expression, pending_node, line, col))
                pending = []
                parts.append(self.compile_expr(child))
            else:
                pending.append((self.compile_pure(child), child))
        for expression, _pending_node in pending:
            parts.append(expression)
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
        if isinstance(node, ast.Index):
            return (
                f"{helper('index')}({self.compile_pure(node.obj)}, "
                f"{self.compile_pure(node.index)}, {line}, {col})"
            )
        if isinstance(node, ast.Slice):
            obj = self.compile_pure(node.obj)
            start = self.compile_pure(node.start) if node.start is not None else "None"
            end = self.compile_pure(node.end) if node.end is not None else "None"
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
            operand = self.compile_pure(operand_node)
            if node.op == "-":
                fallback = f"{helper('neg')}({operand}, {line}, {col})"
                if isinstance(operand_node, ast.Var):
                    return (
                        f"(-{operand} if {self.int_type_check(operand)} else {fallback})"
                    )
                return fallback
            return f"(not {operand})"
        if isinstance(node, ast.Compare):
            return self.compile_compare_pure(node)
        raise AssertionError(f"Unexpected pure expression node: {type(node).__name__}")

    @staticmethod
    def is_simple_atom(node: ast.Node) -> bool:
        """A variable or literal: safe to read twice in a guarded fast path."""
        return isinstance(node, (ast.Var, ast.NumberLit, ast.BoolLit))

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

    @staticmethod
    def int_type_check(expression: str) -> str:
        return f"{helper('type')}({expression}) is {helper('int')}"

    def int_fast_binop(
        self, op: str, left_node: ast.Node, right_node: ast.Node, left: str, right: str,
        line: int, col: int,
    ) -> str:
        """Inline plain integer arithmetic, falling back to the shared helper.

        The fast path only duplicates variables and literals, never calls or
        operations, so evaluation order and side effects stay the same.
        """
        fallback = f"{helper(_HELPERS[op])}({left}, {right}, {line}, {col})"
        if op not in ("+", "-", "*", "/", "%", "**"):
            return fallback
        if not (self.is_simple_atom(left_node) and self.is_simple_atom(right_node)):
            return fallback
        if isinstance(left_node, ast.BoolLit) or isinstance(right_node, ast.BoolLit):
            return fallback
        left_lit = self.is_int_literal(left_node)
        right_lit = self.is_int_literal(right_node)
        if isinstance(left_node, ast.NumberLit) and not left_lit:
            return fallback
        if isinstance(right_node, ast.NumberLit) and not right_lit:
            return fallback
        checks: list[str] = []
        if not left_lit:
            checks.append(self.int_type_check(left))
        if not right_lit:
            checks.append(self.int_type_check(right))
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
        if not (self.is_simple_atom(left_node) and self.is_simple_atom(right_node)):
            return fallback
        if isinstance(left_node, ast.BoolLit) or isinstance(right_node, ast.BoolLit):
            return fallback
        left_lit = self.is_int_literal(left_node)
        right_lit = self.is_int_literal(right_node)
        if isinstance(left_node, ast.NumberLit) and not left_lit:
            return fallback
        if isinstance(right_node, ast.NumberLit) and not right_lit:
            return fallback
        checks: list[str] = []
        if not left_lit:
            checks.append(self.int_type_check(left))
        if not right_lit:
            checks.append(self.int_type_check(right))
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
            parts = self.compile_ordered_children([node.left, node.right], line, col)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper(_HELPERS[node.op])}({parts[0]}, {parts[1]}, {line}, {col})",
                line, col,
            )
            return result
        if isinstance(node, ast.UnaryOp):
            parts = self.compile_ordered_children([node.operand], line, col)
            result = self.new_temp()
            if node.op == "-":
                value = f"{helper('neg')}({parts[0]}, {line}, {col})"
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
        if isinstance(node, ast.Index):
            parts = self.compile_ordered_children([node.obj, node.index], line, col)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper('index')}({parts[0]}, {parts[1]}, {line}, {col})", line, col
            )
            return result
        if isinstance(node, ast.Slice):
            parts = self.compile_ordered_children([node.obj, node.start, node.end], line, col)
            result = self.new_temp()
            self.emit(
                f"{result} = {helper('slice')}({parts[0]}, {parts[1]}, {parts[2]}, {line}, {col})",
                line, col,
            )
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

    def compile_compare_ordered(self, node: ast.Compare) -> str:
        line, col = node.line, node.col
        previous = self.new_temp()
        first = self.compile_expr(node.operands[0])
        self.emit(f"{previous} = {first}", line, col)
        result = ""
        for index, op in enumerate(node.ops):
            if index > 0:
                self.emit(f"if {result}:", line, col)
                self.indent += 1
            following_expr = self.compile_expr(node.operands[index + 1])
            following = self.new_temp()
            self.emit(f"{following} = {following_expr}", line, col)
            if index == 0:
                result = self.new_temp()
            self.emit(
                f"{result} = {helper(_HELPERS[op])}({previous}, {following}, {line}, {col})",
                line, col,
            )
            if index > 0:
                self.indent -= 1
            previous = following
        return result

    def compile_call(self, node: ast.Call) -> str:
        line, col = node.line, node.col
        label = _callee_label(node.callee)
        if isinstance(node.callee, ast.Var):
            name = node.callee.name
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
        # Fast path: a Bibo function called with its exact parameter count goes
        # straight to its generated Python function. Everything else (builtins,
        # default parameters, wrong argument counts, non-functions) uses the
        # shared helper for Bibo's error messages.
        fast_condition = (
            f"{helper('type')}({callee}) is {helper('FastFunction')} "
            f"and {callee}.min_args == {callee}.max_args == {len(args)}"
        )
        direct_args = ", ".join(args)
        fallback = (
            f"{tmp} = {helper('call')}({helper('engine')}, {callee}, {arg_tuple}, "
            f"{label_text}, {line}, {col})"
        )
        depth = self.new_temp()
        self.emit(f"if {fast_condition}:", line, col)
        self.indent += 1
        self.emit(f"{depth} = {helper('engine')}.depth + 1", line, col)
        self.emit(f"if {depth} <= {MAX_CALL_DEPTH}:", line, col)
        self.indent += 1
        self.emit(f"{helper('engine')}.depth = {depth}", line, col)
        self.emit(f"{tmp} = {callee}.func({direct_args})", line, col)
        self.emit(f"{helper('engine')}.depth = {depth} - 1", line, col)
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.emit(fallback, line, col)
        self.indent -= 1
        self.indent -= 1
        self.emit("else:", line, col)
        self.indent += 1
        self.emit(fallback, line, col)
        self.indent -= 1
        return tmp


def generate_python(program: ast.Program, echo: bool = False) -> GeneratedCode:
    """Compile a parsed Bibo program to Python source plus its source map."""
    return PythonCodeGen(program, echo=echo).compile()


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


def _read_member(target: Any, name: str, line: int, col: int) -> Any:
    if isinstance(target, Module):
        return target.get_member(name, line, col)
    raise BiboRuntimeError(
        f"Cannot read member '{name}' from {type_label(target)}. Only modules have members.",
        line,
        col,
    )


class PyBackend:
    """Engine that executes Bibo programs through generated CPython code."""

    def __init__(
        self,
        stdout: Any = None,
        stdin: Any = None,
        echo: bool = False,
        base_dir: str | Path | None = None,
        argv: list[str] | None = None,
    ) -> None:
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stdin = stdin if stdin is not None else sys.stdin
        self.echo = echo
        self.base_dir = os.fspath(base_dir) if base_dir is not None else os.getcwd()
        self.stdlib_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")
        self.argv = list(argv or [])
        self.builtins: dict[str, Any] = {
            name: BuiltinFunction(name, func) for name, func in BUILTINS.items()
        }
        self.globals: dict[str, Any] = dict(self.builtins)
        self.globals["args"] = list(self.argv)
        self.modules: dict = {}
        self.loading: list = []
        self.depth = 0
        self._infos: dict[str, ModuleInfo] = {}
        self._info_counter = 0
        self._main_namespace: dict[str, Any] | None = None

    # --- output -----------------------------------------------------------
    def write(self, text: str) -> None:
        self.stdout.write(text)

    def flush(self) -> None:
        self.stdout.flush()

    # --- namespace --------------------------------------------------------
    def _new_namespace(self, include_args: bool) -> dict[str, Any]:
        ns: dict[str, Any] = {name: value for name, value in self.builtins.items()}
        ns["__builtins__"] = {}
        ns[helper("CATCH_ERRORS")] = (BiboRuntimeError, NameError, RecursionError)
        ns[helper("pytype")] = _PY_TYPE
        ns[helper("pyint")] = _PY_INT
        ns[helper("FastFunction")] = FastFunction
        for name, function in _RUNTIME_FUNCTIONS.items():
            ns[helper(name)] = function
        ns[helper("call")] = call_value
        ns[helper("engine")] = self
        ns[helper("engine_obj")] = self
        ns[helper("attr")] = _read_member
        ns[helper("import_module")] = self._helper_import_module
        ns[helper("import_from")] = self._helper_import_from
        ns[helper("echo")] = self._helper_echo
        ns[helper("message")] = self._helper_message
        if include_args:
            ns["args"] = self.globals["args"]
        return ns

    def _helper_import_module(self, name: str, line: int, col: int) -> Any:
        return self.load_module(name, line, col)

    def _helper_import_from(self, module_name: str, member_name: str, line: int, col: int) -> Any:
        loaded = self.load_module(module_name, line, col)
        return loaded.get_member(member_name, line, col)

    def _helper_echo(self, value: Any) -> None:
        if value is not None:
            self.write(echo_value(value) + "\n")

    def _helper_message(self, exc: BaseException) -> str:
        if isinstance(exc, BiboRuntimeError):
            return exc.message
        return self._python_error(exc).message

    # --- modules ----------------------------------------------------------
    def find_module(self, name: str, line: int, col: int):
        from pathlib import Path

        stdlib_dir = Path(self.stdlib_dir)
        candidates = [stdlib_dir / f"{name}.bibo", Path(self.base_dir) / f"{name}.bibo"]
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
            f"or put {name}.bibo in the program folder.",
            line,
            col,
        )

    @staticmethod
    def _attach_module_source(error: BiboError, path: Path, source: str) -> None:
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
        visible = tuple(dict.fromkeys(list(self.builtins) + generated.global_names))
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
            try:
                program = Parser(Lexer(source).tokenize()).parse()
            except BiboError as error:
                self._attach_module_source(error, path, source)
                raise
            generated = generate_python(program, echo=False)
            info = self._register_info(generated, source, str(path), False)
            module_globals = self._new_namespace(include_args=False)
            try:
                self._execute(generated.source, info, module_globals)
            except BiboError as error:
                self._attach_module_source(error, path, source)
                raise
        finally:
            self.loading.pop()

        members: dict[str, Any] = {}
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
    def run(self, program: ast.Program, source: str | None = None) -> Any:
        generated = generate_python(program, echo=self.echo)
        return self.run_generated(generated, source)

    def run_generated(self, generated: GeneratedCode, source: str | None = None) -> Any:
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

    def _sync_globals(self, info: ModuleInfo, ns: dict[str, Any]) -> None:
        for name in info.global_names:
            python_name = py_identifier(name)
            if python_name in ns:
                self.globals[name] = ns[python_name]

    def call_function(self, func: Any, args: list[Any], line: int, col: int) -> Any:
        """Call a Bibo function directly from Python."""
        return call_value(self, func, tuple(args), func.name if hasattr(func, "name") else None, line, col)

    def _execute(self, source: str, info: ModuleInfo, ns: dict[str, Any]) -> Any:
        code = compile(source, info.pyfile, "exec")
        old_limit = sys.getrecursionlimit()
        raised_limit = old_limit < 2500
        if raised_limit:
            sys.setrecursionlimit(2500)
        try:
            exec(code, ns)
        except BiboError as error:
            self._finalize_error(error, error.__traceback__)
            raise
        except (NameError, RecursionError) as exc:
            error = self._python_error(exc)
            raise error from None
        finally:
            if raised_limit:
                sys.setrecursionlimit(old_limit)
        return None

    # --- error translation ------------------------------------------------
    def _generated_frames(self, tb: Any) -> list[tuple[ModuleInfo, int]]:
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
                if record is not None and record.kind == "call_global" and variable is None:
                    message = undefined_function_message(name, info.visible_globals)
                elif isinstance(exc, UnboundLocalError) or "free variable" in raw:
                    message = (
                        f"Variable '{name}' is not defined yet. Assign it before reading it."
                    )
                else:
                    message = undefined_variable_message(name, info.visible_globals)
        error = BiboRuntimeError(message, line, col)
        if frames:
            self._apply_error_context(error, frames)
        error._bibo_finalized = True  # type: ignore[attr-defined]
        return error

    def _finalize_error(self, error: BiboError, tb: Any) -> None:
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
            if record is not None:
                trace.append((record.func_name, record.line, 0))
        if not error.trace:
            error.trace = trace[:MAX_CALL_DEPTH]
