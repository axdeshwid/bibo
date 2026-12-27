"""Static checks for Bibo source code (``bibo lint``).

The linter works on the parsed AST and reports safe, high-signal warnings:
unused imports, unused local variables, code after return/break/continue/raise,
local names that shadow built-ins, and duplicate literal keys in map literals.
"""

from __future__ import annotations

import json

from . import ast_nodes as ast
from .lexer import Lexer
from .parser import Parser
from .runtime import BUILTINS

PUBLIC_BUILTINS = {name for name in BUILTINS if not name.startswith("_")}


class Diagnostic:
    __slots__ = ("line", "col", "code", "severity", "message", "file")

    def __init__(self, line: int, col: int, code: str, message: str, severity: str = "warning", file: str = ""):
        self.line = line
        self.col = col
        self.code = code
        self.severity = severity
        self.message = message
        self.file = file

    def as_dict(self) -> dict:
        return {
            "file": self.file,
            "line": self.line,
            "col": self.col,
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
        }

    def format(self) -> str:
        prefix = f"{self.file}:" if self.file else ""
        return f"{prefix}{self.line}:{self.col}: {self.severity} {self.code}: {self.message}"


def _children(value):
    if isinstance(value, ast.Node):
        for slot in value.__slots__:
            child = getattr(value, slot, None)
            if isinstance(child, (ast.Node, list, tuple)):
                yield child
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield item


def _walk_expressions(node, visit):
    """Visit every expression node reachable from an AST node or list."""
    if node is None:
        return
    if isinstance(node, list):
        for item in node:
            _walk_expressions(item, visit)
        return
    if not isinstance(node, (ast.Node, tuple)):
        return
    if isinstance(node, tuple):
        for item in node:
            _walk_expressions(item, visit)
        return
    visit(node)
    if isinstance(node, ast.FunctionDef):
        _walk_expressions(node.defaults, visit)
        _walk_expressions(node.body, visit)
        return
    for child in _children(node):
        _walk_expressions(child, visit)


def _collect_reads(statements) -> set[str]:
    reads: set[str] = set()

    def visit(node):
        if isinstance(node, ast.Var):
            reads.add(node.name)

    _walk_expressions(statements, visit)
    return reads


def _collect_imports(statements) -> list[tuple[str, ast.Node]]:
    imports: list[tuple[str, ast.Node]] = []

    def visit(node):
        if isinstance(node, ast.Import):
            for module_name, alias in node.names:
                imports.append((ast.import_binding(module_name, alias), node))
        elif isinstance(node, ast.ImportFrom):
            for member_name, alias in node.names:
                imports.append((alias or member_name, node))

    _walk_expressions(statements, visit)
    return imports


def _terminal_keyword(stmt) -> str | None:
    if isinstance(stmt, ast.Return):
        return "return"
    if isinstance(stmt, ast.Break):
        return "break"
    if isinstance(stmt, ast.Continue):
        return "continue"
    if isinstance(stmt, ast.Raise):
        return "raise"
    return None


def _block_checks(block: list[ast.Node], diagnostics: list[Diagnostic]) -> None:
    terminal: str | None = None
    for stmt in block:
        if terminal is not None:
            diagnostics.append(
                Diagnostic(
                    stmt.line,
                    stmt.col,
                    "W003",
                    f"Unreachable code after '{terminal}'.",
                )
            )
            terminal = None
        keyword = _terminal_keyword(stmt)
        if keyword is not None:
            terminal = keyword
        if isinstance(stmt, ast.If):
            _block_checks(stmt.then_branch, diagnostics)
            if stmt.else_branch is not None:
                _block_checks(stmt.else_branch, diagnostics)
        elif isinstance(stmt, (ast.While, ast.For)):
            _block_checks(stmt.body, diagnostics)
        elif isinstance(stmt, ast.FunctionDef):
            _block_checks(stmt.body, diagnostics)
        elif isinstance(stmt, ast.Try):
            _block_checks(stmt.try_branch, diagnostics)
            if stmt.catch_branch is not None:
                _block_checks(stmt.catch_branch, diagnostics)
            if stmt.finally_branch is not None:
                _block_checks(stmt.finally_branch, diagnostics)


def _duplicate_map_keys(statements, diagnostics: list[Diagnostic]) -> None:
    def visit(node):
        if isinstance(node, ast.MapLit):
            seen: set[str] = set()
            for key, _value in node.entries:
                if isinstance(key, ast.StringLit):
                    if key.value in seen:
                        diagnostics.append(
                            Diagnostic(key.line, key.col, "W005", f"Duplicate map key '{key.value}'.")
                        )
                    seen.add(key.value)

    _walk_expressions(statements, visit)


def _local_assignments(block) -> list[tuple[str, ast.Node]]:
    """Assignments made directly in a function scope (not inside nested functions)."""
    found: list[tuple[str, ast.Node]] = []
    for stmt in block:
        if isinstance(stmt, ast.Assign):
            found.append((stmt.name, stmt))
        elif isinstance(stmt, ast.UnpackAssign):
            for name in stmt.names:
                found.append((name, stmt))
        elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Var):
            found.append((stmt.target.name, stmt))
        elif isinstance(stmt, ast.For):
            found.append((stmt.name, stmt))
            found.extend(_local_assignments(stmt.body))
        elif isinstance(stmt, ast.If):
            found.extend(_local_assignments(stmt.then_branch))
            if stmt.else_branch is not None:
                found.extend(_local_assignments(stmt.else_branch))
        elif isinstance(stmt, ast.While):
            found.extend(_local_assignments(stmt.body))
        elif isinstance(stmt, ast.Try):
            found.extend(_local_assignments(stmt.try_branch))
            if stmt.catch_branch is not None:
                found.extend(_local_assignments(stmt.catch_branch))
            if stmt.finally_branch is not None:
                found.extend(_local_assignments(stmt.finally_branch))
    return found


def _function_checks(statements, diagnostics: list[Diagnostic]) -> None:
    # Collect every function definition, including nested ones.
    functions: list[ast.FunctionDef] = []

    def find(node):
        if isinstance(node, ast.FunctionDef):
            functions.append(node)

    _walk_expressions(statements, find)
    for func in functions:
        reads = _collect_reads(func.body)
        assigned = _local_assignments(func.body)
        first_assignment: dict[str, ast.Node] = {}
        for name, node in assigned:
            first_assignment.setdefault(name, node)
        for name, node in first_assignment.items():
            if name.startswith("_") or name in reads:
                continue
            diagnostics.append(
                Diagnostic(node.line, node.col, "W002", f"Local variable '{name}' is assigned but never used.")
            )
        # Parameters and locals shadowing built-ins are almost always mistakes.
        checked_shadow: set[str] = set()
        for param in func.params:
            if param in PUBLIC_BUILTINS and param not in checked_shadow:
                checked_shadow.add(param)
                diagnostics.append(
                    Diagnostic(func.line, func.col, "W004", f"Parameter '{param}' shadows the built-in '{param}'.")
                )
        for name, node in first_assignment.items():
            if name in PUBLIC_BUILTINS and name not in checked_shadow:
                checked_shadow.add(name)
                diagnostics.append(
                    Diagnostic(node.line, node.col, "W004", f"Local variable '{name}' shadows the built-in '{name}'.")
                )


def lint_source(source: str, file: str = "") -> list[Diagnostic]:
    """Parse source and return lint diagnostics (raises BiboSyntaxError on bad syntax)."""
    program = Parser(Lexer(source).tokenize()).parse()
    diagnostics: list[Diagnostic] = []
    all_reads = _collect_reads(program.statements)
    seen_imports: set[str] = set()
    for binding, node in _collect_imports(program.statements):
        if binding.startswith("_"):
            continue
        if binding in all_reads:
            continue
        key = f"{binding}:{node.line}:{node.col}"
        if key in seen_imports:
            continue
        seen_imports.add(key)
        diagnostics.append(
            Diagnostic(node.line, node.col, "W001", f"Import '{binding}' is never used.")
        )
    _function_checks(program.statements, diagnostics)
    _block_checks(program.statements, diagnostics)
    _duplicate_map_keys(program.statements, diagnostics)
    diagnostics.sort(key=lambda item: (item.line, item.col, item.code))
    for diagnostic in diagnostics:
        diagnostic.file = file
    return diagnostics


def lint_to_json(diagnostics: list[Diagnostic]) -> str:
    return json.dumps([item.as_dict() for item in diagnostics], indent=2, ensure_ascii=False) + "\n"
