"""Abstract syntax tree (AST) nodes for Bibo.

The pipeline looks like this:

    source code --(Lexer)--> tokens --(Parser)--> AST
                --(Compiler)--> bytecode --(VM)--> result

For example, ``x = 1 + 2`` becomes an Assign node whose value is
BinOp("+", NumberLit(1), NumberLit(2)). The compiler turns this tree into
bytecode instructions; the virtual machine (vm.py) runs them.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Node:
    """Common base of all nodes.

    line/col: 1-based position in the source code. Kept so that error
    messages can say where something went wrong.
    """

    line: int = field(default=1, kw_only=True)
    col: int = field(default=1, kw_only=True)


@dataclass
class Program(Node):
    """An ordered list of statements to execute."""

    statements: list[Node]


# --- Values (expressions) ----------------------------------------------------

@dataclass
class NumberLit(Node):
    value: int | float


@dataclass
class StringLit(Node):
    value: str


@dataclass
class BoolLit(Node):
    value: bool


@dataclass
class NullLit(Node):
    """The 'null' value."""


@dataclass
class Var(Node):
    """Reading a variable: ``age``."""

    name: str


@dataclass
class BinOp(Node):
    """Binary operation: ``a + b``, ``x < 5``, ``true and false``."""

    op: str
    left: Node
    right: Node


@dataclass
class UnaryOp(Node):
    """Unary operation: ``-x`` or ``not x``."""

    op: str
    operand: Node


@dataclass
class Compare(Node):
    """Chained comparison: ``0 <= x < 10`` or ``a in b == c``.

    operands has one more item than ops: a < b < c is Compare([a, b, c], ["<", "<"]).
    Each operand is evaluated once, from left to right, and later operands are
    only evaluated while the comparisons so far are true.
    """

    operands: list[Node]
    ops: list[str]


@dataclass
class Call(Node):
    """Function call: ``print("Hello")`` or ``math.sqrt(16)``.

    callee is usually a Var (a plain name) or an Attribute (module.member),
    but any expression can be called, for example ``make_adder(5)(3)``.
    """

    callee: Node
    args: list[Node]


@dataclass
class Attribute(Node):
    """Reading a member of a module: ``math.pi`` or ``text.trim``."""

    obj: Node
    name: str


@dataclass
class ListLit(Node):
    """List literal: ``[1, 2, 3]``."""

    elements: list[Node]


@dataclass
class Index(Node):
    """Indexing: ``items[0]``, ``matrix[1][2]`` or ``"hello"[1]``."""

    obj: Node
    index: Node


@dataclass
class Slice(Node):
    """Slicing: ``items[1:3]``, ``text[:2]`` or ``items[2:]``.

    start and end are None when that side is left out.
    """

    obj: Node
    start: Node | None
    end: Node | None


@dataclass
class MapLit(Node):
    """Map literal: ``{"name": "Sam", "age": 18}``. Keys must be strings."""

    entries: list[tuple[Node, Node]]


# --- Statements (things that get executed) -----------------------------------

@dataclass
class Assign(Node):
    """Assign a value to a variable: ``age = 18``."""

    name: str
    value: Node


@dataclass
class IndexAssign(Node):
    """Assigning to a list or map element: ``items[0] = 5``. target is an Index node."""

    target: Index
    value: Node


@dataclass
class AugAssign(Node):
    """Augmented assignment: ``total += 1`` or ``items[0] *= 2``."""

    target: Node
    op: str
    value: Node


@dataclass
class UnpackAssign(Node):
    """Unpacking a list into variables: ``first, second = pair``."""

    names: list[str]
    value: Node


@dataclass
class ExprStmt(Node):
    """An expression whose value is not used, usually a function call: ``print(1)``."""

    expr: Node


@dataclass
class If(Node):
    """``if condition { ... } else if ... { ... } else { ... }``

    An 'else if' chain is stored as a single If statement inside else_branch.
    """

    condition: Node
    then_branch: list[Node]
    else_branch: list[Node] | None


@dataclass
class While(Node):
    """``while condition { ... }``"""

    condition: Node
    body: list[Node]


@dataclass
class For(Node):
    """``for name in iterable { ... }`` where iterable is a list or a string."""

    name: str
    iterable: Node
    body: list[Node]


@dataclass
class FunctionDef(Node):
    """Function definition: ``fn add(a, b) { ... }``

    defaults holds one expression for each parameter that has a default.
    Defaults always belong to the last parameters, so len(defaults) tells how
    many trailing parameters are optional.
    """

    name: str
    params: list[str]
    body: list[Node]
    defaults: list[Node] = field(default_factory=list)


@dataclass
class Try(Node):
    """``try { ... } catch err { ... }``. Errors in try_branch are caught."""

    try_branch: list[Node]
    catch_name: str
    catch_branch: list[Node]


@dataclass
class Return(Node):
    """``return value`` or plain ``return`` (value is None, meaning null)."""

    value: Node | None


@dataclass
class Break(Node):
    """``break``: leave the innermost loop."""


@dataclass
class Continue(Node):
    """``continue``: jump to the next iteration of the innermost loop."""


@dataclass
class Import(Node):
    """``import math`` or ``import math as m``.

    names holds (module_name, alias_or_None) pairs.
    """

    names: list[tuple[str, str | None]]


@dataclass
class ImportFrom(Node):
    """``from math import sqrt, pi as circle_ratio``.

    names holds (member_name, alias_or_None) pairs.
    """

    module: str
    names: list[tuple[str, str | None]]
