"""Abstract syntax tree (AST) nodes for Bibo.

The pipeline looks like this:

    source code --(Lexer)--> tokens --(Parser)--> AST
                --(Compiler)--> bytecode --(VM)--> result

For example, ``x = 1 + 2`` becomes an Assign node whose value is
BinOp("+", NumberLit(1), NumberLit(2)). The compiler turns this tree into
bytecode instructions; the virtual machine (vm.py) runs them.

The node classes are plain Python classes with slots, so importing them is
fast and creating nodes is cheap.
"""



def import_binding(module_name: str, alias: str | None) -> str:
    """The variable an import binds: the alias, or the last dotted name part."""
    if alias:
        return alias
    return module_name.rsplit(".", 1)[-1]


class Node:
    """Common base of all nodes.

    line/col: 1-based position in the source code. Kept so that error
    messages can say where something went wrong.
    """

    __slots__ = ("line", "col")

    def __init__(self, *, line: int = 1, col: int = 1) -> None:
        self.line = line
        self.col = col



class Program(Node):
    """An ordered list of statements to execute."""
    __slots__ = ('statements',)

    def __init__(self, statements, *, line: int = 1, col: int = 1) -> None:
        self.statements = statements
        self.line = line
        self.col = col


class NumberLit(Node):
    __slots__ = ('value',)

    def __init__(self, value, *, line: int = 1, col: int = 1) -> None:
        self.value = value
        self.line = line
        self.col = col


class StringLit(Node):
    __slots__ = ('value',)

    def __init__(self, value, *, line: int = 1, col: int = 1) -> None:
        self.value = value
        self.line = line
        self.col = col


class BoolLit(Node):
    __slots__ = ('value',)

    def __init__(self, value, *, line: int = 1, col: int = 1) -> None:
        self.value = value
        self.line = line
        self.col = col


class NullLit(Node):
    """The 'null' value."""
    __slots__ = ()

    def __init__(self, *, line: int = 1, col: int = 1) -> None:
        self.line = line
        self.col = col


class Var(Node):
    """Reading a variable: ``age``."""
    __slots__ = ('name',)

    def __init__(self, name, *, line: int = 1, col: int = 1) -> None:
        self.name = name
        self.line = line
        self.col = col


class BinOp(Node):
    """Binary operation: ``a + b``, ``x < 5``, ``true and false``."""
    __slots__ = ('op', 'left', 'right')

    def __init__(self, op, left, right, *, line: int = 1, col: int = 1) -> None:
        self.op = op
        self.left = left
        self.right = right
        self.line = line
        self.col = col


class UnaryOp(Node):
    """Unary operation: ``-x`` or ``not x``."""
    __slots__ = ('op', 'operand')

    def __init__(self, op, operand, *, line: int = 1, col: int = 1) -> None:
        self.op = op
        self.operand = operand
        self.line = line
        self.col = col


class Compare(Node):
    """Chained comparison: ``0 <= x < 10`` or ``a in b == c``.

        operands has one more item than ops: a < b < c is Compare([a, b, c], ["<", "<"]).
        Each operand is evaluated once, from left to right, and later operands are
        only evaluated while the comparisons so far are true.
        
    """
    __slots__ = ('operands', 'ops')

    def __init__(self, operands, ops, *, line: int = 1, col: int = 1) -> None:
        self.operands = operands
        self.ops = ops
        self.line = line
        self.col = col


class Call(Node):
    """Function call: ``print("Hello")`` or ``math.sqrt(16)``.

        callee is usually a Var (a plain name) or an Attribute (module.member),
        but any expression can be called, for example ``make_adder(5)(3)``.
        
    """
    __slots__ = ('callee', 'args')

    def __init__(self, callee, args, *, line: int = 1, col: int = 1) -> None:
        self.callee = callee
        self.args = args
        self.line = line
        self.col = col


class Attribute(Node):
    """Reading a member of a module: ``math.pi`` or ``text.trim``."""
    __slots__ = ('obj', 'name')

    def __init__(self, obj, name, *, line: int = 1, col: int = 1) -> None:
        self.obj = obj
        self.name = name
        self.line = line
        self.col = col


class ListLit(Node):
    """List literal: ``[1, 2, 3]``."""
    __slots__ = ('elements',)

    def __init__(self, elements, *, line: int = 1, col: int = 1) -> None:
        self.elements = elements
        self.line = line
        self.col = col


class Index(Node):
    """Indexing: ``items[0]``, ``matrix[1][2]`` or ``"hello"[1]``."""
    __slots__ = ('obj', 'index')

    def __init__(self, obj, index, *, line: int = 1, col: int = 1) -> None:
        self.obj = obj
        self.index = index
        self.line = line
        self.col = col


class Slice(Node):
    """Slicing: ``items[1:3]``, ``text[:2]``, ``items[2:]`` or ``items[::2]``.

        start, end and step are None when that part is left out.
        
    """
    __slots__ = ('obj', 'start', 'end', 'step')

    def __init__(self, obj, start, end, step=None, *, line: int = 1, col: int = 1) -> None:
        self.obj = obj
        self.start = start
        self.end = end
        self.step = step
        self.line = line
        self.col = col


class MapLit(Node):
    """Map literal: ``{"name": "Sam", "age": 18}``. Keys must be strings."""
    __slots__ = ('entries',)

    def __init__(self, entries, *, line: int = 1, col: int = 1) -> None:
        self.entries = entries
        self.line = line
        self.col = col


class SetLit(Node):
    """Set literal: ``{1, 2, 3}``. An empty ``{}`` stays a map; use ``set()`` for an empty set."""
    __slots__ = ('elements',)

    def __init__(self, elements, *, line: int = 1, col: int = 1) -> None:
        self.elements = elements
        self.line = line
        self.col = col


class Assign(Node):
    """Assign a value to a variable: ``age = 18``."""
    __slots__ = ('name', 'value')

    def __init__(self, name, value, *, line: int = 1, col: int = 1) -> None:
        self.name = name
        self.value = value
        self.line = line
        self.col = col


class IndexAssign(Node):
    """Assigning to a list or map element: ``items[0] = 5``. target is an Index node."""
    __slots__ = ('target', 'value')

    def __init__(self, target, value, *, line: int = 1, col: int = 1) -> None:
        self.target = target
        self.value = value
        self.line = line
        self.col = col


class AugAssign(Node):
    """Augmented assignment: ``total += 1`` or ``items[0] *= 2``."""
    __slots__ = ('target', 'op', 'value')

    def __init__(self, target, op, value, *, line: int = 1, col: int = 1) -> None:
        self.target = target
        self.op = op
        self.value = value
        self.line = line
        self.col = col


class UnpackAssign(Node):
    """Unpacking a list into variables: ``first, second = pair``."""
    __slots__ = ('names', 'value')

    def __init__(self, names, value, *, line: int = 1, col: int = 1) -> None:
        self.names = names
        self.value = value
        self.line = line
        self.col = col


class ExprStmt(Node):
    """An expression whose value is not used, usually a function call: ``print(1)``."""
    __slots__ = ('expr',)

    def __init__(self, expr, *, line: int = 1, col: int = 1) -> None:
        self.expr = expr
        self.line = line
        self.col = col


class If(Node):
    """``if condition { ... } else if ... { ... } else { ... }``

        An 'else if' chain is stored as a single If statement inside else_branch.
        
    """
    __slots__ = ('condition', 'then_branch', 'else_branch')

    def __init__(self, condition, then_branch, else_branch, *, line: int = 1, col: int = 1) -> None:
        self.condition = condition
        self.then_branch = then_branch
        self.else_branch = else_branch
        self.line = line
        self.col = col


class While(Node):
    """``while condition { ... }``"""
    __slots__ = ('condition', 'body')

    def __init__(self, condition, body, *, line: int = 1, col: int = 1) -> None:
        self.condition = condition
        self.body = body
        self.line = line
        self.col = col


class For(Node):
    """``for name in iterable { ... }`` where iterable is a list or a string."""
    __slots__ = ('name', 'iterable', 'body')

    def __init__(self, name, iterable, body, *, line: int = 1, col: int = 1) -> None:
        self.name = name
        self.iterable = iterable
        self.body = body
        self.line = line
        self.col = col


class FunctionDef(Node):
    """Function definition: ``fn add(a, b) { ... }``

        defaults holds one expression for each parameter that has a default.
        Defaults always belong to the last parameters, so len(defaults) tells how
        many trailing parameters are optional.
        
    """
    __slots__ = ('name', 'params', 'body', 'defaults')

    def __init__(self, name, params, body, defaults=None, *, line: int = 1, col: int = 1) -> None:
        self.name = name
        self.params = params
        self.body = body
        self.defaults = [] if defaults is None else defaults
        self.line = line
        self.col = col


class Try(Node):
    """``try { ... } catch err { ... } finally { ... }``.

        catch_name, catch_branch and finally_branch may be None: there is
        always a catch or a finally block, and finally can be used alone.
    """
    __slots__ = ('try_branch', 'catch_name', 'catch_branch', 'finally_branch')

    def __init__(self, try_branch, catch_name, catch_branch, finally_branch=None, *, line: int = 1, col: int = 1) -> None:
        self.try_branch = try_branch
        self.catch_name = catch_name
        self.catch_branch = catch_branch
        self.finally_branch = finally_branch
        self.line = line
        self.col = col


class Return(Node):
    """``return value`` or plain ``return`` (value is None, meaning null)."""
    __slots__ = ('value',)

    def __init__(self, value, *, line: int = 1, col: int = 1) -> None:
        self.value = value
        self.line = line
        self.col = col


class Raise(Node):
    """``raise value``: stop with a runtime error (string or caught error value)."""
    __slots__ = ('value',)

    def __init__(self, value, *, line: int = 1, col: int = 1) -> None:
        self.value = value
        self.line = line
        self.col = col


class Break(Node):
    """``break``: leave the innermost loop."""
    __slots__ = ()

    def __init__(self, *, line: int = 1, col: int = 1) -> None:
        self.line = line
        self.col = col


class Continue(Node):
    """``continue``: jump to the next iteration of the innermost loop."""
    __slots__ = ()

    def __init__(self, *, line: int = 1, col: int = 1) -> None:
        self.line = line
        self.col = col


class Import(Node):
    """``import math`` or ``import math as m``.

        names holds (module_name, alias_or_None) pairs.
        
    """
    __slots__ = ('names',)

    def __init__(self, names, *, line: int = 1, col: int = 1) -> None:
        self.names = names
        self.line = line
        self.col = col


class ImportFrom(Node):
    """``from math import sqrt, pi as circle_ratio``.

        names holds (member_name, alias_or_None) pairs.
        
    """
    __slots__ = ('module', 'names')

    def __init__(self, module, names, *, line: int = 1, col: int = 1) -> None:
        self.module = module
        self.names = names
        self.line = line
        self.col = col


# Shared by both compilers. The full scope analysis is only needed by tools.
def declarations(block):
    """Yield (name, defining statement) in VM slot order, without child scopes."""
    for stmt in block:
        if isinstance(stmt, (Assign, FunctionDef)):
            yield stmt.name, stmt
        elif isinstance(stmt, UnpackAssign):
            for name in stmt.names:
                yield name, stmt
        elif isinstance(stmt, AugAssign):
            if isinstance(stmt.target, Var):
                yield stmt.target.name, stmt
        elif isinstance(stmt, For):
            yield stmt.name, stmt
            yield from declarations(stmt.body)
        elif isinstance(stmt, While):
            yield from declarations(stmt.body)
        elif isinstance(stmt, If):
            yield from declarations(stmt.then_branch)
            if stmt.else_branch:
                yield from declarations(stmt.else_branch)
        elif isinstance(stmt, Try):
            # The catch slot precedes names from the protected block.
            if stmt.catch_name is not None:
                yield stmt.catch_name, stmt
            yield from declarations(stmt.try_branch)
            if stmt.catch_branch:
                yield from declarations(stmt.catch_branch)
            if stmt.finally_branch:
                yield from declarations(stmt.finally_branch)
        elif isinstance(stmt, Import):
            for module, alias in stmt.names:
                yield import_binding(module, alias), stmt
        elif isinstance(stmt, ImportFrom):
            for member, alias in stmt.names:
                yield alias or member, stmt


def scope_names(block):
    return list(dict.fromkeys(name for name, _ in declarations(block)))
