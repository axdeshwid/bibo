"""Bibo compiler: turns the AST into bytecode for the VM.

Rules the compiler relies on (see vm.py for the runtime side):

- Top-level code reads and writes the global dictionary.
- Every function call has its own local slots. Parameters come first, then
  every name that is assigned somewhere in the function body (including for
  loop variables and nested function names). Assignment inside a function
  therefore only ever touches that call's locals.
- A name that is not local is looked up in the enclosing function scopes
  (lexical closures) and finally in the globals.
- Blocks (if / while / for) do not create scopes, so they use the same slots.
"""

from __future__ import annotations

from . import ast_nodes as ast
from . import bytecode as bc
from .bytecode import Code

def _callee_label(node: ast.Node) -> str | None:
    """Short name of a called expression, used in runtime error messages."""
    if isinstance(node, ast.Var):
        return node.name
    if isinstance(node, ast.Attribute):
        return node.name
    return None


_OP_CODES = {
    "+": bc.ADD,
    "-": bc.SUB,
    "*": bc.MUL,
    "/": bc.DIV,
    "%": bc.MOD,
    "==": bc.EQ,
    "!=": bc.NE,
    "<": bc.LT,
    "<=": bc.LE,
    ">": bc.GT,
    ">=": bc.GE,
}


class _Loop:
    __slots__ = ("is_for", "start", "break_jumps")

    def __init__(self, is_for: bool, start: int) -> None:
        self.is_for = is_for
        self.start = start
        self.break_jumps: list[int] = []


# --- Peephole optimizer ------------------------------------------------------
# After code generation, adjacent instructions are fused into the
# superinstructions from bytecode.py. Jumps are updated so they still land on
# the same logical instruction.

_JUMP_OPS = {bc.JUMP, bc.POP_JUMP_IF_FALSE, bc.JUMP_IF_FALSE, bc.JUMP_IF_TRUE, bc.FOR_ITER}
_FUSABLE_BINOPS = {bc.ADD, bc.SUB, bc.MUL, bc.EQ, bc.NE, bc.LT, bc.LE, bc.GE, bc.GT}


def _try_fuse(
    ops: list[tuple[int, object]], i: int, targets: set[int]
) -> tuple[int, int, object, int] | None:
    """Try to fuse the instructions starting at ops[i].

    Returns (width, new_opcode, new_arg, position_index) or None.
    """
    n = len(ops)

    def clear(width: int) -> bool:
        # No jump may point into the middle of a fused instruction.
        return all((i + k) not in targets for k in range(1, width))

    # Calls to a global function with no argument or a simple argument.
    if ops[i][0] == bc.LOAD_GLOBAL_CALL:
        name = ops[i][1]
        if i + 1 < n and clear(2) and ops[i + 1] == (bc.CALL, (0, name)):
            return (2, bc.CALL_GLOBAL, (name, 0, None), i + 1)
        if i + 2 < n and clear(3) and ops[i + 2] == (bc.CALL, (1, name)):
            arg_op, arg_value = ops[i + 1]
            if arg_op == bc.LOAD_CONST:
                return (3, bc.CALL_GLOBAL, (name, 1, arg_value), i + 2)
            if arg_op == bc.LOAD_LOCAL:
                return (3, bc.CALL_GLOBAL, (name, 2, arg_value), i + 2)
            if arg_op == bc.LOAD_GLOBAL:
                return (3, bc.CALL_GLOBAL, (name, 4, arg_value), i + 2)
        if (
            i + 4 < n
            and clear(5)
            and ops[i + 4] == (bc.CALL, (1, name))
            and ops[i + 1][0] == bc.LOAD_LOCAL
            and ops[i + 2][0] == bc.LOAD_CONST
            and ops[i + 3][0] in _FUSABLE_BINOPS
        ):
            data = (ops[i + 3][0], ops[i + 1][1], ops[i + 2][1])
            return (5, bc.CALL_GLOBAL, (name, 3, data), i + 4)

    # x = x OP value  (up to four instructions become one)
    if i + 3 < n and clear(4):
        a, b, c, d = ops[i], ops[i + 1], ops[i + 2], ops[i + 3]
        if c[0] in _FUSABLE_BINOPS:
            sub = c[0]
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_CONST and d[0] == bc.STORE_LOCAL and a[1] == d[1]:
                return (4, bc.LOCAL_CONST_UPDATE, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_CONST and d[0] == bc.STORE_GLOBAL and a[1] == d[1]:
                return (4, bc.GLOBAL_CONST_UPDATE, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_LOCAL and d[0] == bc.STORE_LOCAL and a[1] == d[1]:
                return (4, bc.LOCAL_LOCAL_UPDATE, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_GLOBAL and d[0] == bc.STORE_GLOBAL and a[1] == d[1]:
                return (4, bc.GLOBAL_GLOBAL_UPDATE, (sub, a[1], b[1]), i + 2)

    # value OP value  (three instructions become one)
    if i + 2 < n and clear(3):
        a, b, c = ops[i], ops[i + 1], ops[i + 2]
        if c[0] in _FUSABLE_BINOPS:
            sub = c[0]
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_CONST:
                return (3, bc.LOCAL_CONST_BINOP, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_CONST:
                return (3, bc.GLOBAL_CONST_BINOP, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_LOCAL:
                return (3, bc.LOCAL_LOCAL_BINOP, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_GLOBAL:
                return (3, bc.GLOBAL_GLOBAL_BINOP, (sub, a[1], b[1]), i + 2)
    return None


def _optimize(
    ops: list[tuple[int, object]], positions: list[tuple[int, int]]
) -> tuple[list[tuple[int, object]], list[tuple[int, int]]]:
    """Fuse common instruction patterns and remap jump targets."""
    n = len(ops)
    targets: set[int] = set()
    for op, arg in ops:
        if op in _JUMP_OPS:
            targets.add(int(arg))  # type: ignore[arg-type]

    new_ops: list[tuple[int, object]] = []
    new_positions: list[tuple[int, int]] = []
    mapping = [0] * (n + 1)
    i = 0
    while i < n:
        mapping[i] = len(new_ops)
        fused = _try_fuse(ops, i, targets)
        if fused is not None:
            width, new_op, new_arg, pos_index = fused
            new_ops.append((new_op, new_arg))
            new_positions.append(positions[pos_index])
            for k in range(1, width):
                mapping[i + k] = len(new_ops) - 1
            i += width
            continue
        new_ops.append(ops[i])
        new_positions.append(positions[i])
        i += 1
    mapping[n] = len(new_ops)

    for index, (op, arg) in enumerate(new_ops):
        if op in _JUMP_OPS:
            new_ops[index] = (op, mapping[int(arg)])  # type: ignore[arg-type]
    return new_ops, new_positions


class Compiler:
    def __init__(
        self,
        parent: "Compiler | None" = None,
        name: str = "<module>",
        params: list[str] | None = None,
        is_global: bool = False,
        echo: bool = False,
    ) -> None:
        self.parent = parent
        self.name = name
        self.params = list(params or [])
        self.is_global = is_global
        self.echo = echo and is_global
        self.locals: dict[str, int] = {}
        self.local_names: list[str] = []
        self.ops: list[tuple[int, object]] = []
        self.positions: list[tuple[int, int]] = []
        self.consts: list[object] = []
        self.const_index: dict[tuple[type, object], int] = {}
        self.functions: list[Code] = []
        self.loops: list[_Loop] = []
        if not is_global:
            for param in self.params:
                self.declare(param)

    # --- helpers --------------------------------------------------------------
    def declare(self, name: str) -> None:
        if name not in self.locals:
            self.locals[name] = len(self.local_names)
            self.local_names.append(name)

    def collect_locals(self, statements: list[ast.Node]) -> None:
        """Find every name that is assigned somewhere in this function body."""
        for stmt in statements:
            if isinstance(stmt, ast.Assign):
                self.declare(stmt.name)
            elif isinstance(stmt, ast.For):
                self.declare(stmt.name)
                self.collect_locals(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                self.declare(stmt.name)
            elif isinstance(stmt, ast.If):
                self.collect_locals(stmt.then_branch)
                if stmt.else_branch is not None:
                    self.collect_locals(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                self.collect_locals(stmt.body)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    self.declare(alias or module_name)
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    self.declare(alias or member_name)

    def resolve(self, name: str) -> tuple[str, object]:
        """Return ('local', slot), ('free', (hops, slot, name)) or ('global', name)."""
        if self.is_global:
            return ("global", name)
        if name in self.locals:
            return ("local", self.locals[name])
        compiler = self.parent
        hops = 0
        while compiler is not None and not compiler.is_global:
            hops += 1
            if name in compiler.locals:
                return ("free", (hops, compiler.locals[name], name))
            compiler = compiler.parent
        return ("global", name)

    def emit(self, op: int, arg: object = None, pos: tuple[int, int] | None = None) -> int:
        self.ops.append((op, arg))
        self.positions.append(pos if pos is not None else (1, 1))
        return len(self.ops) - 1

    def const(self, value: object) -> int:
        key = (type(value), value)
        index = self.const_index.get(key)
        if index is None:
            index = len(self.consts)
            self.consts.append(value)
            self.const_index[key] = index
        return index

    def patch(self, index: int, target: int) -> None:
        op, _ = self.ops[index]
        self.ops[index] = (op, target)

    def compile_load(self, name: str, pos: tuple[int, int]) -> None:
        kind, value = self.resolve(name)
        if kind == "local":
            self.emit(bc.LOAD_LOCAL, value, pos)
        elif kind == "free":
            self.emit(bc.LOAD_FREE, value, pos)
        else:
            self.emit(bc.LOAD_GLOBAL, name, pos)

    def compile_store(self, name: str, pos: tuple[int, int]) -> None:
        if self.is_global:
            self.emit(bc.STORE_GLOBAL, name, pos)
            return
        slot = self.locals.get(name)
        if slot is None:
            # Every assigned name is collected before compiling, so this is only
            # a safety net.
            self.declare(name)
            slot = self.locals[name]
        self.emit(bc.STORE_LOCAL, slot, pos)

    def build(self) -> Code:
        ops, positions = _optimize(self.ops, self.positions)
        return Code(
            name=self.name,
            params=self.params,
            local_names=self.local_names,
            nlocals=len(self.local_names),
            ops=ops,
            positions=positions,
            consts=self.consts,
            functions=self.functions,
            is_global=self.is_global,
        )

    # --- statements -------------------------------------------------------------
    def compile_statements(self, statements: list[ast.Node]) -> None:
        for stmt in statements:
            self.compile_statement(stmt)

    def compile_statement(self, node: ast.Node) -> None:
        if isinstance(node, ast.Assign):
            self.compile_expr(node.value)
            self.compile_store(node.name, (node.line, node.col))
        elif isinstance(node, ast.IndexAssign):
            # The value is evaluated first, then the target object and its index.
            self.compile_expr(node.value)
            self.compile_expr(node.target.obj)
            self.compile_expr(node.target.index)
            self.emit(bc.STORE_INDEX, None, (node.line, node.col))
        elif isinstance(node, ast.ExprStmt):
            self.compile_expr(node.expr)
            self.emit(bc.ECHO if self.echo else bc.POP_TOP, None, (node.line, node.col))
        elif isinstance(node, ast.If):
            self.compile_expr(node.condition)
            jump_else = self.emit(bc.POP_JUMP_IF_FALSE, None, (node.condition.line, node.condition.col))
            self.compile_statements(node.then_branch)
            if node.else_branch is not None:
                jump_end = self.emit(bc.JUMP, None, (node.line, node.col))
                self.patch(jump_else, len(self.ops))
                self.compile_statements(node.else_branch)
                self.patch(jump_end, len(self.ops))
            else:
                self.patch(jump_else, len(self.ops))
        elif isinstance(node, ast.While):
            start = len(self.ops)
            self.compile_expr(node.condition)
            jump_exit = self.emit(bc.POP_JUMP_IF_FALSE, None, (node.condition.line, node.condition.col))
            loop = _Loop(is_for=False, start=start)
            self.loops.append(loop)
            self.compile_statements(node.body)
            self.loops.pop()
            self.emit(bc.JUMP, start, (node.line, node.col))
            end = len(self.ops)
            self.patch(jump_exit, end)
            for jump in loop.break_jumps:
                self.patch(jump, end)
        elif isinstance(node, ast.For):
            self.compile_expr(node.iterable)
            self.emit(bc.GET_ITER, None, (node.iterable.line, node.iterable.col))
            loop_start = len(self.ops)
            jump_exit = self.emit(bc.FOR_ITER, None, (node.iterable.line, node.iterable.col))
            self.compile_store(node.name, (node.line, node.col))
            loop = _Loop(is_for=True, start=loop_start)
            self.loops.append(loop)
            self.compile_statements(node.body)
            self.loops.pop()
            self.emit(bc.JUMP, loop_start, (node.line, node.col))
            end = len(self.ops)
            self.patch(jump_exit, end)
            for jump in loop.break_jumps:
                self.patch(jump, end)
        elif isinstance(node, ast.FunctionDef):
            child = Compiler(parent=self, name=node.name, params=node.params, is_global=False, echo=False)
            child.collect_locals(node.body)
            child.compile_statements(node.body)
            end_pos = (node.line, node.col)
            # Falling off the end of a function returns null.
            child.emit(bc.LOAD_CONST, child.const(None), end_pos)
            child.emit(bc.RETURN, None, end_pos)
            index = len(self.functions)
            self.functions.append(child.build())
            self.emit(bc.MAKE_FUNCTION, index, (node.line, node.col))
            self.compile_store(node.name, (node.line, node.col))
        elif isinstance(node, ast.Return):
            pos = (node.line, node.col)
            if node.value is None:
                self.emit(bc.LOAD_CONST, self.const(None), pos)
            else:
                self.compile_expr(node.value)
            self.emit(bc.RETURN, None, pos)
        elif isinstance(node, ast.Break):
            pos = (node.line, node.col)
            loop = self.loops[-1]
            if loop.is_for:
                self.emit(bc.POP_TOP, None, pos)  # drop the for-loop iterator
            jump = self.emit(bc.JUMP, None, pos)
            loop.break_jumps.append(jump)
        elif isinstance(node, ast.Continue):
            loop = self.loops[-1]
            self.emit(bc.JUMP, loop.start, (node.line, node.col))
        elif isinstance(node, ast.Import):
            pos = (node.line, node.col)
            for module_name, alias in node.names:
                self.emit(bc.IMPORT, module_name, pos)
                self.compile_store(alias or module_name, pos)
        elif isinstance(node, ast.ImportFrom):
            pos = (node.line, node.col)
            for member_name, alias in node.names:
                self.emit(bc.IMPORT_FROM, (node.module, member_name), pos)
                self.compile_store(alias or member_name, pos)
        else:
            raise AssertionError(f"Unknown statement node: {type(node).__name__}")

    # --- expressions ------------------------------------------------------------
    def compile_expr(self, node: ast.Node) -> None:
        pos = (node.line, node.col)
        if isinstance(node, ast.NumberLit):
            self.emit(bc.LOAD_CONST, self.const(node.value), pos)
        elif isinstance(node, ast.StringLit):
            self.emit(bc.LOAD_CONST, self.const(node.value), pos)
        elif isinstance(node, ast.BoolLit):
            self.emit(bc.LOAD_CONST, self.const(node.value), pos)
        elif isinstance(node, ast.NullLit):
            self.emit(bc.LOAD_CONST, self.const(None), pos)
        elif isinstance(node, ast.Var):
            self.compile_load(node.name, pos)
        elif isinstance(node, ast.ListLit):
            for element in node.elements:
                self.compile_expr(element)
            self.emit(bc.BUILD_LIST, len(node.elements), pos)
        elif isinstance(node, ast.Index):
            self.compile_expr(node.obj)
            self.compile_expr(node.index)
            self.emit(bc.LOAD_INDEX, None, pos)
        elif isinstance(node, ast.Attribute):
            self.compile_expr(node.obj)
            self.emit(bc.LOAD_ATTR, node.name, pos)
        elif isinstance(node, ast.BinOp):
            op = node.op
            if op == "and":
                self.compile_expr(node.left)
                jump = self.emit(bc.JUMP_IF_FALSE, None, pos)
                self.emit(bc.POP_TOP, None, pos)
                self.compile_expr(node.right)
                self.patch(jump, len(self.ops))
            elif op == "or":
                self.compile_expr(node.left)
                jump = self.emit(bc.JUMP_IF_TRUE, None, pos)
                self.emit(bc.POP_TOP, None, pos)
                self.compile_expr(node.right)
                self.patch(jump, len(self.ops))
            else:
                self.compile_expr(node.left)
                self.compile_expr(node.right)
                self.emit(_OP_CODES[op], None, pos)
        elif isinstance(node, ast.UnaryOp):
            self.compile_expr(node.operand)
            self.emit(bc.NEG if node.op == "-" else bc.NOT, None, pos)
        elif isinstance(node, ast.Call):
            call_name: str | None
            if isinstance(node.callee, ast.Var):
                call_name = node.callee.name
                kind, value = self.resolve(call_name)
                if kind == "global":
                    self.emit(bc.LOAD_GLOBAL_CALL, call_name, pos)
                elif kind == "local":
                    self.emit(bc.LOAD_LOCAL, value, pos)
                else:
                    self.emit(bc.LOAD_FREE, value, pos)
            else:
                self.compile_expr(node.callee)
                call_name = _callee_label(node.callee)
            for arg in node.args:
                self.compile_expr(arg)
            self.emit(bc.CALL, (len(node.args), call_name), pos)
        else:
            raise AssertionError(f"Unknown expression node: {type(node).__name__}")


def compile_program(program: ast.Program, echo: bool = False) -> Code:
    """Compile a whole module. With echo=True, expression statements print their values (REPL)."""
    compiler = Compiler(parent=None, name="<module>", params=[], is_global=True, echo=echo)
    compiler.compile_statements(program.statements)
    compiler.emit(bc.HALT, None, (1, 1))
    return compiler.build()
