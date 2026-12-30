"""Tests for the hardening release.

Covers session secrets and expiry, cookie flags, response header validation,
web.fetch scheme and size limits, generic 500 responses, SQLite transactions,
BLOB values and limits, template include loops and cache bounds, and
concurrent run() calls.
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from bibo import BiboError, run
from bibo import webtemplate

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Local test servers must work even when the machine has an HTTP proxy that
# does not bypass loopback addresses.
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
LONG_SECRET = "hardening-test-secret-0123456789abcdef"


def run_source(source: str, backend: str = "python", base_dir=None) -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), base_dir=base_dir or PROJECT_ROOT, backend=backend)
    return out.getvalue()


def both(test: unittest.TestCase, source: str, base_dir=None) -> str:
    fast = run_source(source, "python", base_dir)
    vm = run_source(source, "vm", base_dir)
    test.assertEqual(fast, vm, msg=source)
    return fast


def error_from(source: str, backend: str = "python") -> str:
    try:
        run_source(source, backend=backend)
    except BiboError as error:
        return error.message
    raise AssertionError("Expected a Bibo error")


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class SessionHardeningTests(unittest.TestCase):
    def test_sessions_require_a_long_secret(self):
        for source, expected in (
            ("import web\nweb.sessions(web.app())", "at least 32 characters"),
            ('import web\nweb.sessions(web.app(), "sessions", "short")', "at least 32 characters"),
            ('import web\nweb.sessions(web.app(), "sessions", "x" * 32, "bibo_session", "yes")', "secure to be true or false"),
            ('import web\nweb.sessions(web.app(), "sessions", "x" * 32, "bibo_session", false, 5)', "max_age as a whole number"),
        ):
            with self.subTest(source=source):
                self.assertIn(expected, error_from(source))
                self.assertIn(expected, error_from(source, "vm"))

    def test_secret_cookie_secure_and_regeneration(self):
        with tempfile.TemporaryDirectory() as folder:
            source = f'''
import web
import text as txt

fn login(req) {{
    req["session"]["user"] = "Ada"
    web.regenerate_session(req)
    return web.text("in")
}}
fn who(req) {{ return web.json(req["session"]) }}
fn logout(req) {{
    req["session"] = {{}}
    return web.text("out")
}}
fn session_secret(req) {{ return web.text(web.random_secret()) }}
app = web.app({{"GET /login": login, "GET /who": who, "GET /logout": logout, "GET /secret": session_secret}})
web.sessions(app, "{folder.replace(chr(92), '/')}", "{LONG_SECRET}", "bibo_session", true, 600)
r = web.handle(app, "GET", "/secret")
secret = r["body"]
print("secret", len(secret), secret != web.handle(app, "GET", "/secret")["body"])
r1 = web.handle(app, "GET", "/login")
c1 = txt.split(r1["set_cookies"][0], ";")[0]
print("cookie", "HttpOnly" in r1["set_cookies"][0], "Secure" in r1["set_cookies"][0], "SameSite=Lax" in r1["set_cookies"][0], "Max-Age=600" in r1["set_cookies"][0])
print("who1", web.handle(app, "GET", "/who", "", {{"Cookie": c1}})["body"])
r2 = web.handle(app, "GET", "/login", "", {{"Cookie": c1}})
c2 = txt.split(r2["set_cookies"][0], ";")[0]
print("rotated", c1 != c2)
print("old", web.handle(app, "GET", "/who", "", {{"Cookie": c1}})["body"])
print("new", web.handle(app, "GET", "/who", "", {{"Cookie": c2}})["body"])
r3 = web.handle(app, "GET", "/logout", "", {{"Cookie": c2}})
print("logout", "Max-Age=0" in r3["set_cookies"][0], "Secure" in r3["set_cookies"][0])
'''
            output = both(self, source)
            self.assertIn("secret 43 true", output)
            self.assertIn("cookie true true true true", output)
            self.assertIn('who1 {"user": "Ada"}', output)
            self.assertIn("rotated true", output)
            self.assertIn("old {}", output)
            self.assertIn('new {"user": "Ada"}', output)
            self.assertIn("logout true true", output)
            files = list(Path(folder).glob("*.json"))
            self.assertEqual(files, [])

    def test_expired_sessions_are_rejected_and_cleaned_up(self):
        outputs = []
        for backend in ("python", "vm"):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                sid = "1" * 32
                signature = hmac.new(LONG_SECRET.encode("utf-8"), sid.encode("ascii"), hashlib.sha256).hexdigest()
                token = sid + "." + signature
                (root / (sid + ".json")).write_text(
                    json.dumps({"expires": time.time() - 5, "data": {"name": "Old"}}), encoding="utf-8"
                )
                stale = root / ("a" * 32 + ".json")
                stale.write_text(json.dumps({"expires": 1, "data": {"old": True}}), encoding="utf-8")
                legacy = root / ("b" * 32 + ".json")
                legacy.write_text(json.dumps({"legacy": True}), encoding="utf-8")
                source = f'''
import web
import text as txt
fn set_it(req) {{
    req["session"]["name"] = "Ada"
    return web.text("ok")
}}
fn who(req) {{ return web.json(req["session"]) }}
app = web.app({{"GET /set": set_it, "GET /who": who}})
web.sessions(app, "{root.as_posix()}", "{LONG_SECRET}")
r = web.handle(app, "GET", "/who", "", {{"Cookie": "bibo_session={token}"}})
print("expired", r["body"], "Max-Age=0" in r["set_cookies"][0])
r2 = web.handle(app, "GET", "/set", "", {{"Cookie": "bibo_session={token}"}})
cookie = txt.split(r2["set_cookies"][0], ";")[0]
print("who", web.handle(app, "GET", "/who", "", {{"Cookie": cookie}})["body"])
'''
                output = run_source(source, backend)
                outputs.append(output)
                names = {path.name for path in root.glob("*.json")}
                self.assertNotIn(stale.name, names)
                self.assertNotIn(legacy.name, names)
                self.assertEqual(len(names), 1)
        self.assertEqual(outputs[0], outputs[1])
        self.assertIn("expired {} true", outputs[0])
        self.assertIn('who {"name": "Ada"}', outputs[0])


class CookieAndHeaderTests(unittest.TestCase):
    def test_cookie_options_and_errors(self):
        source = r'''
import web
r = web.html("ok")
web.cookie(r, "a", "b c", 60, "/", true, "Strict", true)
print(r["set_cookies"][0])
r2 = web.html("ok")
web.delete_cookie(r2, "a", "/", true)
print(r2["set_cookies"][0])
for item in [["a", "b", null, "/", true, "None", false], ["a", "b", null, "no", true, "Lax", false], ["bad name", "b", null, "/", true, "Lax", false]] {
    try {
        web.cookie(web.html("x"), item[0], item[1], item[2], item[3], item[4], item[5], item[6])
        print("unexpected")
    } catch err {
        print("err", err)
    }
}
'''
        output = both(self, source)
        self.assertIn("a=b%20c; Max-Age=60; Path=/; HttpOnly; Secure; SameSite=Strict", output)
        self.assertIn("a=; Max-Age=0; Path=/; HttpOnly; Secure; SameSite=Lax", output)
        self.assertIn("SameSite=None cookies must also set secure=true.", output)
        self.assertIn("cookie path must start", output)
        self.assertIn("cookie name may only contain", output)

    def test_response_header_injection_is_rejected(self):
        source = r'''
import web
fn bad(req) {
    r = web.html("ok")
    r["headers"]["X-Test"] = "safe\r\nSet-Cookie: evil=1"
    return r
}
fn badname(req) {
    r = web.html("ok")
    r["headers"]["Bad Name"] = "x"
    return r
}
fn badcookie(req) {
    r = web.html("ok")
    r["set_cookies"] = ["a=b\r\nX: y"]
    return r
}
for handler in [bad, badname, badcookie] {
    app = web.app({"GET /": handler})
    try {
        web.handle(app, "GET", "/")
        print("unexpected")
    } catch err {
        print("err", err)
    }
}
'''
        output = both(self, source)
        self.assertEqual(output.count("cannot contain line breaks"), 2)
        self.assertIn("not a valid HTTP header name", output)

    def test_default_500_hides_internal_error_but_custom_handler_sees_it(self):
        source = r'''
import web
fn boom(req) { error("secret path C:/private/file.txt") }
fn custom(req) { return web.json({"error": req["error"]}, 500) }
plain = web.app({"GET /boom": boom})
r = web.handle(plain, "GET", "/boom")
print(r["status"], r["body"])
app = web.app({"GET /boom": boom})
web.on_error(app, 500, custom)
r2 = web.handle(app, "GET", "/boom")
print(r2["status"], r2["body"])
'''
        output = both(self, source)
        lines = output.splitlines()
        self.assertEqual(lines[0], "500 500 - Internal server error")
        self.assertNotIn("C:/private", lines[0])
        self.assertEqual(lines[1], '500 {"error": "secret path C:/private/file.txt"}')


class _TestHttpHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path == "/big":
            data = b"x" * 5000
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path == "/redirect-file":
            self.send_response(302)
            self.send_header("Location", "file:///C:/Windows/win.ini")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        data = b"hello"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class FetchHardeningTests(unittest.TestCase):
    def test_fetch_scheme_and_size_limits(self):
        server = HTTPServer(("127.0.0.1", 0), _TestHttpHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            source = f'''
import web
print("ok", web.get("http://127.0.0.1:{port}/")["body"])
for url in ["file:///C:/Windows/win.ini", "ftp://example.com/a", "not a url"] {{
    try {{
        web.get(url)
        print("unexpected")
    }} catch err {{
        print("scheme", err)
    }}
}}
try {{
    web.get("http://127.0.0.1:{port}/big", {{}}, 100)
    print("unexpected")
}} catch err {{
    print("size", err)
}}
try {{
    web.get("http://127.0.0.1:{port}/redirect-file")
    print("unexpected")
}} catch err {{
    print("redirect", err)
}}
'''
            for backend in ("python", "vm"):
                with self.subTest(backend=backend):
                    output = run_source(source, backend)
                    self.assertIn("ok hello", output)
                    self.assertEqual(output.count("web.fetch only supports http:// and https:// URLs."), 3)
                    self.assertIn("larger than the 100 byte limit", output)
                    self.assertIn("web.fetch cannot follow a redirect to a non-http URL.", output)
                    self.assertNotIn("unexpected", output)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


class LiveServerHardeningTests(unittest.TestCase):
    def test_server_generic_500_and_threaded_flag(self):
        script_text = (
            "import web\n"
            "port = num(args[0])\n"
            'fn home(req) { return web.text("ok") }\n'
            'fn boom(req) { error("internal detail") }\n'
            'app = web.app({"GET /": home, "GET /boom": boom})\n'
            "web.serve(app, port, \"127.0.0.1\", true)\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "server.bibo"
            script.write_text(script_text, encoding="utf-8")
            port = free_port()
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            process = subprocess.Popen(
                [sys.executable, "-m", "bibo", str(script), str(port)],
                cwd=str(PROJECT_ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                env=env,
            )
            try:
                end = time.time() + 12
                started = False
                detail = ""
                while time.time() < end:
                    if process.poll() is not None:
                        out, err = process.communicate()
                        detail = f"code={process.returncode} stdout={out!r} stderr={err!r}"
                        break
                    try:
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
                            self.assertEqual(response.read(), b"ok")
                            started = True
                            break
                    except Exception:
                        time.sleep(0.1)
                if not started and not detail:
                    if process.poll() is None:
                        process.terminate()
                    try:
                        out, err = process.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        out, err = process.communicate()
                    detail = f"code={process.returncode} stdout={out!r} stderr={err!r}"
                if not started:
                    self.fail(f"server did not start on port {port}: {detail}")
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/boom")
                self.assertEqual(caught.exception.code, 500)
                self.assertEqual(caught.exception.read(), b"500 - Internal server error")
                self.assertEqual(caught.exception.headers.get("X-Content-Type-Options"), "nosniff")
                caught.exception.close()
            finally:
                process.terminate()
                try:
                    stdout, stderr = process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    stdout, stderr = process.communicate()
            output = (stdout or "") + (stderr or "")
            self.assertIn("internal detail", output)


class SqliteHardeningTests(unittest.TestCase):
    def test_transactions_limits_and_errors(self):
        source = r'''
import sqlite
db = sqlite.open(":memory:")
sqlite.execute(db, "CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)")
print("auto", sqlite.query(db, "SELECT count(*) AS n FROM t")[0]["n"])
sqlite.execute(db, "INSERT INTO t (name) VALUES (?)", ["a"])
sqlite.execute(db, "INSERT INTO t (name) VALUES (?)", ["b"])
print("limit", len(sqlite.query(db, "SELECT * FROM t", [], 1)), len(sqlite.query(db, "SELECT * FROM t")))
sqlite.begin(db)
sqlite.execute(db, "INSERT INTO t (name) VALUES (?)", ["c"])
print("inside", sqlite.query(db, "SELECT count(*) AS n FROM t")[0]["n"])
sqlite.rollback(db)
print("after-rollback", sqlite.query(db, "SELECT count(*) AS n FROM t")[0]["n"])
fn tx_ok() {
    sqlite.execute(db, "INSERT INTO t (name) VALUES (?)", ["d"])
    return "done"
}
fn tx_bad() {
    sqlite.execute(db, "INSERT INTO t (name) VALUES (?)", ["e"])
    error("stop")
}
fn tx_commit() { sqlite.commit(db) }
fn tx_rollback() { sqlite.rollback(db) }
result = sqlite.transaction(db, tx_ok)
print("tx", result, sqlite.query(db, "SELECT count(*) AS n FROM t")[0]["n"])
try {
    sqlite.transaction(db, tx_bad)
} catch err {
    print("caught", err)
}
print("after-error", sqlite.query(db, "SELECT count(*) AS n FROM t")[0]["n"])
sqlite.busy_timeout(db, 2500)
for bad in [tx_commit, tx_rollback] {
    try {
        bad()
    } catch err {
        print("state", err)
    }
}
sqlite.begin(db)
try {
    sqlite.begin(db)
} catch err {
    print("double", err)
}
sqlite.rollback(db)
sqlite.close(db)
'''
        output = both(self, source)
        self.assertIn("auto 0", output)
        self.assertIn("limit 1 2", output)
        self.assertIn("inside 3", output)
        self.assertIn("after-rollback 2", output)
        self.assertIn("tx done 3", output)
        self.assertIn("caught stop", output)
        self.assertIn("after-error 3", output)
        self.assertIn("state No transaction is open", output)
        self.assertIn("double A transaction is already open", output)

    def test_blob_round_trip_keeps_bytes(self):
        import sqlite3
        from bibo.sqlitemodule import Database, builtin_execute, builtin_query

        connection = sqlite3.connect(":memory:")
        database = Database(connection)
        builtin_execute(None, [database, "CREATE TABLE b (x BLOB)", []], 0, 0, "_sqlite_execute")
        builtin_execute(None, [database, "INSERT INTO b (x) VALUES (?)", [b"\x00\xffhello"]], 0, 0, "_sqlite_execute")
        rows = builtin_query(None, [database, "SELECT x FROM b", [], 0], 0, 0, "_sqlite_query")
        self.assertEqual(rows[0]["x"], b"\x00\xffhello")
        self.assertIsInstance(rows[0]["x"], bytes)
        connection.close()

    def test_sqlite_bad_options(self):
        cases = (
            ('import sqlite\nsqlite.open(":memory:", -1)', "timeout in seconds between 0 and 120"),
            ('import sqlite\nsqlite.open(":memory:", true)', "timeout in seconds between 0 and 120"),
            ('import sqlite\nd = sqlite.open(":memory:")\nsqlite.query(d, "SELECT 1", [], 1.5)', "limit as a whole number"),
            ('import sqlite\nd = sqlite.open(":memory:")\nsqlite.busy_timeout(d, 2.5)', "whole number of milliseconds"),
            ('import sqlite\nd = sqlite.open(":memory:")\nsqlite.transaction(d, 5)', "needs a function"),
        )
        for source, expected in cases:
            with self.subTest(source=source.splitlines()[-1]):
                self.assertIn(expected, error_from(source))
                self.assertIn(expected, error_from(source, "vm"))


class TemplateHardeningTests(unittest.TestCase):
    def test_circular_includes_are_friendly(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.html").write_text('A{% include "b.html" %}', encoding="utf-8")
            (root / "b.html").write_text('B{% include "a.html" %}', encoding="utf-8")
            (root / "self.html").write_text('S{% include "self.html" %}', encoding="utf-8")
            source = f'''
import web
web.set_templates("{root.as_posix()}")
for name in ["a.html", "self.html"] {{
    try {{
        web.render_file(name, {{}})
        print("unexpected")
    }} catch err {{
        print("cycle", "circular template include" in err)
    }}
}}
'''
            for backend in ("python", "vm"):
                with self.subTest(backend=backend):
                    self.assertEqual(run_source(source, backend), "cycle true\ncycle true\n")

    def test_template_cache_is_bounded(self):
        old_limit = webtemplate._TEMPLATE_CACHE_LIMIT
        try:
            webtemplate._TEMPLATE_CACHE_LIMIT = 3
            webtemplate._TEMPLATE_CACHE.clear()
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                for index in range(6):
                    (root / f"t{index}.html").write_text(f"t{index}", encoding="utf-8")
                    self.assertEqual(webtemplate.render_file(f"t{index}.html", {}, str(root)), f"t{index}")
                self.assertLessEqual(len(webtemplate._TEMPLATE_CACHE), 3)
                expected = [os.path.realpath(str(root / f"t{i}.html")) for i in (3, 4, 5)]
                # Windows may spell the same temp directory with an 8.3 alias.
                actual = [os.path.realpath(path) for path in webtemplate._TEMPLATE_CACHE]
                self.assertEqual(actual, expected)
        finally:
            webtemplate._TEMPLATE_CACHE_LIMIT = old_limit
            webtemplate._TEMPLATE_CACHE.clear()


class ConcurrencyTests(unittest.TestCase):
    def test_concurrent_run_calls_do_not_share_state(self):
        results: dict[int, str] = {}
        errors: list[BaseException] = []

        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "t.html"
            template.write_text("<b>{{ n }}</b>", encoding="utf-8")

            def worker(index: int) -> None:
                try:
                    source = (
                        "import web\n"
                        f'print({index}, web.render("<b>{{{{ n }}}}</b>", {{"n": {index}}}))\n'
                    )
                    for _ in range(8):
                        output = run_source(source)
                        expected = f"{index} <b>{index}</b>\n"
                        if output != expected:
                            raise AssertionError(f"{output!r} != {expected!r}")
                        rendered = webtemplate.render_file("t.html", {"n": index}, folder)
                        if rendered != f"<b>{index}</b>":
                            raise AssertionError(f"template output {rendered!r}")
                    results[index] = "ok"
                except BaseException as error:  # noqa: BLE001
                    errors.append(error)

            threads = [threading.Thread(target=worker, args=(index,)) for index in range(1, 7)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=60)
        self.assertFalse(errors, errors)
        self.assertEqual(results, {index: "ok" for index in range(1, 7)})
        self.assertGreaterEqual(sys.getrecursionlimit(), 2500)


if __name__ == "__main__":
    unittest.main()
