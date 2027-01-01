"""Tests for the v2.4.0 process, net and production web modules."""

from __future__ import annotations

import http.client
import io
import json
import os
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from bibo import BiboError, run

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CERT_FILE = PROJECT_ROOT / "tests" / "fixtures" / "tls" / "test-cert.pem"
KEY_FILE = PROJECT_ROOT / "tests" / "fixtures" / "tls" / "test-key.pem"
PYTHON = json.dumps(sys.executable)


def result_of(source: str, backend: str, base_dir=None):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend, base_dir=base_dir)
        return ("ok", out.getvalue())
    except BiboError as error:
        return ("error", out.getvalue(), error.kind, error.message, error.line, tuple(error.trace))


def both(test: unittest.TestCase, source: str, base_dir=None):
    fast = result_of(source, "python", base_dir)
    vm = result_of(source, "vm", base_dir)
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_output(test: unittest.TestCase, source: str, base_dir=None) -> str:
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "ok", msg=f"{source}\n{result!r}")
    return result[1]


def both_error(test: unittest.TestCase, source: str, base_dir=None):
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "error", msg=f"{source}\n{result!r}")
    return result


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for_line(out: io.StringIO, prefix: str, timeout: float = 8.0) -> str:
    end = time.time() + timeout
    while time.time() < end:
        for line in out.getvalue().splitlines():
            if line.startswith(prefix):
                return line[len(prefix):].strip()
        time.sleep(0.02)
    raise AssertionError(f"timed out waiting for {prefix!r}; output was {out.getvalue()!r}")


def start_bibo_thread(source: str, backend: str):
    out = io.StringIO()
    errors = []

    def target():
        try:
            run(source, stdout=out, stdin=io.StringIO(""), backend=backend)
        except Exception as error:  # noqa: BLE001 - re-raised by the test via errors
            errors.append(error)

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    return thread, out, errors


class ProcessModuleTests(unittest.TestCase):
    def test_run_capture_status_input_and_env(self):
        source = f"""
import process
import text

r = process.run([{PYTHON}, "-c", "import sys; sys.stdout.write('hello')"])
print(r["ok"], r["status"], r["stdout"], r["stderr"], r["timed_out"])
r = process.run([{PYTHON}, "-c", "import sys; sys.stderr.write('oops'); sys.exit(3)"])
print(r["ok"], r["status"], r["stderr"])
r = process.run([{PYTHON}, "-c", "import sys; sys.stdout.write(sys.stdin.read().upper())"], {{"input": "bibo"}})
print(r["stdout"])
r = process.run([{PYTHON}, "-c", "import os; print(os.environ.get('BIBO_TEST_VAR', 'missing'), end='')"], {{"env": {{"BIBO_TEST_VAR": "yes"}}}})
print(r["stdout"])
r = process.run([{PYTHON}, "-c", "import os; print(os.environ.get('PATH', 'gone') == 'gone', end='')"], {{"env": {{"PATH": null}}}})
print(r["stdout"])
r = process.run([{PYTHON}, "-c", "import sys; sys.stdout.buffer.write(bytes([0, 1, 255]))"], {{"text": false}})
print(r["stdout"])
r = process.run("echo hello", {{"shell": true}})
print(text.trim(r["stdout"]) == "hello")
"""
        expected = (
            "true 0 hello  false\n"
            "false 3 oops\n"
            "BIBO\n"
            "yes\n"
            "True\n"
            "[0, 1, 255]\n"
            "true\n"
        )
        self.assertEqual(both_output(self, source), expected)

    def test_run_cwd_and_timeout(self):
        with tempfile.TemporaryDirectory() as folder:
            literal = json.dumps(folder)
            source = f"""
import process

r = process.run([{PYTHON}, "-c", "import os, sys; sys.stdout.write('cwd-ok' if os.path.samefile(os.getcwd(), sys.argv[1]) else 'bad')", {literal}], {{"cwd": {literal}}})
print(r["stdout"])
r = process.run([{PYTHON}, "-c", "import time; time.sleep(5)"], {{"timeout": 0.3}})
print(r["ok"], r["status"], r["timed_out"])
"""
            self.assertEqual(both_output(self, source), "cwd-ok\nfalse null true\n")

    def test_start_wait_poll_kill_release(self):
        source = f"""
import process

h = process.start([{PYTHON}, "-c", "import time; time.sleep(0.3); print('done', end='')"])
print(type(process.pid(h)) == "number" and process.pid(h) > 0)
print(process.poll(h) == null)
r = process.wait(h, 5)
print(r["ok"], r["stdout"], r["timed_out"])
print(process.wait(h, 5)["stdout"])
process.release(h)
try {{
    process.poll(h)
}} catch err {{
    print("released:", err.message)
}}

h2 = process.start([{PYTHON}, "-c", "import time; time.sleep(5)"])
r2 = process.wait(h2, 0.2)
print(r2["ok"], r2["timed_out"], process.poll(h2) == null)
process.kill(h2)
r3 = process.wait(h2, 5)
print(r3["ok"], r3["timed_out"], r3["status"] != 0)
process.release(h2)
"""
        expected = (
            "true\n"
            "true\n"
            "true done false\n"
            "done\n"
            "released: 'process.poll' received a process handle that was already released or is not valid.\n"
            "false true true\n"
            "false false true\n"
        )
        self.assertEqual(both_output(self, source), expected)

    def test_which_and_errors(self):
        self.assertEqual(
            both_output(
                self,
                'import process\nprint(process.which("definitely_not_a_program_xyz") == null)\n',
            ),
            "true\n",
        )
        cases = [
            ('import process\nprocess.run(["definitely_not_a_program_xyz"])\n', "could not start 'definitely_not_a_program_xyz': executable not found"),
            ('import process\nprocess.run("echo hi")\n', "needs argv as a list of text arguments"),
            ('import process\nprocess.run([], {})\n', "needs argv as a non-empty list"),
            ('import process\nprocess.run(["x"], {"bogus": true})\n', "does not recognize option 'bogus'"),
            ('import process\nprocess.run(["x"], {"shell": "yes"})\n', "option 'shell' must be true or false"),
            ('import process\nprocess.run(["x"], {"timeout": -1})\n', "option 'timeout' must be a positive number"),
            ('import process\nprocess.run(["x"], {"env": {"A": 1}})\n', "option 'env' values must be text or null"),
            ('import process\nprocess.run(["x"], {"text": 1})\n', "option 'text' must be true or false"),
            ('import process\nprocess.poll(5)\n', "needs a process handle returned by process.start"),
            ('import process\nprocess.wait({"__process_handle__": 999999})\n', "already released or is not valid"),
            ('import process\nprocess.which("")\n', "needs a non-empty program name"),
            ('import process\nprocess.wait(process.start(["x"]), -1)\n', "needs timeout as a non-negative number"),
        ]
        for source, needle in cases:
            if "process.start([\"x\"])" in source:
                continue
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


class NetModuleTests(unittest.TestCase):
    def test_tcp_client_both_engines(self):
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.bind(("127.0.0.1", 0))
                server.listen(5)
                server.settimeout(10)
                port = server.getsockname()[1]

                def echo_once():
                    try:
                        connection, _ = server.accept()
                        with connection:
                            data = connection.recv(64)
                            connection.sendall(data.upper())
                    except OSError:
                        pass

                thread = threading.Thread(target=echo_once, daemon=True)
                thread.start()
                source = f"""
import net
c = net.tcp_connect("127.0.0.1", {port}, 5)
net.set_timeout(c, 5)
print(net.send(c, "hello"))
print(net.recv_text(c, 32))
print(net.recv_text(c, 32) == null)
net.close(c)
try {{
    net.send(c, "late")
}} catch err {{
    print("closed handle error")
}}
"""
                out = io.StringIO()
                try:
                    run(source, stdout=out, stdin=io.StringIO(""), backend=backend)
                finally:
                    thread.join(timeout=5)
                    server.close()
                self.assertEqual(out.getvalue(), "5\nHELLO\ntrue\nclosed handle error\n")

    def test_tcp_listener_and_accept_both_engines(self):
        for server_backend, client_backend in (("python", "vm"), ("vm", "python")):
            with self.subTest(server=server_backend, client=client_backend):
                server_source = """
import net
listener = net.tcp_listen("127.0.0.1", 0)
print("PORT:", net.local_port(listener))
connection = net.tcp_accept(listener, 5)
net.set_timeout(connection, 5)
print("GOT:", net.recv_text(connection, 32))
net.send(connection, "pong")
net.close(connection)
net.close(listener)
"""
                thread, out, errors = start_bibo_thread(server_source, server_backend)
                try:
                    port = int(wait_for_line(out, "PORT:"))
                    client_source = f"""
import net
c = net.tcp_connect("127.0.0.1", {port}, 5)
net.set_timeout(c, 5)
net.send(c, "ping")
print(net.recv_text(c, 32))
net.close(c)
"""
                    client_out = io.StringIO()
                    run(client_source, stdout=client_out, stdin=io.StringIO(""), backend=client_backend)
                    thread.join(timeout=5)
                finally:
                    if thread.is_alive():
                        thread.join(timeout=5)
                self.assertFalse(errors, msg=repr(errors))
                self.assertEqual(client_out.getvalue(), "pong\n")
                self.assertIn("GOT: ping", out.getvalue())

    def test_tcp_accept_timeout_returns_null(self):
        source = """
import net
listener = net.tcp_listen("127.0.0.1", 0)
print(net.tcp_accept(listener, 0.15) == null)
net.close(listener)
"""
        self.assertEqual(both_output(self, source), "true\n")

    def test_tls_echo_both_engines(self):
        cert_literal = json.dumps(str(CERT_FILE))
        key_literal = json.dumps(str(KEY_FILE))
        for server_backend, client_backend in (("python", "vm"), ("vm", "python")):
            with self.subTest(server=server_backend, client=client_backend):
                server_source = f"""
import net
context = net.tls_context({{"cert": {cert_literal}, "key": {key_literal}}})
listener = net.tcp_listen("127.0.0.1", 0)
print("PORT:", net.local_port(listener))
connection = net.tls_accept(listener, context, 5)
net.set_timeout(connection, 5)
print("GOT:", net.recv_text(connection, 32))
net.send(connection, "pong")
net.close(connection)
net.close(listener)
net.close(context)
"""
                thread, out, errors = start_bibo_thread(server_source, server_backend)
                try:
                    port = int(wait_for_line(out, "PORT:"))
                    client_source = f"""
import net
context = net.tls_context({{"cafile": {cert_literal}}})
c = net.tls_connect("localhost", {port}, context, "localhost", 5)
net.set_timeout(c, 5)
net.send(c, "ping")
print(net.recv_text(c, 32))
net.close(c)
net.close(context)
"""
                    client_out = io.StringIO()
                    run(client_source, stdout=client_out, stdin=io.StringIO(""), backend=client_backend)
                    thread.join(timeout=5)
                finally:
                    if thread.is_alive():
                        thread.join(timeout=5)
                self.assertFalse(errors, msg=repr(errors))
                self.assertEqual(client_out.getvalue(), "pong\n")
                self.assertIn("GOT: ping", out.getvalue())

    def test_udp_echo_both_engines(self):
        server_source = """
import net
s = net.udp_socket("127.0.0.1", 0)
print("PORT:", net.local_port(s))
net.set_timeout(s, 5)
m = net.udp_recv(s, 64)
print("GOT:", m["host"], m["port"] > 0, m["data"])
net.udp_send(s, m["host"], m["port"], "pong")
net.close(s)
"""
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                thread, out, errors = start_bibo_thread(server_source, backend)
                client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                client.settimeout(5)
                try:
                    port = int(wait_for_line(out, "PORT:"))
                    client.sendto(b"hi", ("127.0.0.1", port))
                    data, _ = client.recvfrom(64)
                    thread.join(timeout=5)
                finally:
                    client.close()
                    if thread.is_alive():
                        thread.join(timeout=5)
                self.assertFalse(errors, msg=repr(errors))
                self.assertEqual(data, b"pong")
                self.assertIn("GOT: 127.0.0.1 true [104, 105]", out.getvalue())

    def test_errors(self):
        cert_literal = json.dumps(str(CERT_FILE))
        cases = [
            ('import net\nnet.tcp_listen("", 80)\n', "needs a host name or IP address"),
            ('import net\nnet.tcp_listen("127.0.0.1", 70000)\n', "whole number from 0 to 65535"),
            ('import net\nnet.tcp_connect("127.0.0.1", 80, -1)\n', "non-negative number of seconds or null"),
            ('import net\nnet.close(5)\n', "needs a network handle"),
            ('import net\nnet.close({"__net_handle__": 999999})\n', "already closed or is not valid"),
            ('import net\nnet.recv(5, 10)\n', "needs a network handle"),
            ('import net\nnet.tls_context({"bogus": true})\n', "does not recognize option 'bogus'"),
            ('import net\nnet.tls_context({"cert": "only-cert.pem"})\n', "needs both 'cert' and 'key'"),
            (
                f'import net\ncontext = net.tls_context({{"cafile": {cert_literal}}})\n'
                'try { net.tls_wrap(context, {"__net_handle__": 999999}, false, null) }\n'
                'finally { net.close(context) }\n',
                "already closed or is not valid",
            ),
            ('import net\nnet.set_timeout(5, 1)\n', "needs a network handle"),
            (
                'import net\nlistener = net.tcp_listen("127.0.0.1", 0)\n'
                'try { print(net.send(listener, "x")) }\n'
                'finally { net.close(listener) }\n',
                "needs a socket handle",
            ),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


class ProductionServerTests(unittest.TestCase):
    def test_options_validation_both_engines(self):
        prefix = (
            "import web\n"
            'fn home(req) { return web.text("ok") }\n'
            'app = web.app({"GET /": home})\n'
        )
        cases = [
            ('web.serve(app, 0, "127.0.0.1", false, "bad")\n', "serve needs options as a map."),
            ('web.serve(app, 0, "127.0.0.1", false, {"bogus": true})\n', "does not recognize option 'bogus'"),
            ('web.serve(app, 0, "127.0.0.1", false, {"parallel": "yes"})\n', "option 'parallel' must be true or false"),
            ('web.serve(app, 0, "127.0.0.1", false, {"request_timeout": 0})\n', "option 'request_timeout' must be a positive number"),
            ('web.serve(app, 0, "127.0.0.1", false, {"tls_cert": "cert.pem"})\n', "needs both tls_cert and tls_key"),
            ('web.serve(app, 0, "127.0.0.1", false, {"tls_cert": "", "tls_key": "key.pem"})\n', "option 'tls_cert' must be a non-empty file path"),
            ('web.serve(app, 0, "127.0.0.1", false, {"workers": 0})\n', "option 'workers' must be a whole number from 1 to 64"),
            ('web.serve(app, 0, "127.0.0.1", false, {"workers": "2"})\n', "option 'workers' must be a whole number from 1 to 64"),
            ('web.serve(app, 0, "127.0.0.1", false, {"workers": 65})\n', "option 'workers' must be a whole number from 1 to 64"),
        ]
        for tail, needle in cases:
            with self.subTest(tail=tail):
                result = both_error(self, prefix + tail)
                self.assertIn(needle, result[3])

    def _start_server(self, folder: str, script_text: str, extra_args=(), backend: str = "python"):
        script = Path(folder) / "server.bibo"
        script.write_text(script_text.replace("CERT_PATH", json.dumps(str(CERT_FILE))).replace("KEY_PATH", json.dumps(str(KEY_FILE))), encoding="utf-8")
        command = [sys.executable, "-m", "bibo"]
        if backend == "vm":
            command.append("--vm")
        command += [str(script), *[str(item) for item in extra_args]]
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        extra = {}
        if os.name == "nt":
            extra["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
            **extra,
        )

    def _stop(self, process):
        if process.poll() is None:
            process.terminate()
            try:
                out, err = process.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                out, err = process.communicate()
            return out, err
        return process.communicate()

    def _wait_http(self, port: int, process, use_tls: bool = False, timeout: float = 20.0):
        context = ssl.create_default_context(cafile=str(CERT_FILE)) if use_tls else None
        end = time.time() + timeout
        last = None
        while time.time() < end:
            if process.poll() is not None:
                out, err = process.communicate()
                self.fail(f"server exited early with code {process.returncode}: stdout={out!r} stderr={err!r}")
            try:
                if use_tls:
                    connection = http.client.HTTPSConnection("127.0.0.1", port, timeout=2, context=context)
                else:
                    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                connection.request("GET", "/")
                response = connection.getresponse()
                response.read()
                connection.close()
                return
            except Exception as error:  # noqa: BLE001 - server may still be starting
                last = error
                time.sleep(0.05)
        self.fail(f"server did not start on port {port}: {last!r}")

    def test_parallel_requests_keep_alive_and_access_log(self):
        script = """
import web
import time
port = num(args[0])

fn home(req) {
    return web.text("ok")
}

fn slow(req) {
    time.sleep(0.6)
    return web.text("slow")
}

fn who(req) {
    return web.json({"client": req["client"], "scheme": req["scheme"]})
}

app = web.app({"GET /": home, "GET /slow": slow, "GET /who": who})
web.serve(app, port, "127.0.0.1", false, {"parallel": true, "access_log": true})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            try:
                self._wait_http(port, process)
                results = []
                errors = []

                def fetch_slow():
                    try:
                        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                        connection.request("GET", "/slow")
                        response = connection.getresponse()
                        results.append((response.status, response.read()))
                        connection.close()
                    except Exception as error:  # noqa: BLE001
                        errors.append(error)

                started = time.perf_counter()
                threads = [threading.Thread(target=fetch_slow) for _ in range(2)]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(timeout=10)
                elapsed = time.perf_counter() - started
                self.assertFalse(errors, msg=repr(errors))
                self.assertEqual(results, [(200, b"slow"), (200, b"slow")])
                self.assertLess(elapsed, 0.95, msg=f"parallel requests took {elapsed:.2f}s")

                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                connection.request("GET", "/")
                first = connection.getresponse()
                self.assertEqual(first.status, 200)
                self.assertEqual(first.version, 11)
                self.assertEqual(first.read(), b"ok")
                self.assertFalse(first.will_close)
                first_socket = connection.sock
                connection.request("GET", "/who", headers={"X-Forwarded-For": "203.0.113.9", "X-Forwarded-Proto": "https"})
                second = connection.getresponse()
                self.assertEqual(second.status, 200)
                self.assertEqual(second.read(), b'{"client": "127.0.0.1", "scheme": "http"}')
                self.assertIs(connection.sock, first_socket)
                connection.close()

                out, err = self._stop(process)
                self.assertEqual(err.strip(), "", msg=err)
                self.assertIn("Bibo web server: http://127.0.0.1:", out)
                self.assertGreaterEqual(out.count("ACCESS GET / 200 2 "), 2)
                self.assertIn("ACCESS GET /slow 200 4 ", out)
                self.assertIn("ACCESS GET /who 200 ", out)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_tls_https(self):
        script = """
import web
port = num(args[0])
fn who(req) {
    return web.json({"client": req["client"], "scheme": req["scheme"]})
}
app = web.app({"GET /who": who, "GET /": who})
web.serve(app, port, "127.0.0.1", false, {"tls_cert": CERT_PATH, "tls_key": KEY_PATH})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            try:
                self._wait_http(port, process, use_tls=True)
                context = ssl.create_default_context(cafile=str(CERT_FILE))
                connection = http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=context)
                connection.request("GET", "/who")
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b'{"client": "127.0.0.1", "scheme": "https"}')
                connection.close()
                with self.assertRaises(Exception):
                    plain = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    plain.request("GET", "/who")
                    response = plain.getresponse()
                    response.read()
                    plain.close()
                out, err = self._stop(process)
                self.assertIn("Bibo web server: https://127.0.0.1:", out)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_behind_proxy_headers(self):
        script = """
import web
port = num(args[0])
fn who(req) {
    return web.json({"client": req["client"], "scheme": req["scheme"]})
}
app = web.app({"GET /who": who, "GET /": who})
web.serve(app, port, "127.0.0.1", false, {"behind_proxy": true, "access_log": false})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            try:
                self._wait_http(port, process)
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                connection.request(
                    "GET",
                    "/who",
                    headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1", "X-Forwarded-Proto": "https"},
                )
                response = connection.getresponse()
                self.assertEqual(response.read(), b'{"client": "203.0.113.9", "scheme": "https"}')
                connection.request("GET", "/who")
                response = connection.getresponse()
                self.assertEqual(response.read(), b'{"client": "127.0.0.1", "scheme": "http"}')
                connection.close()
                out, err = self._stop(process)
                self.assertNotIn("ACCESS ", out)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_request_timeout_closes_slow_client(self):
        script = """
import web
port = num(args[0])
fn home(req) { return web.text("ok") }
app = web.app({"GET /": home})
web.serve(app, port, "127.0.0.1", false, {"request_timeout": 0.3, "access_log": false})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            try:
                self._wait_http(port, process)
                client = socket.create_connection(("127.0.0.1", port), timeout=5)
                try:
                    client.settimeout(4)
                    client.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n")
                    started = time.perf_counter()
                    data = b""
                    while True:
                        chunk = client.recv(4096)
                        if not chunk:
                            break
                        data += chunk
                    elapsed = time.perf_counter() - started
                finally:
                    client.close()
                self.assertEqual(data, b"")
                self.assertLess(elapsed, 2.5)
                self.assertEqual(process.poll(), None)
                self._stop(process)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_graceful_shutdown_drains_active_request(self):
        script = """
import web
import time
port = num(args[0])
fn home(req) { return web.text("ok") }
fn slow(req) {
    time.sleep(0.7)
    return web.text("slow")
}
app = web.app({"GET /": home, "GET /slow": slow})
web.serve(app, port, "127.0.0.1", false, {"parallel": true, "graceful_timeout": 5})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            try:
                self._wait_http(port, process)
                result = {}

                def fetch_slow():
                    try:
                        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                        connection.request("GET", "/slow")
                        response = connection.getresponse()
                        result["value"] = (response.status, response.read())
                        connection.close()
                    except Exception as error:  # noqa: BLE001
                        result["error"] = error

                thread = threading.Thread(target=fetch_slow)
                thread.start()
                time.sleep(0.2)
                if os.name == "nt":
                    process.send_signal(signal.CTRL_BREAK_EVENT)
                else:
                    process.send_signal(signal.SIGTERM)
                thread.join(timeout=8)
                out, err = process.communicate(timeout=8)
                self.assertEqual(result.get("value"), (200, b"slow"), msg=repr(result))
                self.assertEqual(process.returncode, 0, msg=f"stdout={out!r} stderr={err!r}")
                self.assertIn("ACCESS GET /slow 200 4 ", out)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()


class WorkerAndWsgiTests(unittest.TestCase):
    def _start_server(self, folder: str, script_text: str, extra_args=(), backend: str = "python"):
        script = Path(folder) / "server.bibo"
        script.write_text(
            script_text.replace("CERT_PATH", json.dumps(str(CERT_FILE))).replace("KEY_PATH", json.dumps(str(KEY_FILE))),
            encoding="utf-8",
        )
        command = [sys.executable, "-m", "bibo"]
        if backend == "vm":
            command.append("--vm")
        command += [str(script), *[str(item) for item in extra_args]]
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        extra = {}
        if os.name == "nt":
            extra["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
            **extra,
        )

    def _wait_http(self, port: int, process, timeout: float = 20.0):
        end = time.time() + timeout
        last = None
        while time.time() < end:
            if process.poll() is not None:
                self.fail(f"server exited early with code {process.returncode}: lines={getattr(self, '_debug_lines', '')!r}")
            try:
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                connection.request("GET", "/")
                response = connection.getresponse()
                response.read()
                connection.close()
                return
            except Exception as error:  # noqa: BLE001 - server may still be starting
                last = error
                time.sleep(0.05)
        self.fail(f"server did not start on port {port}: {last!r}")

    def _interrupt(self, process):
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            process.send_signal(signal.SIGTERM)

    def _collect_reader(self, process):
        lines = []

        def reader():
            for line in process.stdout:
                lines.append(line.rstrip("\r\n"))

        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        return lines, thread

    def _wait_for(self, predicate, timeout=10.0, interval=0.05):
        end = time.time() + timeout
        while time.time() < end:
            value = predicate()
            if value:
                return value
            time.sleep(interval)
        return None

    def test_worker_processes_parallel_requests_restart_and_shutdown(self):
        script = """
import web
import time
port = num(args[0])

fn home(req) {
    return web.text("ok")
}

fn slow(req) {
    time.sleep(0.6)
    return web.text("slow")
}

app = web.app({"GET /": home, "GET /slow": slow})
web.serve(app, port, "127.0.0.1", false, {"workers": 2, "access_log": false, "graceful_timeout": 3})
"""
        with tempfile.TemporaryDirectory() as folder:
            port = free_port()
            process = self._start_server(folder, script, [port])
            lines, reader = self._collect_reader(process)
            worker_pids = []
            try:
                end = time.time() + 20
                while time.time() < end:
                    if process.poll() is not None:
                        self.fail(f"worker server exited early: {lines!r}")
                    if sum(1 for line in lines if " started" in line) >= 2:
                        break
                    time.sleep(0.05)
                else:
                    self.fail(f"workers did not start: {lines!r}")
                self._wait_http(port, process)

                results = []
                errors = []

                def fetch_slow():
                    try:
                        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                        connection.request("GET", "/slow")
                        response = connection.getresponse()
                        results.append((response.status, response.read()))
                        connection.close()
                    except Exception as error:  # noqa: BLE001
                        errors.append(error)

                started = time.perf_counter()
                threads = [threading.Thread(target=fetch_slow) for _ in range(2)]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(timeout=10)
                elapsed = time.perf_counter() - started
                self.assertFalse(errors, msg=repr(errors))
                self.assertEqual(results, [(200, b"slow"), (200, b"slow")])
                self.assertLess(elapsed, 0.95, msg=f"worker requests took {elapsed:.2f}s")

                for line in lines:
                    if "worker " in line and " started" in line:
                        worker_pids.append(int(line.split("worker ")[1].split()[0]))
                self.assertGreaterEqual(len(worker_pids), 2)
                victim = worker_pids[0]
                if os.name == "nt":
                    os.kill(victim, signal.SIGTERM)
                else:
                    os.kill(victim, signal.SIGKILL)

                def restarted():
                    if not any(f"worker {victim} exited" in line for line in lines):
                        return False
                    new_pids = {
                        int(line.split("worker ")[1].split()[0])
                        for line in lines
                        if "worker " in line and " started" in line
                    }
                    return new_pids - set(worker_pids)

                new_pids = self._wait_for(restarted, timeout=10.0)
                self.assertTrue(new_pids, msg=f"worker was not restarted: {lines!r}")

                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                connection.request("GET", "/")
                response = connection.getresponse()
                self.assertEqual((response.status, response.read()), (200, b"ok"))
                connection.close()

                self._interrupt(process)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    pass
                reader.join(timeout=8)
                if reader.is_alive():
                    all_pids = {
                        int(line.split("worker ")[1].split()[0])
                        for line in lines
                        if "worker " in line and " started" in line
                    }
                    for pid in all_pids:
                        try:
                            os.kill(pid, signal.SIGTERM)
                        except Exception:
                            pass
                    reader.join(timeout=5)
                stderr_text = ""
                if process.poll() is not None and not reader.is_alive():
                    stderr_text = process.stderr.read()
                self.assertFalse(reader.is_alive(), msg=f"worker processes kept stdout open after shutdown: {lines!r}")
                self.assertEqual(process.returncode, 0, msg=f"logs: {lines!r} stderr: {stderr_text!r}")
                self.assertTrue(any("(2 workers)" in line for line in lines), msg=repr(lines))
                self.assertTrue(any(f"worker {victim} exited with code" in line for line in lines), msg=repr(lines))
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                for line in lines:
                    if "worker " in line and " started" in line:
                        try:
                            os.kill(int(line.split("worker ")[1].split()[0]), signal.SIGTERM)
                        except Exception:
                            pass
                if not reader.is_alive():
                    try:
                        process.stdout.close()
                    except Exception:
                        pass
                    try:
                        process.stderr.close()
                    except Exception:
                        pass

    def test_bench_web_quick_json(self):  # noqa: D102
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(PROJECT_ROOT / "tools" / "bench_web.py"),
                        "--quick",
                        "--json",
                        "--backend",
                        backend,
                    ],
                    cwd=str(PROJECT_ROOT),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=60,
                )
                self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}")
                data = json.loads(proc.stdout)
                self.assertEqual(data["requests"], 40)
                self.assertEqual(data["errors"], 0)
                self.assertEqual(data["workers"], 2)
                self.assertEqual(data["backend"], backend)
                self.assertGreater(data["requests_per_second"], 0)
                self.assertIn("p95", data["latency_ms"])

    def test_wsgi_adapter_with_wsgiref(self):
        script = """
import web
import py
port = num(args[0])

fn home(req) {
    return web.text("ok")
}

fn hello(req) {
    return web.json({"path": req["path"], "query": req["query"], "method": req["method"]})
}

fn echo(req) {
    return web.json({"body": req["body"], "json": req["json"], "scheme": req["scheme"]})
}

fn head(req) {
    return web.text("header-only")
}

app = web.app({"GET /": home, "GET /hello": hello, "POST /echo": echo, "HEAD /head": head})
application = web.wsgi(app)
py.set_attr(py.load("socket"), "getfqdn", py.attr(py.load("builtins"), "str"))
wsgiref = py.load("wsgiref.simple_server")
server = py.call(wsgiref, "make_server", ["127.0.0.1", port, application])
print("WSGI READY")
py.call(server, "serve_forever", [])
"""
        for backend in ("python", "vm"):
            with self.subTest(backend=backend):
                with tempfile.TemporaryDirectory() as folder:
                    port = free_port()
                    process = self._start_server(folder, script, [port], backend=backend)
                    try:
                        self._wait_http(port, process)
                        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                        connection.request("GET", "/hello?name=Bibo")
                        response = connection.getresponse()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(
                            json.loads(response.read()),
                            {"path": "/hello", "query": {"name": "Bibo"}, "method": "GET"},
                        )
                        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
                        connection.request(
                            "POST", "/echo", body='{"x": 1}', headers={"Content-Type": "application/json"}
                        )
                        response = connection.getresponse()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(
                            json.loads(response.read()),
                            {"body": '{"x": 1}', "json": {"x": 1}, "scheme": "http"},
                        )
                        connection.request("HEAD", "/head")
                        response = connection.getresponse()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.read(), b"")
                        self.assertEqual(response.getheader("Content-Length"), "11")
                        connection.close()
                    finally:
                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.communicate(timeout=8)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.communicate()

    def test_wsgi_requires_app_both_engines(self):
        source = 'import web\nweb.wsgi(5)\n'
        result = both_error(self, source)
        self.assertIn("wsgi needs an app created by web.app.", result[3])


if __name__ == "__main__":
    unittest.main()
