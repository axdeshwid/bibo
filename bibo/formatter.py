"""Canonical formatter for Bibo source code (``bibo fmt``).

The formatter works on a light token stream that keeps comments and string
literals untouched. It normalizes indentation and spacing, preserves blank
lines (at most one in a row) and is idempotent: formatting already formatted
code changes nothing. Multi-line (triple-quoted) strings are kept verbatim.
"""

from __future__ import annotations

from .lexer import Lexer
from .parser import Parser

_BINARY_OPS = {
    "=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=",
    "==", "!=", "<", "<=", ">", ">=", "+", "-", "*", "/", "%", "**",
    "&", "|", "^", "<<", ">>",
}
_OPENERS = {"(", "[", "{"}
_CLOSERS = {")", "]", "}"}
_CONTROL_WORDS = {
    "if", "elif", "while", "for", "catch", "return", "raise", "and", "or", "not", "in",
}
_MAP_PREFIX_WORDS = {"return", "raise", "in", "and", "or", "not", "elif", "if", "while", "for"}
_MULTI_OPS = sorted(
    ["<<=", ">>=", "==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "%=", "**", "&=", "|=", "^=", "<<", ">>"],
    key=len,
    reverse=True,
)


class _Tok:
    __slots__ = ("kind", "text", "unary", "slice_colon", "brace")

    def __init__(self, kind: str, text: str) -> None:
        self.kind = kind
        self.text = text
        self.unary = False
        self.slice_colon = False
        self.brace = ""


def _is_word(tok: _Tok | None) -> bool:
    return tok is not None and tok.kind in ("WORD", "NUMBER", "STRING")


def _find_triple(line: str, state: str | None) -> tuple[str | None, bool]:
    """Track a triple-quoted string across a line. Returns (new_state, raw_line)."""
    if state is not None:
        index = 0
        while True:
            found = line.find(state, index)
            if found < 0:
                return state, True
            backslashes = 0
            probe = found - 1
            while probe >= 0 and line[probe] == "\\":
                backslashes += 1
                probe -= 1
            if backslashes % 2 == 1:
                index = found + 1
                continue
            return None, True
    i = 0
    quote = None
    while i < len(line):
        ch = line[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch == "#" or (ch == "/" and i + 1 < len(line) and line[i + 1] == "/"):
            break
        if ch in "\"'":
            triple = ch * 3
            if line.startswith(triple, i):
                end = i + 3
                while True:
                    found = line.find(triple, end)
                    if found < 0:
                        return triple, True
                    backslashes = 0
                    probe = found - 1
                    while probe >= 0 and line[probe] == "\\":
                        backslashes += 1
                        probe -= 1
                    if backslashes % 2 == 1:
                        end = found + 1
                        continue
                    return None, True
            quote = ch
        i += 1
    return None, False


def _split_comment(line: str) -> tuple[str, str | None]:
    quote = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            i += 1
            continue
        if ch == "#" or (ch == "/" and i + 1 < len(line) and line[i + 1] == "/"):
            return line[:i], line[i:].rstrip()
        i += 1
    return line, None


def _tokenize(code: str) -> list[_Tok]:
    tokens: list[_Tok] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "fF" and i + 1 < n and code[i + 1] in "\"'":
            start = i
            i += 1
            ch = code[i]
            tokens.append(_Tok("STRING", _read_string(code, start, i)))
            i = _string_end(code, i)
            continue
        if ch in "\"'":
            end = _string_end(code, i)
            tokens.append(_Tok("STRING", code[i:end]))
            i = end
            continue
        if ch.isascii() and ch.isdigit():
            start = i
            while i < n and code[i].isascii() and code[i].isdigit():
                i += 1
            if i + 1 < n and code[i] == "." and code[i + 1].isascii() and code[i + 1].isdigit():
                i += 1
                while i < n and code[i].isascii() and code[i].isdigit():
                    i += 1
            tokens.append(_Tok("NUMBER", code[start:i]))
            continue
        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < n and (code[i].isalnum() or code[i] == "_"):
                i += 1
            tokens.append(_Tok("WORD", code[start:i]))
            continue
        matched = False
        for op in _MULTI_OPS:
            if code.startswith(op, i):
                tokens.append(_Tok("OP", op))
                i += len(op)
                matched = True
                break
        if matched:
            continue
        tokens.append(_Tok("OP", ch))
        i += 1
    return tokens


def _string_end(code: str, quote_pos: int) -> int:
    quote = code[quote_pos]
    i = quote_pos + 1
    n = len(code)
    while i < n:
        ch = code[i]
        if ch == "\\":
            i += 2
            continue
        if ch == quote:
            return i + 1
        i += 1
    return n


def _read_string(code: str, start: int, quote_pos: int) -> str:
    return code[start:_string_end(code, quote_pos)]


def _is_unary(text: str, prev: _Tok | None) -> bool:
    if text not in ("-", "+", "~"):
        return False
    if prev is None:
        return True
    if prev.kind == "WORD" and prev.text in {
        "return", "raise", "in", "and", "or", "not", "if", "elif", "while", "for", "else",
    }:
        return True
    if prev.text in _OPENERS or prev.text in _BINARY_OPS or prev.text in (",", ":", ";"):
        return True
    return False


def _brace_kind(prev: _Tok | None) -> str:
    if prev is None:
        return "map"
    if prev.kind == "WORD":
        if prev.text in _MAP_PREFIX_WORDS:
            return "map"
        return "block"
    if prev.text in (")", "]"):
        return "block"
    if prev.text in ("=", "(", "[", "{", ",", ":", "+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">="):
        return "map"
    return "block"


def _needs_space(prev: _Tok | None, cur: _Tok, stack: list[str]) -> bool:
    if prev is None:
        return False
    # Punctuation that hugs the token before it.
    if cur.text in (")", "]", "}", ",", ".", ";"):
        if cur.text == "}":
            return cur.brace == "block" and prev.text != "{" and prev.text != ","
        return False
    if prev.text == ".":
        return False
    # Opening delimiters.
    if cur.text == "(":
        if prev.text == ",":
            return True
        return prev.kind == "WORD" and prev.text in _CONTROL_WORDS
    if cur.text == "[":
        if prev.text == ",":
            return True
        if prev.text == ":":
            return not prev.slice_colon
        return prev.kind == "WORD" and prev.text in _CONTROL_WORDS
    if cur.text == "{":
        if cur.brace == "block":
            return prev.text not in ("(", "[", "{")
        if prev.kind == "WORD":
            return prev.text in _MAP_PREFIX_WORDS
        return prev.text in _BINARY_OPS or prev.text in (",", ":")
    if prev.text == "{":
        return prev.brace == "block" and cur.text != "}"
    if prev.text in ("(", "["):
        return False
    if prev.text == ",":
        return True
    # Colons: slices have no spaces, maps use "key: value".
    if cur.text == ":":
        return False
    if prev.text == ":":
        return not prev.slice_colon
    # Operators.
    if cur.text in _BINARY_OPS:
        if cur.unary:
            return prev.text not in _OPENERS and prev.text != ","
        return True
    if prev.text in _BINARY_OPS:
        if prev.unary:
            return False
        return True
    if prev.text == ";":
        return True
    # Words and literals next to each other, or after a closing bracket.
    if _is_word(prev) and _is_word(cur):
        return True
    if prev.text in (")", "]", "}") and _is_word(cur):
        return True
    return False


def format_source(source: str) -> str:
    """Return a formatted copy of Bibo source code."""
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    if source and not source.endswith("\n"):
        source += "\n"
    raw_lines = source.split("\n")
    if raw_lines and raw_lines[-1] == "":
        raw_lines.pop()

    output: list[str] = []
    stack: list[str] = []
    last_global: _Tok | None = None
    triple: str | None = None
    blank_pending = False

    for line in raw_lines:
        new_triple, raw = _find_triple(line, triple)
        if raw or new_triple is not None:
            triple = new_triple
            output.append(line.rstrip())
            blank_pending = False
            continue
        triple = new_triple

        code, comment = _split_comment(line)
        tokens = _tokenize(code)
        if not tokens:
            if comment is not None:
                comment_indent = "    " * len(stack)
                output.append(comment_indent + comment)
                blank_pending = False
            else:
                if output and not blank_pending:
                    output.append("")
                    blank_pending = True
            continue

        # Classify tokens that affect nesting before deciding layout.
        leading_closers = 0
        for tok in tokens:
            if tok.text in _CLOSERS:
                leading_closers += 1
            else:
                break
        indent_level = max(0, len(stack) - leading_closers)
        parts: list[str] = []
        prev: _Tok | None = None
        for tok in tokens:
            effective_prev = prev if prev is not None else last_global
            if tok.text == "{":
                tok.brace = _brace_kind(effective_prev)
            elif tok.text == "}":
                if stack and stack[-1] in ("block", "map"):
                    tok.brace = stack[-1]
                else:
                    tok.brace = "block"
            if tok.text in ("-", "+", "~"):
                tok.unary = _is_unary(tok.text, prev)
            if tok.text == ":":
                tok.slice_colon = bool(stack and stack[-1] == "[")
            if _needs_space(prev, tok, stack):
                parts.append(" ")
            parts.append(tok.text)
            if tok.text == "{":
                stack.append(tok.brace)
            elif tok.text == "(":
                stack.append("(")
            elif tok.text == "[":
                stack.append("[")
            elif tok.text in (")", "]"):
                wanted = "(" if tok.text == ")" else "["
                if stack and stack[-1] == wanted:
                    stack.pop()
                elif wanted in stack:
                    while stack and stack.pop() != wanted:
                        pass
            elif tok.text == "}":
                if stack and stack[-1] in ("block", "map"):
                    stack.pop()
            prev = tok

        text_line = " " * (indent_level * 4) + "".join(parts).rstrip()
        if comment is not None:
            text_line += "  " + comment
        output.append(text_line.rstrip())
        blank_pending = False
        if tokens:
            last_global = tokens[-1]

    while output and output[-1] == "":
        output.pop()
    return "\n".join(output) + ("\n" if output else "")


def check_source(source: str) -> bool:
    """True when formatting source would change it."""
    return format_source(source) != source


def parse_for_format(source: str) -> None:
    """Raise BiboSyntaxError when source cannot be parsed (before rewriting)."""
    tokens = Lexer(source).tokenize()
    Parser(tokens).parse()


def format_file(path, in_place: bool = True) -> tuple[bool, str]:
    """Format a file. Returns (changed, formatted_text)."""
    source = path.read_text(encoding="utf-8-sig")
    parse_for_format(source)
    formatted = format_source(source)
    changed = formatted != source
    if in_place and changed:
        path.write_text(formatted, encoding="utf-8", newline="\n")
    return changed, formatted
