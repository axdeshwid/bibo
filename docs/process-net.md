# Processes and networking (`process`, `net`)

`process` runs external programs and `net` opens TCP, UDP and TLS connections.
Both are standard library modules added for v2.4.0, written in Bibo with lazy
Python helpers (`bibo/processmodule.py`, `bibo/netmodule.py`). They work on
both engines and use only the Python standard library.

Both modules run with the permissions of the current user. They are meant for
trusted programs and have no sandbox.

## `process`

| Function | Meaning |
|---|---|
| `process.run(argv, options = {})` | Run a program to completion and return `status`, `ok`, `timed_out`, `stdout`, `stderr`. |
| `process.start(argv, options = {})` | Start a background program and return a process handle. |
| `process.wait(handle, timeout = null)` | Wait for a started process and return its result map. |
| `process.poll(handle)` | Exit status, or `null` while the process is running. |
| `process.kill(handle)` | Kill a running process. |
| `process.pid(handle)` | Operating system process id. |
| `process.release(handle)` | Drop the handle after the process has ended. |
| `process.which(program)` | Full path of a program on `PATH`, or `null`. |

`argv` is a non-empty list of text arguments. The program is started without a
shell unless `shell: true` is set; in that mode a command text is accepted.

Options for `process.run`:

| Option | Meaning |
|---|---|
| `cwd` | Folder path for the child process. |
| `env` | Map of environment overrides; `null` removes a variable. |
| `input` | Text sent to standard input as UTF-8. |
| `shell` | `true` to run a command text through the system shell. |
| `text` | `false` to return `stdout` and `stderr` as byte lists (default `true`). |
| `timeout` | Seconds before the child is killed; the result has `timed_out: true`. |

`process.start` accepts `cwd`, `env` and `shell`. `process.wait` takes a
timeout in seconds or `null`; a timeout returns `timed_out: true` and leaves
the process running so the caller can call `kill` or wait again.

```bibo
import process

result = process.run(["python", "--version"])
if result["ok"] {
    print(result["stdout"])
}

ffmpeg = process.which("ffmpeg")
if ffmpeg == null {
    print("FFmpeg is not installed")
} else {
    info = process.run([ffmpeg, "-version"])
    print(info["stdout"])
}
```

A timed run of a long command:

```bibo
r = process.run(["python", "-c", "import time; time.sleep(10)"], {"timeout": 2})
if r["timed_out"] {
    print("stopped after two seconds")
}
```

Errors: a missing executable raises a runtime error with an install hint
(`process.run could not start 'ffmpeg': executable not found`); invalid
options and argument types raise clear runtime errors. `process.run` does not
raise on a non-zero exit status; check `r["ok"]` and `r["status"]`.

`process` is the foundation for optional tools such as FFmpeg, Buildozer,
Briefcase, PyInstaller and compilers. The v2.6.0 `media` helpers and the
v2.8.0 packaging commands will call through this module.

## `net`

| Function | Meaning |
|---|---|
| `net.tcp_listen(host, port, backlog = 128)` | Listen for TCP connections; port `0` picks a free port. |
| `net.local_port(handle)` | Bound local port of a listener or socket. |
| `net.tcp_accept(listener, timeout = null)` | Accept one connection; returns `null` on timeout. |
| `net.tcp_connect(host, port, timeout = null)` | Connect to a TCP server. |
| `net.send(connection, data)` | Send text (UTF-8) or a byte list; returns the byte count. |
| `net.recv(connection, max_bytes = 65536)` | Receive a byte list, or `null` at end of stream. |
| `net.recv_text(connection, max_bytes = 65536)` | Receive UTF-8 text, or `null` at end of stream. |
| `net.set_timeout(handle, seconds)` | Socket timeout in seconds, or `null` for blocking calls. |
| `net.close(handle)` | Close a connection, listener, UDP socket or TLS context. |
| `net.tls_context(options = {})` | Create a TLS context. |
| `net.tls_accept(listener, context, timeout = null)` | Accept and complete a server-side TLS handshake. |
| `net.tls_connect(host, port, context, server_hostname = null, timeout = null)` | Connect and complete a client-side TLS handshake. |
| `net.tls_wrap(context, connection, server_side = false, server_hostname = null)` | Wrap an open TCP connection with TLS. |
| `net.udp_socket(host = "127.0.0.1", port = 0)` | Bind a UDP socket. |
| `net.udp_send(handle, host, port, data)` | Send a datagram. |
| `net.udp_recv(handle, max_bytes = 65536)` | Receive a datagram as a map with `data`, `host`, `port`. |

### TCP client

```bibo
import net

connection = net.tcp_connect("127.0.0.1", 8080, 5)
net.set_timeout(connection, 5)
net.send(connection, "GET /status\r\n")
reply = net.recv_text(connection, 65536)
if reply != null {
    print(reply)
}
net.close(connection)
```

### TCP echo server

```bibo
import net

listener = net.tcp_listen("127.0.0.1", 0)
print("listening on", net.local_port(listener))
connection = net.tcp_accept(listener, 30)
if connection != null {
    net.set_timeout(connection, 10)
    data = net.recv_text(connection, 4096)
    if data != null {
        net.send(connection, data)
    }
    net.close(connection)
}
net.close(listener)
```

### TLS

Server context options: `cert` and `key` file paths. Client context options:
`cafile` (PEM file of trusted certificates) and `verify` (default `true`; set
`false` only for local tests). Without `cafile` a client context uses the
system trust store.

```bibo
# Server
import net
context = net.tls_context({"cert": "cert.pem", "key": "key.pem"})
listener = net.tcp_listen("127.0.0.1", 8443)
connection = net.tls_accept(listener, context, 30)
if connection != null {
    print(net.recv_text(connection, 4096))
    net.send(connection, "pong")
    net.close(connection)
}
net.close(listener)
net.close(context)

# Client
client_context = net.tls_context({"cafile": "cert.pem"})
c = net.tls_connect("localhost", 8443, client_context, "localhost", 5)
net.send(c, "ping")
print(net.recv_text(c, 32))
net.close(c)
net.close(client_context)
```

### UDP

```bibo
import net

socket_handle = net.udp_socket("127.0.0.1", 0)
net.set_timeout(socket_handle, 5)
net.udp_send(socket_handle, "127.0.0.1", 9000, "ping")
reply = net.udp_recv(socket_handle, 2048)
print(reply["host"], reply["port"], reply["data"])
net.close(socket_handle)
```

### Data and errors

Text is encoded as UTF-8. Binary data uses byte lists (`0` to `255`). `recv`
and `recv_text` return `null` at end of stream. A receive timeout raises a
runtime error that includes `TimeoutError`; `tcp_accept` returns `null` on
timeout instead so server loops can continue. Closed handles raise runtime
errors when used again.

### Limits

- The API is blocking with socket timeouts. There is no selector, event loop
  or async API yet.
- TLS uses Python's `ssl` module and the system OpenSSL build; protocol versions
  and ciphers follow the platform defaults.
- `tcp_listen` resolves the host to the first address from `getaddrinfo`;
  pass `127.0.0.1`, `0.0.0.0`, `::1` or `::` to be explicit.
- Network access is not sandboxed. A public server must validate all input it
  receives.

## Production web servers

The built-in production web mode uses HTTP keep-alive, TLS, timeouts and
graceful shutdown from the same standard-library building blocks. See
[`docs/web.md`](web.md#production-mode) for `web.serve` options. External WSGI
servers and multi-process worker supervision are planned as the remaining
v2.4.0 work.
