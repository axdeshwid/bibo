"""Small source plans for repeated bibo.run calls. Not imported by the CLI."""

from functools import lru_cache

from .lexer import Lexer
from .parser import Parser
from .pybackend import GeneratedCode, _decode_line_map, _encode_line_map, generate_python


@lru_cache(maxsize=16)
def _plan(source: str, echo: bool):
    program = Parser(Lexer(source).tokenize()).parse()
    generated = generate_python(program, echo=echo)
    return generated.source, tuple(_encode_line_map(generated.line_map)), tuple(generated.global_names)


def prepare(source: str, echo: bool) -> GeneratedCode:
    """Share only compiled text and immutable metadata. Never cache execution."""
    if type(source) is not str or len(source) > 16384:
        return generate_python(Parser(Lexer(source).tokenize()).parse(), echo=echo)
    text, lines, names = _plan(source, bool(echo))
    return GeneratedCode(text, _decode_line_map(lines), list(names))
