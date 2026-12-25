"""Bibo lexer: turns source text into a list of tokens.

Example:
    age = 18

becomes:
    IDENT("age")  OP("=")  NUMBER(18)  NEWLINE  EOF
"""

from __future__ import annotations

from .errors import BiboSyntaxError
from .tokens import Token, TokenType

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

SINGLE_CHAR_OPS = set("+-*/%=<>(),{}[];.")
TWO_CHAR_OPS = ("==", "!=", "<=", ">=")
ESCAPE_SEQUENCES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        # Inside ( ) and [ ] a newline is just a space. Only newlines outside
        # brackets end a statement.
        self.bracket_depth = 0

    def tokenize(self) -> list[Token]:
        """Scan the whole source and return the list of tokens."""
        tokens: list[Token] = []
        while True:
            ch = self.peek()
            if ch == "":
                break

            if ch in " \t\r":
                self.advance()
            elif ch == "\n":
                if self.bracket_depth == 0:
                    tokens.append(Token(TokenType.NEWLINE, None, self.line, self.col))
                self.advance()
            elif ch == "#" or (ch == "/" and self.peek(1) == "/"):
                # A comment runs from // or # to the end of the line.
                while self.peek() not in ("", "\n"):
                    self.advance()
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
            elif ch in "\"'":
                tokens.append(self.string())
            elif ch.isalpha() or ch == "_":
                tokens.append(self.identifier())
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

    def string(self) -> Token:
        """Read a single- or double-quoted string, handling escape sequences."""
        quote = self.peek()
        start_line, start_col = self.line, self.col
        self.advance()  # opening quote
        chars: list[str] = []

        while True:
            ch = self.peek()
            if ch == "" or ch == "\n":
                raise BiboSyntaxError(
                    "Unterminated string: the line ended before the closing quote.",
                    start_line,
                    start_col,
                )
            if ch == quote:
                self.advance()
                break
            if ch == "\\":
                self.advance()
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
                chars.append(ESCAPE_SEQUENCES[esc])
                self.advance()
            else:
                chars.append(ch)
                self.advance()

        return Token(TokenType.STRING, "".join(chars), start_line, start_col)

    def identifier(self) -> Token:
        """Read a variable name or a keyword. Unicode letters are allowed."""
        start_line, start_col = self.line, self.col
        start = self.pos
        while self.peek() != "" and (self.peek().isalnum() or self.peek() == "_"):
            self.advance()
        word = self.source[start : self.pos]
        if word in KEYWORDS:
            return Token(TokenType.KEYWORD, word, start_line, start_col)
        return Token(TokenType.IDENT, word, start_line, start_col)
