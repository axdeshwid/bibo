"""Production-oriented HTTP(S) server behind ``web.serve`` options.

The simple ``web.serve(app, port, host, threaded)`` call keeps its original
learning-server behavior in ``websupport.builtin_serve``. Passing an options
map selects this module instead, with TLS, parallel handler calls, HTTP/1.1
keep-alive, request timeouts, proxy header handling, structured access logs
and graceful shutdown.
"""

from __future__ import annotations

import signal
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from socketserver import TCPServer
from typing import Any

from .errors import BiboRuntimeError
from .runtime import is_number, type_label
from .websupport import _response_map, make_request

_OPTION_NAMES = (
    "access_log",
    "behind_proxy",
    "graceful_timeout",
    "keep_alive",
    "parallel",
    "request_timeout",
    "tls_cert",
    "tls_key",
)
_BOOL_DEFAULTS = {
    "access_log": True,
    "behind_proxy": False,
    "keep_alive": True,
    "parallel": False,
}
_NUMBER_DEFAULTS = {
    "graceful_timeout": 15.0,
    "request_timeout": 15.0,
}


def validate_options(value: Any, line: int, col: int) -> dict:
    """Validate and normalize the options map accepted by web.serve."""
    if not isinstance(value, dict):
        raise BiboRuntimeError(
            f"'web.serve' needs options as a map, but got {type_label(value)}.", line, col
        )
    for key in value:
        if not isinstance(key, str) or key not in _OPTION_NAMES:
            choices = ", ".join(_OPTION_NAMES)
            raise BiboRuntimeError(
                f"web.serve does not recognize option '{key}'. Supported options: {choices}.",
                line,
                col,
            )
    result: "dict[str, Any]" = {}
    for key, default in _BOOL_DEFAULTS.items():
        item = value.get(key, default)
        if not isinstance(item, bool):
            raise BiboRuntimeError(
                f"web.serve option '{key}' must be true or false, but got {type_label(item)}.",
                line,
                col,
            )
        result[key] = item
    for key, default in _NUMBER_DEFAULTS.items():
        item = value.get(key, default)
        if not is_number(item) or item <= 0:
            raise BiboRuntimeError(
                f"web.serve option '{key}' must be a positive number of seconds.", line, col
            )
        result[key] = float(item)
    for key in ("tls_cert", "tls_key"):
        item = value.get(key)
        if item is not None and (not isinstance(item, str) or not item.strip()):
            raise BiboRuntimeError(
                f"web.serve option '{key}' must be a non-empty file path.", line, col
            )
        result[key] = item
    if (result["tls_cert"] is None) != (result["tls_key"] is None):
        raise BiboRuntimeError(
            "web.serve needs both tls_cert and tls_key for HTTPS.", line, col
        )
    return result


class _RequestState:
    __slots__ = ("active", "condition", "shutting_down")

    def __init__(self) -> None:
        self.active = 0
        self.condition = threading.Condition()
        self.shutting_down = threading.Event()


def serve_production(engine, app, dispatch, host: str, port: int, threaded: bool, options: dict, line: int, col: int):
    """Run the production server until SIGINT, SIGTERM or KeyboardInterrupt."""
    use_threads = bool(options["parallel"]) or threaded
    keep_alive = options["keep_alive"]
    request_timeout = options["request_timeout"]
    access_log = options["access_log"]
    behind_proxy = options["behind_proxy"]
    tls_enabled = options["tls_cert"] is not None
    graceful_timeout = options["graceful_timeout"]

    ssl_context = None
    if tls_enabled:
        try:
            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ssl_context.load_cert_chain(options["tls_cert"], options["tls_key"])
        except (OSError, ssl.SSLError, ValueError) as error:
            raise BiboRuntimeError(f"web.serve TLS setup failed: {error}", line, col) from None

    dispatch_lock = threading.Lock()
    log_lock = threading.Lock()
    state = _RequestState()

    def write_log(message: str) -> None:
        with log_lock:
            try:
                engine.write(message)
                engine.flush()
            except Exception:  # pragma: no cover - logging must never kill a request
                pass

    class ProductionHTTPServer(HTTPServer):
        allow_reuse_address = True

        def server_bind(self) -> None:
            TCPServer.server_bind(self)
            bound_host, bound_port = self.server_address[:2]
            self.server_name = bound_host
            self.server_port = bound_port

        def handle_error(self, request, client_address) -> None:
            error = sys.exc_info()[1]
            if error is not None:
                write_log(f"Web server connection error from {client_address[0]}: {type(error).__name__}: {error}\n")

    class ProductionThreadingHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True
        block_on_close = False

        def server_bind(self) -> None:
            TCPServer.server_bind(self)
            bound_host, bound_port = self.server_address[:2]
            self.server_name = bound_host
            self.server_port = bound_port

        def handle_error(self, request, client_address) -> None:
            error = sys.exc_info()[1]
            if error is not None:
                write_log(f"Web server connection error from {client_address[0]}: {type(error).__name__}: {error}\n")

    class Handler(BaseHTTPRequestHandler):
        server_version = "BiboWeb"
        protocol_version = "HTTP/1.1" if keep_alive else "HTTP/1.0"
        timeout = request_timeout

        def log_message(self, format, *values) -> None:  # noqa: A002 - stdlib method name
            return

        def setup(self) -> None:
            if ssl_context is not None:
                raw = self.request
                try:
                    raw.settimeout(self.timeout)
                    self.connection = self.request = ssl_context.wrap_socket(raw, server_side=True)
                except (OSError, ssl.SSLError):
                    self.close_connection = True
                    try:
                        raw.close()
                    except OSError:
                        pass
                    raise
            super().setup()

        def _simple_error(self, status: int, message: str) -> None:
            data = message.encode("utf-8")
            try:
                self.send_response(status)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
                    self.wfile.flush()
            except OSError:
                pass
            self.close_connection = True

        def _handle(self) -> None:
            with state.condition:
                state.active += 1
            try:
                self._process_request()
            finally:
                with state.condition:
                    state.active -= 1
                    state.condition.notify_all()

        def _process_request(self) -> None:
            method = self.command
            path = self.path
            started = time.perf_counter()
            client = self.client_address[0] if self.client_address else "local"
            scheme = "https" if tls_enabled else "http"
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
            if behind_proxy:
                forwarded_for = headers.get("x-forwarded-for", "")
                if forwarded_for:
                    first = forwarded_for.split(",")[0].strip()[:128]
                    if first and not any(char.isspace() for char in first):
                        client = first
                forwarded_proto = headers.get("x-forwarded-proto", "")
                if forwarded_proto:
                    proto = forwarded_proto.split(",")[0].strip().lower()
                    if proto in ("http", "https"):
                        scheme = proto
            request = make_request(method, path, raw, headers, client, scheme)
            if too_large:
                request["_body_too_large"] = True
            response = None
            try:
                if options["parallel"]:
                    response = engine.call_function(dispatch, [app, request], line, col)
                else:
                    with dispatch_lock:
                        response = engine.call_function(dispatch, [app, request], line, col)
                status, response_headers, data = _response_map(response, line, col)
                detail = response.get("_error_detail") if isinstance(response, dict) else None
                if detail:
                    write_log(f"Web handler error ({method} {path}): {detail}\n")
            except Exception as error:  # keep the server alive when one handler fails
                message = getattr(error, "message", None) or str(error)
                write_log(f"Web server error ({method} {path}): {message}\n")
                status = 500
                response_headers = [("Content-Type", "text/plain; charset=utf-8")]
                data = b"500 - Internal server error"
            size = len(data)
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            if access_log:
                write_log(
                    f"ACCESS {method} {path} {status} {size} {elapsed_ms:.1f}ms {client}\n"
                )
            elif isinstance(app, dict) and app.get("log_requests"):
                write_log(f"{method} {path} -> {status}\n")
            try:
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
                if state.shutting_down.is_set():
                    self.send_header("Connection", "close")
                    self.close_connection = True
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
                    self.wfile.flush()
            except OSError:
                self.close_connection = True
                return
            if too_large and length > 0:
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

    server_class = ProductionThreadingHTTPServer if use_threads else ProductionHTTPServer
    try:
        server = server_class((host, port), Handler)
    except OSError as error:
        reason = error.strerror or str(error)
        raise BiboRuntimeError(
            f"web.serve could not listen on {host}:{port}: {reason}. Try another port such as 8080 or 8765.",
            line,
            col,
        ) from None

    stop_event = threading.Event()
    previous_handlers = {}

    def request_stop(signum, frame) -> None:
        stop_event.set()

    if threading.current_thread() is threading.main_thread():
        for signal_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            signal_value = getattr(signal, signal_name, None)
            if signal_value is None:
                continue
            try:
                previous_handlers[signal_value] = signal.getsignal(signal_value)
                signal.signal(signal_value, request_stop)
            except (OSError, ValueError):
                pass

    serve_thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True
    )
    serve_thread.start()
    scheme_name = "https" if tls_enabled else "http"
    mode = "parallel" if options["parallel"] else ("threaded" if threaded else "serial")
    write_log(f"Bibo web server: {scheme_name}://{host}:{port} ({mode})\n")

    try:
        while not stop_event.wait(0.2):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        state.shutting_down.set()
        try:
            server.shutdown()
        except Exception:  # pragma: no cover - shutdown must not mask the exit
            pass
        serve_thread.join(timeout=5)
        deadline = time.monotonic() + graceful_timeout
        with state.condition:
            while state.active > 0:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                state.condition.wait(timeout=min(0.1, remaining))
        try:
            server.server_close()
        except Exception:  # pragma: no cover
            pass
        for signal_value, previous in previous_handlers.items():
            try:
                signal.signal(signal_value, previous)
            except (OSError, ValueError):
                pass
    return None
