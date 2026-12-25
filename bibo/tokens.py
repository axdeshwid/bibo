"""Bibo token definitions.

The lexer splits source text into these small pieces; the parser reads them.
"""

from __future__ import annotations

from enum import Enum


class TokenType(Enum):
    NUMBER = "NUMBER"
    STRING = "STRING"
    IDENT = "IDENT"
    KEYWORD = "KEYWORD"
    OP = "OP"
    NEWLINE = "NEWLINE"
    EOF = "EOF"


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
