"""Bibo parser: turns a list of tokens into an AST.

Grammar summary (v0.4):

    program      := separator* statement* EOF
    separator    := NEWLINE | ";"
    statement    := if_stmt | while_stmt | for_stmt | fn_stmt | return_stmt
                  | break_stmt | continue_stmt | simple_stmt
    if_stmt      := ("if" | "elif") NEWLINE* expr block (elif_stmt | "else" (if_stmt | block))?
    while_stmt   := "while" expr block
    for_stmt     := "for" IDENT "in" expr block
    fn_stmt      := "fn" IDENT "(" params? ")" block
    params       := IDENT ("," IDENT)* ","?
    return_stmt  := "return" expr? stmt_end
    break_stmt   := "break" stmt_end
    continue_stmt := "continue" stmt_end
    block        := "{" separator* (statement separator*)* "}"
    simple_stmt  := expr "=" expr stmt_end        (target is a variable or index)
                  | expr stmt_end
    stmt_end     := NEWLINE | ";" | "}" (lookahead) | EOF
    expr         := or
    or           := and ("or" NEWLINE* and)*
    and          := not ("and" NEWLINE* not)*
    not          := "not" NEWLINE* not | comparison
    comparison   := term (OP NEWLINE* term)*
    term         := factor (("+" | "-") NEWLINE* factor)*
    factor       := unary (("*" | "/" | "%") NEWLINE* unary)*
    unary        := "-" NEWLINE* unary | postfix
    postfix      := primary ("[" expr "]")*
    primary      := NUMBER | STRING | "true" | "True" | "false" | "False"
                  | "null" | "None"
                  | IDENT | IDENT "(" arguments? ")" | "(" expr ")"
                  | list_literal
    list_literal := "[" (expr ("," expr)* ","?)? "]"
    arguments    := expr ("," expr)* ","?

Notes:
- 'elif' and 'else if' mean the same thing.
- True/False/None are accepted as aliases of true/false/null.
- Inside ( ) and [ ] the lexer drops newlines, so any expression there can
  span as many lines as you like. Outside brackets, a line may continue
  after any operator (including '='), and after 'and', 'or', 'not', 'else',
  'elif' and the opening keyword of an 'if'.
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
        # Used to reject 'return' outside functions and 'break'/'continue'
        # outside loops while parsing (so these are syntax errors).
        self.function_depth = 0
        self.loop_depth = 0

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
            if tok.value == "elif":
                raise BiboSyntaxError("Unexpected 'elif': there is no matching 'if'.", tok.line, tok.col)
            if tok.value == "while":
                return self.while_statement()
            if tok.value == "for":
                return self.for_statement()
            if tok.value == "fn":
                return self.fn_statement()
            if tok.value == "return":
                return self.return_statement()
            if tok.value == "break":
                return self.break_statement()
            if tok.value == "continue":
                return self.continue_statement()
            if tok.value == "else":
                raise BiboSyntaxError("Unexpected 'else': there is no matching 'if'.", tok.line, tok.col)
        if self.at_op("}"):
            raise BiboSyntaxError("Unexpected '}': there is no open block to close.", tok.line, tok.col)
        return self.simple_statement()

    def if_statement(self, keyword: str = "if") -> ast.If:
        # The current token is 'if' or 'elif'.
        if_tok = self.advance()
        self.skip_newlines()
        condition = self.expression()
        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", f"Expected '{{' after the '{keyword}' condition")
        then_branch = self.block(brace_tok)

        else_branch: list[ast.Node] | None = None
        self.skip_separators()
        if self.at_keyword("elif"):
            # "elif cond { ... }" is an if statement nested in the else branch.
            else_branch = [self.if_statement("elif")]
        elif self.at_keyword("else"):
            self.advance()
            self.skip_newlines()
            if self.at_keyword("if"):
                # "else if" works exactly like "elif".
                else_branch = [self.if_statement("if")]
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
        self.loop_depth += 1
        try:
            body = self.block(brace_tok)
        finally:
            self.loop_depth -= 1
        return ast.While(condition, body, line=while_tok.line, col=while_tok.col)

    def for_statement(self) -> ast.For:
        for_tok = self.advance()  # 'for'
        name_tok = self.current()
        if name_tok.type == TokenType.KEYWORD:
            raise BiboSyntaxError(
                f"'{name_tok.value}' is a keyword and cannot be used as a loop variable name.",
                name_tok.line,
                name_tok.col,
            )
        if name_tok.type != TokenType.IDENT:
            raise BiboSyntaxError(
                f"Expected a variable name after 'for', but found {describe_token(name_tok)}.",
                name_tok.line,
                name_tok.col,
            )
        self.advance()  # loop variable

        if not self.at_keyword("in"):
            tok = self.current()
            raise BiboSyntaxError(
                f"Expected 'in' after the loop variable, but found {describe_token(tok)}.",
                tok.line,
                tok.col,
            )
        self.advance()  # 'in'

        iterable = self.expression()
        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", "Expected '{' after the 'for' expression")
        self.loop_depth += 1
        try:
            body = self.block(brace_tok)
        finally:
            self.loop_depth -= 1
        return ast.For(str(name_tok.value), iterable, body, line=for_tok.line, col=for_tok.col)

    def fn_statement(self) -> ast.FunctionDef:
        fn_tok = self.advance()  # 'fn'
        name_tok = self.current()
        if name_tok.type == TokenType.KEYWORD:
            raise BiboSyntaxError(
                f"'{name_tok.value}' is a keyword and cannot be used as a function name.",
                name_tok.line,
                name_tok.col,
            )
        if name_tok.type != TokenType.IDENT:
            raise BiboSyntaxError(
                f"Expected a function name after 'fn', but found {describe_token(name_tok)}.",
                name_tok.line,
                name_tok.col,
            )
        self.advance()  # the function name

        self.expect_op("(", f"Expected '(' after the function name '{name_tok.value}'")
        params: list[str] = []
        if not self.at_op(")"):
            while True:
                param = self.current()
                if param.type == TokenType.KEYWORD:
                    raise BiboSyntaxError(
                        f"'{param.value}' is a keyword and cannot be used as a parameter name.",
                        param.line,
                        param.col,
                    )
                if param.type != TokenType.IDENT:
                    raise BiboSyntaxError(
                        f"Expected a parameter name, but found {describe_token(param)}.",
                        param.line,
                        param.col,
                    )
                if param.value in params:
                    raise BiboSyntaxError(
                        f"Duplicate parameter name '{param.value}' in function '{name_tok.value}'.",
                        param.line,
                        param.col,
                    )
                params.append(str(param.value))
                self.advance()
                if self.at_op(","):
                    self.advance()
                    if self.at_op(")"):
                        break  # trailing comma is fine
                    continue
                break
        if not self.at_op(")"):
            raise BiboSyntaxError(
                f"Expected ')' to close the parameter list of '{name_tok.value}'.",
                name_tok.line,
                name_tok.col,
            )
        self.advance()  # ')'

        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", f"Expected '{{' to start the body of '{name_tok.value}'")

        # Inside a function 'return' is allowed; 'break' and 'continue' are
        # only allowed in loops that belong to this function.
        saved_function_depth = self.function_depth
        saved_loop_depth = self.loop_depth
        self.function_depth += 1
        self.loop_depth = 0
        try:
            body = self.block(brace_tok)
        finally:
            self.function_depth = saved_function_depth
            self.loop_depth = saved_loop_depth

        return ast.FunctionDef(str(name_tok.value), params, body, line=fn_tok.line, col=fn_tok.col)

    def return_statement(self) -> ast.Return:
        tok = self.advance()  # 'return'
        if self.function_depth == 0:
            raise BiboSyntaxError("'return' can only be used inside a function.", tok.line, tok.col)
        if self.current().type in (TokenType.NEWLINE, TokenType.EOF) or self.at_op(";") or self.at_op("}"):
            self.end_of_statement()
            return ast.Return(None, line=tok.line, col=tok.col)
        value = self.expression()
        self.end_of_statement()
        return ast.Return(value, line=tok.line, col=tok.col)

    def break_statement(self) -> ast.Break:
        tok = self.advance()  # 'break'
        if self.loop_depth == 0:
            raise BiboSyntaxError("'break' can only be used inside a loop.", tok.line, tok.col)
        self.end_of_statement()
        return ast.Break(line=tok.line, col=tok.col)

    def continue_statement(self) -> ast.Continue:
        tok = self.advance()  # 'continue'
        if self.loop_depth == 0:
            raise BiboSyntaxError("'continue' can only be used inside a loop.", tok.line, tok.col)
        self.end_of_statement()
        return ast.Continue(line=tok.line, col=tok.col)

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
        expr = self.expression()
        if self.at_op("="):
            eq_tok = self.advance()  # '='
            if isinstance(expr, ast.Var):
                self.skip_newlines()
                value = self.expression()
                self.end_of_statement()
                return ast.Assign(expr.name, value, line=expr.line, col=expr.col)
            if isinstance(expr, ast.Index):
                self.skip_newlines()
                value = self.expression()
                self.end_of_statement()
                return ast.IndexAssign(expr, value, line=expr.line, col=expr.col)
            raise BiboSyntaxError(
                "You can only assign to a variable or a list element.",
                eq_tok.line,
                eq_tok.col,
            )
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
            raise BiboSyntaxError(
                "Chained assignment is not supported. Assign one variable at a time.",
                tok.line,
                tok.col,
            )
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
            self.skip_newlines()
            right = self.and_expr()
            expr = ast.BinOp("or", expr, right, line=op.line, col=op.col)
        return expr

    def and_expr(self) -> ast.Node:
        expr = self.not_expr()
        while self.at_keyword("and"):
            op = self.advance()
            self.skip_newlines()
            right = self.not_expr()
            expr = ast.BinOp("and", expr, right, line=op.line, col=op.col)
        return expr

    def not_expr(self) -> ast.Node:
        if self.at_keyword("not"):
            op = self.advance()
            self.skip_newlines()
            operand = self.not_expr()
            return ast.UnaryOp("not", operand, line=op.line, col=op.col)
        return self.comparison()

    def comparison(self) -> ast.Node:
        expr = self.term()
        while self.current().type == TokenType.OP and self.current().value in COMPARISON_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.term()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def term(self) -> ast.Node:
        expr = self.factor()
        while self.current().type == TokenType.OP and self.current().value in ADDITIVE_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.factor()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def factor(self) -> ast.Node:
        expr = self.unary()
        while self.current().type == TokenType.OP and self.current().value in MULTIPLICATIVE_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.unary()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def unary(self) -> ast.Node:
        tok = self.current()
        if tok.type == TokenType.OP and tok.value == "-":
            self.advance()
            self.skip_newlines()
            operand = self.unary()
            return ast.UnaryOp("-", operand, line=tok.line, col=tok.col)
        return self.postfix()

    def postfix(self) -> ast.Node:
        expr = self.primary()
        while self.at_op("["):
            bracket_tok = self.advance()  # '['
            self.skip_newlines()
            index = self.expression()
            self.skip_newlines()
            if not self.at_op("]"):
                raise BiboSyntaxError(
                    "Expected ']' to close this index expression.",
                    bracket_tok.line,
                    bracket_tok.col,
                )
            self.advance()  # ']'
            expr = ast.Index(expr, index, line=bracket_tok.line, col=bracket_tok.col)
        return expr

    def primary(self) -> ast.Node:
        tok = self.current()
        if tok.type == TokenType.NUMBER:
            self.advance()
            return ast.NumberLit(tok.value, line=tok.line, col=tok.col)
        if tok.type == TokenType.STRING:
            self.advance()
            return ast.StringLit(str(tok.value), line=tok.line, col=tok.col)
        if tok.type == TokenType.KEYWORD:
            if tok.value in ("true", "True", "false", "False"):
                self.advance()
                return ast.BoolLit(tok.value in ("true", "True"), line=tok.line, col=tok.col)
            if tok.value in ("null", "None"):
                self.advance()
                return ast.NullLit(line=tok.line, col=tok.col)
        if tok.type == TokenType.IDENT:
            self.advance()
            if self.at_op("("):
                return self.finish_call(tok)
            return ast.Var(str(tok.value), line=tok.line, col=tok.col)
        if self.at_op("("):
            open_tok = self.advance()
            self.skip_newlines()
            expr = self.expression()
            self.skip_newlines()
            if not self.at_op(")"):
                raise BiboSyntaxError(
                    "Expected ')' to close this parenthesized expression.",
                    open_tok.line,
                    open_tok.col,
                )
            self.advance()
            return expr
        if self.at_op("["):
            return self.list_literal()
        raise BiboSyntaxError(
            f"Expected an expression, but found {describe_token(tok)}.",
            tok.line,
            tok.col,
        )

    def list_literal(self) -> ast.ListLit:
        open_tok = self.advance()  # '['
        elements: list[ast.Node] = []
        self.skip_newlines()
        if not self.at_op("]"):
            while True:
                elements.append(self.expression())
                self.skip_newlines()
                if self.at_op(","):
                    self.advance()
                    self.skip_newlines()
                    if self.at_op("]"):
                        break  # trailing comma is fine
                    continue
                break
        if not self.at_op("]"):
            tok = self.current()
            if tok.type == TokenType.EOF:
                raise BiboSyntaxError("Expected ']' to close this list.", open_tok.line, open_tok.col)
            raise BiboSyntaxError(
                f"Expected ',' or ']' in the list, but found {describe_token(tok)}.",
                tok.line,
                tok.col,
            )
        self.advance()  # ']'
        return ast.ListLit(elements, line=open_tok.line, col=open_tok.col)

    def finish_call(self, name_tok: Token) -> ast.Call:
        self.advance()  # '('
        args: list[ast.Node] = []
        self.skip_newlines()
        if not self.at_op(")"):
            while True:
                args.append(self.expression())
                self.skip_newlines()
                if self.at_op(","):
                    self.advance()
                    self.skip_newlines()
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
