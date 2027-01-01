"""Bibo parser: turns a list of tokens into an AST.

Selected grammar rules (see docs/grammar.md for the operator precedence table):

    program      := separator* statement* EOF
    separator    := NEWLINE | ";"
    statement    := if_stmt | while_stmt | for_stmt | fn_stmt | try_stmt
                  | return_stmt | break_stmt | continue_stmt
                  | import_stmt | from_stmt | simple_stmt
    if_stmt      := ("if" | "elif") NEWLINE* expr block (elif_stmt | "else" (if_stmt | block))?
    while_stmt   := "while" expr block
    for_stmt     := "for" IDENT "in" expr block
    try_stmt     := "try" block "catch" IDENT block
    fn_stmt      := "fn" IDENT "(" params? ")" block
    params       := IDENT ("=" expr)? ("," IDENT ("=" expr)?)* ","?
    return_stmt  := "return" expr? stmt_end
    break_stmt   := "break" stmt_end
    continue_stmt := "continue" stmt_end
    import_stmt  := "import" import_item ("," import_item)* stmt_end
    import_item  := IDENT ("as" IDENT)?
    from_stmt    := "from" IDENT "import" import_item ("," import_item)* stmt_end
    block        := "{" separator* (statement separator*)* "}"
    simple_stmt  := expr "=" expr stmt_end           (target is a variable or index)
                  | expr AUG_OP expr stmt_end       (see AUGMENTED_OPS)
                  | IDENT ("," IDENT)+ "=" expr stmt_end   (unpacking)
                  | expr stmt_end
    stmt_end     := NEWLINE | ";" | "}" (lookahead) | EOF
    expr         := or
    or           := and ("or" NEWLINE* and)*
    and          := not ("and" NEWLINE* not)*
    not          := "not" NEWLINE* not | comparison
    comparison   := term ((OP | "in" | "not in") NEWLINE* term)*
    term         := factor (("+" | "-") NEWLINE* factor)*
    factor       := unary (("*" | "/" | "%") NEWLINE* unary)*
    unary        := "-" NEWLINE* unary | power
    power        := postfix ("**" NEWLINE* unary)?
    postfix      := primary ( "[" (expr | expr? ":" expr?) "]" | "." IDENT | "(" arguments? ")" )*
    primary      := NUMBER | STRING | f-string | "true" | "True" | "false" | "False"
                  | "null" | "None"
                  | IDENT | "(" expr ")" | list_literal | map_literal
    list_literal := "[" (expr ("," expr)* ","?)? "]"
    map_literal  := "{" (expr ":" expr ("," expr ":" expr)* ","?)? "}"
    arguments    := expr ("," expr)* ","?

Notes:
- 'elif' and 'else if' mean the same thing.
- True/False/None are accepted as aliases of true/false/null.
- 'import name', 'import name as alias' and 'from name import a, b as c'
  load a .bibo module. 'name.member' reads a module member.
- Inside ( ) and [ ] the lexer drops newlines, so any expression there can
  span as many lines as you like. Map literals skip newlines inside { } in the
  parser. Outside brackets, a line may continue after any operator (including
  '=', augmented assignments, '**' and 'in'), and after 'and', 'or', 'not',
  'else', 'elif' and the opening keyword of an 'if'.
- f-strings are turned into ordinary string concatenations by the lexer.
"""

from . import ast_nodes as ast
from .errors import BiboSyntaxError
from .tokens import Token, TokenType

COMPARISON_OPS = ("==", "!=", "<", "<=", ">", ">=")
BIT_OR_OPS = ("|",)
BIT_XOR_OPS = ("^",)
BIT_AND_OPS = ("&",)
SHIFT_OPS = ("<<", ">>")
ADDITIVE_OPS = ("+", "-")
MULTIPLICATIVE_OPS = ("*", "/", "%")
AUGMENTED_OPS = ("+=", "-=", "*=", "/=", "%=", "**=", "&=", "|=", "^=", "<<=", ">>=")

ASSIGNMENT_HINT = "Single '=' is for assignment. Use '==' to compare values."
BAD_TARGET = "You can only assign to a variable, a list element or a map entry."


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


def describe_callee(node: ast.Node) -> str:
    """Name of a called thing for error messages: 'print' or 'math.sqrt'."""
    if isinstance(node, ast.Var):
        return f"'{node.name}'"
    if isinstance(node, ast.Attribute):
        if isinstance(node.obj, ast.Var):
            return f"'{node.obj.name}.{node.name}'"
        return f"'{node.name}'"
    return ""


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
        # 'raise' is a soft keyword: old code may still use it as a variable or
        # function name. As a statement it starts with raise followed by a
        # value, while raise(...) stays an ordinary call to the built-in.
        if tok.type == TokenType.IDENT and tok.value == "raise" and not (
            nxt.type == TokenType.OP and nxt.value in ("=", *AUGMENTED_OPS, "(", ".", "[", ",", ":")
        ):
            return self.raise_statement()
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
            if tok.value == "import":
                return self.import_statement()
            if tok.value == "from":
                return self.from_statement()
            if tok.value == "try":
                return self.try_statement()
            if tok.value == "catch":
                raise BiboSyntaxError("Unexpected 'catch': there is no matching 'try'.", tok.line, tok.col)
            if tok.value == "finally":
                raise BiboSyntaxError("Unexpected 'finally': there is no matching 'try'.", tok.line, tok.col)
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

    def try_statement(self) -> ast.Try:
        try_tok = self.advance()  # 'try'
        self.skip_newlines()
        brace_tok = self.current()
        self.expect_op("{", "Expected '{' after 'try'")
        try_branch = self.block(brace_tok)
        self.skip_separators()
        catch_name: str | None = None
        catch_branch: list[ast.Node] | None = None
        if self.at_keyword("catch"):
            self.advance()  # 'catch'
            self.skip_newlines()
            name_tok = self.current()
            if name_tok.type == TokenType.KEYWORD:
                raise BiboSyntaxError(
                    f"'{name_tok.value}' is a keyword and cannot be used as an error variable name.",
                    name_tok.line,
                    name_tok.col,
                )
            if name_tok.type != TokenType.IDENT:
                raise BiboSyntaxError(
                    f"Expected a variable name after 'catch', but found {describe_token(name_tok)}.",
                    name_tok.line,
                    name_tok.col,
                )
            self.advance()  # catch variable
            self.skip_newlines()
            catch_brace = self.current()
            self.expect_op("{", "Expected '{' after the 'catch' variable")
            catch_name = str(name_tok.value)
            catch_branch = self.block(catch_brace)
            self.skip_separators()
        finally_branch: list[ast.Node] | None = None
        if self.at_keyword("finally"):
            self.advance()  # 'finally'
            self.skip_newlines()
            finally_brace = self.current()
            self.expect_op("{", "Expected '{' after 'finally'")
            finally_branch = self.block(finally_brace)
        if catch_branch is None and finally_branch is None:
            tok = self.current()
            raise BiboSyntaxError(
                f"Expected 'catch' after the 'try' block, but found {describe_token(tok)}.",
                tok.line,
                tok.col,
            )
        return ast.Try(
            try_branch, catch_name, catch_branch, finally_branch, line=try_tok.line, col=try_tok.col
        )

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
        defaults: list[ast.Node] = []
        seen_default = False
        if not self.at_op(")"):
            while True:
                par = self.current()
                if par.type == TokenType.KEYWORD:
                    raise BiboSyntaxError(
                        f"'{par.value}' is a keyword and cannot be used as a parameter name.",
                        par.line,
                        par.col,
                    )
                if par.type != TokenType.IDENT:
                    raise BiboSyntaxError(
                        f"Expected a parameter name, but found {describe_token(par)}.",
                        par.line,
                        par.col,
                    )
                if par.value in params:
                    raise BiboSyntaxError(
                        f"Duplicate parameter name '{par.value}' in function '{name_tok.value}'.",
                        par.line,
                        par.col,
                    )
                params.append(str(par.value))
                self.advance()
                if self.at_op("="):
                    self.advance()
                    self.skip_newlines()
                    defaults.append(self.expression())
                    seen_default = True
                elif seen_default:
                    raise BiboSyntaxError(
                        f"Parameter '{par.value}' without a default cannot come after a parameter with a default.",
                        par.line,
                        par.col,
                    )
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

        return ast.FunctionDef(
            str(name_tok.value), params, body, defaults=defaults, line=fn_tok.line, col=fn_tok.col
        )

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

    def raise_statement(self) -> ast.Raise:
        tok = self.advance()  # 'raise'
        if self.current().type in (TokenType.NEWLINE, TokenType.EOF) or self.at_op(";") or self.at_op("}"):
            raise BiboSyntaxError("Expected a value after 'raise'.", tok.line, tok.col)
        value = self.expression()
        self.end_of_statement()
        return ast.Raise(value, line=tok.line, col=tok.col)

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

    # --- imports ---------------------------------------------------------------
    def import_name(self, kind: str) -> tuple[str, str | None]:
        """Read 'name' or 'name as alias'. kind is 'module' or 'member'."""
        name_tok = self.current()
        if name_tok.type == TokenType.KEYWORD:
            raise BiboSyntaxError(
                f"'{name_tok.value}' is a keyword and cannot be used as a {kind} name.",
                name_tok.line,
                name_tok.col,
            )
        if name_tok.type != TokenType.IDENT:
            raise BiboSyntaxError(
                f"Expected a {kind} name, but found {describe_token(name_tok)}.",
                name_tok.line,
                name_tok.col,
            )
        self.advance()
        module_name = str(name_tok.value)
        if kind == "module":
            while self.at_op("."):
                self.advance()  # '.'
                part = self.current()
                if part.type == TokenType.KEYWORD:
                    raise BiboSyntaxError(
                        f"'{part.value}' is a keyword and cannot be used as a module name.",
                        part.line,
                        part.col,
                    )
                if part.type != TokenType.IDENT:
                    raise BiboSyntaxError(
                        f"Expected a module name after '.', but found {describe_token(part)}.",
                        part.line,
                        part.col,
                    )
                self.advance()
                module_name += "." + str(part.value)
        alias: str | None = None
        if self.at_keyword("as"):
            self.advance()
            alias_tok = self.current()
            if alias_tok.type == TokenType.KEYWORD:
                raise BiboSyntaxError(
                    f"'{alias_tok.value}' is a keyword and cannot be used as an alias name.",
                    alias_tok.line,
                    alias_tok.col,
                )
            if alias_tok.type != TokenType.IDENT:
                raise BiboSyntaxError(
                    f"Expected a name after 'as', but found {describe_token(alias_tok)}.",
                    alias_tok.line,
                    alias_tok.col,
                )
            self.advance()
            alias = str(alias_tok.value)
        return module_name, alias

    def import_statement(self) -> ast.Import:
        tok = self.advance()  # 'import'
        names = [self.import_name("module")]
        while self.at_op(","):
            self.advance()
            names.append(self.import_name("module"))
        self.end_of_statement()
        return ast.Import(names, line=tok.line, col=tok.col)

    def from_statement(self) -> ast.ImportFrom:
        tok = self.advance()  # 'from'
        module_tok = self.current()
        if module_tok.type == TokenType.KEYWORD:
            raise BiboSyntaxError(
                f"'{module_tok.value}' is a keyword and cannot be used as a module name.",
                module_tok.line,
                module_tok.col,
            )
        if module_tok.type != TokenType.IDENT:
            raise BiboSyntaxError(
                f"Expected a module name after 'from', but found {describe_token(module_tok)}.",
                module_tok.line,
                module_tok.col,
            )
        self.advance()
        module_name = str(module_tok.value)
        while self.at_op("."):
            self.advance()  # '.'
            part = self.current()
            if part.type == TokenType.KEYWORD:
                raise BiboSyntaxError(
                    f"'{part.value}' is a keyword and cannot be used as a module name.",
                    part.line,
                    part.col,
                )
            if part.type != TokenType.IDENT:
                raise BiboSyntaxError(
                    f"Expected a module name after '.', but found {describe_token(part)}.",
                    part.line,
                    part.col,
                )
            self.advance()
            module_name += "." + str(part.value)
        if not self.at_keyword("import"):
            current = self.current()
            raise BiboSyntaxError(
                f"Expected 'import' after 'from {module_name}', but found {describe_token(current)}.",
                current.line,
                current.col,
            )
        self.advance()  # 'import'
        if self.at_op("*"):
            star = self.current()
            raise BiboSyntaxError(
                "'from module import *' is not supported. List the names you want, "
                "for example: from math import sqrt, pi",
                star.line,
                star.col,
            )
        names = [self.import_name("member")]
        while self.at_op(","):
            self.advance()
            names.append(self.import_name("member"))
        self.end_of_statement()
        return ast.ImportFrom(module_name, names, line=tok.line, col=tok.col)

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
        if self.at_op(",") and isinstance(expr, ast.Var):
            # Unpacking assignment: first, second = pair
            names = [expr.name]
            while self.at_op(","):
                self.advance()
                self.skip_newlines()
                name_tok = self.current()
                if name_tok.type == TokenType.KEYWORD:
                    raise BiboSyntaxError(
                        f"'{name_tok.value}' is a keyword and cannot be used as a variable name.",
                        name_tok.line,
                        name_tok.col,
                    )
                if name_tok.type != TokenType.IDENT:
                    raise BiboSyntaxError(
                        f"Expected a variable name after ',', but found {describe_token(name_tok)}.",
                        name_tok.line,
                        name_tok.col,
                    )
                if name_tok.value in names:
                    raise BiboSyntaxError(
                        f"Duplicate variable name '{name_tok.value}' in unpacking assignment.",
                        name_tok.line,
                        name_tok.col,
                    )
                names.append(str(name_tok.value))
                self.advance()
                if not self.at_op(",") and not self.at_op("="):
                    tok = self.current()
                    raise BiboSyntaxError(
                        f"Expected ',' or '=' after the variable name, but found {describe_token(tok)}.",
                        tok.line,
                        tok.col,
                    )
            if not self.at_op("="):
                tok = self.current()
                raise BiboSyntaxError(
                    f"Expected '=' after the variable names, but found {describe_token(tok)}.",
                    tok.line,
                    tok.col,
                )
            self.advance()  # '='
            self.skip_newlines()
            value = self.expression()
            self.end_of_statement()
            return ast.UnpackAssign(names, value, line=expr.line, col=expr.col)
        if self.current().type == TokenType.OP and self.current().value in AUGMENTED_OPS:
            op_tok = self.advance()
            if not isinstance(expr, (ast.Var, ast.Index)):
                raise BiboSyntaxError(BAD_TARGET, op_tok.line, op_tok.col)
            self.skip_newlines()
            value = self.expression()
            self.end_of_statement()
            return ast.AugAssign(expr, str(op_tok.value), value, line=expr.line, col=expr.col)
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
            raise BiboSyntaxError(BAD_TARGET, eq_tok.line, eq_tok.col)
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
        first = self.bit_or()
        operands = [first]
        ops: list[str] = []
        op_pos: Token | None = None
        while True:
            tok = self.current()
            if tok.type == TokenType.OP and tok.value in COMPARISON_OPS:
                op = self.advance()
                self.skip_newlines()
                ops.append(str(op.value))
            elif self.at_keyword("in"):
                op = self.advance()
                self.skip_newlines()
                ops.append("in")
            elif (
                self.at_keyword("not")
                and self.peek().type == TokenType.KEYWORD
                and self.peek().value == "in"
            ):
                op = self.advance()
                self.advance()  # 'in'
                self.skip_newlines()
                ops.append("not in")
            else:
                break
            if op_pos is None:
                op_pos = op
            operands.append(self.bit_or())
        if not ops:
            return first
        assert op_pos is not None
        if len(ops) == 1:
            return ast.BinOp(ops[0], operands[0], operands[1], line=op_pos.line, col=op_pos.col)
        return ast.Compare(operands, ops, line=op_pos.line, col=op_pos.col)

    def bit_or(self) -> ast.Node:
        expr = self.bit_xor()
        while self.current().type == TokenType.OP and self.current().value in BIT_OR_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.bit_xor()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def bit_xor(self) -> ast.Node:
        expr = self.bit_and()
        while self.current().type == TokenType.OP and self.current().value in BIT_XOR_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.bit_and()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def bit_and(self) -> ast.Node:
        expr = self.shift()
        while self.current().type == TokenType.OP and self.current().value in BIT_AND_OPS:
            op = self.advance()
            self.skip_newlines()
            right = self.shift()
            expr = ast.BinOp(str(op.value), expr, right, line=op.line, col=op.col)
        return expr

    def shift(self) -> ast.Node:
        expr = self.term()
        while self.current().type == TokenType.OP and self.current().value in SHIFT_OPS:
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
        if tok.type == TokenType.OP and tok.value in ("-", "~"):
            self.advance()
            self.skip_newlines()
            operand = self.unary()
            return ast.UnaryOp(str(tok.value), operand, line=tok.line, col=tok.col)
        return self.power()

    def power(self) -> ast.Node:
        expr = self.postfix()
        if self.at_op("**"):
            op = self.advance()
            self.skip_newlines()
            exponent = self.unary()  # right-associative, and allows 2 ** -1
            return ast.BinOp("**", expr, exponent, line=op.line, col=op.col)
        return expr

    def postfix(self) -> ast.Node:
        expr = self.primary()
        while True:
            if self.at_op("["):
                expr = self.finish_index(expr)
            elif self.at_op("."):
                self.advance()  # '.'
                name_tok = self.current()
                if name_tok.type == TokenType.KEYWORD:
                    raise BiboSyntaxError(
                        f"'{name_tok.value}' is a keyword and cannot be used as a member name.",
                        name_tok.line,
                        name_tok.col,
                    )
                if name_tok.type != TokenType.IDENT:
                    raise BiboSyntaxError(
                        f"Expected a member name after '.', but found {describe_token(name_tok)}.",
                        name_tok.line,
                        name_tok.col,
                    )
                self.advance()
                expr = ast.Attribute(expr, str(name_tok.value), line=name_tok.line, col=name_tok.col)
            elif self.at_op("("):
                expr = self.finish_call(expr)
            else:
                break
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
        if self.at_op("{"):
            return self.brace_literal()
        raise BiboSyntaxError(
            f"Expected an expression, but found {describe_token(tok)}.",
            tok.line,
            tok.col,
        )

    def finish_index(self, obj: ast.Node) -> ast.Node:
        """Parse '[index]' or '[start:end]' after an expression."""
        bracket_tok = self.advance()  # '['
        self.skip_newlines()
        start: ast.Node | None = None
        if not self.at_op(":"):
            start = self.expression()
            self.skip_newlines()
            if not self.at_op(":"):
                if not self.at_op("]"):
                    raise BiboSyntaxError(
                        "Expected ']' to close this index expression.",
                        bracket_tok.line,
                        bracket_tok.col,
                    )
                self.advance()  # ']'
                return ast.Index(obj, start, line=bracket_tok.line, col=bracket_tok.col)
        # From here on it is a slice: obj[start:end] or obj[start:end:step]
        self.advance()  # first ':'
        self.skip_newlines()
        end: ast.Node | None = None
        if not self.at_op("]") and not self.at_op(":"):
            end = self.expression()
            self.skip_newlines()
        step: ast.Node | None = None
        if self.at_op(":"):
            self.advance()  # second ':'
            self.skip_newlines()
            if not self.at_op("]"):
                step = self.expression()
                self.skip_newlines()
        if not self.at_op("]"):
            raise BiboSyntaxError(
                "Expected ']' to close this slice expression.",
                bracket_tok.line,
                bracket_tok.col,
            )
        self.advance()  # ']'
        return ast.Slice(obj, start, end, step, line=bracket_tok.line, col=bracket_tok.col)

    def brace_literal(self) -> ast.Node:
        """Parse a map literal or a set literal.

        ``{}`` stays a map (for backward compatibility) and ``{"a": 1}`` is a
        map; ``{1, 2}`` and ``{1}`` are sets. A comma after the first value
        makes a set, a colon makes a map.
        """
        open_tok = self.advance()  # '{'
        self.skip_newlines()
        if self.at_op("}"):
            self.advance()
            return ast.MapLit([], line=open_tok.line, col=open_tok.col)
        first = self.expression()
        self.skip_newlines()
        if not self.at_op(":"):
            if not self.at_op(",") and not self.at_op("}") and isinstance(first, ast.StringLit):
                # Keep the helpful map hint for things like {"a" 1}.
                tok = self.current()
                raise BiboSyntaxError(
                    f"Expected ':' after the key in a map literal, but found {describe_token(tok)}.",
                    tok.line,
                    tok.col,
                )
            elements = [first]
            while self.at_op(","):
                self.advance()
                self.skip_newlines()
                if self.at_op("}"):
                    break  # trailing comma is fine
                elements.append(self.expression())
                self.skip_newlines()
            if not self.at_op("}"):
                tok = self.current()
                if tok.type == TokenType.EOF:
                    raise BiboSyntaxError("Expected '}' to close this set.", open_tok.line, open_tok.col)
                raise BiboSyntaxError(
                    f"Expected ',' or '}}' in the set, but found {describe_token(tok)}.",
                    tok.line,
                    tok.col,
                )
            self.advance()  # '}'
            return ast.SetLit(elements, line=open_tok.line, col=open_tok.col)
        entries: list[tuple[ast.Node, ast.Node]] = []
        key = first
        while True:
            if not self.at_op(":"):
                tok = self.current()
                raise BiboSyntaxError(
                    f"Expected ':' after the key in a map literal, but found {describe_token(tok)}.",
                    tok.line,
                    tok.col,
                )
            self.advance()  # ':'
            self.skip_newlines()
            value = self.expression()
            self.skip_newlines()
            entries.append((key, value))
            if not self.at_op(","):
                break
            self.advance()
            self.skip_newlines()
            if self.at_op("}"):
                break  # trailing comma is fine
            key = self.expression()
            self.skip_newlines()
        if not self.at_op("}"):
            tok = self.current()
            if tok.type == TokenType.EOF:
                raise BiboSyntaxError("Expected '}' to close this map.", open_tok.line, open_tok.col)
            raise BiboSyntaxError(
                f"Expected ',' or '}}' in the map, but found {describe_token(tok)}.",
                tok.line,
                tok.col,
            )
        self.advance()  # '}'
        return ast.MapLit(entries, line=open_tok.line, col=open_tok.col)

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

    def finish_call(self, callee: ast.Node) -> ast.Call:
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
            label = describe_callee(callee)
            message = (
                f"Expected ')' to close the call to {label}."
                if label
                else "Expected ')' to close this call."
            )
            raise BiboSyntaxError(message, callee.line, callee.col)
        self.advance()
        return ast.Call(callee, args, line=callee.line, col=callee.col)
