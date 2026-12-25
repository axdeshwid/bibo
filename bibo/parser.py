"""Bibo parser: turns a list of tokens into an AST.

Grammar summary (v0.1):

    program      := separator* statement* EOF
    separator    := NEWLINE | ";"
    statement    := if_stmt | while_stmt | simple_stmt
    if_stmt      := "if" expr block ("else" "if" if_stmt | "else" block)?
    while_stmt   := "while" expr block
    block        := "{" separator* (statement separator*)* "}"
    simple_stmt  := IDENT "=" expr stmt_end
                  | expr stmt_end
    stmt_end     := NEWLINE | ";" | "}" (lookahead) | EOF
    expr         := or
    or           := and ("or" and)*
    and          := not ("and" not)*
    not          := "not" not | comparison
    comparison   := term (("==" | "!=" | "<" | "<=" | ">" | ">=") term)*
    term         := factor (("+" | "-") factor)*
    factor       := unary (("*" | "/" | "%") unary)*
    unary        := "-" unary | primary
    primary      := NUMBER | STRING | "true" | "false" | "null"
                  | IDENT | IDENT "(" arguments? ")" | "(" expr ")"
    arguments    := expr ("," expr)* ","?
"""

from __future__ import annotations

from . import ast_nodes as ast
from .errors import BiboSyntaxError
from .tokens import Token, TokenType

COMPARISON_OPS = ("==", "!=", "<", "<=", ">", ">=")
ADDITIVE_OPS = ("+", "-")
MULTIPLICATIVE_OPS = ("*", "/", "%")

ASSIGNMENT_HINT = "Single '=' is for assignment. Use '==' to compare values."


def describe_token(tok: Token) -> str:
    """Describe a token in a readable way for error messages."""
    if tok.type == TokenType.NEWLINE:
        return "end of line"
    if tok.type == TokenType.EOF:
        return "end of file"
    if tok.type == TokenType.NUMBER:
        return f"number ({tok.value})"
    if tok.type == TokenType.STRING:
        return "string"
    return f"'{tok.value}'"


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # --- token stream helpers -------------------------------------------------
    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Token:
        index = min(self.pos + offset, len(self.tokens) - 1)
        return self.tokens[index]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def at_end(self) -> bool:
        return self.current().type == TokenType.EOF

    def at_keyword(self, word: str) -> bool:
        tok = self.current()
        return tok.type == TokenType.KEYWORD and tok.value == word

    def at_op(self, symbol: str) -> bool:
        tok = self.current()
        return tok.type == TokenType.OP and tok.value == symbol

    def skip_separators(self) -> None:
        """Skip newlines and semicolons (empty statements)."""
        while self.current().type == TokenType.NEWLINE or self.at_op(";"):
            self.advance()

    def skip_newlines(self) -> None:
        while self.current().type == TokenType.NEWLINE:
            self.advance()

    def expect_op(self, symbol: str, message: str) -> Token:
        if self.at_op(symbol):
            return self.advance()
        tok = self.current()
        if tok.type == TokenType.OP and tok.value == "=":
            raise BiboSyntaxError(ASSIGNMENT_HINT, tok.line, tok.col)
        raise BiboSyntaxError(f"{message}, but found {describe_token(tok)}.", tok.line, tok.col)

    # --- program and statements -----------------------------------------------
    def parse(self) -> ast.Program:
        statements: list[ast.Node] = []
        while True:
            self.skip_separators()
            if self.at_end():
                break
            statements.append(self.statement())
        return ast.Program(statements, line=1, col=1)

    def statement(self) -> ast.Node:
        tok = self.current()
        nxt = self.peek()
        # Catch attempts like "if = 5" early.
        if tok.type == TokenType.KEYWORD and nxt.type == TokenType.OP and nxt.value == "=":
            raise BiboSyntaxError(
                f"'{tok.value}' is a keyword and cannot be used as a variable name.",
                tok.line,
                tok.col,
            )
        if tok.type == TokenType.KEYWORD:
            if tok.value == "if":
                return self.if_statement()
            if tok.value == "while":
                return self.while_statement()
            if tok.value == "else":
                raise BiboSyntaxError("Unexpected 'else': there is no matching 'if'.", tok.line, tok.col)
        if self.at_op("}"):
            raise BiboSyntaxError("Unexpected '}': there is no open block to close.", tok.line, tok.col)
        return self.simple_statement()

    def if_statement(self) -> ast.If:
        if_tok = self.advance()  # 'if'
        condition = self.expression()
        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", "Expected '{' after the 'if' condition")
        then_branch = self.block(brace_tok)

        else_branch: list[ast.Node] | None = None
        self.skip_separators()
        if self.at_keyword("else"):
            self.advance()
            self.skip_newlines()
            if self.at_keyword("if"):
                # "else if" is simply an if statement nested in the else branch.
                else_branch = [self.if_statement()]
            else:
                else_brace = self.current()
                self.expect_op("{", "Expected '{' or 'if' after 'else'")
                else_branch = self.block(else_brace)

        return ast.If(condition, then_branch, else_branch, line=if_tok.line, col=if_tok.col)

    def while_statement(self) -> ast.While:
        while_tok = self.advance()  # 'while'
        condition = self.expression()
        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", "Expected '{' after the 'while' condition")
        body = self.block(brace_tok)
        return ast.While(condition, body, line=while_tok.line, col=while_tok.col)

    def block(self, brace_tok: Token) -> list[ast.Node]:
        """Parse statements after the opening '{' up to and including its '}'."""
        statements: list[ast.Node] = []
        while True:
            self.skip_separators()
            tok = self.current()
            if tok.type == TokenType.EOF:
                raise BiboSyntaxError(
                    "This block was never closed: expected '}'.",
                    brace_tok.line,
                    brace_tok.col,
                )
            if self.at_op("}"):
                self.advance()
                return statements
            statements.append(self.statement())

    def simple_statement(self) -> ast.Node:
        tok = self.current()
        nxt = self.peek()
        if tok.type == TokenType.IDENT and nxt.type == TokenType.OP and nxt.value == "=":
            name_tok = self.advance()
            self.advance()  # '='
            value = self.expression()
            self.end_of_statement()
            return ast.Assign(str(name_tok.value), value, line=name_tok.line, col=name_tok.col)
        expr = self.expression()
        self.end_of_statement()
        return ast.ExprStmt(expr, line=expr.line, col=expr.col)

    def end_of_statement(self) -> None:
        tok = self.current()
        if tok.type == TokenType.NEWLINE or self.at_op(";"):
            self.advance()
            return
        if self.at_op("}") or tok.type == TokenType.EOF:
            return
        if tok.type == TokenType.OP and tok.value == "=":
            raise BiboSyntaxError(ASSIGNMENT_HINT, tok.line, tok.col)
        raise BiboSyntaxError(
            f"Expected end of statement (newline or ';'), but found {describe_token(tok)}.",
            tok.line,
            tok.col,
        )

    # --- expressions (precedence: lowest first) --------------------------------
    def expression(self) -> ast.Node:
        return self.or_expr()

    def or_expr(self) -> ast.Node:
        expr = self.and_expr()
        while self.at_keyword("or"):
            op = self.advance()
            right = self.and_expr()
            expr = ast.BinOp("or", expr, right, line=op.line, col=op.col)
        return expr

    def and_expr(self) -> ast.Node:
        expr = self.not_expr()
        while self.at_keyword("and"):
            op = self.advance()
            right = self.not_expr()
            expr = ast.BinOp("and", expr, right, line=op.line, col=op.col)
        return expr

    def not_expr(self) -> ast.Node:
        if self.at_keyword("not"):
            op = self.advance()
            operand = self.not_expr()
            return ast.UnaryOp("not", operand, line=op.line, col=op.col)
        return self.comparison()

    def comparison(self) -> ast.Node:
        expr = self.term()
        while self.current().type == TokenType.OP and self.current().value in COMPARISON_OPS:
            op = self.advance()
            right = self.term()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def term(self) -> ast.Node:
        expr = self.factor()
        while self.current().type == TokenType.OP and self.current().value in ADDITIVE_OPS:
            op = self.advance()
            right = self.factor()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def factor(self) -> ast.Node:
        expr = self.unary()
        while self.current().type == TokenType.OP and self.current().value in MULTIPLICATIVE_OPS:
            op = self.advance()
            right = self.unary()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def unary(self) -> ast.Node:
        tok = self.current()
        if tok.type == TokenType.OP and tok.value == "-":
            self.advance()
            operand = self.unary()
            return ast.UnaryOp("-", operand, line=tok.line, col=tok.col)
        return self.primary()

    def primary(self) -> ast.Node:
        tok = self.current()
        if tok.type == TokenType.NUMBER:
            self.advance()
            return ast.NumberLit(tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.STRING:
            self.advance()
            return ast.StringLit(str(tok.value), line=tok.line, col=tok.col)
        if tok.type == TokenType.KEYWORD:
            if tok.value in ("true", "false"):
                self.advance()
                return ast.BoolLit(tok.value == "true", line=tok.line, col=tok.col)
            if tok.value == "null":
                self.advance()
                return ast.NullLit(line=tok.line, col=tok.col)
        if tok.type == TokenType.IDENT:
            self.advance()
            if self.at_op("("):
                return self.finish_call(tok)
            return ast.Var(str(tok.value), line=tok.line, col=tok.col)
        if self.at_op("("):
            open_tok = self.advance()
            expr = self.expression()
            if not self.at_op(")"):
                raise BiboSyntaxError(
                    "Expected ')' to close this parenthesized expression.",
                    open_tok.line,
                    open_tok.col,
                )
            self.advance()
            return expr
        raise BiboSyntaxError(
            f"Expected an expression, but found {describe_token(tok)}.",
            tok.line,
            tok.col,
        )

    def finish_call(self, name_tok: Token) -> ast.Call:
        self.advance()  # '('
        args: list[ast.Node] = []
        if not self.at_op(")"):
            while True:
                args.append(self.expression())
                if self.at_op(","):
                    self.advance()
                    if self.at_op(")"):
                        break  # trailing comma is fine
                    continue
                break
        if not self.at_op(")"):
            raise BiboSyntaxError(
                f"Expected ')' to close the call to '{name_tok.value}'.",
                name_tok.line,
                name_tok.col,
            )
        self.advance()
        return ast.Call(str(name_tok.value), args, line=name_tok.line, col=name_tok.col)
