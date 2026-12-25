"""Bibo - a small, beginner-friendly programming language.

Bibo is written from scratch in Python. This package contains the whole
implementation: lexer, parser, interpreter and REPL.

Example:
    from bibo import run
    run('print("Hello, Bibo!")')
"""

__version__ = "0.1.0"

from .errors import BiboError, BiboRuntimeError, BiboSyntaxError, format_error
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser

__all__ = [
    "BiboError",
    "BiboRuntimeError",
    "BiboSyntaxError",
    "Interpreter",
    "Lexer",
    "Parser",
    "__version__",
    "format_error",
    "run",
]


def run(source: str, stdout=None, stdin=None, echo: bool = False) -> Interpreter:
    """Run Bibo source code from start to finish and return the Interpreter used.

    If stdout/stdin are omitted the real terminal is used. Tests pass
    io.StringIO objects here. With echo=True, expression results are printed
    like in the REPL.
    """
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    interpreter = Interpreter(stdout=stdout, stdin=stdin, echo=echo)
    interpreter.run(program)
    return interpreter
