"""Bytecode definitions for Bibo's virtual machine.

The compiler (compiler.py) turns an AST into Code objects. A Code object holds
a flat list of (opcode, argument) instructions and a parallel list of source
positions. The VM (vm.py) executes the instructions with an operand stack.
"""

from __future__ import annotations

# --- Opcodes ---------------------------------------------------------------
LOAD_CONST = 1
LOAD_LOCAL = 2
STORE_LOCAL = 3
LOAD_FREE = 4
LOAD_GLOBAL = 5
LOAD_GLOBAL_CALL = 6
STORE_GLOBAL = 7
POP_TOP = 8
ECHO = 9

ADD = 10
SUB = 11
MUL = 12
DIV = 13
MOD = 14
EQ = 15
NE = 16
LT = 17
LE = 18
GT = 19
GE = 20
NEG = 21
NOT = 22

BUILD_LIST = 23
LOAD_INDEX = 24
STORE_INDEX = 25
GET_ITER = 26
FOR_ITER = 27

JUMP = 28
POP_JUMP_IF_FALSE = 29
JUMP_IF_FALSE = 30  # peek: if the value is falsy, jump and keep the value ('and')
JUMP_IF_TRUE = 31   # peek: if the value is truthy, jump and keep the value ('or')

MAKE_FUNCTION = 32
CALL = 33
RETURN = 34
HALT = 35

# Fused "superinstructions" created by the compiler's peephole pass.
# They do the work of two to four simple instructions at once, which makes
# loops and arithmetic noticeably faster. The argument is always
# (binary_opcode, ...) where binary_opcode is one of ADD, SUB, MUL, EQ, NE,
# LT, LE, GT, GE.
LOCAL_CONST_BINOP = 36     # push local[slot] OP const[k]
GLOBAL_CONST_BINOP = 37    # push global[name] OP const[k]
LOCAL_LOCAL_BINOP = 38     # push local[a] OP local[b]
GLOBAL_GLOBAL_BINOP = 39   # push global[a] OP global[b]
LOCAL_CONST_UPDATE = 40    # local[slot] = local[slot] OP const[k]
GLOBAL_CONST_UPDATE = 41   # global[name] = global[name] OP const[k]
LOCAL_LOCAL_UPDATE = 42    # local[target] = local[target] OP local[other]
GLOBAL_GLOBAL_UPDATE = 43  # global[target] = global[target] OP global[other]

# Fused call to a global function: the callee lookup, the argument loading and
# the call happen in one instruction. The argument is (name, kind, data):
#   kind 0: no arguments                    data = None
#   kind 1: one constant argument           data = const index
#   kind 2: one local variable argument     data = local slot
#   kind 3: one 'local OP constant' argument data = (opcode, slot, const index)
#   kind 4: one global variable argument    data = global name
CALL_GLOBAL = 44

# Modules (v0.5)
LOAD_ATTR = 45    # pop an object (a module), push its member: arg = member name
IMPORT = 46       # load a module and push it: arg = module name
IMPORT_FROM = 47  # load a module member and push it: arg = (module name, member name)

# Language features added in v0.6
POW = 48          # a ** b
IN = 49           # a in b
NOT_IN = 50       # a not in b
BUILD_MAP = 51    # pop 2*arg values (key, value pairs) and push a map
LOAD_SLICE = 52   # pop end, start, obj and push obj[start:end]
DUP_TWO = 53      # duplicate the top two stack values: a b -> a b a b
ROT3 = 54         # rotate the top three values: a b c -> c a b
UNPACK = 55       # pop a list of arg items and push them so stores get item 0 first
SETUP_TRY = 56    # push an error handler at arg (an instruction index)
POP_TRY = 57      # remove the innermost error handler
GET_RANGE_ITER = 58  # pop 1-3 range arguments and push a lazy iterator over the range

# Hot-path fusions added by the peephole optimizer.
LOCAL_CONST_CMP_JUMP = 59   # if not (local[slot] OP const[k]): ip = target
GLOBAL_CONST_CMP_JUMP = 60  # if not (global[name] OP const[k]): ip = target
LOCAL_LOCAL_CMP_JUMP = 61   # if not (local[a] OP local[b]): ip = target
GLOBAL_GLOBAL_CMP_JUMP = 62 # if not (global[a] OP global[b]): ip = target
RETURN_LOCAL = 63           # return local[slot]
RETURN_CONST = 64           # return const[k]

# v0.11: bitwise operators, sets and slice steps
BIT_AND = 65                # a & b (whole numbers or sets)
BIT_OR = 66                 # a | b
BIT_XOR = 67                # a ^ b
LSHIFT = 68                 # a << b
RSHIFT = 69                 # a >> b
INVERT = 70                 # ~a
BUILD_SET = 71              # pop arg values and push a set (duplicates collapse, order kept)
LOAD_SLICE3 = 72            # pop end, start, step, obj and push obj[start:end:step]
SETUP_FINALLY = 73          # push a finally handler at arg; errors keep the original error object
RAISE_ERROR = 74            # re-raise the error object on top of the stack
RAISE_VALUE = 75            # raise a string or error value on top of the stack

# Performance fusions (v2.10): closure list indexing and constant-left binops.
# LOAD_FREE_INDEX: push free[slot][const[k]], arg = (hops, slot, name, k, free_pos)
LOAD_FREE_INDEX = 76
# STORE_FREE_INDEX: pop value and store free[slot][const[k]] = value,
# arg = (hops, slot, name, k, free_pos)
STORE_FREE_INDEX = 77
# CONST_GLOBAL_BINOP: push const[k] OP global[name],
# arg = (binary_opcode, const_index, global_name, lookup_pos)
CONST_GLOBAL_BINOP = 78

# (destination, exit_ip). On exhaustion pop only the iterator.
FOR_LOCAL = 79
FOR_GLOBAL = 80


class Code:
    """Compiled instructions for a module or a function."""

    __slots__ = (
        "name", "params", "local_names", "nlocals", "ops", "positions", "consts",
        "functions", "entry", "guard", "operand_positions", "is_global", "needs_frame", "filename", "source",
    )

    def __init__(
        self,
        name,
        params,
        local_names,
        nlocals,
        ops=None,
        positions=None,
        consts=None,
        functions=None,
        is_global=False,
        needs_frame=False,
        filename=None,
        source=None,
        operand_positions=None,
    ) -> None:
        self.entry = None
        self.guard = None
        self.operand_positions = {} if operand_positions is None else operand_positions
        self.name = name
        self.params = params
        self.local_names = local_names
        self.nlocals = nlocals
        self.ops = [] if ops is None else ops
        self.positions = [] if positions is None else positions
        self.consts = [] if consts is None else consts
        self.functions = [] if functions is None else functions
        self.is_global = is_global
        self.needs_frame = needs_frame
        self.filename = filename
        self.source = source
