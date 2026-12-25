"""Bibo - a small, beginner-friendly programming language.

Bibo is written from scratch in Python. This package contains the whole
implementation: lexer, parser, bytecode compiler, virtual machine, the fast
Python backend and the REPL.

Example:
    from bibo import run
    run('print("Hello, Bibo!")')
"""

from __future__ import annotations

import importlib

__version__ = "0.7.0"

from .errors import BiboError, BiboRuntimeError, BiboSyntaxError, format_error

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

_LAZY_NAMES = {
    "Lexer": ("bibo.lexer", "Lexer"),
    "Parser": ("bibo.parser", "Parser"),
    "VM": ("bibo.vm", "VM"),
    "Interpreter": ("bibo.vm", "VM"),
    "Function": ("bibo.vm", "Function"),
    "BuiltinFunction": ("bibo.vm", "BuiltinFunction"),
    "Module": ("bibo.vm", "Module"),
}


def __getattr__(name: str):
    """Import the heavier engine classes only when someone asks for them."""
    target = _LAZY_NAMES.get(name)
    if target is None:
        raise AttributeError(f"module 'bibo' has no attribute {name!r}")
    module = importlib.import_module(target[0])
    value = getattr(module, target[1])
    globals()[name] = value
    return value


def run(
    source: str,
    stdout=None,
    stdin=None,
    echo: bool = False,
    base_dir=None,
    argv: list[str] | None = None,
    backend: str = "auto",
):
    """Run Bibo source code from start to finish and return the engine that ran it.

    If stdout/stdin are omitted the real terminal is used. Tests pass
    io.StringIO objects here. With echo=True, expression results are printed
    like in the REPL. base_dir is the folder searched for local modules; it
    defaults to the current working directory. argv holds the strings for the
    program's 'args' list.

    backend='auto' (the default) uses the fast Python backend; backend='vm'
    runs the reference stack VM instead.
    """
    from .lexer import Lexer
    from .parser import Parser

    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    if backend in ("auto", "python", "fast"):
        from .pybackend import PyBackend

        machine = PyBackend(stdout=stdout, stdin=stdin, echo=echo, base_dir=base_dir, argv=argv)
        machine.run(program, source)
        return machine
    if backend == "vm":
        from .vm import VM

        machine = VM(stdout=stdout, stdin=stdin, echo=echo, base_dir=base_dir, argv=argv)
        machine.run(program)
        return machine
    raise ValueError(f"Unknown backend: {backend!r}. Use 'auto' (fast Python backend) or 'vm'.")
