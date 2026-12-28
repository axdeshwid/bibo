"""Production-oriented HTTP(S) server behind ``web.serve`` options.

The simple ``web.serve(app, port, host, threaded)`` call keeps its original
learning-server behavior in ``websupport.builtin_serve``. Passing an options
map selects this module instead, with TLS, parallel handler calls, HTTP/1.1
keep-alive, request timeouts, proxy header handling, structured access logs,
graceful shutdown and optional multi-process workers.
"""

from __future__ import annotations

import base64
import os
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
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
    "workers",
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
_MAX_WORKERS = 64
_WORKER_FLAG = "BIBO_WEB_WORKER"
_WORKER_FD = "BIBO_WEB_WORKER_FD"
_WORKER_FILE = "BIBO_WEB_WORKER_FILE"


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
    workers = value.get("workers", 1)
    if type(workers) is not int or not (1 <= workers <= _MAX_WORKERS):
        raise BiboRuntimeError(
            f"web.serve option 'workers' must be a whole number from 1 to {_MAX_WORKERS}.",
            line,
            col,
        )
    result["workers"] = workers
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


def _install_stop_handlers(stop_event: threading.Event) -> dict:
    previous: "dict[Any, Any]" = {}
    if threading.current_thread() is not threading.main_thread():
        return previous
    for signal_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        signal_value = getattr(signal, signal_name, None)
        if signal_value is None:
            continue
        try:
            previous[signal_value] = signal.getsignal(signal_value)
            signal.signal(signal_value, lambda signum, frame: stop_event.set())
        except (OSError, ValueError):
            pass
    return previous


def _restore_stop_handlers(previous: dict) -> None:
    for signal_value, handler in previous.items():
        try:
            signal.signal(signal_value, handler)
        except (OSError, ValueError):
            pass


def _serve_until_signal(server, state: _RequestState, options: dict) -> None:
    stop_event = threading.Event()
    previous_handlers = _install_stop_handlers(stop_event)
    serve_thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True
    )
    serve_thread.start()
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
        deadline = time.monotonic() + options["graceful_timeout"]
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
        _restore_stop_handlers(previous_handlers)


def _make_listening_socket(host: str, port: int, line: int, col: int) -> socket.socket:
    sock = None
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM, flags=socket.AI_PASSIVE)
        if not infos:
            raise OSError(f"could not resolve '{host}'")
        family, socktype, proto, _canonname, address = infos[0]
        sock = socket.socket(family, socktype, proto)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(address)
        sock.listen(128)
        return sock
    except OSError as error:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        reason = error.strerror or str(error)
        raise BiboRuntimeError(
            f"web.serve could not listen on {host}:{port}: {reason}. Try another port such as 8080 or 8765.",
            line,
            col,
        ) from None


def _receive_worker_socket(line: int, col: int) -> socket.socket:
    if os.name == "nt":
        path = os.environ.get(_WORKER_FILE, "")
        if not path:
            raise BiboRuntimeError(
                "web.serve worker mode is missing its socket share file.", line, col
            )
        deadline = time.time() + 30.0
        raw = b""
        while time.time() < deadline:
            try:
                with open(path, "rb") as handle:
                    raw = handle.read()
                if raw:
                    break
            except OSError:
                raw = b""
            time.sleep(0.05)
        if not raw:
            raise BiboRuntimeError(
                "web.serve worker could not receive the shared listening socket.", line, col
            )
        try:
            sock = socket.fromshare(base64.b64decode(raw))
        except Exception as error:  # noqa: BLE001 - surface share failures as Bibo errors
            raise BiboRuntimeError(
                f"web.serve worker could not receive the shared listening socket: {error}",
                line,
                col,
            ) from None
        try:
            os.remove(path)
        except OSError:
            pass
        return sock
    raw_fd = os.environ.get(_WORKER_FD, "")
    try:
        fd = int(raw_fd)
    except ValueError:
        raise BiboRuntimeError(
            "web.serve worker mode is missing its listening socket descriptor.", line, col
        ) from None
    try:
        return socket.socket(fileno=fd)
    except OSError as error:
        raise BiboRuntimeError(
            f"web.serve worker could not adopt the listening socket: {error}", line, col
        ) from None


def _worker_command(line: int, col: int) -> "list[str]":
    raw_args = sys.argv[1:]
    if not raw_args:
        raise BiboRuntimeError(
            "web.serve worker mode needs a program started with the bibo command.", line, col
        )
    return [sys.executable, "-m", "bibo", *raw_args]


def _spawn_worker(command: "list[str]", listen_sock: socket.socket, line: int, col: int):
    env = os.environ.copy()
    env[_WORKER_FLAG] = "1"
    env.pop(_WORKER_FD, None)
    env.pop(_WORKER_FILE, None)
    if os.name == "nt":
        descriptor, share_file = tempfile.mkstemp(prefix="bibo-web-share-", suffix=".bin")
        os.close(descriptor)
        try:
            os.remove(share_file)
        except OSError:
            pass
        env[_WORKER_FILE] = share_file
        process = subprocess.Popen(
            command, env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        try:
            shared = listen_sock.share(process.pid)
            with open(share_file, "wb") as handle:
                handle.write(base64.b64encode(shared))
        except Exception as error:  # noqa: BLE001
            try:
                process.kill()
                process.wait(timeout=3)
            except Exception:  # noqa: BLE001
                pass
            try:
                os.remove(share_file)
            except OSError:
                pass
            raise BiboRuntimeError(
                f"web.serve could not share the listening socket with a worker: {error}",
                line,
                col,
            ) from None
        return process, share_file
    env[_WORKER_FD] = str(listen_sock.fileno())
    process = subprocess.Popen(command, env=env, pass_fds=(listen_sock.fileno(),))
    return process, None


def _supervise_workers(
    host: str,
    port: int,
    options: dict,
    write_log,
    line: int,
    col: int,
) -> None:
    command = _worker_command(line, col)
    listen_sock = _make_listening_socket(host, port, line, col)
    count = options["workers"]
    workers: "dict[int, dict[str, Any]]" = {}
    restart_times: "list[float]" = []
    scheme_name = "https" if options["tls_cert"] is not None else "http"
    mode = f"{count} workers" + (", parallel" if options["parallel"] else "")

    def start_one() -> None:
        process, share_file = _spawn_worker(command, listen_sock, line, col)
        workers[process.pid] = {"process": process, "share_file": share_file}
        write_log(f"Bibo web worker {process.pid} started\n")

    def stop_one(process) -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "nt":
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.terminate()
        except Exception:  # noqa: BLE001
            pass

    try:
        for _ in range(count):
            start_one()
        write_log(f"Bibo web server: {scheme_name}://{host}:{port} ({mode})\n")
        stop_event = threading.Event()
        previous_handlers = _install_stop_handlers(stop_event)
        try:
            while not stop_event.wait(0.2):
                dead = [
                    (pid, info) for pid, info in workers.items() if info["process"].poll() is not None
                ]
                for pid, info in dead:
                    code = info["process"].returncode
                    workers.pop(pid, None)
                    if info.get("share_file"):
                        try:
                            os.remove(info["share_file"])
                        except OSError:
                            pass
                    now = time.monotonic()
                    restart_times[:] = [item for item in restart_times if now - item < 10.0]
                    restart_times.append(now)
                    if len(restart_times) > 10:
                        write_log(
                            f"Bibo web worker {pid} exited with code {code}; too many restarts, stopping\n"
                        )
                        stop_event.set()
                        break
                    write_log(f"Bibo web worker {pid} exited with code {code}; restarting\n")
                    start_one()
        finally:
            for info in workers.values():
                stop_one(info["process"])
            deadline = time.monotonic() + options["graceful_timeout"] + 2.0
            for info in workers.values():
                process = info["process"]
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    try:
                        process.wait(timeout=remaining)
                    except subprocess.TimeoutExpired:
                        pass
                if process.poll() is None:
                    try:
                        process.kill()
                        process.wait(timeout=3)
                    except Exception:  # noqa: BLE001
                        pass
            for info in workers.values():
                if info.get("share_file"):
                    try:
                        os.remove(info["share_file"])
                    except OSError:
                        pass
            _restore_stop_handlers(previous_handlers)
    finally:
        try:
            listen_sock.close()
        except OSError:
            pass


def serve_production(
    engine, app, dispatch, host: str, port: int, threaded: bool, options: dict, line: int, col: int
):
    """Run the production server until SIGINT, SIGTERM or SIGBREAK."""
    use_threads = bool(options["parallel"]) or threaded
    keep_alive = options["keep_alive"]
    request_timeout = options["request_timeout"]
    access_log = options["access_log"]
    behind_proxy = options["behind_proxy"]
    tls_enabled = options["tls_cert"] is not None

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
                write_log(
                    f"Web server connection error from {client_address[0]}: {type(error).__name__}: {error}\n"
                )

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
                write_log(
                    f"Web server connection error from {client_address[0]}: {type(error).__name__}: {error}\n"
                )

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

    if os.environ.get(_WORKER_FLAG) == "1":
        listening = _receive_worker_socket(line, col)
        server = server_class((host, port), Handler, bind_and_activate=False)
        server.socket = listening
        try:
            server.server_address = listening.getsockname()[:2]
        except OSError:
            server.server_address = (host, port)
        server.server_name = host
        server.server_port = server.server_address[1]
        _serve_until_signal(server, state, options)
        return None

    if options["workers"] > 1:
        _supervise_workers(host, port, options, write_log, line, col)
        return None

    try:
        server = server_class((host, port), Handler)
    except OSError as error:
        reason = error.strerror or str(error)
        raise BiboRuntimeError(
            f"web.serve could not listen on {host}:{port}: {reason}. Try another port such as 8080 or 8765.",
            line,
            col,
        ) from None
    scheme_name = "https" if tls_enabled else "http"
    mode = "parallel" if options["parallel"] else ("threaded" if threaded else "serial")
    write_log(f"Bibo web server: {scheme_name}://{host}:{port} ({mode})\n")
    _serve_until_signal(server, state, options)
    return None
