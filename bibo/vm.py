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

import os
import sys
from time import perf_counter

if False:  # pragma: no cover - imports for type checkers only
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
    FOR_LOCAL,
    FOR_GLOBAL,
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
    GLOBAL_CONST_CMP_JUMP,
    GLOBAL_GLOBAL_CMP_JUMP,
    LOCAL_CONST_CMP_JUMP,
    LOCAL_LOCAL_CMP_JUMP,
    RETURN_LOCAL,
    RETURN_CONST,
    BIT_AND,
    BIT_OR,
    BIT_XOR,
    LSHIFT,
    RSHIFT,
    INVERT,
    BUILD_SET,
    LOAD_SLICE3,
    SETUP_FINALLY,
    RAISE_ERROR,
    RAISE_VALUE,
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
    LOAD_FREE_INDEX,
    STORE_FREE_INDEX,
    CONST_GLOBAL_BINOP,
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
from .errors import BiboError, BiboErrorValue, BiboExit, BiboRuntimeError
from .lexer import Lexer
from .parser import Parser

from .runtime import (
    BUILTINS,
    UNBOUND,
    MAX_CALL_DEPTH,
    BiboSet,
    BuiltinFunction,
    Function,
    Frame,
    Module,
    _arity_error,
    _range_triple,
    add_values,
    bitwise_values,
    check_user_args,
    compare_values,
    contains_values,
    div_values,
    echo_value,
    error_member,
    index_value,
    invert_value,
    map_key,
    mod_values,
    mul_values,
    neg_value,
    op_add,
    op_eq,
    op_ge,
    op_gt,
    op_le,
    op_lt,
    op_mul,
    op_ne,
    op_sub,
    power_values,
    raised_error,
    slice_value,
    store_index,
    sub_values,
    type_label,
    undefined_function_message,
    undefined_variable_message,
    values_equal,
)

# Comparison and binary opcode tables belong to the VM; the fast backend
# never touches opcodes, so runtime.py stays free of a bytecode import.
_CMP_TEXT = {bc.LT: "<", bc.LE: "<=", bc.GT: ">", bc.GE: ">="}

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


def compare_op(sub: int, left: Any, right: Any, line: int, col: int) -> bool:
    """Comparison opcode for the fused compare-and-jump instructions."""
    if sub == bc.EQ:
        return values_equal(left, right)
    if sub == bc.NE:
        return not values_equal(left, right)
    return compare_values(_CMP_TEXT[sub], left, right, line, col)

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
        # Capture cwd now, but only load pathlib when a path is actually used.
        self._program_dir = os.fspath(base_dir) if base_dir is not None else os.getcwd()
        self._base_path: Path | None = None
        self._stdlib_path: Path | None = None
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
        # Optional hooks used by bibo debug and bibo profile. None means no
        # extra work in the instruction loop.
        self.debugger: Any = None
        self.profiler: Any = None

    # --- output helpers -----------------------------------------------------
    def write(self, text: str) -> None:
        self.stdout.write(text)

    def flush(self) -> None:
        self.stdout.flush()

    # --- modules --------------------------------------------------------------
    @property
    def base_dir(self) -> Path:
        if self._base_path is None:
            from pathlib import Path

            self._base_path = Path(self._program_dir)
        return self._base_path

    @base_dir.setter
    def base_dir(self, directory: str | Path) -> None:
        from pathlib import Path

        self._base_path = Path(directory)

    @property
    def stdlib_dir(self) -> Path:
        if self._stdlib_path is None:
            from pathlib import Path

            self._stdlib_path = Path(__file__).resolve().parent / "lib"
        return self._stdlib_path

    @stdlib_dir.setter
    def stdlib_dir(self, directory: str | Path) -> None:
        from pathlib import Path

        self._stdlib_path = Path(directory)

    def find_module(self, name: str, line: int, col: int) -> Path:
        """Find name.bibo or a package module in the stdlib or program folder.

        Standard library names are reserved: a local file called math.bibo does
        not replace the built-in math module. A dotted name such as pkg.mod
        loads pkg/mod.bibo (or pkg/mod/__init__.bibo) relative to the program
        folder; ``import pkg.mod`` binds the last segment (or the alias).
        """
        stdlib = self.stdlib_dir
        base = self.base_dir
        parts = name.split(".")
        candidates: list[Path] = []
        if len(parts) == 1:
            candidates = [stdlib / f"{parts[0]}.bibo", base / f"{parts[0]}.bibo", base / parts[0] / "__init__.bibo"]
        else:
            candidates = [
                base.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo",
                base.joinpath(*parts) / "__init__.bibo",
                stdlib.joinpath(*parts[:-1]) / f"{parts[-1]}.bibo",
            ]
        seen: set[Path] = set()
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            if resolved.is_file():
                return resolved
        available = sorted(path.stem for path in stdlib.glob("*.bibo"))
        listing = ", ".join(available) if available else "none"
        raise BiboRuntimeError(
            f"Module '{name}' was not found. Use a standard library module ({listing}) "
            f"or put {name}.bibo or a package module (pkg/mod.bibo or pkg/__init__.bibo) in the program folder.",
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

    def load_module(self, name: str, line: int, col: int, call_depth: int = 0) -> Module:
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
                self.run_code(code, None, module_globals, base_call_depth=call_depth)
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
        """Read target.name from a module or a structured error value."""
        if isinstance(target, Module):
            return target.get_member(name, line, col)
        if isinstance(target, BiboErrorValue):
            return error_member(target, name, line, col)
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
        base_depth = len(self.profiler.stack) if self.profiler is not None else 0
        if self.profiler is None:
            return self.run_code(code, frame, func.globals, base_call_depth=base_depth)
        self.profiler.on_call(func.name, perf_counter())
        try:
            return self.run_code(code, frame, func.globals, base_call_depth=base_depth + 1)
        finally:
            while len(self.profiler.stack) > base_depth:
                self.profiler.on_return(perf_counter())

    def run_code(
        self,
        code: Code,
        frame: Frame | None,
        globals_dict: dict[str, Any] | None = None,
        base_call_depth: int = 0,
    ) -> Any:
        """Run code and remember which module's file it came from if it fails."""
        previous_code = self._active_code
        self._active_code = code
        try:
            return self._run_loop(code, frame, globals_dict, base_call_depth)
        except BiboError as error:
            active = self._active_code
            if error.filename is None and active is not None and active.filename is not None:
                error.filename = active.filename
                error.source = active.source
            raise
        finally:
            self._active_code = previous_code

    def _operand_position(self, index: int, operand: int) -> tuple[int, int]:
        """Resolve a failed lookup inside a fused instruction, including nested calls."""
        code = self._active_code
        assert code is not None
        return code.operand_positions[index][operand]

    def _run_loop(
        self,
        code: Code,
        frame: Frame | None,
        globals_dict: dict[str, Any] | None = None,
        base_call_depth: int = 0,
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
        call_depth = base_call_depth
        debugger = self.debugger
        profiler = self.profiler
        direct_calls = debugger is None and profiler is None
        debug_last: list[int] = []
        while ip < total:
            try:
                if debugger is not None and ops[ip][0] != HALT:
                    debug_position = positions[ip]
                    if call_depth >= len(debug_last):
                        debug_last.extend([-1] * (call_depth + 1 - len(debug_last)))
                    if debug_last[call_depth] != debug_position[0]:
                        debug_last[call_depth] = debug_position[0]
                        debugger.on_line(
                            debug_position[0],
                            local_values,
                            local_names,
                            global_values,
                            self._active_code,
                            call_stack,
                            call_depth,
                        )
                op, arg = ops[ip]
                ip += 1

                # --- hot instructions first ---------------------------------------
                if op == CALL or op == CALL_GLOBAL:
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
                                *positions[ip - 1],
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
                                    *self._operand_position(ip - 1, 0),
                                )
                            args = [value]
                        elif kind == 4:
                            try:
                                value = global_values[data]
                            except KeyError:
                                raise BiboRuntimeError(
                                    undefined_variable_message(data, global_values),
                                    *self._operand_position(ip - 1, 0),
                                ) from None
                            args = [value]
                        else:  # kind == 3: the argument is 'local OP constant'
                            sub, slot, k = data
                            left = local_values[slot]
                            if left is UNBOUND:
                                raise BiboRuntimeError(
                                    f"Variable '{local_names[slot]}' is not defined yet. "
                                    "Assign it before reading it.",
                                    *self._operand_position(ip - 1, 0),
                                )
                            right = consts[k]
                            if type(left) is int and type(right) is int:
                                if sub == SUB:
                                    argument = left - right
                                elif sub == ADD:
                                    argument = left + right
                                elif sub == LT:
                                    argument = left < right
                                elif sub == LE:
                                    argument = left <= right
                                elif sub == GT:
                                    argument = left > right
                                elif sub == GE:
                                    argument = left >= right
                                elif sub == EQ:
                                    argument = left == right
                                elif sub == NE:
                                    argument = left != right
                                else:
                                    argument = left * right
                                # A recursive one-slot integer call shares all code
                                # tables. Resolve the callee every time (rebinding is
                                # legal), and preserve normal call frames on descent.
                                if (direct_calls and type(callee) is Function
                                        and callee.code is self._active_code
                                        and callee.code.guard is not None
                                        and callee.code.nlocals == 1
                                        and call_depth < MAX_CALL_DEPTH
                                        and type(argument) is int):
                                    compare, _, bound, ret_op, ret_arg, target_ip = callee.code.guard
                                    if compare(argument, bound):
                                        append(argument if ret_op == RETURN_LOCAL else consts[ret_arg])
                                        continue
                                    stack_base = len(stack)
                                    call_stack.append((callee.code, local_values, frame, parent_frame,
                                                       ip, stack_base, global_values, total))
                                    call_depth += 1
                                    local_values = [argument]
                                    parent_frame = callee.closure
                                    frame = Frame(local_values, parent_frame) if callee.code.needs_frame else None
                                    global_values = callee.globals
                                    ip = target_ip
                                    continue
                                args = [argument]
                            else:
                                try:
                                    args = [binops[sub](left, right)]
                                except BiboRuntimeError as error:
                                    error.line, error.col = self._operand_position(ip - 1, 1)
                                    raise
                    if type(callee) is Function:
                        if call_depth >= MAX_CALL_DEPTH:
                            raise BiboRuntimeError(
                                "Maximum recursion depth exceeded. Check that your function has a base case "
                                "that stops the recursion.",
                                *positions[ip - 1],
                            )
                        callee_code = callee.code
                        nargs = len(args)
                        if nargs < callee.min_args or nargs > callee.max_args:
                            pos = positions[ip - 1]
                            _arity_error(callee, nargs, pos[0], pos[1])
                        if nargs < callee.max_args:
                            args.extend(callee.defaults[nargs - callee.min_args:])
                        start_ip = 0
                        if direct_calls and callee_code.guard is not None:
                            compare, slot, bound, ret_op, ret_arg, target_ip = callee_code.guard
                            operand = args[slot]
                            if type(operand) is int:
                                if compare(operand, bound):
                                    append(args[ret_arg] if ret_op == RETURN_LOCAL else callee_code.consts[ret_arg])
                                    continue
                                start_ip = target_ip
                        elif direct_calls and callee_code.entry is not None:
                            result = callee_code.entry(args, callee.closure)
                            if result is not UNBOUND:
                                append(result)
                                continue
                        # The argument vector is fresh and belongs to this call.
                        new_locals = args
                        if callee_code.nlocals > len(new_locals):
                            new_locals.extend([UNBOUND] * (callee_code.nlocals - len(new_locals)))
                        # Everything currently on the operand stack belongs to the
                        # caller. The callee gets its own empty area on top; when it
                        # returns, leftovers (such as a 'for' iterator when returning
                        # from inside a loop) are removed before the result is pushed.
                        stack_base = len(stack)
                        call_stack.append(
                            (self._active_code, local_values, frame, parent_frame, ip, stack_base,
                             global_values, total)
                        )
                        call_depth += 1
                        if (callee_code is self._active_code and direct_calls
                                and not callee_code.needs_frame):
                            # The opcode, constant and source tables are shared
                            # across recursive calls. Only bindings change.
                            local_values = new_locals
                            parent_frame = callee.closure
                            global_values = callee.globals
                            frame = None
                            ip = start_ip
                            continue
                        frame = Frame(new_locals, callee.closure) if callee_code.needs_frame else None
                        parent_frame = callee.closure
                        local_values = new_locals
                        local_names = callee_code.local_names
                        ops = callee_code.ops
                        positions = callee_code.positions
                        consts = callee_code.consts
                        functions = callee_code.functions
                        global_values = callee.globals
                        self._active_code = callee_code
                        if profiler is not None:
                            profiler.on_call(callee.name, perf_counter())
                        total = len(ops)
                        ip = start_ip
                    elif isinstance(callee, BuiltinFunction):
                        pos = positions[ip - 1]
                        append(callee.func(self, args, pos[0], pos[1], call_name or callee.name))
                    else:
                        target = f"'{call_name}'" if call_name else "This value"
                        pos = positions[ip - 1]
                        raise BiboRuntimeError(
                            f"{target} is not a function (it is {type_label(callee)}). "
                            "Only functions can be called.",
                            pos[0],
                            pos[1],
                        )

                elif op == LOCAL_CONST_CMP_JUMP:
                    sub, slot, k, target = arg
                    left = local_values[slot]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 0),
                        )
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == LT:
                            keep = left < right
                        elif sub == LE:
                            keep = left <= right
                        elif sub == GT:
                            keep = left > right
                        elif sub == GE:
                            keep = left >= right
                        elif sub == EQ:
                            keep = left == right
                        else:
                            keep = left != right
                    else:
                        keep = compare_op(sub, left, right, *positions[ip - 1])
                    if not keep:
                        ip = target

                elif op == RETURN or op == RETURN_LOCAL or op == RETURN_CONST:
                    if op == RETURN:
                        result = pop()
                    elif op == RETURN_LOCAL:
                        result = local_values[arg]
                        if result is UNBOUND:
                            raise BiboRuntimeError(
                                f"Variable '{local_names[arg]}' is not defined yet. Assign it before reading it.",
                                *positions[ip - 1],
                            )
                    else:
                        result = consts[arg]
                    if not call_stack:
                        return result
                    if profiler is not None:
                        profiler.on_return(perf_counter())
                    (
                        self._active_code, local_values, frame, parent_frame, ip, stack_base,
                        global_values, total,
                    ) = call_stack.pop()
                    code = self._active_code
                    if ops is not code.ops:
                        ops = code.ops
                        positions = code.positions
                        consts = code.consts
                        functions = code.functions
                        local_names = code.local_names
                    call_depth -= 1
                    if debugger is not None and len(debug_last) > call_depth + 1:
                        del debug_last[call_depth + 1:]
                    if len(stack) != stack_base:
                        del stack[stack_base:]
                    append(result)

                elif op == JUMP:
                    ip = arg

                elif op == ADD:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left + right)
                    else:
                        append(add_values(left, right, *positions[ip - 1]))

                elif op == CONST_GLOBAL_BINOP:
                    sub, k, name, lookup_pos = arg
                    try:
                        right = global_values[name]
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *lookup_pos,
                        ) from None
                    left = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            append(left + right)
                        elif sub == LT:
                            append(left < right)
                        elif sub == LE:
                            append(left <= right)
                        elif sub == SUB:
                            append(left - right)
                        elif sub == GT:
                            append(left > right)
                        elif sub == GE:
                            append(left >= right)
                        elif sub == EQ:
                            append(left == right)
                        elif sub == NE:
                            append(left != right)
                        else:
                            append(left * right)
                    else:
                        try:
                            append(binops[sub](left, right))
                        except BiboRuntimeError as error:
                            error.line, error.col = positions[ip - 1]
                            raise

                elif op == LOAD_CONST:
                    append(consts[arg])

                elif op == LOAD_LOCAL:
                    value = local_values[arg]
                    if value is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[arg]}' is not defined yet. Assign it before reading it.",
                            *positions[ip - 1],
                        )
                    append(value)

                elif op == STORE_LOCAL:
                    local_values[arg] = pop()

                elif op == STORE_GLOBAL:
                    global_values[arg] = pop()

                elif op == LOAD_FREE_INDEX:
                    hops, slot, name, index, free_pos = arg
                    holder = parent_frame
                    for _ in range(hops - 1):
                        holder = holder.parent
                    target = holder.locals[slot]
                    if target is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{name}' is not defined yet. Assign it before reading it.",
                            *free_pos,
                        )
                    key = consts[index]
                    if type(target) is list and type(key) is int and 0 <= key < len(target):
                        append(target[key])
                    else:
                        append(index_value(target, key, *positions[ip - 1]))

                elif op == STORE_FREE_INDEX:
                    hops, slot, name, index, free_pos = arg
                    value = pop()
                    holder = parent_frame
                    for _ in range(hops - 1):
                        holder = holder.parent
                    target = holder.locals[slot]
                    if target is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{name}' is not defined yet. Assign it before reading it.",
                            *free_pos,
                        )
                    key = consts[index]
                    if type(target) is list and type(key) is int and 0 <= key < len(target):
                        target[key] = value
                    else:
                        store_index(target, key, value, *positions[ip - 1])


                elif op == GLOBAL_CONST_CMP_JUMP:
                    sub, name, k, load_pos, target = arg
                    try:
                        left = global_values[name]
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *load_pos,
                        ) from None
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == LT:
                            keep = left < right
                        elif sub == LE:
                            keep = left <= right
                        elif sub == GT:
                            keep = left > right
                        elif sub == GE:
                            keep = left >= right
                        elif sub == EQ:
                            keep = left == right
                        else:
                            keep = left != right
                    else:
                        keep = compare_op(sub, left, right, *positions[ip - 1])
                    if not keep:
                        ip = target

                elif op == LOCAL_LOCAL_CMP_JUMP:
                    sub, slot_a, slot_b, target = arg
                    left = local_values[slot_a]
                    right = local_values[slot_b]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot_a]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 0),
                        )
                    if right is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot_b]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 1),
                        )
                    if type(left) is int and type(right) is int:
                        if sub == LT:
                            keep = left < right
                        elif sub == LE:
                            keep = left <= right
                        elif sub == GT:
                            keep = left > right
                        elif sub == GE:
                            keep = left >= right
                        elif sub == EQ:
                            keep = left == right
                        else:
                            keep = left != right
                    else:
                        keep = compare_op(sub, left, right, *positions[ip - 1])
                    if not keep:
                        ip = target

                elif op == GLOBAL_GLOBAL_UPDATE:
                    sub, target, other = arg
                    try:
                        left = global_values[target]
                        right = global_values[other]
                    except KeyError as missing:
                        name = missing.args[0]
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *self._operand_position(ip - 1, 0 if name == target else 1),
                        ) from None
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            global_values[target] = left + right
                        elif sub == LT:
                            global_values[target] = left < right
                        elif sub == LE:
                            global_values[target] = left <= right
                        elif sub == SUB:
                            global_values[target] = left - right
                        elif sub == GT:
                            global_values[target] = left > right
                        elif sub == GE:
                            global_values[target] = left >= right
                        elif sub == EQ:
                            global_values[target] = left == right
                        elif sub == NE:
                            global_values[target] = left != right
                        else:
                            global_values[target] = left * right
                    else:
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
                            *self._operand_position(ip - 1, 0),
                        ) from None
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            global_values[name] = left + right
                        elif sub == LT:
                            global_values[name] = left < right
                        elif sub == LE:
                            global_values[name] = left <= right
                        elif sub == SUB:
                            global_values[name] = left - right
                        elif sub == GT:
                            global_values[name] = left > right
                        elif sub == GE:
                            global_values[name] = left >= right
                        elif sub == EQ:
                            global_values[name] = left == right
                        elif sub == NE:
                            global_values[name] = left != right
                        else:
                            global_values[name] = left * right
                    else:
                        try:
                            global_values[name] = binops[sub](left, right)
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
                            *self._operand_position(ip - 1, 0),
                        )
                    if right is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[other]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 1),
                        )
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            local_values[target] = left + right
                        elif sub == LT:
                            local_values[target] = left < right
                        elif sub == LE:
                            local_values[target] = left <= right
                        elif sub == SUB:
                            local_values[target] = left - right
                        elif sub == GT:
                            local_values[target] = left > right
                        elif sub == GE:
                            local_values[target] = left >= right
                        elif sub == EQ:
                            local_values[target] = left == right
                        elif sub == NE:
                            local_values[target] = left != right
                        else:
                            local_values[target] = left * right
                    else:
                        try:
                            local_values[target] = binops[sub](left, right)
                        except BiboRuntimeError as error:
                            error.line, error.col = positions[ip - 1]
                            raise

                elif op == LOCAL_CONST_UPDATE:
                    sub, slot, k = arg
                    left = local_values[slot]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 0),
                        )
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            local_values[slot] = left + right
                        elif sub == LT:
                            local_values[slot] = left < right
                        elif sub == LE:
                            local_values[slot] = left <= right
                        elif sub == SUB:
                            local_values[slot] = left - right
                        elif sub == GT:
                            local_values[slot] = left > right
                        elif sub == GE:
                            local_values[slot] = left >= right
                        elif sub == EQ:
                            local_values[slot] = left == right
                        elif sub == NE:
                            local_values[slot] = left != right
                        else:
                            local_values[slot] = left * right
                    else:
                        try:
                            local_values[slot] = binops[sub](left, right)
                        except BiboRuntimeError as error:
                            error.line, error.col = positions[ip - 1]
                            raise

                elif op == LOCAL_CONST_BINOP:
                    sub, slot, k = arg
                    left = local_values[slot]
                    if left is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 0),
                        )
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            append(left + right)
                        elif sub == LT:
                            append(left < right)
                        elif sub == LE:
                            append(left <= right)
                        elif sub == SUB:
                            append(left - right)
                        elif sub == GT:
                            append(left > right)
                        elif sub == GE:
                            append(left >= right)
                        elif sub == EQ:
                            append(left == right)
                        elif sub == NE:
                            append(left != right)
                        else:
                            append(left * right)
                    else:
                        try:
                            append(binops[sub](left, right))
                        except BiboRuntimeError as error:
                            error.line, error.col = positions[ip - 1]
                            raise

                elif op == LOAD_GLOBAL:
                    try:
                        append(global_values[arg])
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(arg, global_values),
                            *positions[ip - 1],
                        ) from None

                elif op == FOR_LOCAL:
                    slot, exit_ip = arg
                    try:
                        local_values[slot] = next(stack[-1])
                    except StopIteration:
                        pop()
                        ip = exit_ip

                elif op == FOR_GLOBAL:
                    name, exit_ip = arg
                    try:
                        global_values[name] = next(stack[-1])
                    except StopIteration:
                        pop()
                        ip = exit_ip

                elif op == FOR_ITER:
                    try:
                        append(next(stack[-1]))
                    except StopIteration:
                        pop()
                        ip = arg

                elif op == GET_RANGE_ITER:
                    line, col = positions[ip - 1]
                    if arg == 0:
                        range_args: list[Any] = []
                    else:
                        range_args = stack[-arg:]
                        del stack[-arg:]
                    start, stop, step = _range_triple(range_args, line, col)
                    append(iter(range(start, stop, step)))

                elif op == POP_JUMP_IF_FALSE:
                    if not pop():
                        ip = arg

                elif op == JUMP_IF_FALSE:
                    if not stack[-1]:
                        ip = arg

                elif op == JUMP_IF_TRUE:
                    if stack[-1]:
                        ip = arg

                elif op == GLOBAL_CONST_BINOP:
                    sub, name, k, load_pos = arg
                    try:
                        left = global_values[name]
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *load_pos,
                        ) from None
                    right = consts[k]
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            append(left + right)
                        elif sub == LT:
                            append(left < right)
                        elif sub == LE:
                            append(left <= right)
                        elif sub == SUB:
                            append(left - right)
                        elif sub == GT:
                            append(left > right)
                        elif sub == GE:
                            append(left >= right)
                        elif sub == EQ:
                            append(left == right)
                        elif sub == NE:
                            append(left != right)
                        else:
                            append(left * right)
                    else:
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
                            *self._operand_position(ip - 1, 0 if name == name_a else 1),
                        ) from None
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            append(left + right)
                        elif sub == LT:
                            append(left < right)
                        elif sub == LE:
                            append(left <= right)
                        elif sub == SUB:
                            append(left - right)
                        elif sub == GT:
                            append(left > right)
                        elif sub == GE:
                            append(left >= right)
                        elif sub == EQ:
                            append(left == right)
                        elif sub == NE:
                            append(left != right)
                        else:
                            append(left * right)
                    else:
                        try:
                            append(binops[sub](left, right))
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
                            *self._operand_position(ip - 1, 0),
                        )
                    if right is UNBOUND:
                        raise BiboRuntimeError(
                            f"Variable '{local_names[slot_b]}' is not defined yet. Assign it before reading it.",
                            *self._operand_position(ip - 1, 1),
                        )
                    if type(left) is int and type(right) is int:
                        if sub == ADD:
                            append(left + right)
                        elif sub == LT:
                            append(left < right)
                        elif sub == LE:
                            append(left <= right)
                        elif sub == SUB:
                            append(left - right)
                        elif sub == GT:
                            append(left > right)
                        elif sub == GE:
                            append(left >= right)
                        elif sub == EQ:
                            append(left == right)
                        elif sub == NE:
                            append(left != right)
                        else:
                            append(left * right)
                    else:
                        try:
                            append(binops[sub](left, right))
                        except BiboRuntimeError as error:
                            error.line, error.col = positions[ip - 1]
                            raise

                elif op == GLOBAL_GLOBAL_CMP_JUMP:
                    sub, name_a, name_b, target = arg
                    try:
                        left = global_values[name_a]
                        right = global_values[name_b]
                    except KeyError as missing:
                        name = missing.args[0]
                        raise BiboRuntimeError(
                            undefined_variable_message(name, global_values),
                            *self._operand_position(ip - 1, 0 if name == name_a else 1),
                        ) from None
                    if type(left) is int and type(right) is int:
                        if sub == LT:
                            keep = left < right
                        elif sub == LE:
                            keep = left <= right
                        elif sub == GT:
                            keep = left > right
                        elif sub == GE:
                            keep = left >= right
                        elif sub == EQ:
                            keep = left == right
                        else:
                            keep = left != right
                    else:
                        keep = compare_op(sub, left, right, *positions[ip - 1])
                    if not keep:
                        ip = target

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

                elif op == SUB:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left - right)
                    else:
                        append(sub_values(left, right, *positions[ip - 1]))

                elif op == MUL:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left * right)
                    else:
                        append(mul_values(left, right, *positions[ip - 1]))

                elif op == BIT_AND:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left & right)
                    else:
                        append(bitwise_values("&", left, right, *positions[ip - 1]))

                elif op == BIT_OR:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left | right)
                    else:
                        append(bitwise_values("|", left, right, *positions[ip - 1]))

                elif op == BIT_XOR:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int:
                        append(left ^ right)
                    else:
                        append(bitwise_values("^", left, right, *positions[ip - 1]))

                elif op == LSHIFT:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int and right >= 0:
                        append(left << right)
                    else:
                        append(bitwise_values("<<", left, right, *positions[ip - 1]))

                elif op == RSHIFT:
                    right = pop()
                    left = pop()
                    if type(left) is int and type(right) is int and right >= 0:
                        append(left >> right)
                    else:
                        append(bitwise_values(">>", left, right, *positions[ip - 1]))

                elif op == INVERT:
                    append(invert_value(pop(), *positions[ip - 1]))

                elif op == POP_TOP:
                    pop()

                elif op == LOAD_GLOBAL_CALL:
                    try:
                        append(global_values[arg])
                    except KeyError:
                        raise BiboRuntimeError(
                            undefined_function_message(arg, global_values),
                            *positions[ip - 1],
                        ) from None

                elif op == LOAD_INDEX:
                    index = pop()
                    target = pop()
                    append(index_value(target, index, *positions[ip - 1]))

                elif op == STORE_INDEX:
                    index = pop()
                    target = pop()
                    value = pop()
                    store_index(target, index, value, *positions[ip - 1])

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

                elif op == BUILD_SET:
                    line, col = positions[ip - 1]
                    new_set = BiboSet()
                    if arg:
                        items = stack[-arg:]
                        del stack[-arg:]
                        for item in items:
                            new_set.add(item, line, col)
                    append(new_set)

                elif op == LOAD_SLICE:
                    end_value = pop()
                    start_value = pop()
                    target = pop()
                    append(slice_value(target, start_value, end_value, *positions[ip - 1]))

                elif op == LOAD_SLICE3:
                    step_value = pop()
                    end_value = pop()
                    start_value = pop()
                    target = pop()
                    append(
                        slice_value(
                            target, start_value, end_value, *positions[ip - 1], step=step_value
                        )
                    )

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

                elif op == SETUP_TRY or op == SETUP_FINALLY:
                    try_handlers.append(
                        (
                            arg, ops, positions, consts, functions, local_names, local_values,
                            frame, parent_frame, total, stack_base, global_values, self._active_code,
                            len(call_stack), len(stack), op == SETUP_FINALLY,
                        )
                    )

                elif op == POP_TRY:
                    try_handlers.pop()

                elif op == RAISE_ERROR:
                    raise pop()

                elif op == RAISE_VALUE:
                    value = pop()
                    raise raised_error(value, *positions[ip - 1])

                elif op == ECHO:
                    value = pop()
                    if value is not None:
                        self.write(echo_value(value) + "\n")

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

                elif op == GET_ITER:
                    value = pop()
                    if isinstance(value, (list, str, dict, BiboSet, range)):
                        append(iter(value))
                    else:
                        raise BiboRuntimeError(
                            f"'for' can only loop over a list, a string or a map, but got {type_label(value)}.",
                            *positions[ip - 1],
                        )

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
                    append(self.load_module(arg, *positions[ip - 1], call_depth))

                elif op == IMPORT_FROM:
                    module_name, member_name = arg
                    line, col = positions[ip - 1]
                    loaded = self.load_module(module_name, line, col, call_depth)
                    append(loaded.get_member(member_name, line, col))

                elif op == HALT:
                    return pop() if stack else None
                else:
                    raise BiboRuntimeError(f"Unknown instruction: {op}", *positions[ip - 1])
            except BiboRuntimeError as error:
                if not try_handlers:
                    for saved in reversed(call_stack):
                        caller_code = saved[0]
                        saved_ip = saved[4]
                        call_line = caller_code.positions[saved_ip - 1][0]
                        caller_name = "main" if caller_code.name == "<module>" else caller_code.name
                        error.trace.append((caller_name, call_line, 0))
                    raise
                (
                    handler_ip, ops, positions, consts, functions, local_names, local_values,
                    frame, parent_frame, total, stack_base, global_values, self._active_code,
                    saved_call_depth, saved_stack_len, is_finally,
                ) = try_handlers.pop()
                if not error.trace:
                    # Calls made inside the protected block are unwound now;
                    # remember their call sites for the caught error value and
                    # for a re-raised error.
                    for saved_call in reversed(call_stack[saved_call_depth:]):
                        caller_code = saved_call[0]
                        call_line = caller_code.positions[saved_call[4] - 1][0]
                        caller_name = "main" if caller_code.name == "<module>" else caller_code.name
                        error.trace.append((caller_name, call_line, 0))
                del call_stack[saved_call_depth:]
                call_depth = base_call_depth + saved_call_depth
                if profiler is not None:
                    while len(profiler.stack) > call_depth:
                        profiler.on_return(perf_counter())
                if debugger is not None and len(debug_last) > saved_call_depth + 1:
                    del debug_last[saved_call_depth + 1:]
                del stack[saved_stack_len:]
                # A catch handler gets a string-compatible error value with
                # fields; a finally handler gets the original error object so
                # it can re-raise the error unchanged.
                append(error if is_finally else error.to_value())
                ip = handler_ip
            except BiboExit as stop:
                # exit() skips catch blocks but still runs finally blocks.
                finally_index = -1
                for index in range(len(try_handlers) - 1, -1, -1):
                    if try_handlers[index][-1]:
                        finally_index = index
                        break
                if finally_index < 0:
                    raise
                del try_handlers[finally_index + 1:]
                (
                    handler_ip, ops, positions, consts, functions, local_names, local_values,
                    frame, parent_frame, total, stack_base, global_values, self._active_code,
                    saved_call_depth, saved_stack_len, _is_finally,
                ) = try_handlers.pop()
                del call_stack[saved_call_depth:]
                call_depth = base_call_depth + saved_call_depth
                if profiler is not None:
                    while len(profiler.stack) > call_depth:
                        profiler.on_return(perf_counter())
                if debugger is not None and len(debug_last) > saved_call_depth + 1:
                    del debug_last[saved_call_depth + 1:]
                del stack[saved_stack_len:]
                append(stop)
                ip = handler_ip
        return None
