"""Socket and TLS helpers behind Bibo's ``net`` standard library module.

The user-facing API lives in ``bibo/lib/net.bibo``. Handles wrap TCP/UDP
sockets, TCP listeners and TLS contexts. Binary data crosses the boundary as
lists of byte values 0-255 and text is encoded as UTF-8.
"""

from __future__ import annotations

import socket
import ssl
import threading
from typing import Any

from .errors import BiboRuntimeError
from .runtime import _check_argc, is_number, type_label

_HANDLE_KEY = "__net_handle__"
_DEFAULT_BACKLOG = 128
_MAX_BYTES_LIMIT = 100_000_000
_TLS_OPTIONS = ("cafile", "cert", "key", "verify")

_registry_lock = threading.RLock()
_handles: "dict[int, _Entry]" = {}
_next_handle = 0


class _Entry:
    __slots__ = ("kind", "obj")

    def __init__(self, kind: str, obj: Any) -> None:
        self.kind = kind
        self.obj = obj


def _need_string(value: Any, what: str, line: int, col: int, name: str) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as text, but got {type_label(value)}.", line, col
        )
    return value


def _need_port(value: Any, what: str, line: int, col: int, name: str, allow_zero: bool = True) -> int:
    minimum = 0 if allow_zero else 1
    if type(value) is not int or not (minimum <= value <= 65535):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as a whole number from {minimum} to 65535.", line, col
        )
    return value


def _need_whole(value: Any, what: str, minimum: int, maximum: int, line: int, col: int, name: str) -> int:
    if type(value) is not int or not (minimum <= value <= maximum):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as a whole number from {minimum} to {maximum}.", line, col
        )
    return value


def _optional_timeout(value: Any, line: int, col: int, name: str):
    if value is None:
        return None
    if not is_number(value) or value < 0:
        raise BiboRuntimeError(
            f"'{name}' needs timeout as a non-negative number of seconds or null.", line, col
        )
    return float(value)


def _operation_error(operation: str, error: BaseException, line: int, col: int) -> BiboRuntimeError:
    detail = str(error)
    suffix = f": {detail}" if detail else ""
    return BiboRuntimeError(f"{operation} failed: {type(error).__name__}{suffix}", line, col)


def _register(kind: str, obj: Any) -> dict:
    global _next_handle
    with _registry_lock:
        _next_handle += 1
        handle_id = _next_handle
        _handles[handle_id] = _Entry(kind, obj)
    return {_HANDLE_KEY: handle_id}


def _require(value: Any, kinds: "tuple[str, ...]", name: str, line: int, col: int) -> Any:
    if not (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    ):
        raise BiboRuntimeError(
            f"'{name}' needs a network handle, but got {type_label(value)}.", line, col
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        entry = _handles.get(handle_id)
    if entry is None:
        raise BiboRuntimeError(
            f"'{name}' received a network handle that was already closed or is not valid.",
            line,
            col,
        )
    if entry.kind not in kinds:
        expected = " or ".join(kinds)
        raise BiboRuntimeError(
            f"'{name}' needs a {expected} handle, but got a {entry.kind} handle.", line, col
        )
    return entry.obj


def _drop(value: dict) -> None:
    with _registry_lock:
        _handles.pop(value[_HANDLE_KEY], None)


def _bytes_from_bibo(value: Any, what: str, line: int, col: int, name: str) -> bytes:
    if isinstance(value, str):
        return value.encode("utf-8")
    if isinstance(value, list):
        data = bytearray()
        for item in value:
            if type(item) is not int or not (0 <= item <= 255):
                raise BiboRuntimeError(
                    f"'{name}' needs {what} as text or a list of byte values from 0 to 255.",
                    line,
                    col,
                )
            data.append(item)
        return bytes(data)
    raise BiboRuntimeError(
        f"'{name}' needs {what} as text or a list of byte values from 0 to 255, "
        f"but got {type_label(value)}.",
        line,
        col,
    )


def _close_entry(entry: _Entry) -> None:
    obj = entry.obj
    if entry.kind in ("socket", "listener"):
        try:
            obj.close()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# TCP
# ---------------------------------------------------------------------------

def builtin_tcp_listen(engine, args, line: int, col: int, name: str):
    _check_argc("net.tcp_listen", args, line, col, 3)
    name = "net.tcp_listen"
    host = _need_string(args[0], "a host name or IP address", line, col, name).strip()
    if not host or any(char.isspace() for char in host) or "\x00" in host:
        raise BiboRuntimeError(
            "'net.tcp_listen' needs a host name or IP address such as '127.0.0.1'.", line, col
        )
    port = _need_port(args[1], "a port", line, col, name)
    backlog = _need_whole(args[2], "a backlog size", 1, 65535, line, col, name)
    sock = None
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM, flags=socket.AI_PASSIVE)
        if not infos:
            raise OSError(f"could not resolve '{host}'")
        family, socktype, proto, _canonname, address = infos[0]
        sock = socket.socket(family, socktype, proto)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(address)
        sock.listen(backlog)
    except OSError as error:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        raise _operation_error(f"net.tcp_listen({host}:{port})", error, line, col) from None
    return _register("listener", sock)


def builtin_local_port(engine, args, line: int, col: int, name: str):
    _check_argc("net.local_port", args, line, col, 1)
    sock = _require(args[0], ("listener", "socket"), "net.local_port", line, col)
    try:
        return int(sock.getsockname()[1])
    except OSError as error:
        raise _operation_error("net.local_port", error, line, col) from None


def builtin_tcp_accept(engine, args, line: int, col: int, name: str):
    _check_argc("net.tcp_accept", args, line, col, 2)
    name = "net.tcp_accept"
    listener = _require(args[0], ("listener",), name, line, col)
    timeout = _optional_timeout(args[1], line, col, name)
    previous_timeout = None
    try:
        previous_timeout = listener.gettimeout()
        listener.settimeout(timeout)
        connection, _address = listener.accept()
    except (socket.timeout, TimeoutError):
        return None
    except BlockingIOError:
        return None
    except OSError as error:
        raise _operation_error("net.tcp_accept", error, line, col) from None
    finally:
        try:
            listener.settimeout(previous_timeout)
        except OSError:
            pass
    return _register("socket", connection)


def builtin_tcp_connect(engine, args, line: int, col: int, name: str):
    _check_argc("net.tcp_connect", args, line, col, 3)
    name = "net.tcp_connect"
    host = _need_string(args[0], "a host name or IP address", line, col, name).strip()
    if not host:
        raise BiboRuntimeError("'net.tcp_connect' needs a host name or IP address.", line, col)
    port = _need_port(args[1], "a port", line, col, name, allow_zero=False)
    timeout = _optional_timeout(args[2], line, col, name)
    sock = None
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.settimeout(None)
    except OSError as error:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        raise _operation_error(f"net.tcp_connect({host}:{port})", error, line, col) from None
    return _register("socket", sock)


# ---------------------------------------------------------------------------
# Sending and receiving
# ---------------------------------------------------------------------------

def builtin_send(engine, args, line: int, col: int, name: str):
    _check_argc("net.send", args, line, col, 2)
    name = "net.send"
    sock = _require(args[0], ("socket",), name, line, col)
    data = _bytes_from_bibo(args[1], "data", line, col, name)
    try:
        sock.sendall(data)
    except OSError as error:
        raise _operation_error("net.send", error, line, col) from None
    return len(data)


def _recv_bytes(sock: Any, max_bytes: int, line: int, col: int, operation: str):
    try:
        data = sock.recv(max_bytes)
    except (socket.timeout, TimeoutError) as error:
        raise _operation_error(operation, error, line, col) from None
    except OSError as error:
        raise _operation_error(operation, error, line, col) from None
    if not data:
        return None
    return data


def builtin_recv(engine, args, line: int, col: int, name: str):
    _check_argc("net.recv", args, line, col, 2)
    name = "net.recv"
    sock = _require(args[0], ("socket",), name, line, col)
    max_bytes = _need_whole(args[1], "a byte count", 1, _MAX_BYTES_LIMIT, line, col, name)
    data = _recv_bytes(sock, max_bytes, line, col, name)
    return None if data is None else list(data)


def builtin_recv_exact(engine, args, line: int, col: int, name: str):
    """Read a fixed-size TCP frame without consuming bytes from the next one."""
    name = "net.recv_exact"
    _check_argc(name, args, line, col, 2)
    sock = _require(args[0], ("socket",), name, line, col)
    size = _need_whole(args[1], "a byte count", 0, _MAX_BYTES_LIMIT, line, col, name)
    result = bytearray()
    while len(result) < size:
        chunk = _recv_bytes(sock, min(size - len(result), 65536), line, col, name)
        if chunk is None:
            if not result:
                return None
            raise BiboRuntimeError(f"net.recv_exact: EOF after {len(result)} of {size} bytes.", line, col)
        result.extend(chunk)
    return list(result)


def builtin_recv_text(engine, args, line: int, col: int, name: str):
    _check_argc("net.recv_text", args, line, col, 2)
    name = "net.recv_text"
    sock = _require(args[0], ("socket",), name, line, col)
    max_bytes = _need_whole(args[1], "a byte count", 1, _MAX_BYTES_LIMIT, line, col, name)
    data = _recv_bytes(sock, max_bytes, line, col, name)
    return None if data is None else data.decode("utf-8", errors="replace")


def builtin_set_timeout(engine, args, line: int, col: int, name: str):
    _check_argc("net.set_timeout", args, line, col, 2)
    name = "net.set_timeout"
    sock = _require(args[0], ("socket", "listener"), name, line, col)
    timeout = _optional_timeout(args[1], line, col, name)
    try:
        sock.settimeout(timeout)
    except OSError as error:
        raise _operation_error("net.set_timeout", error, line, col) from None
    return None


def builtin_close(engine, args, line: int, col: int, name: str):
    _check_argc("net.close", args, line, col, 1)
    value = args[0]
    if not (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    ):
        raise BiboRuntimeError(
            f"'net.close' needs a network handle, but got {type_label(value)}.", line, col
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        entry = _handles.pop(handle_id, None)
    if entry is None:
        raise BiboRuntimeError(
            "'net.close' received a network handle that was already closed or is not valid.",
            line,
            col,
        )
    _close_entry(entry)
    return None


# ---------------------------------------------------------------------------
# TLS
# ---------------------------------------------------------------------------

def builtin_tls_context(engine, args, line: int, col: int, name: str):
    _check_argc("net.tls_context", args, line, col, 1)
    name = "net.tls_context"
    options = args[0]
    if not isinstance(options, dict):
        raise BiboRuntimeError(
            f"'{name}' needs options as a map, but got {type_label(options)}.", line, col
        )
    for key in options:
        if not isinstance(key, str) or key not in _TLS_OPTIONS:
            raise BiboRuntimeError(
                f"'{name}' does not recognize option '{key}'. Supported options: cafile, cert, key, verify.",
                line,
                col,
            )
    for key in ("cafile", "cert", "key"):
        if key in options and (not isinstance(options[key], str) or not options[key]):
            raise BiboRuntimeError(
                f"'{name}' option '{key}' must be a non-empty file path.", line, col
            )
    verify = options.get("verify", True)
    if not isinstance(verify, bool):
        raise BiboRuntimeError(f"'{name}' option 'verify' must be true or false.", line, col)
    server_mode = "cert" in options or "key" in options
    try:
        if server_mode:
            if "cert" not in options or "key" not in options:
                raise BiboRuntimeError(
                    f"'{name}' needs both 'cert' and 'key' for a server context.", line, col
                )
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(options["cert"], options["key"])
        elif verify:
            context = ssl.create_default_context(cafile=options.get("cafile"))
        else:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
    except BiboRuntimeError:
        raise
    except (OSError, ssl.SSLError, ValueError) as error:
        raise _operation_error("net.tls_context", error, line, col) from None
    return _register("context", context)


def _wrap_tls(context: ssl.SSLContext, sock: Any, server_side: bool, server_hostname, line: int, col: int):
    try:
        if server_side:
            return context.wrap_socket(sock, server_side=True)
        return context.wrap_socket(sock, server_hostname=server_hostname)
    except (OSError, ssl.SSLError, ValueError) as error:
        try:
            sock.close()
        except OSError:
            pass
        raise _operation_error("net TLS handshake", error, line, col) from None


def builtin_tls_wrap(engine, args, line: int, col: int, name: str):
    _check_argc("net.tls_wrap", args, line, col, 4)
    name = "net.tls_wrap"
    context = _require(args[0], ("context",), name, line, col)
    sock = _require(args[1], ("socket",), name, line, col)
    server_side = args[2]
    if not isinstance(server_side, bool):
        raise BiboRuntimeError(f"'{name}' needs server_side to be true or false.", line, col)
    server_hostname = args[3]
    if server_hostname is not None:
        server_hostname = _need_string(server_hostname, "a server name", line, col, name)
    if not server_side and not server_hostname:
        raise BiboRuntimeError(
            f"'{name}' needs server_hostname for a client TLS connection.", line, col
        )
    _drop(args[1])
    wrapped = _wrap_tls(context, sock, server_side, server_hostname, line, col)
    return _register("socket", wrapped)


def builtin_tls_accept(engine, args, line: int, col: int, name: str):
    _check_argc("net.tls_accept", args, line, col, 3)
    name = "net.tls_accept"
    listener = _require(args[0], ("listener",), name, line, col)
    context = _require(args[1], ("context",), name, line, col)
    timeout = _optional_timeout(args[2], line, col, name)
    previous_timeout = None
    try:
        previous_timeout = listener.gettimeout()
        listener.settimeout(timeout)
        connection, _address = listener.accept()
    except (socket.timeout, TimeoutError, BlockingIOError):
        return None
    except OSError as error:
        raise _operation_error("net.tls_accept", error, line, col) from None
    finally:
        try:
            listener.settimeout(previous_timeout)
        except OSError:
            pass
    try:
        connection.settimeout(timeout)
        wrapped = context.wrap_socket(connection, server_side=True)
        wrapped.settimeout(None)
    except (OSError, ssl.SSLError, ValueError) as error:
        try:
            connection.close()
        except OSError:
            pass
        raise _operation_error("net.tls_accept handshake", error, line, col) from None
    return _register("socket", wrapped)


def builtin_tls_connect(engine, args, line: int, col: int, name: str):
    _check_argc("net.tls_connect", args, line, col, 5)
    name = "net.tls_connect"
    host = _need_string(args[0], "a host name or IP address", line, col, name).strip()
    if not host:
        raise BiboRuntimeError("'net.tls_connect' needs a host name or IP address.", line, col)
    port = _need_port(args[1], "a port", line, col, name, allow_zero=False)
    context = _require(args[2], ("context",), name, line, col)
    server_hostname = args[3]
    if server_hostname is None:
        server_hostname = host
    else:
        server_hostname = _need_string(server_hostname, "a server name", line, col, name)
    timeout = _optional_timeout(args[4], line, col, name)
    sock = None
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        wrapped = context.wrap_socket(sock, server_hostname=server_hostname)
        wrapped.settimeout(None)
    except (OSError, ssl.SSLError, ValueError) as error:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        raise _operation_error(f"net.tls_connect({host}:{port})", error, line, col) from None
    return _register("socket", wrapped)


# ---------------------------------------------------------------------------
# UDP
# ---------------------------------------------------------------------------

def builtin_udp_socket(engine, args, line: int, col: int, name: str):
    _check_argc("net.udp_socket", args, line, col, 2)
    name = "net.udp_socket"
    host = _need_string(args[0], "a host name or IP address", line, col, name).strip()
    if not host:
        raise BiboRuntimeError("'net.udp_socket' needs a host name or IP address.", line, col)
    port = _need_port(args[1], "a port", line, col, name)
    sock = None
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM, flags=socket.AI_PASSIVE)
        family, socktype, proto, _canonname, address = infos[0]
        sock = socket.socket(family, socktype, proto)
        sock.bind(address)
    except OSError as error:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        raise _operation_error(f"net.udp_socket({host}:{port})", error, line, col) from None
    return _register("socket", sock)


def builtin_udp_send(engine, args, line: int, col: int, name: str):
    _check_argc("net.udp_send", args, line, col, 4)
    name = "net.udp_send"
    sock = _require(args[0], ("socket",), name, line, col)
    host = _need_string(args[1], "a host name or IP address", line, col, name).strip()
    port = _need_port(args[2], "a port", line, col, name, allow_zero=False)
    data = _bytes_from_bibo(args[3], "data", line, col, name)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
        return sock.sendto(data, infos[0][4])
    except OSError as error:
        raise _operation_error("net.udp_send", error, line, col) from None


def builtin_udp_recv(engine, args, line: int, col: int, name: str):
    _check_argc("net.udp_recv", args, line, col, 2)
    name = "net.udp_recv"
    sock = _require(args[0], ("socket",), name, line, col)
    max_bytes = _need_whole(args[1], "a byte count", 1, _MAX_BYTES_LIMIT, line, col, name)
    try:
        data, address = sock.recvfrom(max_bytes)
    except (socket.timeout, TimeoutError) as error:
        raise _operation_error("net.udp_recv", error, line, col) from None
    except OSError as error:
        raise _operation_error("net.udp_recv", error, line, col) from None
    return {"data": list(data), "host": address[0], "port": address[1]}
