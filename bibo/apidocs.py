"""Local Python API documentation for the Bibo package (``bibo docs api``).

The module list comes from the installed ``bibo`` package. Each module page
shows its docstring, public functions and public classes with signatures and
docstrings. The server binds to 127.0.0.1 only and also serves the offline
manual on the same port, so the "Manual" link works without a second process.
"""

from __future__ import annotations

import html
import importlib
import inspect
import pathlib
import pkgutil
import re
import sys
import urllib.parse
import webbrowser
from typing import Any, Optional, TextIO

import bibo

from .manual import (
    _ICON,
    _SIDEBAR_SCRIPT,
    _STYLE,
    DocCatalog,
    ManualServer,
    _ManualHandler,
)

API_USAGE = """Browse the Python API reference of the installed bibo package.

Usage:
  bibo docs api [module] [options]

Arguments:
  module             Open a module page directly (for example: runtime, vm, repl)

Options:
  --port N           Port for the local server (default: 0, any free port)
  --no-browser       Do not open the default browser
  --docs-dir DIR     Docs folder used for the manual pages on the same server
  -h, --help         Show this help

The server listens on 127.0.0.1 only and stops with Ctrl+C. Modules listed
are the Python source modules of the bibo package, not Bibo standard library
modules such as math or web.
"""

_API_EXTRA_CSS = """
.api-item { margin: 1.6em 0 0; padding-top: 1.1em; border-top: 1px solid var(--line); }
.api-item:first-of-type { border-top: 0; padding-top: 0; }
.api-item h3 { margin: 0 0 0.4em; font-size: 1.2rem; }
.api-item h3 code { font-size: 0.95em; background: transparent; padding: 0; }
.api-signature { display: block; margin: 0 0 0.5em; padding: 9px 12px; border-radius: 7px; background: var(--pre-bg); color: var(--pre-text); font: 0.92rem/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; overflow-x: auto; white-space: pre-wrap; overflow-wrap: anywhere; }
.api-doc p { margin: 0.45em 0; }
.api-doc h2 { margin-top: 1.8em; }
.api-method { margin: 1em 0 0 1.1em; padding-left: 0.9em; border-left: 3px solid var(--line); }
.api-method h4 { margin: 0.6em 0 0.3em; font-size: 0.95rem; }
.api-empty { color: var(--muted); font-style: italic; }
.api-meta { color: var(--muted); font-size: 0.9em; margin-top: -0.4em; }
.api-list { display: grid; gap: 10px; margin: 1.2em 0 0; padding: 0; list-style: none; }
.api-list li { padding: 1rem 0; border-bottom: 1px solid var(--line); }
.api-list a { font-weight: 600; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.api-list p { margin: 3px 0 0; color: var(--muted); font-size: 0.93em; }
"""


def module_names() -> list[str]:
    """Return the short names of all modules in the bibo package."""
    return sorted(info.name for info in pkgutil.iter_modules(bibo.__path__))


def module_path_name(name: str) -> str:
    return f"bibo.{name}"


def _module_doc(module: Any) -> str:
    doc = module.__doc__ or ""
    return doc.strip()


def module_summary(name: str) -> str:
    try:
        module = importlib.import_module(module_path_name(name))
    except Exception as error:  # noqa: BLE001
        return f"Could not import this module: {error}"
    doc = _module_doc(module)
    if not doc:
        return "No module docstring."
    return doc.splitlines()[0].strip()


def _clean_docstring(text: str) -> str:
    """Dedent a raw docstring like inspect.cleandoc, preserving relative indentation."""
    lines = text.expandtabs().splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ""
    first = lines[0].strip()
    rest = lines[1:]
    margin = min((len(line) - len(line.lstrip()) for line in rest if line.strip()), default=0)
    cleaned = [first] + [line[margin:] if line.strip() else "" for line in rest]
    return "\n".join(cleaned)


def render_docstring(text: str) -> str:
    """Render a plain docstring as safe HTML paragraphs, lists and code blocks."""
    doc = _clean_docstring(text or "").strip()
    if not doc:
        return ""
    out: list[str] = []
    for block in re.split(r"\n\s*\n", doc):
        lines = block.splitlines()
        nonempty = [line for line in lines if line.strip()]
        if not nonempty:
            continue
        if all(re.match(r"^\s*[-*]\s+", line) for line in nonempty):
            items = [re.sub(r"^\s*[-*]\s+", "", line) for line in nonempty]
            out.append("<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in items) + "</ul>")
            continue
        if all(re.match(r"^\s*\d+[.)]\s+", line) for line in nonempty):
            items = [re.sub(r"^\s*\d+[.)]\s+", "", line) for line in nonempty]
            out.append("<ol>" + "".join(f"<li>{html.escape(item)}</li>" for item in items) + "</ol>")
            continue
        if all(line.startswith(("    ", "\t")) for line in nonempty):
            code_lines = [line[4:] if line.startswith("    ") else line.lstrip("\t") for line in lines]
            out.append("<pre><code>" + html.escape("\n".join(code_lines).strip("\n")) + "</code></pre>")
            continue
        prose = " ".join(line.strip() for line in nonempty)
        out.append(f"<p>{html.escape(prose)}</p>")
    return "\n".join(out)


def _signature(obj: Any) -> str:
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return "(...)"


def _class_methods(cls: type) -> list[tuple[str, Any]]:
    methods: list[tuple[str, Any]] = []
    for name, member in inspect.getmembers(cls):
        if name.startswith("_"):
            continue
        if not (inspect.isfunction(member) or inspect.ismethod(member)):
            continue
        qualname = getattr(member, "__qualname__", "")
        if not qualname.startswith(cls.__qualname__ + "."):
            continue
        if getattr(member, "__module__", None) != cls.__module__:
            continue
        methods.append((name, member))
    return sorted(methods, key=lambda item: item[0])


def _api_members(name: str) -> tuple[Any, list[tuple[str, Any]], list[tuple[str, type]]]:
    module = importlib.import_module(module_path_name(name))
    functions: list[tuple[str, Any]] = []
    classes: list[tuple[str, type]] = []
    for member_name, member in inspect.getmembers(module):
        if member_name.startswith("_"):
            continue
        if getattr(member, "__module__", None) != module.__name__:
            continue
        if inspect.isfunction(member):
            functions.append((member_name, member))
        elif inspect.isclass(member):
            classes.append((member_name, member))
    return module, sorted(functions, key=lambda item: item[0]), sorted(classes, key=lambda item: item[0])


def _api_page_shell(title: str, body: str, active: str, catalog: Optional[DocCatalog]) -> str:
    modules = module_names()
    sidebar = ['<nav class="sidebar" aria-label="API modules"><details open><summary>Python modules</summary><ul>']
    for name in modules:
        css = ' class="active"' if name == active else ""
        sidebar.append(f'<li><a href="/api/{urllib.parse.quote(name)}"{css}>{html.escape(name)}</a></li>')
    sidebar.append("</ul></details></nav>" + _SIDEBAR_SCRIPT)
    manual_link = '<a class="lang-link" href="/en/">Manual</a>' if catalog is not None else ""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"{_ICON}"
        f"<title>{html.escape(title)} · Bibo API</title>\n"
        '<link rel="stylesheet" href="/style.css">\n'
        "</head>\n<body>\n"
        '<header class="topbar"><a class="brand" href="/api">Bibo <span>API</span></a>'
        '<div class="top-links">' + manual_link
        + '<a href="https://github.com/axdeshwid/bibo" rel="noopener">GitHub</a></div></header>\n'
        '<div class="layout">\n' + "\n".join(sidebar)
        + '\n<main class="content">\n<article class="doc api-doc">\n' + body
        + "\n</article>\n</main>\n</div>\n"
        '<footer class="site-footer">Bibo API · generated locally from the installed bibo package</footer>\n'
        "</body>\n</html>\n"
    )


def render_api_index(catalog: Optional[DocCatalog] = None) -> str:
    modules = module_names()
    items = []
    for name in modules:
        summary = module_summary(name)
        items.append(
            f'<li><a href="/api/{urllib.parse.quote(name)}">bibo.{html.escape(name)}</a>'
            f"<p>{html.escape(summary)}</p></li>"
        )
    body = (
        "<h1>Bibo Python API</h1>\n"
        f'<p class="api-meta">{len(modules)} modules in the <code>bibo</code> package (version '
        f"{html.escape(getattr(bibo, '__version__', '?'))}). Each page lists public functions and classes "
        "defined in that module with their signatures and docstrings.</p>\n"
        '<ul class="api-list">\n' + "\n".join(items) + "\n</ul>"
    )
    return _api_page_shell("Python API", body, "", catalog)


def render_module_page(name: str, catalog: Optional[DocCatalog] = None) -> Optional[str]:
    if name not in module_names():
        return None
    try:
        module, functions, classes = _api_members(name)
    except Exception as error:  # noqa: BLE001
        body = (
            f"<h1>bibo.{html.escape(name)}</h1>\n"
            f'<p class="api-empty">Could not import this module: {html.escape(str(error))}</p>'
        )
        return _api_page_shell(f"bibo.{name}", body, name, catalog)
    try:
        source_rel = (
            f"bibo/{pathlib.Path(module.__file__).name}"
            if getattr(module, "__file__", None)
            else f"bibo/{name}.py"
        )
    except Exception:  # noqa: BLE001
        source_rel = f"bibo/{name}.py"
    parts = [f"<h1>bibo.{html.escape(name)}</h1>"]
    parts.append(
        f'<p class="api-meta">Source: <a href="https://github.com/axdeshwid/bibo/blob/main/{html.escape(source_rel)}">'
        f"{html.escape(source_rel)}</a></p>"
    )
    doc_html = render_docstring(_module_doc(module))
    if doc_html:
        parts.append(doc_html)
    parts.append(f"<h2>Functions ({len(functions)})</h2>")
    if functions:
        for function_name, function in functions:
            anchor = f"bibo.{name}.{function_name}"
            parts.append(f'<section class="api-item" id="{html.escape(anchor, quote=True)}">')
            parts.append(f'<h3><code>{html.escape(function_name)}</code></h3>')
            parts.append(
                f'<div class="api-signature">{html.escape(function_name + _signature(function))}</div>'
            )
            doc = render_docstring(function.__doc__ or "")
            if doc:
                parts.append(doc)
            parts.append("</section>")
    else:
        parts.append('<p class="api-empty">No public functions defined in this module.</p>')
    parts.append(f"<h2>Classes ({len(classes)})</h2>")
    if classes:
        for class_name, cls in classes:
            anchor = f"bibo.{name}.{class_name}"
            parts.append(f'<section class="api-item" id="{html.escape(anchor, quote=True)}">')
            parts.append(f'<h3><code>{html.escape(class_name)}</code></h3>')
            parts.append(f'<div class="api-signature">{html.escape(class_name + _signature(cls))}</div>')
            doc = render_docstring(cls.__doc__ or "")
            if doc:
                parts.append(doc)
            methods = _class_methods(cls)
            if methods:
                parts.append("<div class=\"api-methods\">")
                for method_name, method in methods:
                    parts.append('<div class="api-method">')
                    parts.append(
                        f"<h4><code>{html.escape(method_name + _signature(method))}</code></h4>"
                    )
                    method_doc = render_docstring(method.__doc__ or "")
                    if method_doc:
                        parts.append(method_doc)
                    parts.append("</div>")
                parts.append("</div>")
            parts.append("</section>")
    else:
        parts.append('<p class="api-empty">No public classes defined in this module.</p>')
    return _api_page_shell(f"bibo.{name}", "\n".join(parts), name, catalog)


class _ApiHandler(_ManualHandler):
    def _handle(self, head: bool) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        segments = [urllib.parse.unquote(segment) for segment in parsed.path.split("/") if segment]
        catalog: Optional[DocCatalog] = getattr(self.server, "catalog", None)
        if segments == ["style.css"]:
            self._send(200, _STYLE + _API_EXTRA_CSS, "text/css; charset=utf-8", head=head)
            return
        if segments[:1] == ["api"]:
            if len(segments) == 1 or (len(segments) == 2 and segments[1] in ("", "index", "index.html")):
                self._send(200, render_api_index(catalog), head=head)
                return
            if len(segments) == 2:
                name = segments[1]
                if name.endswith(".html"):
                    name = name[:-5]
                page = render_module_page(name, catalog)
                if page is not None:
                    self._send(200, page, head=head)
                    return
                self._send(404, self._api_not_found(name), head=head)
                return
            self._send(404, self._api_not_found(segments[-1]), head=head)
            return
        if catalog is None:
            self._send(404, "<!DOCTYPE html><title>Bibo</title><p>Page not found.</p>", head=head)
            return
        super()._handle(head)

    @staticmethod
    def _api_not_found(name: str) -> str:
        return (
            "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<title>Module not found · Bibo API</title><link rel=\"stylesheet\" href=\"/style.css\"></head>"
            "<body><main class=\"content\"><article class=\"doc\">"
            f"<h1>Module not found</h1><p><code>{html.escape(name)}</code> is not a module in the bibo package.</p>"
            '<p><a href="/api">Back to the module index</a></p></article></main></body></html>\n'
        )


class ApiServer(ManualServer):
    """Local server for the API docs and the manual, bound to 127.0.0.1."""

    def __init__(self, port: int, catalog: Optional[DocCatalog]) -> None:
        super().__init__(port, catalog)  # type: ignore[arg-type]
        self.RequestHandlerClass = _ApiHandler


def serve_api(catalog: Optional[DocCatalog], port: int = 0, open_browser: bool = True, module: Optional[str] = None, stdout: TextIO = sys.stdout) -> int:
    if module is not None and module not in module_names():
        print(f"Error: unknown bibo module '{module}'.", file=sys.stderr)
        return 2
    try:
        server = ApiServer(port, catalog)
    except OSError as error:
        print(f"Error: could not start the API docs server: {error}", file=sys.stderr)
        return 2
    actual_port = server.server_address[1]
    path = f"/api/{urllib.parse.quote(module)}" if module else "/api"
    url = f"http://127.0.0.1:{actual_port}{path}"
    print(f"Bibo API docs: {url}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


def run_api_command(arguments: list[str]) -> int:
    from .manual import default_docs_dir

    port = 0
    open_browser = True
    module: Optional[str] = None
    docs_dir_arg: Optional[str] = None
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if token in ("-h", "--help"):
            print(API_USAGE, end="")
            return 0
        if token == "--port":
            if index + 1 >= len(arguments):
                print("Error: --port needs a number between 0 and 65535.", file=sys.stderr)
                return 2
            try:
                port = int(arguments[index + 1])
            except ValueError:
                print("Error: --port needs a number between 0 and 65535.", file=sys.stderr)
                return 2
            if port < 0 or port > 65535:
                print("Error: --port must be between 0 and 65535.", file=sys.stderr)
                return 2
            index += 2
            continue
        if token == "--no-browser":
            open_browser = False
            index += 1
            continue
        if token == "--docs-dir":
            if index + 1 >= len(arguments):
                print("Error: --docs-dir needs a folder.", file=sys.stderr)
                return 2
            docs_dir_arg = arguments[index + 1]
            index += 2
            continue
        if token.startswith("-"):
            print(f"Error: unknown option for 'bibo docs api': {token}", file=sys.stderr)
            print(API_USAGE, file=sys.stderr)
            return 2
        if module is not None:
            print("Error: bibo docs api takes at most one module name.", file=sys.stderr)
            return 2
        module = token
        index += 1
    if module is not None and module not in module_names():
        print(f"Error: unknown bibo module '{module}'. Run 'bibo docs api' to list the modules.", file=sys.stderr)
        return 2
    docs_dir = pathlib.Path(docs_dir_arg).expanduser() if docs_dir_arg else default_docs_dir()
    catalog: Optional[DocCatalog] = None
    if docs_dir is not None and docs_dir.is_dir():
        try:
            catalog = DocCatalog(docs_dir)
        except OSError:
            catalog = None
    return serve_api(catalog, port=port, open_browser=open_browser, module=module)
