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

import operator

from . import ast_nodes as ast
from . import bytecode as bc
from .ast_nodes import declarations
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
    "**": bc.POW,
    "in": bc.IN,
    "not in": bc.NOT_IN,
    "&": bc.BIT_AND,
    "|": bc.BIT_OR,
    "^": bc.BIT_XOR,
    "<<": bc.LSHIFT,
    ">>": bc.RSHIFT,
}


def _assigns_name(statements: list[ast.Node], name: str) -> bool:
    """True when the program assigns to `name` anywhere (used for the range fast path)."""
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


class _Loop:
    __slots__ = ("is_for", "start", "break_jumps", "try_depth")

    def __init__(self, is_for: bool, start: int, try_depth: int = 0) -> None:
        self.is_for = is_for
        self.start = start
        self.break_jumps: list[int] = []
        self.try_depth = try_depth


# --- Peephole optimizer ------------------------------------------------------
# After code generation, adjacent instructions are fused into the
# superinstructions from bytecode.py. Jumps are updated so they still land on
# the same logical instruction.

_JUMP_OPS = {
    bc.JUMP, bc.POP_JUMP_IF_FALSE, bc.JUMP_IF_FALSE, bc.JUMP_IF_TRUE, bc.FOR_ITER,
    bc.SETUP_TRY, bc.SETUP_FINALLY,
}
_TUPLE_JUMP_OPS = {
    bc.FOR_LOCAL, bc.FOR_GLOBAL,
    bc.LOCAL_CONST_CMP_JUMP, bc.GLOBAL_CONST_CMP_JUMP,
    bc.LOCAL_LOCAL_CMP_JUMP, bc.GLOBAL_GLOBAL_CMP_JUMP,
}
_FUSABLE_BINOPS = {bc.ADD, bc.SUB, bc.MUL, bc.EQ, bc.NE, bc.LT, bc.LE, bc.GE, bc.GT}
_CMP_SUBS = {bc.EQ, bc.NE, bc.LT, bc.LE, bc.GT, bc.GE}


def _jump_target(op: int, arg: object) -> int | None:
    """Instruction index a jump points to, or None for normal instructions."""
    if op in _JUMP_OPS:
        return int(arg)  # type: ignore[arg-type]
    if op in _TUPLE_JUMP_OPS:
        return int(arg[-1])  # type: ignore[index]
    return None


def _with_target(op: int, arg: object, target: int) -> object:
    if op in _TUPLE_JUMP_OPS:
        return tuple(arg)[:-1] + (target,)  # type: ignore[arg-type]
    return target


def _try_fuse(
    ops: list[tuple[int, object]],
    i: int,
    targets: set[int],
    positions: list[tuple[int, int]],
) -> tuple[int, int, object, int] | None:
    """Try to fuse the instructions starting at ops[i].

    Returns (width, new_opcode, new_arg, position_index) or None.
    """
    n = len(ops)

    def clear(width: int) -> bool:
        # No jump may point into the middle of a fused instruction.
        return all((i + k) not in targets for k in range(1, width))

    # Preserve debugger line events when the iterable starts on another line.
    if (ops[i][0] == bc.FOR_ITER and i + 1 < n and clear(2)
            and positions[i][0] == positions[i + 1][0]):
        store, destination = ops[i + 1]
        if store in (bc.STORE_LOCAL, bc.STORE_GLOBAL):
            opcode = bc.FOR_LOCAL if store == bc.STORE_LOCAL else bc.FOR_GLOBAL
            return (2, opcode, (destination, ops[i][1]), i)

    # Closure list index: LOAD_FREE; LOAD_CONST; LOAD_INDEX / STORE_INDEX.
    if i + 2 < n and clear(3) and ops[i][0] == bc.LOAD_FREE and ops[i + 1][0] == bc.LOAD_CONST:
        target_op = ops[i + 2][0]
        if target_op in (bc.LOAD_INDEX, bc.STORE_INDEX):
            hops, slot, name = ops[i][1]
            k = ops[i + 1][1]
            free_pos = positions[i]
            if target_op == bc.LOAD_INDEX:
                return (3, bc.LOAD_FREE_INDEX, (hops, slot, name, k, free_pos), i + 2)
            return (3, bc.STORE_FREE_INDEX, (hops, slot, name, k, free_pos), i + 2)

    # Constant on the left: LOAD_CONST; LOAD_GLOBAL; BINOP.
    if (
        i + 2 < n
        and clear(3)
        and ops[i][0] == bc.LOAD_CONST
        and ops[i + 1][0] == bc.LOAD_GLOBAL
        and ops[i + 2][0] in _FUSABLE_BINOPS
    ):
        return (
            3,
            bc.CONST_GLOBAL_BINOP,
            (ops[i + 2][0], ops[i][1], ops[i + 1][1], positions[i + 1]),
            i + 2,
        )

    # LOAD A; LOAD B; COMPARE; POP_JUMP_IF_FALSE -> one compare-and-jump.
    if i + 3 < n and clear(4) and ops[i + 3][0] == bc.POP_JUMP_IF_FALSE:
        a, b, cmp_op, jump_op = ops[i], ops[i + 1], ops[i + 2], ops[i + 3]
        sub = cmp_op[0]
        target = jump_op[1]
        if sub in _CMP_SUBS:
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_CONST:
                return (4, bc.LOCAL_CONST_CMP_JUMP, (sub, a[1], b[1], target), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_CONST:
                # Keep the load position for name errors and the operator position for type errors.
                return (4, bc.GLOBAL_CONST_CMP_JUMP, (sub, a[1], b[1], positions[i], target), i + 2)
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_LOCAL:
                return (4, bc.LOCAL_LOCAL_CMP_JUMP, (sub, a[1], b[1], target), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_GLOBAL:
                return (4, bc.GLOBAL_GLOBAL_CMP_JUMP, (sub, a[1], b[1], target), i + 2)

    # comparison + POP_JUMP_IF_FALSE -> one compare-and-jump instruction.
    if i + 1 < n and clear(2) and ops[i + 1][0] == bc.POP_JUMP_IF_FALSE:
        op0, arg0 = ops[i]
        target = ops[i + 1][1]
        if op0 == bc.LOCAL_CONST_BINOP and arg0[0] in _CMP_SUBS:
            sub, slot, k = arg0
            return (2, bc.LOCAL_CONST_CMP_JUMP, (sub, slot, k, target), i)
        if op0 == bc.GLOBAL_CONST_BINOP and arg0[0] in _CMP_SUBS:
            sub, name, k, load_pos = arg0
            return (2, bc.GLOBAL_CONST_CMP_JUMP, (sub, name, k, load_pos, target), i)
        if op0 == bc.LOCAL_LOCAL_BINOP and arg0[0] in _CMP_SUBS:
            sub, slot_a, slot_b = arg0
            return (2, bc.LOCAL_LOCAL_CMP_JUMP, (sub, slot_a, slot_b, target), i)
        if op0 == bc.GLOBAL_GLOBAL_BINOP and arg0[0] in _CMP_SUBS:
            sub, name_a, name_b = arg0
            return (2, bc.GLOBAL_GLOBAL_CMP_JUMP, (sub, name_a, name_b, target), i)

    # return local[slot] / return const[k]
    if i + 1 < n and clear(2) and ops[i + 1] == (bc.RETURN, None):
        if ops[i][0] == bc.LOAD_LOCAL:
            return (2, bc.RETURN_LOCAL, ops[i][1], i)
        if ops[i][0] == bc.LOAD_CONST:
            return (2, bc.RETURN_CONST, ops[i][1], i)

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
                return (3, bc.GLOBAL_CONST_BINOP, (sub, a[1], b[1], positions[i]), i + 2)
            if a[0] == bc.LOAD_LOCAL and b[0] == bc.LOAD_LOCAL:
                return (3, bc.LOCAL_LOCAL_BINOP, (sub, a[1], b[1]), i + 2)
            if a[0] == bc.LOAD_GLOBAL and b[0] == bc.LOAD_GLOBAL:
                return (3, bc.GLOBAL_GLOBAL_BINOP, (sub, a[1], b[1]), i + 2)
    return None


# Keep extra source locations off the VM's successful execution path.
_OPERAND_FUSIONS = {
    bc.LOCAL_CONST_BINOP, bc.LOCAL_CONST_UPDATE, bc.LOCAL_CONST_CMP_JUMP,
    bc.GLOBAL_CONST_UPDATE, bc.LOCAL_LOCAL_BINOP, bc.LOCAL_LOCAL_UPDATE,
    bc.LOCAL_LOCAL_CMP_JUMP, bc.GLOBAL_GLOBAL_BINOP, bc.GLOBAL_GLOBAL_UPDATE,
    bc.GLOBAL_GLOBAL_CMP_JUMP,
}


def _optimize(
    ops: list[tuple[int, object]], positions: list[tuple[int, int]]
) -> tuple[list[tuple[int, object]], list[tuple[int, int]], dict[int, tuple]]:
    """Fuse common instruction patterns and remap jump targets."""
    n = len(ops)
    targets: set[int] = set()
    for op, arg in ops:
        target = _jump_target(op, arg)
        if target is not None:
            targets.add(target)

    new_ops: list[tuple[int, object]] = []
    new_positions: list[tuple[int, int]] = []
    operand_positions: dict[int, tuple] = {}
    mapping = [0] * (n + 1)
    i = 0
    dead = False
    while i < n:
        mapping[i] = len(new_ops)
        if dead and i not in targets:
            i += 1
            continue
        dead = False
        fused = _try_fuse(ops, i, targets, positions)
        if fused is not None:
            width, new_op, new_arg, pos_index = fused
            dead = new_op in (bc.RETURN_LOCAL, bc.RETURN_CONST)
            if new_op in _OPERAND_FUSIONS:
                operand_positions[len(new_ops)] = (positions[i], positions[i + 1])
            elif new_op == bc.CALL_GLOBAL and width >= 3:
                # Argument load and, for local OP constant, the operator.
                operand_positions[len(new_ops)] = (positions[i + 1], positions[i + width - 2])
            new_ops.append((new_op, new_arg))
            new_positions.append(positions[pos_index])
            for k in range(1, width):
                mapping[i + k] = len(new_ops) - 1
            i += width
            continue
        dead = ops[i][0] in (bc.RETURN, bc.JUMP)
        new_ops.append(ops[i])
        new_positions.append(positions[i])
        i += 1
    mapping[n] = len(new_ops)

    for index, (op, arg) in enumerate(new_ops):
        target = _jump_target(op, arg)
        if target is not None:
            new_ops[index] = (op, _with_target(op, arg, mapping[target]))
    return new_ops, new_positions, operand_positions


_INT_OPS = {
    bc.ADD: operator.add, bc.SUB: operator.sub, bc.MUL: operator.mul,
    bc.LT: operator.lt, bc.LE: operator.le, bc.GT: operator.gt,
    bc.GE: operator.ge, bc.EQ: operator.eq, bc.NE: operator.ne,
}


def _direct_entry(code: Code):
    """Resolve slots once for common leaf functions and conditional returns.

    An entry returns UNBOUND before any side effects if a guard fails. The VM
    then executes the original instructions with their original positions.
    """
    from .runtime import UNBOUND

    ops = code.ops
    count = len(code.params)
    op, arg = ops[0]
    if op == bc.RETURN_LOCAL and arg < count:
        return lambda args, closure: args[arg]
    if op == bc.RETURN_CONST:
        result = code.consts[arg]
        return lambda args, closure: result
    if len(ops) < 2:
        return None
    second, ret = ops[1]
    if op == bc.LOCAL_CONST_CMP_JUMP and second in (bc.RETURN_LOCAL, bc.RETURN_CONST):
        sub, slot, k, target = arg
        bound = code.consts[k]
        if slot >= count or type(bound) is not int or (second == bc.RETURN_LOCAL and ret >= count):
            return None
        # A failed integer comparison can jump straight to the alternative.
        # Non-integers, debugger and profiler still start at instruction zero.
        code.guard = (_INT_OPS[sub], slot, bound, second, ret, target)
        return None
    if op in (bc.LOCAL_CONST_BINOP, bc.LOCAL_LOCAL_BINOP) and second == bc.RETURN:
        sub, a, b = arg
        if a >= count or sub not in _INT_OPS:
            return None
        binary = _INT_OPS[sub]
        if op == bc.LOCAL_CONST_BINOP and type(code.consts[b]) is int:
            right = code.consts[b]
            return lambda args, closure: binary(args[a], right) if type(args[a]) is int else UNBOUND
        if op == bc.LOCAL_LOCAL_BINOP and b < count:
            def pair(args, closure):
                x, y = args[a], args[b]
                return binary(x, y) if type(x) is int and type(y) is int else UNBOUND
            return pair
    # Read/modify/return of the same captured cell. Check all three addresses
    # and the operands before writing. A different cell uses normal bytecode.
    if (op == bc.LOAD_FREE_INDEX and len(ops) >= 6 and second == bc.LOAD_CONST
            and ops[2][0] in (bc.ADD, bc.SUB, bc.MUL) and ops[3][0] == bc.STORE_FREE_INDEX
            and ops[4][0] == bc.LOAD_FREE_INDEX and ops[5][0] == bc.RETURN
            and arg[:4] == ops[3][1][:4] == ops[4][1][:4] and arg[0] == 1):
        slot = arg[1]
        index = code.consts[arg[3]]
        amount = code.consts[ret]
        update = _INT_OPS[ops[2][0]]
        if type(index) is int and type(amount) is int:
            def update_cell(args, closure):
                data = closure.locals[slot]
                if type(data) is list and 0 <= index < len(data) and type(data[index]) is int:
                    data[index] = update(data[index], amount)
                    return data[index]
                return UNBOUND
            return update_cell
    return None


# Independent fallbacks allow differential checks against the original collectors.
USE_SHARED_BINDINGS = True


class Compiler:
    def __init__(
        self,
        parent: "Compiler | None" = None,
        name: str = "<module>",
        params: list[str] | None = None,
        is_global: bool = False,
        echo: bool = False,
        range_fast: bool = False,
    ) -> None:
        self.parent = parent
        self.name = name
        self.params = list(params or [])
        self.is_global = is_global
        self.echo = echo and is_global
        self.range_fast = range_fast
        self.try_depth = 0
        # Active finally blocks: (handler depth before the try, finally body).
        self.finally_stack: list[tuple[int, list[ast.Node]]] = []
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
        if not USE_SHARED_BINDINGS:
            self._legacy_collect_locals(statements)
            return
        for name, _ in declarations(statements):
            self.declare(name)

    def _legacy_collect_locals(self, statements: list[ast.Node]) -> None:
        """Find every name that is assigned somewhere in this function body."""
        for stmt in statements:
            if isinstance(stmt, ast.Assign):
                self.declare(stmt.name)
            elif isinstance(stmt, ast.UnpackAssign):
                for name in stmt.names:
                    self.declare(name)
            elif isinstance(stmt, ast.AugAssign):
                if isinstance(stmt.target, ast.Var):
                    self.declare(stmt.target.name)
            elif isinstance(stmt, ast.For):
                self.declare(stmt.name)
                self._legacy_collect_locals(stmt.body)
            elif isinstance(stmt, ast.FunctionDef):
                self.declare(stmt.name)
            elif isinstance(stmt, ast.If):
                self._legacy_collect_locals(stmt.then_branch)
                if stmt.else_branch is not None:
                    self._legacy_collect_locals(stmt.else_branch)
            elif isinstance(stmt, ast.While):
                self._legacy_collect_locals(stmt.body)
            elif isinstance(stmt, ast.Try):
                if stmt.catch_name is not None:
                    self.declare(stmt.catch_name)
                self._legacy_collect_locals(stmt.try_branch)
                if stmt.catch_branch is not None:
                    self._legacy_collect_locals(stmt.catch_branch)
                if stmt.finally_branch is not None:
                    self._legacy_collect_locals(stmt.finally_branch)
            elif isinstance(stmt, ast.Import):
                for module_name, alias in stmt.names:
                    self.declare(ast.import_binding(module_name, alias))
            elif isinstance(stmt, ast.ImportFrom):
                for member_name, alias in stmt.names:
                    self.declare(alias or member_name)

    def new_temp(self) -> int:
        """Reserve a hidden local slot for compiler-generated temporary values."""
        slot = len(self.local_names)
        self.local_names.append(f"$temp{slot}")
        return slot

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
        ops, positions, operand_positions = _optimize(self.ops, self.positions)
        code = Code(
            name=self.name,
            params=self.params,
            local_names=self.local_names,
            nlocals=len(self.local_names),
            ops=ops,
            positions=positions,
            operand_positions=operand_positions,
            consts=self.consts,
            functions=self.functions,
            is_global=self.is_global,
            needs_frame=bool(self.functions),
        )

        if not self.is_global and ops:
            code.entry = _direct_entry(code)
        return code

    # --- statements -------------------------------------------------------------
    def compile_statements(self, statements: list[ast.Node]) -> None:
        for stmt in statements:
            self.compile_statement(stmt)

    def _emit_finally_chain(self, min_depth: int, pos: tuple[int, int]) -> None:
        """Emit inline copies of finally blocks for return, break and continue.

        Finally blocks between the current point and the exit run from the
        innermost outwards. The handlers of each one are popped before its body
        runs, so an error inside the finally block reaches the handlers outside
        it. The compile-time depth and context are restored afterwards because
        the rest of the protected block still needs them.
        """
        original_depth = self.try_depth
        original_stack = self.finally_stack
        try:
            for index in range(len(original_stack) - 1, -1, -1):
                outer_depth, body = original_stack[index]
                if outer_depth < min_depth:
                    break
                while self.try_depth > outer_depth:
                    self.emit(bc.POP_TRY, None, pos)
                    self.try_depth -= 1
                self.finally_stack = original_stack[:index]
                self.compile_statements(body)
            while self.try_depth > min_depth:
                self.emit(bc.POP_TRY, None, pos)
                self.try_depth -= 1
        finally:
            self.try_depth = original_depth
            self.finally_stack = original_stack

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
        elif isinstance(node, ast.AugAssign):
            pos = (node.line, node.col)
            op_code = _OP_CODES[node.op[:-1]]
            target = node.target
            if isinstance(target, ast.Var):
                self.compile_load(target.name, pos)
                self.compile_expr(node.value)
                self.emit(op_code, None, pos)
                self.compile_store(target.name, pos)
            else:
                # Evaluate the target object and index once, read the old value,
                # apply the operator, then store the result back.
                self.compile_expr(target.obj)
                self.compile_expr(target.index)
                self.emit(bc.DUP_TWO, None, pos)
                self.emit(bc.LOAD_INDEX, None, pos)
                self.compile_expr(node.value)
                self.emit(op_code, None, pos)
                self.emit(bc.ROT3, None, pos)
                self.emit(bc.STORE_INDEX, None, pos)
        elif isinstance(node, ast.UnpackAssign):
            pos = (node.line, node.col)
            self.compile_expr(node.value)
            self.emit(bc.UNPACK, len(node.names), pos)
            for name in node.names:
                self.compile_store(name, pos)
        elif isinstance(node, ast.Try):
            pos = (node.line, node.col)
            if node.finally_branch is None:
                setup = self.emit(bc.SETUP_TRY, None, pos)
                self.try_depth += 1
                self.compile_statements(node.try_branch)
                self.try_depth -= 1
                self.emit(bc.POP_TRY, None, pos)
                jump_end = self.emit(bc.JUMP, None, pos)
                self.patch(setup, len(self.ops))
                # The VM jumps here with the error message on the stack.
                self.compile_store(node.catch_name, pos)
                self.compile_statements(node.catch_branch)
                self.patch(jump_end, len(self.ops))
            else:
                # The finally handler is set up first, so an inner catch
                # handler is above it and catches errors from the try block;
                # errors from the catch block reach the finally handler.
                outer_depth = self.try_depth
                setup_finally = self.emit(bc.SETUP_FINALLY, None, pos)
                self.try_depth += 1
                self.finally_stack.append((outer_depth, node.finally_branch))
                if node.catch_branch is not None:
                    setup_catch = self.emit(bc.SETUP_TRY, None, pos)
                    self.try_depth += 1
                    self.compile_statements(node.try_branch)
                    self.try_depth -= 1
                    self.emit(bc.POP_TRY, None, pos)
                    jump_after_catch = self.emit(bc.JUMP, None, pos)
                    self.patch(setup_catch, len(self.ops))
                    self.compile_store(node.catch_name, pos)
                    self.compile_statements(node.catch_branch)
                    self.patch(jump_after_catch, len(self.ops))
                else:
                    self.compile_statements(node.try_branch)
                self.finally_stack.pop()
                self.try_depth -= 1
                self.emit(bc.POP_TRY, None, pos)
                # Normal path: run the finally block, then skip the error path.
                self.compile_statements(node.finally_branch)
                jump_end = self.emit(bc.JUMP, None, pos)
                # Error path: the VM pushes the original error object here.
                self.patch(setup_finally, len(self.ops))
                error_slot = self.new_temp()
                self.emit(bc.STORE_LOCAL, error_slot, pos)
                self.compile_statements(node.finally_branch)
                self.emit(bc.LOAD_LOCAL, error_slot, pos)
                self.emit(bc.RAISE_ERROR, None, pos)
                self.patch(jump_end, len(self.ops))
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
            loop = _Loop(is_for=False, start=start, try_depth=self.try_depth)
            self.loops.append(loop)
            self.compile_statements(node.body)
            self.loops.pop()
            self.emit(bc.JUMP, start, (node.line, node.col))
            end = len(self.ops)
            self.patch(jump_exit, end)
            for jump in loop.break_jumps:
                self.patch(jump, end)
        elif isinstance(node, ast.For):
            iterable = node.iterable
            use_range_iter = (
                self.range_fast
                and isinstance(iterable, ast.Call)
                and isinstance(iterable.callee, ast.Var)
                and iterable.callee.name == "range"
                and 1 <= len(iterable.args) <= 3
                and self.resolve("range") == ("global", "range")
            )
            if use_range_iter:
                for range_arg in iterable.args:
                    self.compile_expr(range_arg)
                self.emit(bc.GET_RANGE_ITER, len(iterable.args), (iterable.line, iterable.col))
            else:
                self.compile_expr(iterable)
                self.emit(bc.GET_ITER, None, (iterable.line, iterable.col))
            loop_start = len(self.ops)
            jump_exit = self.emit(bc.FOR_ITER, None, (iterable.line, iterable.col))
            self.compile_store(node.name, (node.line, node.col))
            loop = _Loop(is_for=True, start=loop_start, try_depth=self.try_depth)
            self.loops.append(loop)
            self.compile_statements(node.body)
            self.loops.pop()
            self.emit(bc.JUMP, loop_start, (node.line, node.col))
            end = len(self.ops)
            self.patch(jump_exit, end)
            for jump in loop.break_jumps:
                self.patch(jump, end)
        elif isinstance(node, ast.FunctionDef):
            # Default values are evaluated once, when the function is defined.
            for default_expr in node.defaults:
                self.compile_expr(default_expr)
            child = Compiler(
                parent=self, name=node.name, params=node.params, is_global=False, echo=False,
                range_fast=self.range_fast,
            )
            child.collect_locals(node.body)
            child.compile_statements(node.body)
            end_pos = (node.line, node.col)
            # Falling off the end of a function returns null.
            child.emit(bc.LOAD_CONST, child.const(None), end_pos)
            child.emit(bc.RETURN, None, end_pos)
            index = len(self.functions)
            self.functions.append(child.build())
            self.emit(bc.MAKE_FUNCTION, (index, len(node.defaults)), (node.line, node.col))
            self.compile_store(node.name, (node.line, node.col))
        elif isinstance(node, ast.Raise):
            pos = (node.line, node.col)
            self.compile_expr(node.value)
            self.emit(bc.RAISE_VALUE, None, pos)
        elif isinstance(node, ast.Return):
            pos = (node.line, node.col)
            if node.value is None:
                self.emit(bc.LOAD_CONST, self.const(None), pos)
            else:
                self.compile_expr(node.value)
            if self.finally_stack:
                # Keep the result in a hidden local while the finally blocks run.
                result_slot = self.new_temp()
                self.emit(bc.STORE_LOCAL, result_slot, pos)
                self._emit_finally_chain(0, pos)
                self.emit(bc.LOAD_LOCAL, result_slot, pos)
            else:
                for _ in range(self.try_depth):
                    self.emit(bc.POP_TRY, None, pos)
            self.emit(bc.RETURN, None, pos)
        elif isinstance(node, ast.Break):
            pos = (node.line, node.col)
            loop = self.loops[-1]
            self._emit_finally_chain(loop.try_depth, pos)
            if loop.is_for:
                self.emit(bc.POP_TOP, None, pos)  # drop the for-loop iterator
            jump = self.emit(bc.JUMP, None, pos)
            loop.break_jumps.append(jump)
        elif isinstance(node, ast.Continue):
            pos = (node.line, node.col)
            loop = self.loops[-1]
            self._emit_finally_chain(loop.try_depth, pos)
            self.emit(bc.JUMP, loop.start, pos)
        elif isinstance(node, ast.Import):
            pos = (node.line, node.col)
            for module_name, alias in node.names:
                self.emit(bc.IMPORT, module_name, pos)
                self.compile_store(ast.import_binding(module_name, alias), pos)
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
        elif isinstance(node, ast.MapLit):
            for key, value in node.entries:
                self.compile_expr(key)
                self.compile_expr(value)
            self.emit(bc.BUILD_MAP, len(node.entries), pos)
        elif isinstance(node, ast.SetLit):
            for element in node.elements:
                self.compile_expr(element)
            self.emit(bc.BUILD_SET, len(node.elements), pos)
        elif isinstance(node, ast.Index):
            self.compile_expr(node.obj)
            self.compile_expr(node.index)
            self.emit(bc.LOAD_INDEX, None, pos)
        elif isinstance(node, ast.Slice):
            self.compile_expr(node.obj)
            if node.start is None:
                self.emit(bc.LOAD_CONST, self.const(None), pos)
            else:
                self.compile_expr(node.start)
            if node.end is None:
                self.emit(bc.LOAD_CONST, self.const(None), pos)
            else:
                self.compile_expr(node.end)
            if node.step is None:
                self.emit(bc.LOAD_SLICE, None, pos)
            else:
                self.compile_expr(node.step)
                self.emit(bc.LOAD_SLICE3, None, pos)
        elif isinstance(node, ast.Attribute):
            self.compile_expr(node.obj)
            self.emit(bc.LOAD_ATTR, node.name, pos)
        elif isinstance(node, ast.BinOp):
            op = node.op
            if (op in ("+", "-", "*") and isinstance(node.left, ast.NumberLit)
                    and isinstance(node.right, ast.NumberLit)
                    and type(node.left.value) is int and type(node.right.value) is int
                    and node.left.value.bit_length() + node.right.value.bit_length() <= 128):
                left, right = node.left.value, node.right.value
                folded = left + right if op == "+" else left - right if op == "-" else left * right
                self.emit(bc.LOAD_CONST, self.const(folded), pos)
            elif op == "and":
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
            if node.op == "-":
                self.emit(bc.NEG, None, pos)
            elif node.op == "~":
                self.emit(bc.INVERT, None, pos)
            else:
                self.emit(bc.NOT, None, pos)
        elif isinstance(node, ast.Compare):
            # Chained comparison: evaluate each operand once, stop as soon as a
            # comparison is false, and leave that false value on the stack.
            current_slot = self.new_temp()
            self.compile_expr(node.operands[0])
            self.emit(bc.STORE_LOCAL, current_slot, pos)
            false_jumps: list[int] = []
            last_index = len(node.ops) - 1
            for index, op in enumerate(node.ops):
                next_slot = self.new_temp()
                self.compile_expr(node.operands[index + 1])
                self.emit(bc.STORE_LOCAL, next_slot, pos)
                self.emit(bc.LOAD_LOCAL, current_slot, pos)
                self.emit(bc.LOAD_LOCAL, next_slot, pos)
                self.emit(_OP_CODES[op], None, pos)
                if index < last_index:
                    jump = self.emit(bc.JUMP_IF_FALSE, None, pos)
                    false_jumps.append(jump)
                    self.emit(bc.POP_TOP, None, pos)
                    current_slot = next_slot
            end = len(self.ops)
            for jump in false_jumps:
                self.patch(jump, end)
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
    # In the REPL, earlier inputs may have replaced 'range', so the fast path
    # is only safe for normal programs that never assign to that name.
    range_fast = not echo and not _assigns_name(program.statements, "range")
    compiler = Compiler(
        parent=None, name="<module>", params=[], is_global=True, echo=echo, range_fast=range_fast
    )
    compiler.compile_statements(program.statements)
    compiler.emit(bc.HALT, None, (1, 1))
    return compiler.build()
