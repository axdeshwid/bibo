"""Tests for the v0.8 web module, Bibo web examples and comparison apps."""

from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from bibo import BiboError, run

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Local test servers must work even when the machine has an HTTP proxy that
# does not bypass loopback addresses.
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))

WEB_APP_SOURCE = r'''
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn greet(req) {
    return web.json({"hello": web.input(req, "name", "world")})
}

fn echo(req) {
    return web.json({"got": web.input(req, "text", "")}, 201)
}

fn user(req) {
    return web.json({"name": req["params"]["name"], "q": web.input(req, "q", "none")})
}

fn redirect_home(req) {
    return web.redirect("/")
}

fn explode(req) {
    error("boom from handler")
}

fn bad_return(req) {
    return 42
}

fn plain(req) {
    return web.text("plain text", 202)
}

fn headers(req) {
    response = web.html("<b>ok</b>", 203)
    response["headers"]["X-Bibo"] = "yes"
    return response
}

app = web.app({
    "GET /": home,
    "GET /greet": greet,
    "POST /echo": echo,
    "GET /users/{name}": user,
    "GET /go": redirect_home,
    "GET /explode": explode,
    "GET /bad": bad_return,
    "GET /plain": plain,
    "GET /headers": headers
})

print(web.handle(app, "GET", "/?name=<Ada>")["status"], "&lt;Ada&gt;" in web.handle(app, "GET", "/?name=<Ada>")["body"])
print(web.handle(app, "GET", "/greet?name=Sam")["body"])
print(web.handle(app, "GET", "/greet")["body"])
form = {"Content-Type": "application/x-www-form-urlencoded"}
print(web.handle(app, "POST", "/echo", "text=hi", form)["status"], web.handle(app, "POST", "/echo", "text=hi", form)["body"])
json_headers = {"Content-Type": "application/json"}
print(web.handle(app, "POST", "/echo", '{"text": "json hi"}', json_headers)["status"], web.handle(app, "POST", "/echo", '{"text": "json hi"}', json_headers)["body"])
print(web.handle(app, "GET", "/users/Ali%20Veli?q=42")["body"])
print(web.handle(app, "GET", "/go")["status"], web.handle(app, "GET", "/go")["headers"]["Location"])
print(web.handle(app, "GET", "/nope")["status"])
print(web.handle(app, "POST", "/greet")["status"])
print(web.handle(app, "GET", "/explode")["status"], web.handle(app, "GET", "/explode")["body"])
print(web.handle(app, "GET", "/bad")["status"])
print(web.handle(app, "GET", "/plain")["status"], web.handle(app, "GET", "/plain")["headers"]["Content-Type"])
print(web.handle(app, "GET", "/headers")["status"], web.handle(app, "GET", "/headers")["headers"]["X-Bibo"])
'''


def run_source(source: str, backend: str = "python", stdin: str = "", base_dir=None):
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(stdin), base_dir=base_dir, backend=backend)
    return out.getvalue()


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def wait_for_server(port: int, timeout: float = 10.0, process=None) -> None:
    end = time.time() + timeout
    last_error = ""
    while time.time() < end:
        if process is not None and process.poll() is not None:
            out, err = process.communicate()
            raise AssertionError(
                f"server exited on port {port} with code {process.returncode}: "
                f"stdout={out!r} stderr={err!r}"
            )
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
                response.read()
                return
        except Exception as error:
            last_error = repr(error)
            time.sleep(0.1)
    detail = f" last_error={last_error!r} proxies={urllib.request.getproxies()!r}"
    try:
        probe = socket.create_connection(("127.0.0.1", port), timeout=1)
        probe.close()
        detail += " socket=ok"
    except Exception as error:
        detail += f" socket={error!r}"
    if process is not None:
        if process.poll() is None:
            process.terminate()
        try:
            out, err = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            out, err = process.communicate()
        detail += f" code={process.returncode} stdout={out!r} stderr={err!r}"
    raise AssertionError(f"server did not start on port {port}{detail}")


class WebServer:
    def __init__(self, script: Path, port: int, extra_args: list[str] | None = None, cwd: Path | None = None):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(PROJECT_ROOT) + (os.pathsep + existing if existing else "")
        command = [sys.executable, "-m", "bibo", *(extra_args or []), str(script), str(port)]
        self.process = subprocess.Popen(
            command,
            cwd=str(cwd or PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.port = port

    def __enter__(self):
        wait_for_server(self.port, process=self.process)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.process.poll() is None:
            self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        try:
            self.process.communicate(timeout=5)
        except Exception:
            pass


class TestWebHandle(unittest.TestCase):
    def test_web_responses_match_between_backends(self):
        vm = run_source(WEB_APP_SOURCE, backend="vm")
        fast = run_source(WEB_APP_SOURCE, backend="python")
        self.assertEqual(vm, fast)
        lines = vm.splitlines()
        self.assertEqual(lines[0], "200 true")
        self.assertEqual(lines[1], '{"hello": "Sam"}')
        self.assertEqual(lines[2], '{"hello": "world"}')
        self.assertEqual(lines[3], '201 {"got": "hi"}')
        self.assertEqual(lines[4], '201 {"got": "json hi"}')
        self.assertEqual(lines[5], '{"name": "Ali Veli", "q": "42"}')
        self.assertEqual(lines[6], "302 /")
        self.assertEqual(lines[7], "404")
        self.assertEqual(lines[8], "405")
        self.assertEqual(lines[9], "500 500 - Internal server error")
        self.assertEqual(lines[10], "500")
        self.assertEqual(lines[11], "202 text/plain; charset=utf-8")
        self.assertEqual(lines[12], "203 yes")

    def test_render_escapes_values_and_page_escapes_title(self):
        source = r'''
import web
text = web.render("Hi {{ name }}, {{ count }}!", {"name": "<Ada & 'x'>", "count": 3})
print(text)
page = web.page("<title>", "<p>Body</p>")
print("&lt;title&gt;" in page, "<p>Body</p>" in page)
'''
        output = run_source(source)
        self.assertEqual(output.splitlines()[0], "Hi &lt;Ada &amp; &#x27;x&#x27;&gt;, 3!")
        self.assertEqual(output.splitlines()[1], "true true")

    def test_render_errors(self):
        cases = [
            ('import web\nprint(web.render("{{ name", {}))', "without a closing"),
            ('import web\nprint(web.render("{{ }} ", {}))', "empty placeholder"),
            ('import web\nprint(web.render("{{ name }}", {}))', "no value for 'name'"),
            ('import web\nprint(web.render(5, {}))', "template string"),
            ('import web\nprint(web.render("x", []))', "map of values"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                for backend in ("python", "vm"):
                    with self.assertRaises(BiboError) as caught:
                        run_source(source, backend=backend)
                    self.assertIn(expected, caught.exception.message)

    def test_route_and_handle_errors(self):
        cases = [
            ('import web\nweb.app({"GET": print})', "must look like 'GET /path'"),
            ('import web\napp = web.app()\nweb.route(app, "GET", "no-slash", print)', "starts with '/'"),
            ('import web\napp = web.app()\nweb.route(app, "GET", "/", 5)', "handler function"),
            ('import web\nweb.handle({}, "GET", "/")', "app created by web.app"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                for backend in ("python", "vm"):
                    with self.assertRaises(BiboError) as caught:
                        run_source(source, backend=backend)
                    self.assertIn(expected, caught.exception.message)

    def test_route_added_after_creation(self):
        source = r'''
import web
app = web.app()
fn hi(req) { return web.text("hi") }
web.route(app, "get", "/hi", hi)
response = web.handle(app, "GET", "/hi")
print(response["status"], response["body"])
'''
        self.assertEqual(run_source(source), "200 hi\n")

    def test_input_precedence(self):
        source = r'''
import web
fn show(req) {
    return web.text(web.input(req, "value", "default"))
}
app = web.app({"POST /users/{value}": show})
print(web.handle(app, "POST", "/users/path?value=query", "value=form", {"Content-Type": "application/x-www-form-urlencoded"})["body"])
app2 = web.app({"POST /": show})
json_headers = {"Content-Type": "application/json"}
form_headers = {"Content-Type": "application/x-www-form-urlencoded"}
print(web.handle(app2, "POST", "/?value=query", "value=form", form_headers)["body"])
print(web.handle(app2, "POST", "/", "value=form", form_headers)["body"])
print(web.handle(app2, "POST", "/", '{"value": "json"}', json_headers)["body"])
print(web.handle(app2, "POST", "/", "other=1", form_headers)["body"])
'''
        output = run_source(source)
        self.assertEqual(output, "path\nquery\nform\njson\ndefault\n")

    def test_request_map_fields(self):
        source = r'''
import web
fn inspect(req) {
    return web.json({
        "method": req["method"],
        "path": req["path"],
        "query": req["query"],
        "headers": req["headers"],
        "body": req["body"],
        "form": req["form"],
        "json": req["json"],
        "params": req["params"]
    })
}
app = web.app({"POST /api/{id}": inspect})
response = web.handle(app, "POST", "/api/7?a=1&b=two", '{"x": [1, 2], "ok": true}', {"Content-Type": "application/json", "X-Test": "Yes"})
print(response["body"])
'''
        output = run_source(source)
        data = json.loads(output)
        self.assertEqual(data["method"], "POST")
        self.assertEqual(data["path"], "/api/7")
        self.assertEqual(data["query"], {"a": "1", "b": "two"})
        self.assertEqual(data["headers"]["x-test"], "Yes")
        self.assertEqual(data["form"], {})
        self.assertEqual(data["json"], {"x": [1, 2], "ok": True})
        self.assertEqual(data["params"], {"id": "7"})

    def test_form_request_fields(self):
        source = r'''
import web
fn inspect(req) {
    return web.json({"form": req["form"], "query": req["query"], "json": req["json"]})
}
app = web.app({"POST /": inspect})
print(web.handle(app, "POST", "/?a=1", "b=two&c=", {"Content-Type": "application/x-www-form-urlencoded"})["body"])
'''
        data = json.loads(run_source(source))
        self.assertEqual(data["query"], {"a": "1"})
        self.assertEqual(data["form"], {"b": "two", "c": ""})
        self.assertIsNone(data["json"])

    def test_json_and_text_responses(self):
        source = r'''
import web
fn info(req) { return web.json({"number": 2, "text": "ş", "ok": true, "nothing": null}) }
fn plain(req) { return web.text("hello", 201) }
app = web.app({"GET /": info, "GET /plain": plain})
a = web.handle(app, "GET", "/")
b = web.handle(app, "GET", "/plain")
print(a["status"], a["headers"]["Content-Type"])
print(a["body"])
print(b["status"], b["headers"]["Content-Type"], b["body"])
'''
        output = run_source(source)
        self.assertIn("200 application/json; charset=utf-8", output)
        self.assertIn('{"number": 2, "text": "ş", "ok": true, "nothing": null}', output)
        self.assertIn("201 text/plain; charset=utf-8 hello", output)

    def test_json_encoding_errors_are_bibo_errors(self):
        with self.assertRaises(BiboError) as caught:
            run_source("import web\nprint(web.json(print))")
        self.assertIn("web.json cannot convert", caught.exception.message)

    def test_web_module_works_inside_a_function_and_route_pattern_with_multiple_params(self):
        source = r'''
import web
fn page(req) {
    return web.json({"a": req["params"]["a"], "b": req["params"]["b"]})
}
fn make_app() {
    return web.app({"GET /x/{a}/y/{b}": page})
}
print(web.handle(make_app(), "GET", "/x/1/y/two")["body"])
'''
        self.assertEqual(run_source(source), '{"a": "1", "b": "two"}\n')


class TestWebServerIntegration(unittest.TestCase):
    def test_hello_site_with_default_and_vm_backends(self):
        for flags in ([], ["--vm"]):
            with self.subTest(flags=flags):
                port = free_port()
                with WebServer(PROJECT_ROOT / "examples" / "web" / "hello_site.bibo", port, flags):
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/?name=%3CAda%3E") as response:
                        self.assertEqual(response.status, 200)
                        page = response.read().decode("utf-8")
                        self.assertIn("Hello, &lt;Ada&gt;!", page)
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/greet?name=Sam") as response:
                        self.assertEqual(response.status, 200)
                        self.assertEqual(json.loads(response.read().decode("utf-8")), {"message": "Hello, Sam!"})
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/echo",
                        data=json.dumps({"text": "hi"}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(request) as response:
                        self.assertEqual(response.status, 201)
                        self.assertEqual(
                            json.loads(response.read().decode("utf-8")),
                            {"you_sent": "hi", "method": "POST"},
                        )
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}/missing")
                    self.assertEqual(caught.exception.code, 404)
                    caught.exception.close()

    def test_guestbook_example_saves_and_escapes_messages(self):
        port = free_port()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with WebServer(PROJECT_ROOT / "examples" / "web" / "guestbook.bibo", port, cwd=root):
                body = urllib.parse.urlencode({"message": "<b>hello</b>"}).encode("utf-8")
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/add",
                    data=body,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    method="POST",
                )
                with urllib.request.urlopen(request) as response:
                    page = response.read().decode("utf-8")
                    self.assertIn("&lt;b&gt;hello&lt;/b&gt;", page)
                    self.assertNotIn("<b>hello</b>", page)
            self.assertEqual((root / "guestbook.txt").read_text(encoding="utf-8"), "<b>hello</b>\n")

    def test_fetch_helpers_against_running_server(self):
        port = free_port()
        with WebServer(PROJECT_ROOT / "examples" / "web" / "hello_site.bibo", port):
            source = f'''
import web
r1 = web.get("http://127.0.0.1:{port}/api/greet?name=Ada")
print(r1["status"], r1["json"]["message"])
r2 = web.post("http://127.0.0.1:{port}/api/echo", '{{"text": "hey"}}', {{"Content-Type": "application/json"}})
print(r2["status"], r2["json"]["you_sent"])
r3 = web.get("http://127.0.0.1:{port}/missing")
print(r3["status"])
'''
            for backend in ("python", "vm"):
                with self.subTest(backend=backend):
                    self.assertEqual(run_source(source, backend=backend), "200 Hello, Ada!\n201 hey\n404\n")

    def test_fetch_reports_connection_errors(self):
        port = free_port()
        with self.assertRaises(BiboError) as caught:
            run_source(f'import web\nweb.get("http://127.0.0.1:{port}/")')
        self.assertIn("web.fetch could not reach", caught.exception.message)

    def test_comparison_bibo_app_runs(self):
        port = free_port()
        script = PROJECT_ROOT / "docs" / "comparisons" / "bibo" / "hello_web.bibo"
        with WebServer(script, port):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/?name=%3CAda%3E") as response:
                page = response.read().decode("utf-8")
                self.assertIn("Hello, &lt;Ada&gt;!", page)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/greet?name=Ada") as response:
                self.assertEqual(json.loads(response.read().decode("utf-8")), {"message": "Hello, Ada!"})
            request = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/echo",
                data=b'{"text": "hi"}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request) as response:
                self.assertEqual(response.status, 201)
                self.assertEqual(json.loads(response.read().decode("utf-8")), {"you_sent": "hi"})

    @unittest.skipIf(
        sys.platform == "darwin",
        "stdlib HTTPServer reverses DNS for 127.0.0.1 and can hang on macOS runners",
    )
    def test_comparison_python_app_runs(self):
        port = free_port()
        env = os.environ.copy()
        process = subprocess.Popen(
            [sys.executable, str(PROJECT_ROOT / "docs" / "comparisons" / "python" / "hello_web.py"), str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        try:
            wait_for_server(port, process=process)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/?name=%3CAda%3E") as response:
                page = response.read().decode("utf-8")
                self.assertIn("Hello, &lt;Ada&gt;!", page)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/greet?name=Ada") as response:
                self.assertEqual(json.loads(response.read().decode("utf-8")), {"message": "Hello, Ada!"})
            request = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/echo",
                data=b'{"text": "hi"}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request) as response:
                self.assertEqual(response.status, 201)
                self.assertEqual(json.loads(response.read().decode("utf-8")), {"you_sent": "hi"})
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            process.communicate()


if __name__ == "__main__":
    unittest.main()
