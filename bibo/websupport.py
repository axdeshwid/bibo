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

from functools import lru_cache
import os
import time

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_value

_SESSION_MAX_AGE = 7 * 24 * 60 * 60
_SESSION_MIN_MAX_AGE = 60
_SESSION_MAX_ALLOWED_AGE = 366 * 24 * 60 * 60
_SECRET_MIN_LENGTH = 32
_SERVER_TIMEOUT = 15
_COOKIE_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-")
_HEADER_CHARS = frozenset("!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_SESSION_CHARS = frozenset("0123456789abcdef")


def _valid_cookie_name(name: str) -> bool:
    return bool(name) and all(ch in _COOKIE_CHARS for ch in name)


def _valid_header_name(name: str) -> bool:
    return bool(name) and all(ch in _HEADER_CHARS for ch in name)


def _valid_session_id(sid: str) -> bool:
    return len(sid) == 32 and all(ch in _SESSION_CHARS for ch in sid)


def _need_string(value, what: str, line: int, col: int) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(f"web needs {what} as a string, but got {format_value(value)}.", line, col)
    return value


def _has_header_break(value: str) -> bool:
    return "\r" in value or "\n" in value or "\x00" in value


def _header_map(headers, line: int, col: int) -> dict[str, str]:
    if not isinstance(headers, dict):
        raise BiboRuntimeError("web needs headers as a map of strings.", line, col)
    result: dict[str, str] = {}
    for key, value in headers.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise BiboRuntimeError("web headers must be a map from string names to string values.", line, col)
        if not _valid_header_name(key):
            raise BiboRuntimeError("web header names must be valid HTTP header names.", line, col)
        if _has_header_break(value):
            raise BiboRuntimeError("web header values cannot contain line breaks or null characters.", line, col)
        result[key.lower()] = value
    return result


def _pairs_to_map(pairs: list[tuple[str, str]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in pairs:
        result[key] = value
    return result


def _parse_json_body(body: str, content_type: str):
    import json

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
    import urllib.parse
    from http.cookies import SimpleCookie

    jar = SimpleCookie()
    try:
        jar.load(header)
    except Exception:
        return {}
    return {key: urllib.parse.unquote(morsel.value) for key, morsel in jar.items()}


def _parse_multipart(raw: bytes, content_type: str) -> tuple[dict[str, str], dict]:
    from email import policy as _email_policy
    from email.parser import BytesParser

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


def make_request(method: str, target: str, body, headers: dict[str, str], client: str = "local", scheme: str = "http") -> dict:
    """Build the request map Bibo handlers receive."""
    import urllib.parse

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
        "scheme": scheme,
    }


# --- private built-ins called from bibo/lib/web.bibo -------------------------

@lru_cache(maxsize=256)
def _route_parts(pattern: str) -> tuple[str, ...]:
    # Only declared patterns are cached. Never retain request paths or params.
    return tuple(pattern.split("/"))


def _match_route(pattern: str, path: str, parts: list[str]) -> dict | None:
    if pattern == path:
        return {}
    if "{" not in pattern:
        return None
    fields = _route_parts(pattern) if len(pattern) <= 2048 else tuple(pattern.split("/"))
    params = {}
    for index, field in enumerate(fields):
        if len(field) >= 5 and field.startswith("{") and field.endswith("...}"):
            params[field[1:-4]] = "/".join(parts[index:])
            return params
        if index >= len(parts):
            return None
        if len(field) >= 3 and field.startswith("{") and field.endswith("}"):
            params[field[1:-1]] = parts[index]
        elif field != parts[index]:
            return None
    return params if len(fields) == len(parts) else None


def builtin_resolve(engine, args, line, col, name):
    """One ordered scan, including allowed methods for 405 and HEAD fallback."""
    _check_argc(name, args, line, col, 3)
    routes, method, path = args
    if not isinstance(routes, list) or not isinstance(method, str) or not isinstance(path, str):
        raise BiboRuntimeError("web.resolve needs routes and a string method and path.", line, col)
    allowed: dict[str, None] = {}
    parts = None
    for entry in routes:
        if (not isinstance(entry, dict) or not isinstance(entry.get("pattern"), str)
                or not isinstance(entry.get("method"), str)):
            raise BiboRuntimeError("web.resolve found an invalid route.", line, col)
        pattern = entry["pattern"]
        if pattern == path:
            params = {}
        elif "{" not in pattern:
            continue
        else:
            if parts is None:
                parts = path.split("/")
            params = _match_route(pattern, path, parts)
            if params is None:
                continue
        verb = entry["method"]
        if verb == method or (method == "HEAD" and verb == "GET"):
            return {"status": 200, "route": entry, "params": params}
        if not _valid_header_name(verb):
            raise BiboRuntimeError("web.resolve found an invalid HTTP method.", line, col)
        allowed[verb] = None
        if verb == "GET":
            allowed["HEAD"] = None
    return {"status": 405 if allowed else 404, "allowed": list(allowed)}


def builtin_query_string(engine, args, line, col, name):
    """Encode repeated keys in insertion order, using Bibo scalar formatting."""
    from urllib.parse import urlencode

    _check_argc(name, args, line, col, 1)
    if not isinstance(args[0], dict):
        raise BiboRuntimeError("web.query_string needs a map.", line, col)
    pairs = []
    for key, value in args[0].items():
        for item in value if isinstance(value, list) else [value]:
            if not isinstance(item, (str, int, float, bool)) and item is not None:
                raise BiboRuntimeError("web.query_string needs scalar values or lists of scalars.", line, col)
            pairs.append((key, "" if item is None else format_value(item)))
    return urlencode(pairs)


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
    import secrets

    _check_argc(name, args, line, col, 0)
    return secrets.token_urlsafe(32)


def builtin_tokens_match(engine, args, line: int, col: int, name: str):
    import hmac

    _check_argc(name, args, line, col, 2)
    left, right = args
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def builtin_password_hash(engine, args, line: int, col: int, name: str):
    import hashlib
    import secrets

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
    import hashlib
    import hmac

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
    import html as _html

    _check_argc(name, args, line, col, 1)
    return _html.escape(format_value(args[0]), quote=True)


def builtin_json_encode(engine, args, line: int, col: int, name: str):
    import json

    _check_argc(name, args, line, col, 1)
    try:
        return json.dumps(args[0], ensure_ascii=False)
    except (TypeError, ValueError) as error:
        raise BiboRuntimeError(f"web.json cannot convert this value to JSON: {error}.", line, col) from None


def builtin_json_parse(engine, args, line: int, col: int, name: str):
    import json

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
    import urllib.parse

    _check_argc(name, args, line, col, 7)
    cookie_name = _need_string(args[0], "a cookie name", line, col).strip()
    if not _valid_cookie_name(cookie_name):
        raise BiboRuntimeError("A cookie name may only contain letters, digits, '_', '-' and '.'.", line, col)
    value = format_value(args[1])
    max_age = args[2]
    if max_age is not None:
        if type(max_age) is not int or max_age < 0:
            raise BiboRuntimeError("A cookie max_age must be a whole number of seconds or null.", line, col)
    path = _need_string(args[3], "the cookie path", line, col)
    if not path.startswith("/") or _has_header_break(path) or ";" in path:
        raise BiboRuntimeError("A cookie path must start with '/' and cannot contain ';' or line breaks.", line, col)
    http_only = args[4]
    if not isinstance(http_only, bool):
        raise BiboRuntimeError("The http_only cookie option must be true or false.", line, col)
    same_site = _need_string(args[5], "the SameSite cookie option", line, col).strip().capitalize()
    if same_site not in ("Lax", "Strict", "None", ""):
        raise BiboRuntimeError("SameSite must be 'Lax', 'Strict', 'None' or an empty string.", line, col)
    secure = args[6]
    if not isinstance(secure, bool):
        raise BiboRuntimeError("The secure cookie option must be true or false.", line, col)
    if same_site == "None" and not secure:
        raise BiboRuntimeError("SameSite=None cookies must also set secure=true.", line, col)
    parts = [f"{cookie_name}={urllib.parse.quote(value, safe='')}"]
    if max_age is not None:
        parts.append(f"Max-Age={max_age}")
    parts.append(f"Path={path}")
    if http_only:
        parts.append("HttpOnly")
    if secure:
        parts.append("Secure")
    if same_site:
        parts.append(f"SameSite={same_site}")
    return "; ".join(parts)


def _check_session_options(secret: str, max_age, line: int, col: int) -> int:
    if not isinstance(secret, str) or len(secret) < _SECRET_MIN_LENGTH:
        raise BiboRuntimeError(
            f"A session secret must be a string of at least {_SECRET_MIN_LENGTH} characters. "
            "Use web.random_secret() to make one.",
            line,
            col,
        )
    if type(max_age) is not int or isinstance(max_age, bool) or not (
        _SESSION_MIN_MAX_AGE <= max_age <= _SESSION_MAX_ALLOWED_AGE
    ):
        raise BiboRuntimeError(
            f"A session max_age must be a whole number of seconds between {_SESSION_MIN_MAX_AGE} "
            f"and {_SESSION_MAX_ALLOWED_AGE}.",
            line,
            col,
        )
    return max_age


def _session_id(token: str, secret: str) -> str | None:
    import hashlib
    import hmac

    if not token or "." not in token:
        return None
    sid, signature = token.split(".", 1)
    if not _valid_session_id(sid):
        return None
    expected = hmac.new(secret.encode("utf-8"), sid.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None
    return sid


def _session_cookie(cookie_name: str, token: str, max_age: int, secure: bool = False) -> str:
    cookie = f"{cookie_name}={token}; Max-Age={max_age}; Path=/; HttpOnly; SameSite=Lax"
    if secure:
        cookie += "; Secure"
    return cookie


def _session_path(root: str, sid: str) -> str:
    return os.path.join(root, sid + ".json")


def _remove_quietly(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def _cleanup_sessions(root: str, keep_sid: str = "") -> None:
    """Remove expired or malformed session files from the session folder."""
    import json

    now = time.time()
    try:
        entries = list(os.scandir(root))
    except OSError:
        return
    for entry in entries:
        name = entry.name
        if not name.endswith(".json") or not entry.is_file(follow_symlinks=False):
            continue
        if keep_sid and name == keep_sid + ".json":
            continue
        path = entry.path
        try:
            with open(path, "r", encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError):
            _remove_quietly(path)
            continue
        expires = record.get("expires") if isinstance(record, dict) else None
        data = record.get("data") if isinstance(record, dict) else None
        if (
            not isinstance(expires, (int, float))
            or isinstance(expires, bool)
            or not isinstance(data, dict)
            or expires <= now
        ):
            _remove_quietly(path)


def builtin_session_load(engine, args, line: int, col: int, name: str):
    import json

    _check_argc(name, args, line, col, 4)
    folder = _need_string(args[0], "a session folder", line, col)
    secret = _need_string(args[1], "a session secret", line, col)
    token = _need_string(args[2], "a session token", line, col)
    _check_session_options(secret, args[3], line, col)
    sid = _session_id(token, secret)
    if sid is None:
        return {}
    root = os.path.realpath(folder)
    path = _session_path(root, sid)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, ValueError):
        return {}
    if not isinstance(record, dict):
        _remove_quietly(path)
        return {}
    expires = record.get("expires")
    data = record.get("data")
    if (
        not isinstance(expires, (int, float))
        or isinstance(expires, bool)
        or not isinstance(data, dict)
        or expires <= time.time()
    ):
        _remove_quietly(path)
        return {}
    return data


def builtin_session_save(engine, args, line: int, col: int, name: str):
    import hashlib
    import hmac
    import json
    import secrets
    import tempfile

    _check_argc(name, args, line, col, 8)
    folder = _need_string(args[0], "a session folder", line, col)
    secret = _need_string(args[1], "a session secret", line, col)
    session = args[2]
    if not isinstance(session, dict):
        raise BiboRuntimeError("A session must be a map.", line, col)
    token = _need_string(args[3], "a session token", line, col)
    cookie_name = _need_string(args[4], "a session cookie name", line, col)
    if not _valid_cookie_name(cookie_name):
        raise BiboRuntimeError("A session cookie name may only contain letters, digits, '_', '-' and '.'.", line, col)
    secure = args[5]
    if not isinstance(secure, bool):
        raise BiboRuntimeError("The secure session option must be true or false.", line, col)
    max_age = _check_session_options(secret, args[6], line, col)
    regenerate = args[7]
    if not isinstance(regenerate, bool):
        raise BiboRuntimeError("The regenerate session option must be true or false.", line, col)
    old_sid = _session_id(token, secret)
    root = os.path.realpath(folder)
    if not session:
        if token:
            if old_sid is not None:
                _remove_quietly(_session_path(root, old_sid))
            return _session_cookie(cookie_name, "", 0, secure)
        return None
    sid = secrets.token_hex(16) if old_sid is None or regenerate else old_sid
    try:
        os.makedirs(root, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(root, 0o700)
            except OSError:
                pass
        path = _session_path(root, sid)
        record = {"expires": time.time() + max_age, "data": session}
        descriptor, temporary = tempfile.mkstemp(prefix=".bibo-session-", suffix=".tmp", dir=root)
        try:
            if os.name != "nt":
                try:
                    os.chmod(temporary, 0o600)
                except OSError:
                    pass
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump(record, handle, ensure_ascii=False)
            os.replace(temporary, path)
        except Exception:
            _remove_quietly(temporary)
            raise
        if old_sid is not None and old_sid != sid:
            _remove_quietly(_session_path(root, old_sid))
        _cleanup_sessions(root, sid)
    except (OSError, TypeError, ValueError) as error:
        raise BiboRuntimeError(f"Could not save the session: {error}.", line, col) from None
    signature = hmac.new(secret.encode("utf-8"), sid.encode("ascii"), hashlib.sha256).hexdigest()
    return _session_cookie(cookie_name, sid + "." + signature, max_age, secure)


def _static_response(folder: str, relpath: str, line: int, col: int) -> dict:
    import mimetypes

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
        if not _valid_header_name(key):
            raise BiboRuntimeError(
                f"Response header name '{key}' is not a valid HTTP header name.", line, col
            )
        if _has_header_break(value):
            raise BiboRuntimeError(
                f"Response header '{key}' cannot contain line breaks or null characters.", line, col
            )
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
            if _has_header_break(cookie):
                raise BiboRuntimeError("Response cookies cannot contain line breaks or null characters.", line, col)
            header_list.append(("Set-Cookie", cookie))
    body = result.get("body", "")
    if isinstance(body, (bytes, bytearray)):
        data = bytes(body)
    elif isinstance(body, str):
        data = body.encode("utf-8")
    else:
        data = format_value(body).encode("utf-8")
    return status, header_list, data


_SAFE_REDIRECT_HANDLER = None


def _safe_redirect_handler():
    """Build the redirect handler class once; urllib stays out of import time."""
    global _SAFE_REDIRECT_HANDLER
    if _SAFE_REDIRECT_HANDLER is None:
        import urllib.error
        import urllib.parse
        import urllib.request

        class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                scheme = urllib.parse.urlsplit(newurl).scheme.lower()
                if scheme not in ("http", "https"):
                    raise urllib.error.URLError("redirect to a non-http URL is not allowed")
                return super().redirect_request(req, fp, code, msg, headers, newurl)

        _SAFE_REDIRECT_HANDLER = _SafeRedirectHandler
    return _SAFE_REDIRECT_HANDLER


def builtin_validate_response(engine, args, line: int, col: int, name: str):
    _check_argc(name, args, line, col, 1)
    _response_map(args[0], line, col)
    return None


def _read_limited(stream, limit: int, line: int, col: int) -> bytes:
    data = stream.read(limit + 1)
    if data is None:
        data = b""
    if len(data) > limit:
        raise BiboRuntimeError(f"web.fetch response is larger than the {limit} byte limit.", line, col)
    return data


def builtin_serve(engine, args, line: int, col: int, name: str):
    name = "web.serve"
    _check_argc(name, args, line, col, 6)
    app = args[0]
    port = args[1]
    dispatch = args[2]
    host = _need_string(args[3], "a server host", line, col).strip()
    threaded = args[4]
    options = args[5]
    if not isinstance(options, dict):
        raise BiboRuntimeError("web.serve needs options as a map.", line, col)
    production_options = None
    if options:
        from . import webserver

        production_options = webserver.validate_options(options, line, col)
    if type(port) is not int or isinstance(port, bool) or not (1 <= port <= 65535):
        raise BiboRuntimeError("web.serve needs a port number from 1 to 65535.", line, col)
    if not host or any(char.isspace() for char in host) or _has_header_break(host):
        raise BiboRuntimeError("web.serve needs a host name or IP address such as '127.0.0.1'.", line, col)
    if not isinstance(threaded, bool):
        raise BiboRuntimeError("The threaded server option must be true or false.", line, col)
    if production_options is not None:
        from . import webserver

        return webserver.serve_production(
            engine, app, dispatch, host, port, threaded, production_options, line, col
        )
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
    from socketserver import TCPServer

    class LocalHTTPServer(HTTPServer):
        # HTTPServer.server_bind calls socket.getfqdn(host), which can hang
        # for many seconds on macOS when reverse DNS for 127.0.0.1 is slow.
        # Store the bind address directly instead.
        def server_bind(self) -> None:
            TCPServer.server_bind(self)
            host, port = self.server_address[:2]
            self.server_name = host
            self.server_port = port

    class LocalThreadingHTTPServer(ThreadingHTTPServer):
        daemon_threads = True

        def server_bind(self) -> None:
            TCPServer.server_bind(self)
            host, port = self.server_address[:2]
            self.server_name = host
            self.server_port = port

    dispatch_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "BiboWeb"
        timeout = _SERVER_TIMEOUT

        def log_message(self, format, *values) -> None:  # noqa: A002 - stdlib method name
            return

        def _simple_error(self, status: int, message: str) -> None:
            data = message.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
                self.wfile.flush()
            self.close_connection = True

        def _handle(self) -> None:
            transfer_encoding = (self.headers.get("Transfer-Encoding") or "").strip().lower()
            if transfer_encoding and transfer_encoding != "identity":
                self._simple_error(400, "400 - Transfer-Encoding is not supported.")
                return
            raw_length = self.headers.get("Content-Length")
            try:
                length = int(raw_length) if raw_length not in (None, "") else 0
            except (TypeError, ValueError):
                length = -1
            if length < 0:
                self._simple_error(400, "400 - Invalid Content-Length header.")
                return
            limit = app.get("max_body_size", 2 * 1024 * 1024) if isinstance(app, dict) else None
            too_large = limit is not None and limit != 0 and length > limit
            if too_large:
                raw = b""
                self.close_connection = True
            else:
                try:
                    raw = self.rfile.read(length) if length > 0 else b""
                except OSError:
                    self.close_connection = True
                    return
            headers = {key.lower(): value for key, value in self.headers.items()}
            client = self.client_address[0] if self.client_address else "local"
            request = make_request(self.command, self.path, raw, headers, client)
            if too_large:
                request["_body_too_large"] = True
            response = None
            try:
                with dispatch_lock:
                    response = engine.call_function(dispatch, [app, request], line, col)
                status, response_headers, data = _response_map(response, line, col)
                detail = response.get("_error_detail") if isinstance(response, dict) else None
                if detail:
                    engine.write(f"Web handler error ({self.command} {self.path}): {detail}\n")
                    engine.flush()
            except Exception as error:  # keep the server alive when one handler fails
                message = getattr(error, "message", None) or str(error)
                engine.write(f"Web server error ({self.command} {self.path}): {message}\n")
                engine.flush()
                status = 500
                response_headers = [("Content-Type", "text/plain; charset=utf-8")]
                data = b"500 - Internal server error"
            if isinstance(app, dict) and app.get("log_requests"):
                engine.write(f"{self.command} {self.path} -> {status}\n")
                engine.flush()
            self.send_response(status)
            sent_names = set()
            for key, value in response_headers:
                lowered = key.lower()
                if lowered == "content-length":
                    continue
                sent_names.add(lowered)
                self.send_header(key, value)
            if "x-content-type-options" not in sent_names:
                self.send_header("X-Content-Type-Options", "nosniff")
            if "referrer-policy" not in sent_names:
                self.send_header("Referrer-Policy", "same-origin")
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

    server_class = LocalThreadingHTTPServer if threaded else LocalHTTPServer
    try:
        server = server_class((host, port), Handler)
    except OSError as error:
        reason = error.strerror or str(error)
        raise BiboRuntimeError(
            f"web.serve could not listen on {host}:{port}: {reason}. Try another port such as 8080 or 8765.",
            line,
            col,
        ) from None
    engine.write(f"Bibo web server: http://{host}:{port}\n")
    engine.flush()
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return None


def builtin_wsgi(engine, args, line: int, col: int, name: str):
    import threading

    """Return a Python WSGI callable handle for a Bibo web app."""
    _check_argc("web.wsgi", args, line, col, 2)
    app = args[0]
    dispatch = args[1]
    from http import HTTPStatus

    from . import pymodule

    lock = threading.Lock()

    def application(environ, start_response):
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/") or "/")
        query = str(environ.get("QUERY_STRING", ""))
        target = path + ("?" + query if query else "")
        raw_length = environ.get("CONTENT_LENGTH", "") or "0"
        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            length = 0
        if length < 0:
            length = 0
        limit = app.get("max_body_size", 2 * 1024 * 1024) if isinstance(app, dict) else None
        too_large = limit is not None and limit != 0 and length > limit
        raw = b""
        stream = environ.get("wsgi.input")
        if not too_large and length > 0 and stream is not None:
            try:
                raw = stream.read(length)
            except Exception:
                raw = b""
        headers = {}
        for key, value in environ.items():
            if key.startswith("HTTP_"):
                headers[key[5:].lower().replace("_", "-")] = str(value)
        if environ.get("CONTENT_TYPE"):
            headers["content-type"] = str(environ["CONTENT_TYPE"])
        if environ.get("CONTENT_LENGTH"):
            headers["content-length"] = str(environ["CONTENT_LENGTH"])
        if "host" not in headers:
            headers["host"] = str(environ.get("SERVER_NAME", ""))
        client = str(environ.get("REMOTE_ADDR", "local") or "local")
        scheme = str(environ.get("wsgi.url_scheme", "http"))
        if scheme not in ("http", "https"):
            scheme = "http"
        request = make_request(method, target, raw, headers, client, scheme)
        if too_large:
            request["_body_too_large"] = True
        try:
            with lock:
                response = engine.call_function(dispatch, [app, request], line, col)
            status, response_headers, data = _response_map(response, line, col)
            detail = response.get("_error_detail") if isinstance(response, dict) else None
            if detail:
                engine.write(f"Web handler error ({method} {target}): {detail}\n")
                engine.flush()
        except Exception as error:
            message = getattr(error, "message", None) or str(error)
            engine.write(f"Web server error ({method} {target}): {message}\n")
            engine.flush()
            status = 500
            response_headers = [("Content-Type", "text/plain; charset=utf-8")]
            data = b"500 - Internal server error"
        try:
            phrase = HTTPStatus(status).phrase
        except ValueError:
            phrase = "OK"
        out_headers = [
            (key, value) for key, value in response_headers if key.lower() != "content-length"
        ]
        names = {key.lower() for key, _value in out_headers}
        if "x-content-type-options" not in names:
            out_headers.append(("X-Content-Type-Options", "nosniff"))
        if "referrer-policy" not in names:
            out_headers.append(("Referrer-Policy", "same-origin"))
        out_headers.append(("Content-Length", str(len(data))))
        start_response(f"{status} {phrase}", out_headers)
        if method == "HEAD":
            return [b""]
        return [data]

    application.__name__ = "bibo_wsgi_application"
    return pymodule._register(application)


def builtin_fetch(engine, args, line: int, col: int, name: str):
    import urllib.error
    import urllib.parse
    import urllib.request

    _check_argc(name, args, line, col, 5)
    url = _need_string(args[0], "a URL", line, col)
    method = _need_string(args[1], "the method", line, col).strip().upper()
    body = _need_string(args[2], "the request body", line, col)
    headers = _header_map(args[3], line, col)
    max_bytes = args[4]
    if type(max_bytes) is not int or isinstance(max_bytes, bool) or not (1 <= max_bytes <= 1_000_000_000):
        raise BiboRuntimeError("web.fetch needs a max_bytes whole number between 1 and 1000000000.", line, col)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise BiboRuntimeError("web.fetch only supports http:// and https:// URLs.", line, col)
    if not method:
        raise BiboRuntimeError("web.fetch needs an HTTP method such as GET or POST.", line, col)
    request = urllib.request.Request(
        url, data=body.encode("utf-8") if body else None, headers=headers, method=method
    )
    handlers = [_safe_redirect_handler()()]
    if (parts.hostname or "").lower() in ("localhost", "127.0.0.1", "::1"):
        # Never send a loopback request through a system HTTP proxy; macOS
        # runners and some desktops configure one that cannot reach localhost.
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    try:
        response = opener.open(request, timeout=15)
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400 and error.headers is not None:
            location = error.headers.get("Location", "")
            scheme = urllib.parse.urlsplit(location).scheme.lower()
            if location and scheme not in ("http", "https"):
                error.close()
                raise BiboRuntimeError(
                    "web.fetch cannot follow a redirect to a non-http URL.", line, col
                ) from None
        status = error.code
        raw_headers = error.headers
        try:
            raw_body = _read_limited(error, max_bytes, line, col)
        finally:
            error.close()
    except BiboRuntimeError:
        raise
    except (urllib.error.URLError, OSError, ValueError) as error:
        reason = getattr(error, "reason", None) or str(error)
        raise BiboRuntimeError(f"web.fetch could not reach '{url}': {reason}.", line, col) from None
    else:
        status = response.status
        raw_headers = response.headers
        try:
            raw_body = _read_limited(response, max_bytes, line, col)
        finally:
            response.close()
    headers_map = {key.lower(): value for key, value in raw_headers.items()} if raw_headers else {}
    charset = raw_headers.get_content_charset() if raw_headers is not None else None
    try:
        text = raw_body.decode(charset or "utf-8", errors="replace")
    except LookupError:
        text = raw_body.decode("utf-8", errors="replace")
    return {
        "status": status,
        "headers": headers_map,
        "body": text,
        "json": _parse_json_body(text, headers_map.get("content-type", "")),
    }
