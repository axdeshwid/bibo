"""Bibo - a small, beginner-friendly programming language.

Bibo is written from scratch in Python. This package contains the whole
implementation: lexer, parser, bytecode compiler, virtual machine and REPL.

Example:
    from bibo import run
    run('print("Hello, Bibo!")')
"""

__version__ = "0.6.0"

from .errors import BiboError, BiboRuntimeError, BiboSyntaxError, format_error
from .lexer import Lexer
from .parser import Parser
from .vm import BuiltinFunction, Function, Module, VM

# The execution engine used to be called Interpreter; keep the old name as an alias.
Interpreter = VM

__all__ = [
    "BiboError",
    "BiboRuntimeError",
    "BiboSyntaxError",
    "BuiltinFunction",
    "Function",
    "Interpreter",
    "Lexer",
    "Module",
    "Parser",
    "VM",
    "__version__",
    "format_error",
    "run",
]


def run(source: str, stdout=None, stdin=None, echo: bool = False, base_dir=None, argv=None) -> VM:
    """Run Bibo source code from start to finish and return the VM that ran it.

    If stdout/stdin are omitted the real terminal is used. Tests pass
    io.StringIO objects here. With echo=True, expression results are printed
    like in the REPL. base_dir is the folder searched for local modules; it
    defaults to the current working directory. argv holds the strings for the
    program's 'args' list.
    """
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    machine = VM(stdout=stdout, stdin=stdin, echo=echo, base_dir=base_dir, argv=argv)
    machine.run(program)
    return machine
