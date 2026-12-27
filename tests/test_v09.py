"""Tests for the v0.9 web upgrade: templates, static files, sessions, uploads, SQLite."""

from __future__ import annotations

import http.cookiejar
import io
import json
import os
import re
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


def run_source(source: str, backend: str = "python"):
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), base_dir=PROJECT_ROOT, backend=backend)
    return out.getvalue()


def both(test: unittest.TestCase, source: str) -> str:
    fast = run_source(source, "python")
    vm = run_source(source, "vm")
    test.assertEqual(fast, vm)
    return fast


def make_assets(folder: Path):
    templates = folder / "templates"
    static = folder / "static"
    sessions = folder / "sessions"
    templates.mkdir()
    static.mkdir()
    sessions.mkdir()
    (templates / "base.html").write_text(
        "<!doctype html><html><head><title>{% block title %}Site{% endblock %}</title></head>"
        '<body>{% include "nav.html" %}{% block content %}{% endblock %}</body></html>',
        encoding="utf-8",
    )
    (templates / "nav.html").write_text(
        "<nav>{% if user %}<span>{{ user.name | upper }}</span>{% else %}<span>guest</span>{% endif %}</nav>",
        encoding="utf-8",
    )
    (templates / "home.html").write_text(
        '{% extends "base.html" %}'
        "{% block title %}Home {{ title }}{% endblock %}"
        "{% block content %}<h1>{{ title | trim }}</h1>"
        "{% if items %}<ul>{% for item in items %}"
        "<li>{{ loop.index }}: {{ item }} {{ loop.first }} {{ loop.last }}</li>"
        "{% endfor %}</ul>{% else %}<p>No items</p>{% endif %}"
        '<p>{{ missing | default("fallback") }}</p>'
        "<div>{{ raw_html | raw }}</div>"
        '{% for key, value in data %}<b>{{ key }}={{ value }}</b>{% endfor %}'
        "{% endblock %}",
        encoding="utf-8",
    )
    (templates / "block.html").write_text(
        "{% extends 'base.html' %}{% block content %}Child{% endblock %}", encoding="utf-8"
    )
    (static / "style.css").write_text("body { color: #123456; }\n", encoding="utf-8")
    (static / "app.js").write_text("console.log('bibo');\n", encoding="utf-8")
    (static / "index.html").write_text("<h1>Static index</h1>", encoding="utf-8")
    (static / "pixel.bin").write_bytes(b"\x00\x01\x02bibo")
    return templates, static, sessions


class TestTemplates(unittest.TestCase):
    def test_inline_if_elif_else_for_filters_and_dots(self):
        source = r'''
import web
template = """
{# comment #}
{% if user and user.name == "Ada" %}admin {{ user.name | upper }}
{% elif user %}user {{ user.name | lower }}
{% else %}nobody{% endif %}
{% for item in items %}{{ loop.index0 }}/{{ loop.length }}:{{ item }}:{{ loop.first }}:{{ loop.last }};{% endfor %}
{{ "  hello  " | trim | title }}|{{ missing | default("fallback") }}|{{ raw | raw }}|{{ items | length }}|{{ words | join("-") }}|{{ "a-b-a" | replace("a", "x") }}
"""
print(web.render(template, {"user": {"name": "Ada"}, "items": ["a", "<b>"], "raw": "<b>raw</b>", "words": ["x", "y", "z"]}))
print(web.render("{% if user %}yes{% else %}no{% endif %}", {"user": null}))
print(web.render("{{ data.user.name }} {{ data[\"count\"] }} {{ flag }} {{ nothing }}", {"data": {"user": {"name": "Sam"}, "count": 4}, "flag": true, "nothing": null}))
'''
        output = both(self, source)
        lines = output.splitlines()
        self.assertIn("admin ADA", output)
        self.assertIn("0/2:a:true:false;", output)
        self.assertIn("1/2:&lt;b&gt;:false:true;", output)
        self.assertIn("Hello|fallback|<b>raw</b>|2|x-y-z|x-b-x", output)
        self.assertIn("no", lines)
        self.assertEqual(lines[-1], "Sam 4 true ")

    def test_template_missing_and_syntax_errors(self):
        cases = [
            ('import web\nprint(web.render("{{ missing }}", {}))', "no value for 'missing'"),
            ('import web\nprint(web.render("{{ user.name }}", {"user": {}}))', "no value for 'user.name'"),
            ('import web\nprint(web.render("{% if x %}no end", {}))', "endif"),
            ('import web\nprint(web.render("{% for x in xs %}no end", {}))', "endfor"),
            ('import web\nprint(web.render("{% unknown %} ", {}))', "unknown template tag"),
            ('import web\nprint(web.render("{{ 1 + }}", {}))', "not valid"),
            ('import web\nprint(web.render("{{ f() }}", {"f": 1}))', "function calls"),
            ('import web\nprint(web.render("{{ 1 / 0 }}", {}))', "template math failed"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                for backend in ("python", "vm"):
                    with self.assertRaises(BiboError) as caught:
                        run_source(source, backend)
                    self.assertIn(expected, caught.exception.message)

    def test_render_file_inheritance_include_blocks_and_dictionaries(self):
        with tempfile.TemporaryDirectory() as folder:
            templates, _static, _sessions = make_assets(Path(folder))
            source = f'''
import web
web.set_templates("{templates.as_posix()}")
html = web.render_file("home.html", {{"title": "  Hello Bibo  ", "items": ["a", "<b>", "c"], "user": {{"name": "ada"}}, "raw_html": "<strong>ok</strong>", "data": {{"k": 1, "z": 2}}}})
print(html)
print(web.render_file("nav.html", {{}}))
'''
            output = both(self, source)
            self.assertIn("<title>Home   Hello Bibo  </title>", output)
            self.assertIn("<h1>Hello Bibo</h1>", output)
            self.assertIn("<li>1: a true false</li>", output)
            self.assertIn("<li>2: &lt;b&gt; false false</li>", output)
            self.assertIn("<li>3: c false true</li>", output)
            self.assertIn("fallback", output)
            self.assertIn("<strong>ok</strong>", output)
            self.assertIn("<span>ADA</span>", output)
            self.assertIn("<b>k=1</b><b>z=2</b>", output)
            self.assertIn("<nav><span>guest</span></nav>", output)

    def test_template_file_errors_and_traversal_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            templates, _static, _sessions = make_assets(Path(folder))
            (Path(folder) / "secret.html").write_text("SECRET", encoding="utf-8")
            source = f'''
import web
web.set_templates("{templates.as_posix()}")
print(web.render_file("nope.html", {{}}))
'''
            with self.assertRaises(BiboError) as caught:
                run_source(source)
            self.assertIn("could not find template 'nope.html'", caught.exception.message)
            source = f'''
import web
web.set_templates("{templates.as_posix()}")
print(web.render('{{% include "../secret.html" %}}', {{}}))
'''
            with self.assertRaises(BiboError) as caught:
                run_source(source)
            self.assertIn("outside the templates folder", caught.exception.message)
            (templates / "bad.html").write_text("{% if x %}", encoding="utf-8")
            source = f'''
import web
web.set_templates("{templates.as_posix()}")
print(web.render_file("bad.html", {{}}))
'''
            with self.assertRaises(BiboError) as caught:
                run_source(source)
            self.assertIn("bad.html", caught.exception.message)


class TestWebV09Features(unittest.TestCase):
    def test_static_files_cookies_sessions_flash_middleware_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            templates, static, sessions = make_assets(root)
            source = f'''
import web
import maps
import text as txt

web.set_templates("{templates.as_posix()}")

fn home(req) {{
    return web.html(web.render_file("home.html", {{"title": "Hi", "items": [], "raw_html": "", "data": {{}}}}))
}}
fn ping(req) {{ return web.text("pong") }}
fn echo_cookie(req) {{
    return web.text(req["cookies"]["demo"] + "|" + web.input(req, "x", ""))
}}
fn login(req) {{
    req["session"]["user"] = web.input(req, "name", "guest")
    web.flash(req, "Hi " + req["session"]["user"])
    return web.redirect("/profile")
}}
fn logout(req) {{
    req["session"] = {{}}
    return web.redirect("/")
}}
fn profile(req) {{
    messages = web.flashes(req)
    response = web.json({{"user": maps.get(req["session"], "user", "none"), "flashes": messages}})
    return web.cookie(response, "demo", "a b", 60)
}}
fn remove_cookie(req) {{
    response = web.text("bye")
    return web.delete_cookie(response, "demo")
}}
fn explode(req) {{ error("kaboom") }}
fn page404(req) {{ return web.html("<h1>Custom 404 " + req["path"] + "</h1>", 404) }}
fn page500(req) {{ return web.json({{"error": req["error"]}}, 500) }}
fn wild(req) {{ return web.text("wild=" + req["params"]["path"]) }}

fn make_app() {{
    app = web.app({{
        "GET /": home,
        "GET /cookie": echo_cookie,
        "GET /login": login,
        "GET /logout": logout,
        "GET /profile": profile,
        "GET /removecookie": remove_cookie,
        "GET /boom": explode,
        "GET /files/{{path...}}": wild
    }})
    web.static(app, "/static", "{static.as_posix()}")
    web.mount(app, "/api", {{"GET /ping": ping}})
    web.sessions(app, "{sessions.as_posix()}", "test-session-secret-0123456789abcdef")
    web.on_error(app, 404, page404)
    web.on_error(app, 500, page500)
    fn before_hook(req) {{
        if req["path"] == "/private" {{ return web.text("forbidden", 403) }}
        return null
    }}
    fn after_hook(req, response) {{
        response["headers"]["X-App"] = "Bibo"
        return response
    }}
    web.before(app, before_hook)
    web.after(app, after_hook)
    return app
}}

app = make_app()
r = web.handle(app, "GET", "/")
print("HOME", r["status"], "<h1>Hi</h1>" in r["body"], r["headers"]["X-App"])
r = web.handle(app, "GET", "/static/style.css")
print("CSS", r["status"], r["headers"]["Content-Type"], txt.trim(r["body"]))
r = web.handle(app, "GET", "/static/app.js")
print("JS", r["status"], r["headers"]["Content-Type"])
r = web.handle(app, "GET", "/static")
print("INDEX", r["status"], r["body"])
r = web.handle(app, "GET", "/static/nope.css")
print("STATIC404", r["status"], "Custom 404 /static/nope.css" in r["body"])
r = web.handle(app, "GET", "/static/../templates/base.html")
print("TRAV", r["status"])
r = web.handle(app, "GET", "/files/a/b/c.txt")
print("WILD", r["status"], r["body"])
r = web.handle(app, "GET", "/api/ping")
print("MOUNT", r["status"], r["body"])
r = web.handle(app, "GET", "/nope")
print("CUSTOM404", r["status"], "<h1>Custom 404 /nope</h1>" in r["body"], r["headers"]["X-App"])
r = web.handle(app, "GET", "/boom")
print("BOOM", r["status"], r["body"], r["headers"]["X-App"])
r = web.handle(app, "GET", "/private")
print("PRIVATE", r["status"], r["body"], r["headers"]["X-App"])
r = web.handle(app, "GET", "/cookie?x=<b>", "", {{"Cookie": "demo=hello%20world"}})
print("COOKIE", r["body"])
r = web.handle(app, "GET", "/removecookie")
print("REMOVE", r["set_cookies"][0])
r = web.handle(app, "GET", "/login?name=Ada")
print("LOGIN", r["status"], r["headers"]["Location"], len(r["set_cookies"]))
cookie = txt.split(r["set_cookies"][0], ";")[0]
print("SESSIONCOOKIE", txt.starts_with(cookie, "bibo_session="), "HttpOnly" in r["set_cookies"][0])
r = web.handle(app, "GET", "/profile", "", {{"Cookie": cookie}})
print("PROFILE", r["body"], len(r["set_cookies"]))
r = web.handle(app, "GET", "/profile", "", {{"Cookie": cookie}})
print("PROFILE2", r["body"])
r = web.handle(app, "GET", "/logout", "", {{"Cookie": cookie}})
print("LOGOUT", r["status"], txt.trim(txt.split(r["set_cookies"][0], ";")[1]))
'''
            output = both(self, source)
            self.assertIn("HOME 200 true Bibo", output)
            self.assertIn("CSS 200 text/css; charset=utf-8 body { color: #123456; }", output)
            self.assertIn("JS 200 text/javascript; charset=utf-8", output)
            self.assertIn("INDEX 200 <h1>Static index</h1>", output)
            self.assertIn("STATIC404 404 true", output)
            self.assertIn("TRAV 404", output)
            self.assertIn("WILD 200 wild=a/b/c.txt", output)
            self.assertIn("MOUNT 200 pong", output)
            self.assertIn("CUSTOM404 404 true Bibo", output)
            self.assertIn('BOOM 500 {"error": "kaboom"} Bibo', output)
            self.assertIn("PRIVATE 403 forbidden Bibo", output)
            self.assertIn("COOKIE hello world|<b>", output)
            self.assertIn("REMOVE demo=; Max-Age=0", output)
            self.assertIn("LOGIN 302 /profile 1", output)
            self.assertIn("SESSIONCOOKIE true true", output)
            self.assertIn('PROFILE {"user": "Ada", "flashes": ["Hi Ada"]} 2', output)
            self.assertIn('PROFILE2 {"user": "Ada", "flashes": []}', output)
            self.assertIn("LOGOUT 302 Max-Age=0", output)
            self.assertFalse(any(sessions.glob("*.json")))

    def test_session_cookie_tampering_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            templates, static, sessions = make_assets(root)
            source = f'''
import web
import text as txt
fn profile(req) {{
    return web.json(req["session"])
}}
fn set_it(req) {{
    req["session"]["name"] = "Ada"
    return web.text("ok")
}}
app = web.app({{"GET /set": set_it, "GET /profile": profile}})
web.sessions(app, "{sessions.as_posix()}", "test-session-secret-0123456789abcdef")
r = web.handle(app, "GET", "/set")
cookie = txt.split(r["set_cookies"][0], ";")[0]
print(web.handle(app, "GET", "/profile", "", {{"Cookie": cookie}})["body"])
print(web.handle(app, "GET", "/profile", "", {{"Cookie": cookie + "tampered"}})["body"])
'''
            output = both(self, source)
            self.assertEqual(output, '{"name": "Ada"}\n{}\n')

    def test_mount_and_route_errors_and_wildcard_options(self):
        source = r'''
import web
fn echo(req) { return web.text(req["params"]["a"] + ":" + req["params"]["b"]) }
fn tail(req) { return web.text("tail=" + req["params"]["rest"]) }
app = web.app({"GET /x/{a}/{b}": echo, "GET /t/{rest...}": tail})
web.mount(app, "/api/", {"GET /ping": echo})
print(web.handle(app, "GET", "/x/1/two")["body"])
print(web.handle(app, "GET", "/t/a/b/c")["body"])
print(web.handle(app, "GET", "/t")["body"])
print(web.handle(app, "GET", "/x/1")["status"])
print(web.handle(app, "POST", "/x/1/2")["status"])
'''
        output = both(self, source)
        self.assertEqual(output.splitlines()[0], "1:two")
        self.assertEqual(output.splitlines()[1], "tail=a/b/c")
        self.assertEqual(output.splitlines()[2], "tail=")
        self.assertEqual(output.splitlines()[3], "404")
        self.assertEqual(output.splitlines()[4], "405")

    def test_before_hook_short_circuit_and_logging_flag(self):
        source = r'''
import web
fn home(req) { return web.text("home") }
fn block(req) { return web.text("blocked", 403) }
app = web.app({"GET /": home})
web.before(app, block)
web.log_requests(app, true)
r = web.handle(app, "GET", "/")
print(r["status"], r["body"])
'''
        self.assertEqual(both(self, source), "403 blocked\n")


class TestUploadsAndSqlite(unittest.TestCase):
    def test_multipart_upload_handle_and_save(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            boundary = "BiboBoundary123"
            body = (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="title"\r\n\r\n'
                "My File\r\n"
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="file"; filename="note.txt"\r\n'
                "Content-Type: text/plain\r\n\r\n"
                "hello uploaded file\r\n"
                f"--{boundary}--\r\n"
            )
            source = f'''
import web
fn upload(req) {{
    f = web.upload(req, "file")
    if f == null {{ return web.text("no file", 400) }}
    text = web.upload_text(f)
    saved = web.save_upload(f, "{ (root / 'saved.txt').as_posix() }")
    return web.json({{"title": web.input(req, "title", ""), "filename": f["filename"], "size": f["size"], "text": text, "saved": saved}})
}}
app = web.app({{"POST /upload": upload}})
r = web.handle(app, "POST", "/upload", {json.dumps(body)}, {{"Content-Type": "multipart/form-data; boundary={boundary}"}})
print(r["body"])
'''
            output = both(self, source)
            data = json.loads(output)
            self.assertEqual(data["title"], "My File")
            self.assertEqual(data["filename"], "note.txt")
            self.assertEqual(data["size"], len("hello uploaded file"))
            self.assertEqual(data["text"], "hello uploaded file")
            self.assertEqual(data["saved"], len("hello uploaded file"))
            self.assertEqual((root / "saved.txt").read_text(encoding="utf-8"), "hello uploaded file")

    def test_sqlite_module_memory_and_file(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs = []
            for backend in ("python", "vm"):
                db_path = (Path(folder) / f"app-{backend}.db").as_posix()
                source = f'''
import sqlite
db = sqlite.open("{db_path}")
sqlite.execute(db, "CREATE TABLE notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, body TEXT)")
sqlite.execute(db, "INSERT INTO notes (title, body) VALUES (?, ?)", ["First", "Hello"])
sqlite.execute(db, "INSERT INTO notes (title, body) VALUES (?, ?)", ["O'Reilly", "It's safe"])
print(sqlite.last_id(db))
print(sqlite.query(db, "SELECT id, title, body FROM notes ORDER BY id"))
sqlite.execute(db, "UPDATE notes SET title = ? WHERE id = ?", ["Updated", 1])
print(sqlite.query(db, "SELECT id, title FROM notes WHERE id = ?", [1]))
print(sqlite.query(db, "SELECT count(*) AS total FROM notes"))
try {{
    sqlite.query(db, "SELECT * FROM nope")
}} catch err {{
    print("caught", "no such table" in err)
}}
sqlite.close(db)
db2 = sqlite.open(":memory:")
sqlite.execute(db2, "CREATE TABLE t (x INTEGER)")
sqlite.execute(db2, "INSERT INTO t (x) VALUES (?)", [7])
print(sqlite.query(db2, "SELECT x FROM t"))
sqlite.close(db2)
'''
                outputs.append(run_source(source, backend))
            self.assertEqual(outputs[0], outputs[1])
            lines = outputs[0].splitlines()
            self.assertEqual(lines[0], "2")
            self.assertIn('"title": "First"', lines[1])
            self.assertIn('"title": "O\'Reilly"', lines[1])
            self.assertEqual(lines[2], '[{"id": 1, "title": "Updated"}]')
            self.assertEqual(lines[3], '[{"total": 2}]')
            self.assertEqual(lines[4], "caught true")
            self.assertEqual(lines[5], '[{"x": 7}]')
            self.assertTrue((Path(folder) / "app-python.db").is_file())
            self.assertTrue((Path(folder) / "app-vm.db").is_file())

    def test_sqlite_bad_arguments_and_bad_database(self):
        cases = [
            ('import sqlite\nsqlite.open(5)', "file path as a string"),
            ('import sqlite\nsqlite.execute("nope", "SELECT 1")', "database created by sqlite.open"),
            ('import sqlite\nd = sqlite.open(":memory:")\nsqlite.query(d, 5)', "SQL as a string"),
            ('import sqlite\nd = sqlite.open(":memory:")\nsqlite.query(d, "SELECT 1", "x")', "parameters must be a list"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                with self.assertRaises(BiboError) as caught:
                    run_source(source)
                self.assertIn(expected, caught.exception.message)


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


class TestNotesSiteEndToEnd(unittest.TestCase):
    def test_notes_site_with_both_backends(self):
        script = PROJECT_ROOT / "examples" / "web" / "notes_site.bibo"
        for flags in ([], ["--vm"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as folder:
                port = free_port()
                db_path = (Path(folder) / "notes.db").as_posix()
                sessions = (Path(folder) / "sessions").as_posix()
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONUTF8"] = "1"
                process = subprocess.Popen(
                    [sys.executable, "-m", "bibo", *flags, str(script), str(port), db_path, sessions],
                    cwd=str(PROJECT_ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                try:
                    wait_for_server(port, process=process)
                    jar = http.cookiejar.CookieJar()
                    opener = urllib.request.build_opener(
                        urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar)
                    )
                    with opener.open(f"http://127.0.0.1:{port}/") as response:
                        home = response.read().decode("utf-8")
                    self.assertIn("Welcome to Bibo Notes", home)
                    self.assertIn("/static/style.css", home)
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/style.css") as response:
                        self.assertEqual(response.headers.get("Content-Type"), "text/css; charset=utf-8")
                        self.assertIn("--accent", response.read().decode("utf-8"))
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/app.js") as response:
                        self.assertEqual(response.headers.get("Content-Type"), "text/javascript; charset=utf-8")
                    with opener.open(f"http://127.0.0.1:{port}/new") as response:
                        form_page = response.read().decode("utf-8")
                    match = re.search(r'name="_csrf" value="([^"]+)"', form_page)
                    self.assertIsNotNone(match)
                    csrf = match.group(1)
                    data = urllib.parse.urlencode({"title": "Site Test", "body": "<script>alert(1)</script>"}).encode()
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/notes",
                        data=data,
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                        method="POST",
                    )
                    with self.assertRaises(urllib.error.HTTPError) as denied:
                        opener.open(request)
                    self.assertEqual(denied.exception.code, 403)
                    self.assertIn("That form expired.", denied.exception.read().decode("utf-8"))
                    denied.exception.close()
                    data = urllib.parse.urlencode(
                        {"title": "Site Test", "body": "<script>alert(1)</script>", "_csrf": csrf}
                    ).encode()
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/notes",
                        data=data,
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                        method="POST",
                    )
                    with opener.open(request) as response:
                        page = response.read().decode("utf-8")
                        self.assertTrue(response.geturl().endswith("/notes/3"))
                    self.assertIn("Site Test", page)
                    self.assertIn("Note saved.", page)
                    self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
                    self.assertNotIn("<script>alert(1)</script>", page)
                    with opener.open(f"http://127.0.0.1:{port}/?q=Test") as response:
                        search = response.read().decode("utf-8")
                    self.assertIn("Site Test", search)
                    self.assertNotIn("Welcome to Bibo Notes", search)
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/notes") as response:
                        payload = json.loads(response.read().decode("utf-8"))
                    self.assertEqual(payload["total"], 3)
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/notes",
                        data=json.dumps({"title": "API Note", "body": "from json"}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(request) as response:
                        self.assertEqual(response.status, 201)
                        self.assertEqual(json.loads(response.read().decode("utf-8"))["title"], "API Note")
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}/notes/9999")
                    self.assertEqual(caught.exception.code, 404)
                    self.assertIn("We could not find that page.", caught.exception.read().decode("utf-8"))
                    caught.exception.close()
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    process.communicate()


if __name__ == "__main__":
    unittest.main()
