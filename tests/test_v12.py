"""Tests for the v0.12.0 web hardening release.

The same programs run on both engines (fast backend and reference VM):

- request body limits: web.max_body_size, 413 responses and uploads
- CSRF helpers: web.csrf_token, web.csrf_field and web.check_csrf
- template {% for %}...{% else %}...{% endfor %}
- password helpers: web.password_hash and web.verify_password
- files.is_file and files.is_dir
"""

from __future__ import annotations

import io
import os
import random
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from bibo import BiboError, run
from bibo.errors import BiboExit

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Local test servers must work even when the machine has an HTTP proxy that
# does not bypass loopback addresses.
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))


def run_source(source: str, backend: str = "python") -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
    return out.getvalue()


def run_both(test: unittest.TestCase, source: str) -> str:
    fast = run_source(source, "python")
    vm = run_source(source, "vm")
    test.assertEqual(fast, vm, msg=source)
    return fast


def result_of(source: str, backend: str):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
        return ("ok", out.getvalue(), None)
    except BiboExit as stop:
        return ("exit", out.getvalue(), stop.code)
    except BiboError as error:
        return ("err", out.getvalue(), (error.message, error.line, error.col, list(error.trace)))


def both_results(test: unittest.TestCase, source: str):
    fast = result_of(source, "python")
    vm = result_of(source, "vm")
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_errors(test: unittest.TestCase, source: str):
    result = both_results(test, source)
    test.assertEqual(result[0], "err", msg=source)
    return result[2]


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def wait_for_server(port: int, timeout: float = 12.0, process=None) -> None:
    end = time.time() + timeout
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
        except Exception:
            time.sleep(0.1)
    detail = ""
    if process is not None:
        if process.poll() is None:
            process.terminate()
        try:
            out, err = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            out, err = process.communicate()
        detail = f": code={process.returncode} stdout={out!r} stderr={err!r}"
    raise AssertionError(f"server did not start on port {port}{detail}")


class BodyLimitTests(unittest.TestCase):
    def test_handle_body_limit_bytes_and_errors(self):
        source = r'''
import web

fn echo(req) { return web.text(str(len(req["body"]))) }
fn too_big(req) { return web.json({"error": "Too much"}, 413) }
fn home(req) { return web.text("ok") }

app = web.app({"GET /": home, "POST /echo": echo})
print("default", app["max_body_size"])
same = web.max_body_size(app, 10)
print("same", same == app, app["max_body_size"])
print("equal", web.handle(app, "POST", "/echo", "0123456789")["status"])
r = web.handle(app, "POST", "/echo", "12345")
print("under", r["status"], r["body"])
r = web.handle(app, "POST", "/echo", "01234567890")
print("over", r["status"], r["body"])
r = web.handle(app, "POST", "/echo", "şşş")
print("utf8-under", r["status"], r["body"])
print("utf8-over", web.handle(app, "POST", "/echo", "şşşşşş")["status"])
print("get-still-works", web.handle(app, "GET", "/")["status"])
web.max_body_size(app, 0)
print("zero", web.handle(app, "POST", "/echo", "012345678901234567890123456789")["body"])
web.max_body_size(app, null)
print("null", web.handle(app, "POST", "/echo", "012345678901234567890123456789")["body"])

small = web.app({"POST /echo": echo})
web.max_body_size(small, 5)
web.on_error(small, 413, too_big)
r = web.handle(small, "POST", "/echo", "123456")
print("custom", r["status"], r["body"])
r = web.handle(small, "POST", "/echo", "12345")
print("custom-under", r["status"], r["body"])
'''
        self.assertEqual(
            run_both(self, source),
            "default 2097152\n"
            "same true 10\n"
            "equal 200\n"
            "under 200 5\n"
            "over 413 413 - Payload too large\n"
            "utf8-under 200 3\n"
            "utf8-over 413\n"
            "get-still-works 200\n"
            "zero 30\n"
            "null 30\n"
            'custom 413 {"error": "Too much"}\n'
            "custom-under 200 5\n",
        )

    def test_max_body_size_errors_are_friendly(self):
        cases = (
            ("import web\nweb.max_body_size({}, 10)\n", "max_body_size needs an app created by web.app."),
            ("import web\nweb.max_body_size(web.app(), -1)\n", "max_body_size needs a whole number of bytes, or null for no limit."),
            ("import web\nweb.max_body_size(web.app(), 1.5)\n", "max_body_size needs a whole number of bytes, or null for no limit."),
            ("import web\nweb.max_body_size(web.app(), true)\n", "max_body_size needs a whole number of bytes, or null for no limit."),
            ('import web\nweb.max_body_size(web.app(), "10")\n', "max_body_size needs a whole number of bytes, or null for no limit."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)


class LiveBodyLimitTests(unittest.TestCase):
    def test_server_rejects_large_content_length_before_reading(self):
        script_text = (
            "import web\n"
            "port = num(args[0])\n"
            'fn echo(req) { return web.text("ok") }\n'
            'app = web.app({"GET /": echo, "POST /echo": echo})\n'
            "web.max_body_size(app, 100)\n"
            "web.serve(app, port)\n"
        )
        for flags in ([], ["--vm"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as folder:
                script = Path(folder) / "limit_server.bibo"
                script.write_text(script_text, encoding="utf-8")
                port = free_port()
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONUTF8"] = "1"
                process = subprocess.Popen(
                    [sys.executable, "-m", "bibo", *flags, str(script), str(port)],
                    cwd=str(PROJECT_ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                try:
                    wait_for_server(port, process=process)
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/echo", data=b"x" * 50, method="POST"
                    )
                    with urllib.request.urlopen(request) as response:
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.read(), b"ok")
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/echo", data=b"x" * 200, method="POST"
                    )
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(request)
                    self.assertEqual(caught.exception.code, 413)
                    self.assertEqual(caught.exception.read(), b"413 - Payload too large")
                    caught.exception.close()
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
                        self.assertEqual(response.read(), b"ok")
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    process.communicate()

    def test_upload_body_stays_inside_the_limit(self):
        source = r'''
import web
fn upload(req) {
    file = web.upload(req, "file")
    if file == null { return web.text("missing", 400) }
    return web.text(file["filename"] + ":" + str(file["size"]))
}
app = web.app({"POST /upload": upload})
web.max_body_size(app, 200)
boundary = "BIBOBOUNDARY"
fn part(text) { return "--" + boundary + "\r\n" + text + "\r\n" }
body = part("Content-Disposition: form-data; name=\"file\"; filename=\"a.txt\"\r\nContent-Type: text/plain\r\n") + "hello" + "\r\n--" + boundary + "--\r\n"
headers = {"Content-Type": "multipart/form-data; boundary=" + boundary}
r = web.handle(app, "POST", "/upload", body, headers)
print("small", r["status"], r["body"])
big = part("Content-Disposition: form-data; name=\"file\"; filename=\"big.txt\"\r\nContent-Type: text/plain\r\n") + "hello" + "\r\n--" + boundary + "--\r\n"
web.max_body_size(app, 40)
r = web.handle(app, "POST", "/upload", body, headers)
print("over", r["status"])
'''
        self.assertEqual(
            run_both(self, source),
            "small 200 a.txt:5\nover 413\n",
        )


class CsrfTests(unittest.TestCase):
    def test_csrf_helpers_both_engines(self):
        with tempfile.TemporaryDirectory() as folder:
            sessions = Path(folder) / "sessions"
            source = r'''
import web
import text as txt

fn home(req) {
    return web.html(web.csrf_field(req))
}
fn token(req) { return web.json({"token": web.csrf_token(req)}) }
fn submit(req) {
    if not web.check_csrf(req) {
        return web.text("denied", 403)
    }
    return web.text("ok")
}
app = web.app({"GET /": home, "GET /token": token, "POST /submit": submit})
web.sessions(app, "__SESSIONS__", "test-session-secret-0123456789abcdef")
r = web.handle(app, "GET", "/")
print("field", r["status"], txt.starts_with(r["body"], '<input type="hidden" name="_csrf" value="'))
cookie = txt.split(r["set_cookies"][0], ";")[0]
token = txt.slice(r["body"], txt.index_of(r["body"], 'value="') + 7, -2)
print("reused", web.handle(app, "GET", "/token", "", {"Cookie": cookie})["body"] == web.json({"token": token})["body"])
print("len", len(token) >= 40)
form = {"Cookie": cookie, "Content-Type": "application/x-www-form-urlencoded"}
print("missing", web.handle(app, "POST", "/submit", "a=1", form)["status"])
print("wrong", web.handle(app, "POST", "/submit", "a=1&_csrf=wrong", form)["status"])
print("form", web.handle(app, "POST", "/submit", "a=1&_csrf=" + token, form)["body"])
print("json", web.handle(app, "POST", "/submit", '{"_csrf": "' + token + '"}', {"Cookie": cookie, "Content-Type": "application/json"})["body"])
print("header", web.handle(app, "POST", "/submit", "a=1", {"Cookie": cookie, "X-CSRF-Token": token})["body"])
print("wrong-header", web.handle(app, "POST", "/submit", "a=1", {"Cookie": cookie, "X-CSRF-Token": "wrong"})["status"])
r2 = web.handle(app, "GET", "/")
token2 = txt.slice(r2["body"], txt.index_of(r2["body"], 'value="') + 7, -2)
cookie2 = txt.split(r2["set_cookies"][0], ";")[0]
print("different", token2 != token)
print("cross", web.handle(app, "POST", "/submit", "a=1&_csrf=" + token, {"Cookie": cookie2, "Content-Type": "application/x-www-form-urlencoded"})["status"])
'''.replace("__SESSIONS__", sessions.as_posix())
            output = run_both(self, source)
            self.assertEqual(
                output,
                "field 200 true\n"
                "reused true\n"
                "len true\n"
                "missing 403\n"
                "wrong 403\n"
                "form ok\n"
                "json ok\n"
                "header ok\n"
                "wrong-header 403\n"
                "different true\n"
                "cross 403\n",
            )

    def test_csrf_errors_are_friendly(self):
        cases = (
            ("import web\nweb.csrf_token({})\n", "csrf_token needs sessions enabled with web.sessions(app)."),
            ('import web\nweb.csrf_token("x")\n', "csrf_token needs a request map."),
            ('import web\nweb.csrf_field("x")\n', "csrf_field needs a request map."),
            ("import web\nweb.check_csrf({})\n", "check_csrf needs sessions enabled with web.sessions(app)."),
            ('import web\nweb.check_csrf("x")\n', "check_csrf needs a request map."),
            ('import web\nweb.csrf_field({})["x"]\n', "csrf_token needs sessions enabled with web.sessions(app)."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)


class TemplateForElseTests(unittest.TestCase):
    def test_for_else_renders_only_for_empty_loops(self):
        source = r'''
import web

tpl = "{% for x in items %}[{{ x }}]{% else %}none{% endfor %}"
print(web.render(tpl, {"items": []}))
print(web.render(tpl, {"items": [1, 2]}))
print(web.render(tpl, {"items": set()}))
print(web.render(tpl, {"items": {1, 2}}))

pairs = "{% for k, v in data %}{{ k }}={{ v }};{% else %}empty{% endfor %}"
print(web.render(pairs, {"data": {}}))
print(web.render(pairs, {"data": {"a": 1, "b": 2}}))

nested = "{% for x in items %}{% if x > 1 %}{{ x }}{% endif %}{% else %}<empty>{% endfor %}"
print(web.render(nested, {"items": []}))
print(web.render(nested, {"items": [1, 2]}))

inside = "{% for x in items %}{{ loop.index }}{% else %}{% if flag %}flag{% else %}quiet{% endif %}{% endfor %}"
print(web.render(inside, {"items": [], "flag": true}))
print(web.render(inside, {"items": [9], "flag": true}))
'''
        self.assertEqual(
            run_both(self, source),
            "none\n"
            "[1][2]\n"
            "none\n"
            "[1][2]\n"
            "empty\n"
            "a=1;b=2;\n"
            "<empty>\n"
            "2\n"
            "flag\n"
            "1\n",
        )

    def test_for_else_syntax_errors(self):
        from bibo.webtemplate import TemplateError, render_string

        cases = (
            ("{% for x in items %}a{% else 1 %}b{% endfor %}", "'else' takes no arguments."),
            ("{% for x in items %}a{% else %}b{% else %}c{% endfor %}", "unexpected '{% else %}'"),
            ("{% for x in items %}a{% else %}b", "endfor"),
        )
        for template, expected in cases:
            with self.subTest(template=template):
                with self.assertRaises(TemplateError) as caught:
                    render_string(template, {"items": []})
                self.assertIn(expected, str(caught.exception))


class FilesHelpersTests(unittest.TestCase):
    def test_is_file_and_is_dir_in_both_engines(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            existing = root / "note.txt"
            existing.write_text("hi", encoding="utf-8")
            missing = root / "missing.txt"
            new_dir = root / "made" / "sub"
            source = r'''
import files
print(files.is_file("__FILE__"), files.is_dir("__FILE__"))
print(files.is_file("__ROOT__"), files.is_dir("__ROOT__"))
print(files.is_file("__MISSING__"), files.is_dir("__MISSING__"))
print(files.is_file("__MISSING__"), files.exists("__MISSING__"))
files.make_dir("__NEWDIR__")
print(files.is_dir("__NEWDIR__"), files.is_file("__NEWDIR__"))
files.remove("__NEWDIR__")
print(files.exists("__ROOT__"), files.exists("__NEWDIR__"))
'''.replace("__FILE__", existing.as_posix()).replace("__ROOT__", root.as_posix()).replace(
                "__MISSING__", missing.as_posix()
            ).replace("__NEWDIR__", new_dir.as_posix())
            self.assertEqual(
                run_both(self, source),
                "true false\n"
                "false true\n"
                "false false\n"
                "false false\n"
                "true false\n"
                "true false\n",
            )

    def test_files_helpers_errors(self):
        cases = (
            ("import files\nfiles.is_file(1)\n", "files.is_file needs a file path as a string, but got number."),
            ("import files\nfiles.is_dir(null)\n", "files.is_dir needs a file path as a string, but got null."),
            ("import files\nfiles.is_file()\n", "Function 'is_file' expects 1 argument, but got 0."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)


class PasswordHashTests(unittest.TestCase):
    def test_password_hash_and_verify(self):
        source = r'''
import web
import text as txt

h = web.password_hash("s3cret!", 1000)
print("format", txt.starts_with(h, "pbkdf2_sha256$1000$"), len(txt.split(h, "$")) == 4)
print("verify", web.verify_password("s3cret!", h), web.verify_password("wrong", h))
print("garbage", web.verify_password("s3cret!", "garbage"), web.verify_password("s3cret!", ""))
print("short", web.verify_password("s3cret!", "pbkdf2_sha256$1000$00$00"))
print("huge", web.verify_password("s3cret!", "pbkdf2_sha256$999999999$00112233445566778899aabbccddeeff$" + "00"))
h2 = web.password_hash("s3cret!", 1000)
print("salted", h != h2, web.verify_password("s3cret!", h2))
print("empty", web.verify_password("", web.password_hash("", 1000)))
print("unicode", web.verify_password("şifre", web.password_hash("şifre", 1000)))
print("len", len(txt.split(h, "$")[2]), len(txt.split(h, "$")[3]))
'''
        self.assertEqual(
            run_both(self, source),
            "format true true\n"
            "verify true false\n"
            "garbage false false\n"
            "short false\n"
            "huge false\n"
            "salted true true\n"
            "empty true\n"
            "unicode true\n"
            "len 32 64\n",
        )

    def test_password_errors_are_friendly(self):
        cases = (
            ("import web\nweb.password_hash(123)\n", "password_hash needs a password string."),
            ('import web\nweb.password_hash("x", 999)\n', "password_hash needs a whole number of iterations (at least 1000)."),
            ('import web\nweb.password_hash("x", 1000.5)\n', "password_hash needs a whole number of iterations (at least 1000)."),
            ('import web\nweb.password_hash("x", true)\n', "password_hash needs a whole number of iterations (at least 1000)."),
            ('import web\nweb.verify_password(1, "x")\n', "verify_password needs a password string."),
            ('import web\nweb.verify_password("x", 1)\n', "verify_password needs the stored hash string from web.password_hash."),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                message, _line, _col, _trace = both_errors(self, source)
                self.assertIn(expected, message)


class DifferentialFuzzTests(unittest.TestCase):
    def test_random_language_pack_expressions_match_vm(self):
        rng = random.Random(20261226)
        atoms = [
            "a", "b", "c", "0", "1", "2", "3", "7", "-1", "2.5",
            "true", "false", "null", '"x"', '"abcd"', "[]", "[1, 2, 3]",
            '"abc"', "{1, 2}", "{2, 3}", "{1, 2, 3}", "set()",
            "{}", '{"k": 1}',
        ]
        binary_ops = [
            "+", "-", "*", "%", "==", "!=", "<", ">", "in", "not in",
            "and", "or", "&", "|", "^", "<<", ">>",
        ]

        def expression(depth: int) -> str:
            if depth <= 0 or rng.random() < 0.3:
                return rng.choice(atoms)
            choice = rng.random()
            if choice < 0.12:
                return "(" + rng.choice(["-", "not ", "~"]) + expression(depth - 1) + ")"
            if choice < 0.28:
                target = rng.choice(["a", "b", "c", '"abcdef"', "[10, 20, 30, 40]"])
                start = rng.choice(["", "0", "1", "-2"])
                end = rng.choice(["", "2", "3", "-1"])
                step = rng.choice(["", "1", "2", "-1", "-2"])
                if step == "" and rng.random() < 0.5:
                    return f"({target})[{start}:{end}]"
                return f"({target})[{start}:{end}:{step}]"
            op = rng.choice(binary_ops)
            left = expression(depth - 1)
            right = expression(depth - 1)
            if op in ("<<", ">>"):
                right = rng.choice(["0", "1", "2", "3", "b"])
            return f"({left} {op} {right})"

        value_sets = [
            ["2", "3", "0"],
            ["-5", "1", "2"],
            ["1.5", "2.5", "0.5"],
            ["true", "false", "null"],
            ['"a"', '"ab"', '"abc"'],
            ["{1, 2}", "{2, 3}", "{1, 3}"],
            ["[1, 2, 3]", "[4, 5]", "[]"],
        ]
        for index in range(100):
            values = rng.choice(value_sets)
            source = f"a = {values[0]}\nb = {values[1]}\nc = {values[2]}\n"
            source += f"print({expression(2)})\n"
            with self.subTest(case=index, source=source):
                fast = result_of(source, "python")
                vm = result_of(source, "vm")
                self.assertEqual(fast, vm, msg=source)

    def test_random_finally_flows_match_vm(self):
        rng = random.Random(1212)
        try_actions = [
            'append(out, "body")',
            'return out + ["try-return"]',
            'error("try-boom")',
            "if i == 0 { break }",
            "if i == 0 { i = i + 1; continue }",
        ]
        catch_actions = [
            'append(out, "catch")',
            'return out + ["catch-return"]',
            'error("catch-boom")',
        ]
        finally_actions = [
            'append(out, "cleanup")',
            'return out + ["finally-return"]',
            'if i == 1 { error("finally-boom") }',
        ]
        combos = []
        for try_action in try_actions:
            for catch_action in catch_actions:
                for finally_action in finally_actions:
                    combos.append((try_action, catch_action, finally_action))
        for index, (try_action, catch_action, finally_action) in enumerate(rng.sample(combos, 40)):
            source = (
                "fn run() {\n"
                "    out = []\n"
                "    i = 0\n"
                "    while i < 2 {\n"
                "        try {\n"
                f"            {try_action}\n"
                "        } catch err {\n"
                '            append(out, "caught:" + err)\n'
                f"            {catch_action}\n"
                "        } finally {\n"
                f"            {finally_action}\n"
                "        }\n"
                "        i = i + 1\n"
                "    }\n"
                "    return out\n"
                "}\n"
                'try { print(run()) } catch err { print("outer:" + err) }\n'
            )
            with self.subTest(case=index, source=source):
                fast = result_of(source, "python")
                vm = result_of(source, "vm")
                self.assertEqual(fast, vm, msg=source)


if __name__ == "__main__":
    unittest.main()
