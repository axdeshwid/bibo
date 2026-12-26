"""Bibo token definitions.

The lexer splits source text into these small pieces; the parser reads them.
"""

from __future__ import annotations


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
