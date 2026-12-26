"""Python helpers behind Bibo's `web` standard library module.

The user-facing API lives in bibo/lib/web.bibo (routing, templates, responses).
This module only does the things Python's standard library does well:
parsing HTTP requests and query strings, JSON, HTML escaping, a small local
HTTP server and an HTTP client. Everything here uses the standard library and
is imported lazily, so programs that do not import `web` pay nothing for it.
"""

from __future__ import annotations

import html as _html
import json
import urllib.error
import urllib.parse
import urllib.request

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_value


def _need_string(value, what: str, line: int, col: int) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(f"web needs {what} as a string, but got {format_value(value)}.", line, col)
    return value


def _header_map(headers, line: int, col: int) -> dict[str, str]:
    if not isinstance(headers, dict):
        raise BiboRuntimeError("web needs headers as a map of strings.", line, col)
    result: dict[str, str] = {}
    for key, value in headers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise BiboRuntimeError("web headers must be a map from string names to string values.", line, col)
        result[key.lower()] = value
    return result


def _pairs_to_map(pairs: list[tuple[str, str]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in pairs:
        result[key] = value
    return result


def _parse_json_body(body: str, content_type: str):
    stripped = body.strip()
    if not stripped:
        return None
    looks_like_json = stripped[:1] in ("{", "[", '"')
    if "json" in content_type.lower() or looks_like_json:
        try:
            return json.loads(stripped)
        except (ValueError, TypeError):
            return None
    return None


def make_request(method: str, target: str, body: str, headers: dict[str, str]) -> dict:
    """Build the request map Bibo handlers receive."""
    parts = urllib.parse.urlsplit(target)
    path = urllib.parse.unquote(parts.path) or "/"
    query = _pairs_to_map(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    content_type = headers.get("content-type", "")
    form: dict[str, str] = {}
    if "application/x-www-form-urlencoded" in content_type.lower() and body:
        form = _pairs_to_map(urllib.parse.parse_qsl(body, keep_blank_values=True))
    return {
        "method": method.upper(),
        "path": path,
        "query": query,
        "params": {},
        "headers": headers,
        "body": body,
        "form": form,
        "json": _parse_json_body(body, content_type),
    }


# --- private built-ins called from bibo/lib/web.bibo -------------------------

def builtin_request(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 4)
    method = _need_string(args[0], "the method", line, col)
    target = _need_string(args[1], "the path", line, col)
    body = _need_string(args[2], "the request body", line, col)
    headers = _header_map(args[3], line, col)
    return make_request(method.strip().upper(), target, body, headers)


def builtin_escape(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    return _html.escape(format_value(args[0]), quote=True)


def builtin_json_encode(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    try:
        return json.dumps(args[0], ensure_ascii=False)
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"web.json cannot convert this value to JSON: {error}.", line, col) from None


def _response_map(result, line: int, col: int) -> tuple[int, dict[str, str], str]:
    if isinstance(result, str):
        return 200, {"Content-Type": "text/html; charset=utf-8"}, result
    if not isinstance(result, dict):
        raise BiboRuntimeError(
            "A web handler must return text or a response map such as web.html(...) or web.json(...).",
            line,
            col,
        )
    status = result.get("status", 200)
    if type(status) is not int or not (100 <= status <= 599):
        raise BiboRuntimeError("A web response status must be a whole number from 100 to 599.", line, col)
    headers = result.get("headers", {})
    if not isinstance(headers, dict):
        raise BiboRuntimeError("A web response headers value must be a map of strings.", line, col)
    clean_headers: dict[str, str] = {}
    for key, value in headers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise BiboRuntimeError("Response headers must map strings to strings.", line, col)
        clean_headers[key] = value
    if not any(key.lower() == "content-type" for key in clean_headers):
        clean_headers["Content-Type"] = "text/html; charset=utf-8"
    body = result.get("body", "")
    if not isinstance(body, str):
        body = format_value(body)
    return status, clean_headers, body


def builtin_serve(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    app = args[0]
    port = args[1]
    dispatch = args[2]
    if type(port) is not int or not isinstance(port, int) or isinstance(port, bool) or not (1 <= port <= 65535):
        raise BiboRuntimeError("web.serve needs a port number from 1 to 65535.", line, col)
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        server_version = "BiboWeb"

        def log_message(self, format, *values) -> None:  # noqa: A002 - stdlib method name
            return

        def _handle(self) -> None:
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                length = 0
            raw = self.rfile.read(length) if length > 0 else b""
            body = raw.decode("utf-8", errors="replace")
            headers = {key.lower(): value for key, value in self.headers.items()}
            request = make_request(self.command, self.path, body, headers)
            try:
                response = engine.call_function(dispatch, [app, request], line, col)
                status, response_headers, response_body = _response_map(response, line, col)
            except Exception as error:  # keep the server alive when one handler fails
                message = getattr(error, "message", None) or str(error)
                status = 500
                response_headers = {"Content-Type": "text/plain; charset=utf-8"}
                response_body = "500 - " + message
            data = response_body.encode("utf-8")
            self.send_response(status)
            for key, value in response_headers.items():
                if key.lower() == "content-length":
                    continue
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        do_GET = _handle
        do_POST = _handle
        do_PUT = _handle
        do_PATCH = _handle
        do_DELETE = _handle
        do_HEAD = _handle
        do_OPTIONS = _handle

    try:
        server = HTTPServer(("127.0.0.1", port), Handler)
    except OSError as error:
        reason = error.strerror or str(error)
        raise BiboRuntimeError(f"web.serve could not listen on port {port}: {reason}.", line, col) from None
    engine.write(f"Bibo web server: http://127.0.0.1:{port}\n")
    engine.flush()
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return None


def builtin_fetch(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 4)
    url = _need_string(args[0], "a URL", line, col)
    method = _need_string(args[1], "the method", line, col).strip().upper()
    body = _need_string(args[2], "the request body", line, col)
    headers = _header_map(args[3], line, col)
    request = urllib.request.Request(
        url, data=body.encode("utf-8") if body else None, headers=headers, method=method
    )
    try:
        response = urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        status = error.code
        raw_headers = error.headers
        raw_body = error.read()
    except (urllib.error.URLError, OSError, ValueError) as error:
        reason = getattr(error, "reason", None) or str(error)
        raise BiboRuntimeError(f"web.fetch could not reach '{url}': {reason}.", line, col) from None
    else:
        status = response.status
        raw_headers = response.headers
        raw_body = response.read()
        response.close()
    headers_map = {key.lower(): value for key, value in raw_headers.items()} if raw_headers else {}
    charset = raw_headers.get_content_charset() if raw_headers is not None else None
    text = raw_body.decode(charset or "utf-8", errors="replace")
    return {
        "status": status,
        "headers": headers_map,
        "body": text,
        "json": _parse_json_body(text, headers_map.get("content-type", "")),
    }
