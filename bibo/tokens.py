"""Bibo token definitions.

The lexer splits source text into these small pieces; the parser reads them.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TokenType(Enum):
    NUMBER = "NUMBER"
    STRING = "STRING"
    IDENT = "IDENT"
    KEYWORD = "KEYWORD"
    OP = "OP"
    NEWLINE = "NEWLINE"
    EOF = "EOF"


@dataclass
class Token:
    """A single piece of source code.

    value: int/float for NUMBER, str for STRING/IDENT/KEYWORD/OP, None for
           NEWLINE and EOF.
    line/col: 1-based position in the source; used in error messages.
    """

    type: TokenType
    value: object
    line: int
    col: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"
