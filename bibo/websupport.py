"""Python helpers behind Bibo's `web` standard library module.

The user-facing API lives in bibo/lib/web.bibo (routing, templates, responses,
sessions, middleware). This module only does the things Python's standard
library does well: parsing HTTP requests, query strings, forms, multipart
uploads and JSON, HTML escaping, cookies and sessions, static files, a small
local HTTP server and an HTTP client. Everything here uses the standard
library and is imported lazily, so programs that do not import `web` pay
nothing for it.
"""

from __future__ import annotations

import hashlib
import hmac
import html as _html
import json
import mimetypes
import os
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request
from email import policy as _email_policy
from email.parser import BytesParser
from http.cookies import SimpleCookie

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_value

_COOKIE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")
_SESSION_ID = re.compile(r"^[a-f0-9]{32}$")
_SESSION_MAX_AGE = 7 * 24 * 60 * 60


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


def _parse_cookies(header: str) -> dict[str, str]:
    jar = SimpleCookie()
    try:
        jar.load(header)
    except Exception:
        return {}
    return {key: urllib.parse.unquote(morsel.value) for key, morsel in jar.items()}


def _parse_multipart(raw: bytes, content_type: str) -> tuple[dict[str, str], dict]:
    form: dict[str, str] = {}
    files: dict[str, dict] = {}
    try:
        header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1")
        message = BytesParser(policy=_email_policy.default).parsebytes(header + raw)
        if not message.is_multipart():
            return form, files
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if name is None:
                continue
            payload = part.get_payload(decode=True) or b""
            filename = part.get_filename()
            if filename is not None:
                files[name] = {
                    "filename": os.path.basename(filename) or "upload",
                    "content_type": part.get_content_type(),
                    "size": len(payload),
                    "data": payload,
                }
            else:
                charset = part.get_content_charset() or "utf-8"
                try:
                    form[name] = payload.decode(charset, errors="replace")
                except LookupError:
                    form[name] = payload.decode("utf-8", errors="replace")
    except Exception:
        return form, files
    return form, files


def make_request(method: str, target: str, body, headers: dict[str, str], client: str = "local") -> dict:
    """Build the request map Bibo handlers receive."""
    if isinstance(body, (bytes, bytearray)):
        raw = bytes(body)
        body_text = raw.decode("utf-8", errors="replace")
    else:
        body_text = body if isinstance(body, str) else str(body)
        raw = body_text.encode("utf-8")
    parts = urllib.parse.urlsplit(target)
    path = urllib.parse.unquote(parts.path) or "/"
    query = _pairs_to_map(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    content_type = headers.get("content-type", "")
    form: dict[str, str] = {}
    files: dict[str, dict] = {}
    if "multipart/form-data" in content_type.lower():
        form, files = _parse_multipart(raw, content_type)
    elif "application/x-www-form-urlencoded" in content_type.lower() and body_text:
        form = _pairs_to_map(urllib.parse.parse_qsl(body_text, keep_blank_values=True))
    return {
        "method": method.upper(),
        "path": path,
        "url": target,
        "query": query,
        "params": {},
        "headers": headers,
        "cookies": _parse_cookies(headers.get("cookie", "")),
        "body": body_text,
        "form": form,
        "json": _parse_json_body(body_text, content_type),
        "files": files,
        "client": client,
        "host": headers.get("host", ""),
        "scheme": "http",
    }


# --- private built-ins called from bibo/lib/web.bibo -------------------------

def builtin_request(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 4)
    method = _need_string(args[0], "the method", line, col)
    target = _need_string(args[1], "the path", line, col)
    body = args[2]
    if not isinstance(body, str):
        body = _need_string(body, "the request body", line, col)
    headers = _header_map(args[3], line, col)
    return make_request(method.strip().upper(), target, body, headers)


def builtin_body_size(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    body = args[0]
    if isinstance(body, (bytes, bytearray)):
        return len(body)
    if isinstance(body, str):
        return len(body.encode("utf-8"))
    return 0


def builtin_secret_token(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    return secrets.token_urlsafe(32)


def builtin_tokens_match(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    left, right = args
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def builtin_password_hash(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    password = _need_string(args[0], "a password", line, col)
    iterations = args[1]
    if type(iterations) is not int or isinstance(iterations, bool) or not (1000 <= iterations <= 10_000_000):
        raise BiboRuntimeError(
            "web.password_hash needs a whole number of iterations between 1000 and 10000000.", line, col
        )
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def builtin_verify_password(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    password = _need_string(args[0], "a password", line, col)
    stored = _need_string(args[1], "a stored password hash", line, col)
    parts = stored.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256" or not parts[1].isdigit():
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    if iterations < 1000 or iterations > 10_000_000 or len(salt) != 16 or len(expected) != 32:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(digest, expected)


def builtin_escape(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    return _html.escape(format_value(args[0]), quote=True)


def builtin_json_encode(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    try:
        return json.dumps(args[0], ensure_ascii=False)
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"web.json cannot convert this value to JSON: {error}.", line, col) from None


def builtin_json_parse(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    source = args[0]
    if not isinstance(source, str):
        raise BiboRuntimeError("web.json_parse needs JSON text as a string.", line, col)
    try:
        return json.loads(source)
    except json.JSONDecodeError as error:
        raise BiboRuntimeError(
            f"web.json_parse could not read JSON at line {error.lineno}, column {error.colno}: {error.msg}.",
            line,
            col,
        ) from None


def builtin_today(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 0)
    import datetime

    return datetime.date.today().isoformat()


def builtin_render(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    template = _need_string(args[0], "a template string", line, col)
    values = args[1]
    if not isinstance(values, dict):
        raise BiboRuntimeError("web.render needs a map of values.", line, col)
    directory = _need_string(args[2], "the templates folder", line, col)
    from .webtemplate import TemplateError, render_string

    try:
        return render_string(template, values, directory)
    except TemplateError as error:
        raise BiboRuntimeError(str(error), line, col) from None


def builtin_render_file(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    filename = _need_string(args[0], "a template name", line, col)
    values = args[1]
    if not isinstance(values, dict):
        raise BiboRuntimeError("web.render_file needs a map of values.", line, col)
    directory = _need_string(args[2], "the templates folder", line, col)
    from .webtemplate import TemplateError, render_file

    try:
        return render_file(filename, values, directory)
    except TemplateError as error:
        raise BiboRuntimeError(str(error), line, col) from None


def builtin_cookie(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 6)
    cookie_name = _need_string(args[0], "a cookie name", line, col).strip()
    if not _COOKIE_NAME.match(cookie_name):
        raise BiboRuntimeError("A cookie name may only contain letters, digits, '_', '-' and '.'.", line, col)
    value = format_value(args[1])
    max_age = args[2]
    if max_age is not None:
        if type(max_age) is not int or max_age < 0:
            raise BiboRuntimeError("A cookie max_age must be a whole number of seconds or null.", line, col)
    path = _need_string(args[3], "the cookie path", line, col)
    if not path.startswith("/"):
        raise BiboRuntimeError("A cookie path must start with '/'.", line, col)
    http_only = args[4]
    if not isinstance(http_only, bool):
        raise BiboRuntimeError("The http_only cookie option must be true or false.", line, col)
    same_site = _need_string(args[5], "the SameSite cookie option", line, col).strip().capitalize()
    if same_site not in ("Lax", "Strict", "None", ""):
        raise BiboRuntimeError("SameSite must be 'Lax', 'Strict', 'None' or an empty string.", line, col)
    parts = [f"{cookie_name}={urllib.parse.quote(value, safe='')}"]
    if max_age is not None:
        parts.append(f"Max-Age={max_age}")
    parts.append(f"Path={path}")
    if http_only:
        parts.append("HttpOnly")
    if same_site:
        parts.append(f"SameSite={same_site}")
    return "; ".join(parts)


def _session_id(token: str, secret: str) -> str | None:
    if not token or "." not in token:
        return None
    sid, signature = token.split(".", 1)
    if not _SESSION_ID.match(sid):
        return None
    expected = hmac.new(secret.encode("utf-8"), sid.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None
    return sid


def _session_cookie(cookie_name: str, token: str, max_age: int) -> str:
    return f"{cookie_name}={token}; Max-Age={max_age}; Path=/; HttpOnly; SameSite=Lax"


def builtin_session_load(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    folder = _need_string(args[0], "a session folder", line, col)
    secret = _need_string(args[1], "a session secret", line, col)
    token = _need_string(args[2], "a session token", line, col)
    sid = _session_id(token, secret)
    if sid is None:
        return {}
    path = os.path.join(os.path.realpath(folder), sid + ".json")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def builtin_session_save(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 5)
    folder = _need_string(args[0], "a session folder", line, col)
    secret = _need_string(args[1], "a session secret", line, col)
    session = args[2]
    if not isinstance(session, dict):
        raise BiboRuntimeError("A session must be a map.", line, col)
    token = _need_string(args[3], "a session token", line, col)
    cookie_name = _need_string(args[4], "a session cookie name", line, col)
    sid = _session_id(token, secret)
    if not session:
        if token:
            return _session_cookie(cookie_name, "", 0)
        return None
    if sid is None:
        sid = secrets.token_hex(16)
    root = os.path.realpath(folder)
    try:
        os.makedirs(root, exist_ok=True)
        path = os.path.join(root, sid + ".json")
        temporary = path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(session, handle, ensure_ascii=False)
        os.replace(temporary, path)
    except (OSError, TypeError, ValueError) as error:
        raise BiboRuntimeError(f"Could not save the session: {error}.", line, col) from None
    signature = hmac.new(secret.encode("utf-8"), sid.encode("ascii"), hashlib.sha256).hexdigest()
    return _session_cookie(cookie_name, sid + "." + signature, _SESSION_MAX_AGE)


def _static_response(folder: str, relpath: str, line: int, col: int) -> dict:
    root = os.path.realpath(folder)
    if not os.path.isdir(root):
        return {
            "status": 404,
            "headers": {"Content-Type": "text/plain; charset=utf-8"},
            "body": f"404 - Static folder '{folder}' was not found.",
        }
    relative = relpath.replace("\\", "/").lstrip("/")
    if relative == "":
        relative = "index.html"
    candidate = os.path.realpath(os.path.join(root, relative.replace("/", os.sep)))
    try:
        if os.path.commonpath([root, candidate]) != root:
            raise ValueError
    except ValueError:
        return {"status": 404, "headers": {"Content-Type": "text/plain; charset=utf-8"}, "body": "404 - File not found"}
    if os.path.isdir(candidate):
        candidate = os.path.join(candidate, "index.html")
    if not os.path.isfile(candidate):
        return {
            "status": 404,
            "headers": {"Content-Type": "text/plain; charset=utf-8"},
            "body": f"404 - File not found: {relpath}",
        }
    content_type = mimetypes.guess_type(candidate)[0] or "application/octet-stream"
    if content_type == "application/javascript":
        content_type = "text/javascript"
    try:
        with open(candidate, "rb") as handle:
            raw = handle.read()
    except OSError:
        return {"status": 404, "headers": {"Content-Type": "text/plain; charset=utf-8"}, "body": "404 - File not found"}
    text_like = (
        content_type.startswith("text/")
        or content_type in ("application/javascript", "application/json", "image/svg+xml", "application/xml")
    )
    if text_like:
        content_type += "; charset=utf-8"
        try:
            body = raw.decode("utf-8")
        except UnicodeDecodeError:
            body = raw
    else:
        body = raw
    return {
        "status": 200,
        "headers": {"Content-Type": content_type, "Cache-Control": "no-cache"},
        "body": body,
    }


def builtin_static(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    folder = _need_string(args[0], "a static folder", line, col)
    relpath = _need_string(args[1], "a static file path", line, col)
    return _static_response(folder, relpath, line, col)


def builtin_save_upload(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 2)
    upload = args[0]
    if not isinstance(upload, dict) or not isinstance(upload.get("data"), (bytes, bytearray)):
        raise BiboRuntimeError("web.save_upload needs a value from req['files'].", line, col)
    path = _need_string(args[1], "a file path", line, col)
    data = bytes(upload["data"])
    try:
        with open(path, "wb") as handle:
            handle.write(data)
    except OSError as error:
        raise BiboRuntimeError(f"Could not save the uploaded file: {error}.", line, col) from None
    return len(data)


def builtin_upload_text(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    upload = args[0]
    if not isinstance(upload, dict) or not isinstance(upload.get("data"), (bytes, bytearray)):
        raise BiboRuntimeError("web.upload_text needs a value from req['files'].", line, col)
    try:
        return bytes(upload["data"]).decode("utf-8")
    except UnicodeDecodeError:
        raise BiboRuntimeError("The uploaded file is not valid UTF-8 text.", line, col) from None


def _response_map(result, line: int, col: int) -> tuple[int, list[tuple[str, str]], bytes]:
    if isinstance(result, str):
        return 200, [("Content-Type", "text/html; charset=utf-8")], result.encode("utf-8")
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
    header_list: list[tuple[str, str]] = []
    has_content_type = False
    for key, value in headers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise BiboRuntimeError("Response headers must map strings to strings.", line, col)
        if key.lower() == "content-type":
            has_content_type = True
        header_list.append((key, value))
    if not has_content_type:
        header_list.append(("Content-Type", "text/html; charset=utf-8"))
    cookies = result.get("set_cookies", [])
    if cookies is not None:
        if not isinstance(cookies, list):
            raise BiboRuntimeError("A web response set_cookies value must be a list of strings.", line, col)
        for cookie in cookies:
            if not isinstance(cookie, str):
                raise BiboRuntimeError("Response cookies must be strings.", line, col)
            header_list.append(("Set-Cookie", cookie))
    body = result.get("body", "")
    if isinstance(body, (bytes, bytearray)):
        data = bytes(body)
    elif isinstance(body, str):
        data = body.encode("utf-8")
    else:
        data = format_value(body).encode("utf-8")
    return status, header_list, data


def builtin_serve(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 3)
    app = args[0]
    port = args[1]
    dispatch = args[2]
    if type(port) is not int or isinstance(port, bool) or not (1 <= port <= 65535):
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
            limit = app.get("max_body_size", 2 * 1024 * 1024) if isinstance(app, dict) else None
            too_large = limit is not None and limit != 0 and length > limit
            if too_large:
                raw = b""
                self.close_connection = True
            else:
                raw = self.rfile.read(length) if length > 0 else b""
            headers = {key.lower(): value for key, value in self.headers.items()}
            client = self.client_address[0] if self.client_address else "local"
            request = make_request(self.command, self.path, raw, headers, client)
            if too_large:
                request["_body_too_large"] = True
            try:
                response = engine.call_function(dispatch, [app, request], line, col)
                status, response_headers, data = _response_map(response, line, col)
            except Exception as error:  # keep the server alive when one handler fails
                message = getattr(error, "message", None) or str(error)
                status = 500
                response_headers = [("Content-Type", "text/plain; charset=utf-8")]
                data = ("500 - " + message).encode("utf-8")
            if isinstance(app, dict) and app.get("log_requests"):
                engine.write(f"{self.command} {self.path} -> {status}\n")
                engine.flush()
            self.send_response(status)
            for key, value in response_headers:
                if key.lower() == "content-length":
                    continue
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
                self.wfile.flush()
            if too_large and length > 0:
                # Drain a bounded part of the rejected body after the response.
                # Closing a socket with unread data can reset the connection on
                # Windows before the client has read the 413 response.
                try:
                    self.connection.settimeout(0.5)
                    remaining = min(length, max(limit or 0, 0) + 65536)
                    while remaining > 0:
                        chunk = self.rfile.read(min(65536, remaining))
                        if not chunk:
                            break
                        remaining -= len(chunk)
                except OSError:
                    pass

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
        raise BiboRuntimeError(
            f"web.serve could not listen on port {port}: {reason}. Try another port such as 8080 or 8765.",
            line,
            col,
        ) from None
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
