"""Shared declaration order and lexical resolution for the Bibo AST.

The engines need only the binding stream. Tools can additionally request
reads, first writes, source locations and closure depths without executing code.
"""

from __future__ import annotations

from . import ast_nodes as ast


def declarations(block):
    """Yield (name, defining statement) in VM slot order, without child scopes."""
    for stmt in block:
        if isinstance(stmt, (ast.Assign, ast.FunctionDef)):
            yield stmt.name, stmt
        elif isinstance(stmt, ast.UnpackAssign):
            for name in stmt.names:
                yield name, stmt
        elif isinstance(stmt, ast.AugAssign):
            if isinstance(stmt.target, ast.Var):
                yield stmt.target.name, stmt
        elif isinstance(stmt, ast.For):
            yield stmt.name, stmt
            yield from declarations(stmt.body)
        elif isinstance(stmt, ast.While):
            yield from declarations(stmt.body)
        elif isinstance(stmt, ast.If):
            yield from declarations(stmt.then_branch)
            if stmt.else_branch:
                yield from declarations(stmt.else_branch)
        elif isinstance(stmt, ast.Try):
            # The catch slot precedes names from the protected block.
            if stmt.catch_name is not None:
                yield stmt.catch_name, stmt
            yield from declarations(stmt.try_branch)
            if stmt.catch_branch:
                yield from declarations(stmt.catch_branch)
            if stmt.finally_branch:
                yield from declarations(stmt.finally_branch)
        elif isinstance(stmt, ast.Import):
            for module, alias in stmt.names:
                yield ast.import_binding(module, alias), stmt
        elif isinstance(stmt, ast.ImportFrom):
            for member, alias in stmt.names:
                yield alias or member, stmt


def scope_names(block):
    return list(dict.fromkeys(name for name, _ in declarations(block)))


class Scope:
    """Binding sites use AST statement coordinates. Read spans are half-open."""

    __slots__ = ("function", "params", "bindings", "locals", "reads", "writes",
                 "captures", "globals", "used", "children")

    def __init__(self, block, function=None):
        self.function = function
        self.params = tuple(function.params) if function else ()
        self.bindings = list(declarations(block))
        self.locals = dict.fromkeys(self.params)
        self.writes = {}
        for name, stmt in self.bindings:
            self.locals.setdefault(name)
            self.writes.setdefault(name, stmt)
        self.reads = {}
        self.captures = {}
        self.globals = set()
        self.used = set()
        self.children = []

    def first_read_span(self, name):
        node = self.reads.get(name)
        if node is None:
            return None
        return (node.line, node.col, node.col + len(name))

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


def analyze(statements):
    """Resolve static scopes before visiting reads, even in dead branches."""
    root = Scope(statements)

    def visit(node, scope, ancestors):
        if isinstance(node, ast.Var):
            name = node.name
            scope.reads.setdefault(name, node)
            if name in scope.locals:
                scope.used.add(name)
                return
            for depth, parent in enumerate(reversed(ancestors), 1):
                if parent is root:
                    break
                if name in parent.locals:
                    scope.captures[name] = depth
                    parent.used.add(name)
                    return
            scope.globals.add(name)
            root.used.add(name)
        elif isinstance(node, ast.FunctionDef):
            # Defaults are evaluated in the enclosing scope.
            visit(node.defaults, scope, ancestors)
            child = Scope(node.body, node)
            scope.children.append(child)
            visit(node.body, child, (*ancestors, scope))
        elif isinstance(node, (list, tuple)):
            for item in node:
                visit(item, scope, ancestors)
        elif isinstance(node, ast.Node):
            for slot in node.__slots__:
                child = getattr(node, slot)
                if isinstance(child, (ast.Node, list, tuple)):
                    visit(child, scope, ancestors)

    visit(statements, root, ())
    return root
