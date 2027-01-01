"""Bibo lexer: turns source text into a list of tokens.

Example:
    age = 18

becomes:
    IDENT("age")  OP("=")  NUMBER(18)  NEWLINE  EOF
"""

from .errors import BiboSyntaxError


class TokenType:
    """The kind of a token.

    A tiny class with singleton members instead of enum.Enum keeps the
    interpreter's startup path light; the members are compared by identity
    and have .name and .value like an enum member.
    """

    __slots__ = ("name", "value")

    def __init__(self, name: str) -> None:
        self.name = name
        self.value = name

    def __repr__(self) -> str:
        return f"<TokenType.{self.name}: {self.value!r}>"


TokenType.NUMBER = TokenType("NUMBER")
TokenType.STRING = TokenType("STRING")
TokenType.IDENT = TokenType("IDENT")
TokenType.KEYWORD = TokenType("KEYWORD")
TokenType.OP = TokenType("OP")
TokenType.NEWLINE = TokenType("NEWLINE")
TokenType.EOF = TokenType("EOF")


class Token:
    """A single piece of source code.

    value: int/float for NUMBER, str for STRING/IDENT/KEYWORD/OP, None for
           NEWLINE and EOF.
    line/col: 1-based position in the source; used in error messages.
    """

    __slots__ = ("type", "value", "line", "col")

    def __init__(self, type: TokenType, value: object, line: int, col: int) -> None:
        self.type = type
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"


KEYWORDS = {
    "if",
    "elif",
    "else",
    "while",
    "fn",
    "return",
    "break",
    "continue",
    "for",
    "in",
    "import",
    "from",
    "as",
    "try",
    "catch",
    "finally",
    "true",
    "false",
    "null",
    # Python-style spellings accepted as aliases.
    "True",
    "False",
    "None",
    "and",
    "or",
    "not",
}

SINGLE_CHAR_OPS = set("+-*/%=<>(),{}[];.:&|^~")
THREE_CHAR_OPS = ("<<=", ">>=", "**=")
TWO_CHAR_OPS = ("==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "%=", "**", "&=", "|=", "^=", "<<", ">>")
ESCAPE_SEQUENCES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}


class Lexer:
    def __init__(self, source: str, line: int = 1, col: int = 1, bracket_depth: int = 0) -> None:
        self.source = source
        self.pos = 0
        self.line = line
        self.col = col
        # Inside ( ) and [ ] a newline is just a space. Only newlines outside
        # brackets end a statement. The parser handles newlines inside map
        # literals, so '{' is not counted here (it also opens blocks).
        self.bracket_depth = bracket_depth

    def tokenize(self) -> list[Token]:
        """Scan the whole source and return the list of tokens."""
        tokens: list[Token] = []
        source = self.source
        size = len(source)
        while self.pos < size:
            ch = source[self.pos]

            if ch in " \t\r":
                end = self.pos + 1
                while end < size and source[end] in " \t\r":
                    end += 1
                self.col += end - self.pos
                self.pos = end
            elif ch == "\n":
                if self.bracket_depth == 0:
                    tokens.append(Token(TokenType.NEWLINE, None, self.line, self.col))
                self.advance()
            elif ch == "#" or (ch == "/" and self.peek(1) == "/"):
                # A comment runs from // or # to the end of the line.
                end = source.find("\n", self.pos)
                if end < 0:
                    end = size
                self.col += end - self.pos
                self.pos = end
            elif ch in "([":
                self.bracket_depth += 1
                tokens.append(Token(TokenType.OP, ch, self.line, self.col))
                self.advance()
            elif ch in ")]":
                if self.bracket_depth > 0:
                    self.bracket_depth -= 1
                tokens.append(Token(TokenType.OP, ch, self.line, self.col))
                self.advance()
            elif self.is_ascii_digit(ch):
                tokens.append(self.number())
            elif ch in "fF" and self.peek(1) in ('"', "'"):
                tokens.extend(self.fstring())
            elif ch in "\"'":
                tokens.append(self.string())
            elif ch.isalpha() or ch == "_":
                tokens.append(self.identifier())
            elif self.source[self.pos : self.pos + 3] in THREE_CHAR_OPS:
                tokens.append(Token(TokenType.OP, self.source[self.pos : self.pos + 3], self.line, self.col))
                self.advance()
                self.advance()
                self.advance()
            elif self.source[self.pos : self.pos + 2] in TWO_CHAR_OPS:
                tokens.append(Token(TokenType.OP, self.source[self.pos : self.pos + 2], self.line, self.col))
                self.advance()
                self.advance()
            elif ch in SINGLE_CHAR_OPS:
                tokens.append(Token(TokenType.OP, ch, self.line, self.col))
                self.advance()
            else:
                raise BiboSyntaxError(f"Unexpected character: {ch!r}", self.line, self.col)

        # If the file does not end with a newline, add one so the parser can
        # always treat every statement as newline-terminated.
        if tokens and tokens[-1].type != TokenType.NEWLINE:
            tokens.append(Token(TokenType.NEWLINE, None, self.line, self.col))
        tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return tokens

    # --- helpers --------------------------------------------------------------

    def peek(self, offset: int = 0) -> str:
        """Return the character `offset` positions ahead (or '' past the end)."""
        index = self.pos + offset
        return self.source[index] if index < len(self.source) else ""

    def advance(self) -> str:
        """Move one character forward, update line/column and return that character."""
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    @staticmethod
    def is_ascii_digit(ch: str) -> bool:
        return "0" <= ch <= "9"

    # --- token readers --------------------------------------------------------

    def number(self) -> Token:
        """Read a number such as 42 or 3.14."""
        start_line, start_col = self.line, self.col
        start = self.pos
        while self.is_ascii_digit(self.peek()):
            self.advance()
        is_float = False
        if self.peek() == "." and self.is_ascii_digit(self.peek(1)):
            is_float = True
            self.advance()  # the dot
            while self.is_ascii_digit(self.peek()):
                self.advance()

        # Catch things like "12abc" right away.
        if self.peek().isalpha() or self.peek() == "_":
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            raise BiboSyntaxError(
                f"A number cannot be directly followed by a letter: '{self.source[start : self.pos]}'",
                start_line,
                start_col,
            )

        text = self.source[start : self.pos]
        value: int | float = float(text) if is_float else int(text)
        return Token(TokenType.NUMBER, value, start_line, start_col)

    def escape(self) -> str:
        """Read an escape sequence; the current character is the backslash."""
        self.advance()  # the backslash
        esc = self.peek()
        if esc in ("", "\n"):
            raise BiboSyntaxError(
                r"Expected an escape character after '\'. Supported: \n, \t, \r, \\, \", \'",
                self.line,
                self.col,
            )
        if esc not in ESCAPE_SEQUENCES:
            raise BiboSyntaxError(
                f"Unknown escape sequence: \\{esc}. Supported: \\n, \\t, \\r, \\\\, \\\" and \\'",
                self.line,
                self.col,
            )
        self.advance()
        return ESCAPE_SEQUENCES[esc]

    def string(self) -> Token:
        """Read a single- or double-quoted string (single-line or triple-quoted)."""
        quote = self.peek()
        start_line, start_col = self.line, self.col
        triple = self.source.startswith(quote * 3, self.pos)
        self.advance()  # opening quote
        if triple:
            self.advance()
            self.advance()
        chars: list[str] = []

        while True:
            ch = self.peek()
            if ch == "":
                if triple:
                    raise BiboSyntaxError(
                        f"Unterminated multi-line string: expected closing {quote * 3}.",
                        start_line,
                        start_col,
                    )
                raise BiboSyntaxError(
                    "Unterminated string: the line ended before the closing quote.",
                    start_line,
                    start_col,
                )
            if not triple and ch == "\n":
                raise BiboSyntaxError(
                    "Unterminated string: the line ended before the closing quote.",
                    start_line,
                    start_col,
                )
            if triple and self.source.startswith(quote * 3, self.pos):
                self.advance()
                self.advance()
                self.advance()
                break
            if not triple and ch == quote:
                self.advance()
                break
            if ch == "\\":
                chars.append(self.escape())
                continue
            chars.append(ch)
            self.advance()

        return Token(TokenType.STRING, "".join(chars), start_line, start_col)

    def fstring(self) -> list[Token]:
        """Read an f-string like f"Hello, {name}!" as a string expression.

        The result is the token stream for ``"" + "Hello, " + (name) + "!"``,
        so the parser and compiler need no special node for f-strings.
        ``{{`` and ``}}`` produce literal braces.
        """
        start_line, start_col = self.line, self.col
        self.advance()  # 'f' or 'F'
        quote = self.peek()
        triple = self.source.startswith(quote * 3, self.pos)
        self.advance()  # opening quote
        if triple:
            self.advance()
            self.advance()

        parts: list[tuple[str, object, int, int]] = []
        chars: list[str] = []
        part_line, part_col = self.line, self.col

        def flush_text() -> None:
            nonlocal chars
            if chars:
                parts.append(("text", "".join(chars), part_line, part_col))
                chars = []

        while True:
            ch = self.peek()
            if ch == "":
                if triple:
                    raise BiboSyntaxError(
                        f"Unterminated multi-line f-string: expected closing {quote * 3}.",
                        start_line,
                        start_col,
                    )
                raise BiboSyntaxError(
                    "Unterminated f-string: the line ended before the closing quote.",
                    start_line,
                    start_col,
                )
            if not triple and ch == "\n":
                raise BiboSyntaxError(
                    "Unterminated f-string: the line ended before the closing quote.",
                    start_line,
                    start_col,
                )
            if triple and self.source.startswith(quote * 3, self.pos):
                self.advance()
                self.advance()
                self.advance()
                break
            if not triple and ch == quote:
                self.advance()
                break
            if ch == "\\":
                chars.append(self.escape())
                continue
            if ch == "{":
                if self.peek(1) == "{":
                    chars.append("{")
                    self.advance()
                    self.advance()
                    continue
                flush_text()
                expr_tokens, expr_line, expr_col = self._fstring_expr(triple, start_line, start_col)
                parts.append(("expr", expr_tokens, expr_line, expr_col))
                part_line, part_col = self.line, self.col
                continue
            if ch == "}":
                if self.peek(1) == "}":
                    chars.append("}")
                    self.advance()
                    self.advance()
                    continue
                raise BiboSyntaxError(
                    "A single '}' is not allowed in an f-string. Use '}}' for a literal '}'.",
                    self.line,
                    self.col,
                )
            chars.append(ch)
            self.advance()
        flush_text()

        # Start with an empty string so the whole expression is always a string,
        # even when the f-string only contains a placeholder: f"{x}" -> "" + (x).
        tokens: list[Token] = [Token(TokenType.STRING, "", start_line, start_col)]
        for kind, value, line, col in parts:
            tokens.append(Token(TokenType.OP, "+", line, col))
            if kind == "text":
                tokens.append(Token(TokenType.STRING, str(value), line, col))
            else:
                tokens.append(Token(TokenType.OP, "(", line, col))
                tokens.extend(value)  # type: ignore[arg-type]
                tokens.append(Token(TokenType.OP, ")", line, col))
        return tokens

    def _fstring_expr(self, triple: bool, str_line: int, str_col: int) -> tuple[list[Token], int, int]:
        """Read ``{expression}`` inside an f-string and return its tokens."""
        self.advance()  # '{'
        expr_start = self.pos
        expr_line, expr_col = self.line, self.col
        depth = 1
        while True:
            ch = self.peek()
            if ch == "":
                kind = "multi-line f-string" if triple else "f-string"
                raise BiboSyntaxError(
                    f"Unterminated {kind}: expected '}}' to close the expression.",
                    str_line,
                    str_col,
                )
            if ch in "\"'":
                self._skip_nested_string(ch)
                continue
            if ch == "{":
                depth += 1
                self.advance()
                continue
            if ch == "}":
                depth -= 1
                if depth == 0:
                    text = self.source[expr_start : self.pos]
                    self.advance()  # '}'
                    break
                self.advance()
                continue
            self.advance()

        if text.strip() == "":
            raise BiboSyntaxError("Empty expression in an f-string.", expr_line, expr_col)
        sub = Lexer(text, line=expr_line, col=expr_col, bracket_depth=1)
        sub_tokens = sub.tokenize()
        while sub_tokens and sub_tokens[-1].type in (TokenType.NEWLINE, TokenType.EOF):
            sub_tokens.pop()
        return sub_tokens, expr_line, expr_col

    def _skip_nested_string(self, quote: str) -> None:
        """Skip a string literal inside an f-string placeholder."""
        triple = self.source.startswith(quote * 3, self.pos)
        self.advance()
        if triple:
            self.advance()
            self.advance()
        while True:
            ch = self.peek()
            if ch == "":
                return
            if ch == "\\":
                self.advance()
                if self.peek() != "":
                    self.advance()
                continue
            if triple and self.source.startswith(quote * 3, self.pos):
                self.advance()
                self.advance()
                self.advance()
                return
            if not triple and ch == quote:
                self.advance()
                return
            if not triple and ch == "\n":
                return  # the sub-lexer reports the unterminated string
            self.advance()

    def identifier(self) -> Token:
        """Read a variable name or a keyword. Unicode letters are allowed."""
        start_line, start_col = self.line, self.col
        start = self.pos
        source = self.source
        end = start
        size = len(source)
        while end < size and (source[end].isalnum() or source[end] == "_"):
            end += 1
        self.pos = end
        self.col += end - start
        word = source[start:end]
        if word in KEYWORDS:
            return Token(TokenType.KEYWORD, word, start_line, start_col)
        return Token(TokenType.IDENT, word, start_line, start_col)
