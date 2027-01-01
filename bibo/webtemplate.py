"""Small, safe template engine for Bibo's web module.

Syntax:
  {{ value }}                 HTML-escaped output (dots read map keys)
  {{ value | raw }}           output without escaping
  {{ name | default("x") }}   fallback when the value is missing or null
  {{ name | upper }}, lower, trim, title, length, join(", "), replace("a", "b")
  {% if cond %}...{% elif cond %}...{% else %}...{% endif %}
  {% for item in items %}...{% endfor %}
  {% for key, value in map %}...{% endfor %}
  {% include "partial.html" %}
  {% extends "base.html" %}{% block content %}...{% endblock %}
  {# comment #}

Expressions are parsed with Python's AST and evaluated by a tiny walker that
only allows reading values, literals, comparisons, boolean logic and basic
arithmetic. Calls, imports and attribute tricks are rejected.
"""

from __future__ import annotations

import ast
import html as _html
import os
import stat
import threading
from typing import Any
from collections import OrderedDict
from functools import lru_cache

from .runtime import BiboSet, format_value


class TemplateError(Exception):
    """A friendly template syntax or rendering error."""


class _MissingType:
    def __bool__(self):
        return False

    def __repr__(self):
        return "MISSING"


_MISSING = _MissingType()


class _Text:
    __slots__ = ("text",)

    def __init__(self, text):
        self.text = text


class _Output:
    __slots__ = ("expr", "filters", "line", "has_default")

    def __init__(self, expr, filters, line):
        self.expr = expr
        self.filters = filters
        self.line = line
        self.has_default = any(name == "default" for name, _args in filters)


class _If:
    __slots__ = ("branches", "line")

    def __init__(self, branches, line):
        self.branches = branches  # list of (condition_text_or_None, body)
        self.line = line


class _For:
    __slots__ = ("variables", "iterable", "body", "else_body", "line", "plan")

    def __init__(self, variables, iterable, body, else_body, line):
        self.variables = variables
        self.iterable = iterable
        self.body = body
        self.else_body = else_body
        self.plan = _loop_plan(variables, body)
        self.line = line


class _Include:
    __slots__ = ("path", "line")

    def __init__(self, path, line):
        self.path = path
        self.line = line


class _Block:
    __slots__ = ("name", "body", "line")

    def __init__(self, name, body, line):
        self.name = name
        self.body = body
        self.line = line


class _Extends:
    __slots__ = ("path", "line")

    def __init__(self, path, line):
        self.path = path
        self.line = line


# --- tokenizer ---------------------------------------------------------------

def _line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _tokenize(template: str):
    tokens = []
    pos = 0
    length = len(template)
    while pos < length:
        starts = []
        for opener in ("{{", "{%", "{#"):
            index = template.find(opener, pos)
            if index != -1:
                starts.append((index, opener))
        if not starts:
            tokens.append(("text", template[pos:], _line_at(template, pos)))
            break
        index, opener = min(starts, key=lambda item: item[0])
        if index > pos:
            tokens.append(("text", template[pos:index], _line_at(template, pos)))
        line = _line_at(template, index)
        if opener == "{#":
            close = template.find("#}", index + 2)
            if close == -1:
                raise TemplateError("web.render found '{#' without a closing '#}'.")
            pos = close + 2
            continue
        closing = "}}" if opener == "{{" else "%}"
        close = template.find(closing, index + 2)
        if close == -1:
            raise TemplateError(f"web.render found '{opener}' without a closing '{closing}'.")
        inner = template[index + 2:close].strip()
        if opener == "{{":
            if not inner:
                raise TemplateError("web.render found an empty placeholder '{{ }}'.")
            tokens.append(("output", inner, line))
        else:
            if not inner:
                raise TemplateError("web.render found an empty template tag '{% %}'.")
            tokens.append(("tag", inner, line))
        pos = close + 2
    return tokens


def _parse_string_literal(text: str, line: int) -> str:
    try:
        value = ast.literal_eval(text)
    except Exception:
        raise TemplateError(f"line {line}: expected a quoted file name, got {text!r}.") from None
    if not isinstance(value, str):
        raise TemplateError(f"line {line}: expected a quoted file name, got {text!r}.")
    return value


def _split_top_level(text: str, separator: str) -> list[str]:
    """Split on separator outside quotes and brackets."""
    parts = []
    current = []
    quote = None
    depth = 0
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            current.append(ch)
            if ch == "\\" and i + 1 < len(text):
                i += 1
                current.append(text[i])
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            current.append(ch)
        elif ch in "([{":
            depth += 1
            current.append(ch)
        elif ch in ")]}":
            depth -= 1
            current.append(ch)
        elif ch == separator and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    parts.append("".join(current))
    return parts


def _parse_filters(text: str, line: int):
    pieces = _split_top_level(text, "|")
    expression = pieces[0].strip()
    if not expression:
        raise TemplateError(f"line {line}: empty template expression.")
    filters = []
    for piece in pieces[1:]:
        piece = piece.strip()
        if not piece:
            raise TemplateError(f"line {line}: empty filter in template expression.")
        if "(" in piece and piece.endswith(")"):
            name, rest = piece.split("(", 1)
            name = name.strip()
            arg_text = rest[:-1].strip()
            args = [item.strip() for item in _split_top_level(arg_text, ",")] if arg_text else []
            filters.append((name, args))
        else:
            filters.append((piece, []))
    return expression, filters


def _parse_tag(text: str):
    text = text.strip()
    if not text:
        return "", ""
    parts = text.split(None, 1)
    return parts[0], (parts[1].strip() if len(parts) > 1 else "")


# --- parser ------------------------------------------------------------------

def _parse(template: str, tokens=None, index=0, stops=()):
    if tokens is None:
        tokens = _tokenize(template)
    nodes = []
    while index < len(tokens):
        kind, value, line = tokens[index]
        if kind == "text":
            nodes.append(_Text(value))
            index += 1
            continue
        if kind == "output":
            expr, filters = _parse_filters(value, line)
            nodes.append(_Output(expr, filters, line))
            index += 1
            continue
        tag, args = _parse_tag(value)
        if tag in stops:
            return nodes, (tag, args, line), index + 1
        if tag in ("endif", "elif", "else", "endfor", "endblock"):
            raise TemplateError(f"line {line}: unexpected '{{% {tag} %}}'.")
        if tag == "if":
            if not args:
                raise TemplateError(f"line {line}: 'if' needs a condition.")
            branches = []
            condition = args
            body, stop, index = _parse(template, tokens, index + 1, {"elif", "else", "endif"})
            branches.append((condition, body))
            while stop[0] == "elif":
                condition = stop[1]
                if not condition:
                    raise TemplateError(f"line {stop[2]}: 'elif' needs a condition.")
                body, stop, index = _parse(template, tokens, index, {"elif", "else", "endif"})
                branches.append((condition, body))
            if stop[0] == "else":
                body, stop, index = _parse(template, tokens, index, {"endif"})
                branches.append((None, body))
            if stop[0] != "endif":
                raise TemplateError(f"line {line}: 'if' was not closed with 'endif'.")
            nodes.append(_If(branches, line))
            continue
        if tag == "for":
            if " in " not in args:
                raise TemplateError(f"line {line}: 'for' must look like 'for item in items'.")
            variables_text, iterable = args.split(" in ", 1)
            variables = [piece.strip() for piece in variables_text.split(",") if piece.strip()]
            if not variables or len(variables) > 2:
                raise TemplateError(f"line {line}: 'for' can use one variable or two variables.")
            body, stop, index = _parse(template, tokens, index + 1, {"endfor", "else"})
            else_body = None
            if stop[0] == "else":
                if stop[1]:
                    raise TemplateError(f"line {stop[2]}: 'else' takes no arguments.")
                else_body, stop, index = _parse(template, tokens, index, {"endfor"})
            if stop[0] != "endfor":
                raise TemplateError(f"line {line}: 'for' was not closed with 'endfor'.")
            nodes.append(_For(variables, iterable.strip(), body, else_body, line))
            continue
        if tag == "block":
            if not args:
                raise TemplateError(f"line {line}: 'block' needs a name.")
            body, stop, index = _parse(template, tokens, index + 1, {"endblock"})
            if stop[0] != "endblock":
                raise TemplateError(f"line {line}: 'block {args}' was not closed with 'endblock'.")
            nodes.append(_Block(args, body, line))
            continue
        if tag == "include":
            path = _parse_string_literal(args, line)
            nodes.append(_Include(path, line))
            index += 1
            continue
        if tag == "extends":
            path = _parse_string_literal(args, line)
            nodes.append(_Extends(path, line))
            index += 1
            continue
        raise TemplateError(f"line {line}: unknown template tag '{tag}'.")
    if stops:
        raise TemplateError(f"line {tokens[-1][2] if tokens else 1}: expected one of {', '.join(sorted(stops))}.")
    return nodes, None, index


# --- expression evaluation ---------------------------------------------------

def _eval(node, context, strict, origin=""):
    if isinstance(node, ast.Expression):
        return _eval(node.body, context, strict, origin)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        name = node.id
        if name in ("true", "True"):
            return True
        if name in ("false", "False"):
            return False
        if name in ("null", "None"):
            return None
        if name in context:
            return context[name]
        if strict:
            raise TemplateError(f"web.render has no value for '{name}'.")
        return _MISSING
    if isinstance(node, ast.Attribute):
        value = _eval(node.value, context, strict, origin)
        if value is _MISSING:
            return _MISSING
        key = node.attr
        if isinstance(value, dict):
            if key in value:
                return value[key]
            if strict:
                path = ast.unparse(node)
                raise TemplateError(f"web.render has no value for '{path}'.")
            return _MISSING
        if strict:
            raise TemplateError(f"web.render cannot read '{key}' from this value.")
        return _MISSING
    if isinstance(node, ast.Subscript):
        value = _eval(node.value, context, strict, origin)
        key = _eval(node.slice, context, strict, origin)
        if value is _MISSING:
            return _MISSING
        try:
            return value[key]
        except (KeyError, IndexError, TypeError):
            if strict:
                path = ast.unparse(node)
                raise TemplateError(f"web.render has no value for '{path}'.") from None
            return _MISSING
    if isinstance(node, ast.List):
        return [_eval(item, context, strict, origin) for item in node.elts]
    if isinstance(node, ast.Set):
        from .runtime import build_set
        from .errors import BiboRuntimeError

        items = tuple(_eval(item, context, strict, origin) for item in node.elts)
        try:
            return build_set(items, 0, 0)
        except BiboRuntimeError as error:
            raise TemplateError(f"web.render: {error.message}") from None
    if isinstance(node, ast.Tuple):
        return tuple(_eval(item, context, strict, origin) for item in node.elts)
    if isinstance(node, ast.Dict):
        return {
            _eval(key, context, strict, origin): _eval(value, context, strict, origin)
            for key, value in zip(node.keys, node.values)
        }
    if isinstance(node, ast.UnaryOp):
        value = _eval(node.operand, context, strict, origin)
        if isinstance(node.op, ast.Not):
            return not value
        if isinstance(node.op, ast.USub):
            return -value
        if isinstance(node.op, ast.UAdd):
            return +value
        if isinstance(node.op, ast.Invert):
            from .runtime import invert_value
            from .errors import BiboRuntimeError

            try:
                return invert_value(value, 0, 0)
            except BiboRuntimeError as error:
                raise TemplateError(f"web.render: {error.message}") from None
        raise TemplateError("web.render: unsupported unary operator in template expression.")
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            result = True
            for value_node in node.values:
                result = _eval(value_node, context, False, origin)
                if not result:
                    return result
            return result
        result = False
        for value_node in node.values:
            result = _eval(value_node, context, False, origin)
            if result:
                return result
        return result
    if isinstance(node, ast.BinOp):
        left = _eval(node.left, context, strict, origin)
        right = _eval(node.right, context, strict, origin)
        try:
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                from .runtime import BiboSet, sub_values
                from .errors import BiboRuntimeError

                if isinstance(left, BiboSet) or isinstance(right, BiboSet):
                    try:
                        return sub_values(left, right, 0, 0)
                    except BiboRuntimeError as error:
                        raise TemplateError(f"web.render: {error.message}") from None
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Mod):
                return left % right
            bitwise_ops = {
                ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^",
                ast.LShift: "<<", ast.RShift: ">>",
            }
            bitwise_name = bitwise_ops.get(type(node.op))
            if bitwise_name is not None:
                from .runtime import bitwise_values
                from .errors import BiboRuntimeError

                try:
                    return bitwise_values(bitwise_name, left, right, 0, 0)
                except BiboRuntimeError as error:
                    raise TemplateError(f"web.render: {error.message}") from None
        except TemplateError:
            raise
        except Exception as error:
            raise TemplateError(f"web.render: template math failed: {error}.") from None
        raise TemplateError("web.render: unsupported math operator in template expression.")
    if isinstance(node, ast.Compare):
        left = _eval(node.left, context, False, origin)
        for operator, comparator in zip(node.ops, node.comparators):
            right = _eval(comparator, context, False, origin)
            if isinstance(operator, ast.Eq):
                ok = left == right
            elif isinstance(operator, ast.NotEq):
                ok = left != right
            elif isinstance(operator, ast.Lt):
                ok = left < right
            elif isinstance(operator, ast.LtE):
                ok = left <= right
            elif isinstance(operator, ast.Gt):
                ok = left > right
            elif isinstance(operator, ast.GtE):
                ok = left >= right
            elif isinstance(operator, ast.In):
                ok = left in right
            elif isinstance(operator, ast.NotIn):
                ok = left not in right
            elif isinstance(operator, ast.Is):
                ok = left is right
            elif isinstance(operator, ast.IsNot):
                ok = left is not right
            else:
                raise TemplateError("web.render: unsupported comparison in template expression.")
            if not ok:
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        raise TemplateError("web.render: function calls are not allowed in template expressions.")
    raise TemplateError("web.render: unsupported expression in template.")


def _simple_path(node):
    """Return ('user', 'name') for a dotted name expression, else None."""
    names = []
    current = node
    while isinstance(current, ast.Attribute):
        names.append(current.attr)
        current = current.value
    if not isinstance(current, ast.Name):
        return None
    if current.id in ("true", "True", "false", "False", "null", "None"):
        return None
    names.append(current.id)
    names.reverse()
    return tuple(names)


@lru_cache(maxsize=512)
def _compile_expression(expression: str):
    """Parse a template expression once and precompute the common dotted path."""
    tree = ast.parse(expression, mode="eval")
    return _simple_path(tree.body), tree


def _lookup_path(path, context: dict, strict: bool):
    first = path[0]
    if first in context:
        value = context[first]
    elif strict:
        raise TemplateError(f"web.render has no value for '{first}'.")
    else:
        return _MISSING
    for index in range(1, len(path)):
        if value is _MISSING:
            return _MISSING
        key = path[index]
        if isinstance(value, dict):
            if key in value:
                value = value[key]
                continue
            if strict:
                raise TemplateError(f"web.render has no value for '{'.'.join(path[:index + 1])}'.")
            return _MISSING
        if strict:
            raise TemplateError(f"web.render cannot read '{key}' from this value.")
        return _MISSING
    return value


def _evaluate(expression: str, context: dict, strict: bool, line: int):
    try:
        path, tree = _compile_expression(expression)
    except SyntaxError:
        raise TemplateError(f"line {line}: template expression is not valid: {expression!r}.") from None
    try:
        if path is not None:
            return _lookup_path(path, context, strict)
        return _eval(tree, context, strict)
    except TemplateError as error:
        message = str(error)
        if message.startswith("line "):
            raise
        if message.startswith("web.render"):
            raise TemplateError(f"line {line}: {message}") from None
        raise


def _filter_value(value, name: str, args: list[str], context: dict, line: int):
    if name in ("raw", "safe"):
        if args:
            raise TemplateError(f"line {line}: filter '{name}' takes no arguments.")
        return value, True
    if name == "escape":
        return value, False
    if name == "upper":
        return str(value).upper(), False
    if name == "lower":
        return str(value).lower(), False
    if name == "title":
        return str(value).title(), False
    if name == "trim":
        return str(value).strip(), False
    if name in ("length", "len"):
        try:
            return len(value), False
        except TypeError:
            raise TemplateError(f"line {line}: cannot take the length of this value.") from None
    if name == "default":
        if len(args) != 1:
            raise TemplateError(f"line {line}: filter 'default' needs one argument.")
        fallback = _evaluate(args[0], context, False, line)
        return (fallback if value is _MISSING or value is None else value), False
    if name == "join":
        if len(args) != 1:
            raise TemplateError(f"line {line}: filter 'join' needs one argument.")
        separator = _evaluate(args[0], context, False, line)
        return separator.join(str(item) for item in value), False
    if name == "replace":
        if len(args) != 2:
            raise TemplateError(f"line {line}: filter 'replace' needs two arguments.")
        old = _evaluate(args[0], context, False, line)
        new = _evaluate(args[1], context, False, line)
        return str(value).replace(str(old), str(new)), False
    raise TemplateError(f"line {line}: unknown template filter '{name}'.")


def _stringify(value) -> str:
    if value is None or value is _MISSING:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e16:
        return str(int(value))
    if isinstance(value, (list, dict, BiboSet)):
        return format_value(value)
    return str(value)


def _render_output(node: _Output, context: dict) -> str:
    value = _evaluate(node.expr, context, not node.has_default, node.line)
    safe = False
    for name, args in node.filters:
        value, filter_safe = _filter_value(value, name, args, context, node.line)
        safe = safe or filter_safe
    text = value if type(value) is str else _stringify(value)
    if safe:
        return text
    return _html.escape(text, quote=True)


_TEMPLATE_CACHE: "OrderedDict[str, tuple[int, int, dict]]" = OrderedDict()
_TEMPLATE_CACHE_LOCK = threading.RLock()
_TEMPLATE_CACHE_LIMIT = 256


def _has_symlink(path: str) -> bool:
    """True when any component of an absolute path is a symbolic link."""
    current = path
    parts = []
    while True:
        parts.append(current)
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return any(os.path.islink(part) for part in parts)


_ROOT_CACHE: "OrderedDict[str, str]" = OrderedDict()
_ROOT_CACHE_LOCK = threading.RLock()
_ROOT_CACHE_LIMIT = 64


def _root_for(templates_dir: str) -> str:
    absolute = templates_dir if os.path.isabs(templates_dir) else os.path.abspath(templates_dir)
    with _ROOT_CACHE_LOCK:
        cached = _ROOT_CACHE.get(absolute)
        if cached is not None:
            _ROOT_CACHE.move_to_end(absolute)
            return cached
    # realpath is expensive on Windows (GetFinalPathName), so skip it when no
    # component is a symlink. Symlinks inside the folder are still checked on
    # every resolve() call.
    root = os.path.realpath(absolute) if _has_symlink(absolute) else absolute
    with _ROOT_CACHE_LOCK:
        _ROOT_CACHE[absolute] = root
        _ROOT_CACHE.move_to_end(absolute)
        while len(_ROOT_CACHE) > _ROOT_CACHE_LIMIT:
            del _ROOT_CACHE[next(iter(_ROOT_CACHE))]
    return root


@lru_cache(maxsize=512)
def _lexical_path(root: str, name: str):
    """Cache string manipulation only. Recheck filesystem links on every load."""
    lexical = os.path.normpath(os.path.join(root, name))
    try:
        inside = os.path.commonpath([root, lexical]) == root
    except ValueError:
        inside = False
    if not inside:
        raise TemplateError(f"web.render cannot include a template outside the templates folder: '{name}'.")
    relative = os.path.relpath(lexical, root)
    return lexical, () if relative == os.curdir else tuple(relative.split(os.sep))


class _TemplateLoader:
    def __init__(self, templates_dir):
        self.templates_dir = templates_dir or "."
        self._root = None

    def root(self) -> str:
        if self._root is None:
            self._root = _root_for(self.templates_dir)
        return self._root

    def resolve_with_stat(self, name: str):
        """Resolve a template name and, when possible, return one lstat result."""
        root = self.root()
        lexical, parts = _lexical_path(root, name)
        current = root
        last_info = None
        for index, part in enumerate(parts):
            current = os.path.join(current, part)
            try:
                info = os.lstat(current)
            except OSError:
                return lexical, None
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0):
                candidate = os.path.realpath(lexical)
                try:
                    inside = os.path.commonpath([root, candidate]) == root
                except ValueError:
                    inside = False
                if not inside:
                    raise TemplateError(
                        f"web.render cannot include a template outside the templates folder: '{name}'."
                    )
                return candidate, None
            if index == len(parts) - 1:
                last_info = info
        return lexical, last_info

    def resolve(self, name: str) -> str:
        path, _info = self.resolve_with_stat(name)
        return path

    def load(self, name: str) -> dict:
        path, stat_result = self.resolve_with_stat(name)
        with _TEMPLATE_CACHE_LOCK:
            if stat_result is None:
                try:
                    stat_result = os.stat(path)
                except OSError:
                    raise TemplateError(f"web.render could not find template '{name}'.") from None
            cached = _TEMPLATE_CACHE.get(path)
            if cached is not None and cached[0] == stat_result.st_mtime_ns and cached[1] == stat_result.st_size:
                _TEMPLATE_CACHE.move_to_end(path)
                return cached[2]
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    text = handle.read()
            except OSError as error:
                raise TemplateError(f"web.render could not read template '{name}': {error}.") from None
            template = self.parse(text, name)
            template["path"] = path
            _TEMPLATE_CACHE[path] = (stat_result.st_mtime_ns, stat_result.st_size, template)
            _TEMPLATE_CACHE.move_to_end(path)
            while len(_TEMPLATE_CACHE) > _TEMPLATE_CACHE_LIMIT:
                oldest = next(iter(_TEMPLATE_CACHE))
                del _TEMPLATE_CACHE[oldest]
            return template

    def parse(self, text: str, name: str) -> dict:
        return _build_template(text, name)


def _build_template(text: str, name: str) -> dict:
    try:
        nodes, _stop, _index = _parse(text)
    except TemplateError as error:
        message = str(error)
        raise TemplateError(f"web.render: {name}: {message}") from None
    extends = None
    for node in nodes:
        if isinstance(node, _Extends):
            extends = node.path
            break
    blocks = {}

    def collect(items):
        for item in items:
            if isinstance(item, _Block):
                blocks[item.name] = item
            elif isinstance(item, _If):
                for _cond, body in item.branches:
                    collect(body)
            elif isinstance(item, _For):
                collect(item.body)

    collect(nodes)
    return {"nodes": nodes, "extends": extends, "blocks": blocks, "name": name, "dir": os.path.dirname(name)}


@lru_cache(maxsize=256)
def _parse_inline(template: str) -> dict:
    """Parse an inline template once; rendered output is never cached."""
    return _build_template(template, "<inline>")


def _merge_templates(loader: _TemplateLoader, template: dict):
    """Follow extends and merge blocks. Returns (root_nodes, blocks, root_name)."""
    blocks = dict(template["blocks"])
    current = template
    seen = {current["name"]}
    while current["extends"]:
        parent_name = os.path.normpath(os.path.join(current["dir"], current["extends"]))
        if parent_name in seen:
            raise TemplateError(f"web.render: circular template inheritance through '{parent_name}'.")
        seen.add(parent_name)
        parent = loader.load(parent_name)
        for name, block in parent["blocks"].items():
            blocks.setdefault(name, block)
        current = parent
    return current["nodes"], blocks, current["name"]


def _loop_plan(variables, body):
    """Precompute field reads for simple row templates. Never evaluate user code."""
    if len(variables) != 1 or variables[0] == "loop":
        return None
    plan = []
    for node in body:
        if isinstance(node, _Text):
            plan.append((0, node.text, None))
            continue
        if isinstance(node, _Output) and not node.filters:
            expression, kind, literal = node.expr, 1, None
        elif isinstance(node, _If) and len(node.branches) == 1:
            expression, branch = node.branches[0]
            if not expression or len(branch) != 1 or not isinstance(branch[0], _Text):
                return None
            kind, literal = 2, branch[0].text
        else:
            return None
        try:
            path, _ = _compile_expression(expression)
        except SyntaxError:
            return None  # Report invalid expressions only when reached.
        if not path or len(path) != 2 or path[0] != variables[0]:
            return None
        plan.append((kind, path[1], literal))
    return tuple(plan)


def _render_row(plan, item, parts):
    # Revert to the normal evaluator on missing strict fields for line errors.
    start = len(parts)
    for kind, field, literal in plan:
        if kind == 0:
            parts.append(field)
        elif kind == 1:
            if field not in item:
                del parts[start:]
                return False
            value = item[field]
            parts.append(_html.escape(value if type(value) is str else _stringify(value)))
        elif item.get(field):
            parts.append(literal)
    return True


def _render_nodes(nodes, context, loader, blocks, active_blocks=None, include_stack=None) -> str:
    active_blocks = set() if active_blocks is None else active_blocks
    include_stack = () if include_stack is None else include_stack
    parts: list[str] = []
    for node in nodes:
        if isinstance(node, _Text):
            parts.append(node.text)
        elif isinstance(node, _Output):
            parts.append(_render_output(node, context))
        elif isinstance(node, _Extends):
            continue
        elif isinstance(node, _Include):
            include_name = node.path
            template = loader.load(include_name)
            include_path = template["path"]
            if include_path in include_stack:
                raise TemplateError(f"web.render: circular template include through '{include_name}'.")
            root_nodes, include_blocks, _root_name = _merge_templates(loader, template)
            parts.append(
                _render_nodes(
                    root_nodes, context, loader, include_blocks, active_blocks, include_stack + (include_path,)
                )
            )
        elif isinstance(node, _If):
            for condition, body in node.branches:
                if condition is None or bool(_evaluate(condition, context, False, node.line)):
                    parts.append(_render_nodes(body, context, loader, blocks, active_blocks, include_stack))
                    break
        elif isinstance(node, _For):
            iterable = _evaluate(node.iterable, context, False, node.line)
            if iterable is _MISSING or iterable is None:
                items: Any = []
            elif isinstance(iterable, dict):
                items = iterable.items() if len(node.variables) == 2 else iterable.keys()
            elif isinstance(iterable, (list, tuple, str, range, BiboSet)):
                items = iterable
            else:
                items = []
            total = len(items)
            if total == 0 and node.else_body is not None:
                parts.append(_render_nodes(node.else_body, context, loader, blocks, active_blocks, include_stack))
            child = dict(context)
            for index, item in enumerate(items):
                if node.plan and type(item) is dict and _render_row(node.plan, item, parts):
                    continue
                if len(node.variables) == 1:
                    child[node.variables[0]] = item
                else:
                    try:
                        first, second = item
                    except Exception:
                        raise TemplateError(
                            f"line {node.line}: template 'for' with two variables needs [key, value] items."
                        ) from None
                    child[node.variables[0]] = first
                    child[node.variables[1]] = second
                child["loop"] = {
                    "index": index + 1,
                    "index0": index,
                    "first": index == 0,
                    "last": index == total - 1,
                    "length": total,
                }
                parts.append(_render_nodes(node.body, child, loader, blocks, active_blocks, include_stack))
        elif isinstance(node, _Block):
            # Inside an overridden block, use the override once to avoid recursion.
            if node.name in blocks and node.name not in active_blocks:
                override = blocks[node.name]
                active_blocks.add(node.name)
                try:
                    parts.append(_render_nodes(override.body, context, loader, blocks, active_blocks, include_stack))
                finally:
                    active_blocks.discard(node.name)
            else:
                parts.append(_render_nodes(node.body, context, loader, blocks, active_blocks, include_stack))
    return "".join(parts)


def render_string(template: str, values: dict, templates_dir: str = ".") -> str:
    if not isinstance(template, str):
        raise TemplateError("web.render needs a template string.")
    if not isinstance(values, dict):
        raise TemplateError("web.render needs a map of values.")
    loader = _TemplateLoader(templates_dir)
    try:
        parsed = _parse_inline(template)
        blocks = dict(parsed["blocks"])
        text = _render_nodes(parsed["nodes"], dict(values), loader, blocks)
    except TemplateError as error:
        message = str(error)
        if message.startswith("web.render: <inline>:"):
            message = message.replace("web.render: <inline>: ", "")
        raise TemplateError(message) from None
    # Inline templates report errors without a file name; keep existing friendly text.
    return text


def render_file(name: str, values: dict, templates_dir: str = ".") -> str:
    if not isinstance(name, str):
        raise TemplateError("web.render_file needs a template name as a string.")
    if not isinstance(values, dict):
        raise TemplateError("web.render_file needs a map of values.")
    loader = _TemplateLoader(templates_dir)
    template = loader.load(name)
    root_nodes, blocks, _root_name = _merge_templates(loader, template)
    try:
        include_root = template.get("path") or loader.resolve(name)
        return _render_nodes(root_nodes, dict(values), loader, blocks, None, (include_root,))
    except TemplateError as error:
        message = str(error)
        if message.startswith("line "):
            raise TemplateError(f"web.render: {name}: {message}") from None
        raise
