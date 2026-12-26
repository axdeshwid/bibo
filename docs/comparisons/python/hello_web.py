#!/usr/bin/env python3
"""The same small web app as hello_web.bibo, using only Python's standard library.

Run it with:

    python docs/comparisons/python/hello_web.py 8000
"""

import html
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def send(self, status, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query, keep_blank_values=True).items()}
        name = query.get("name", "world")
        if url.path == "/":
            body = f"<h1>Hello, {html.escape(name)}!</h1>"
            page = (
                "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                f"<title>Hello</title></head><body>{body}</body></html>"
            )
            self.send(200, page)
        elif url.path == "/api/greet":
            self.send(200, json.dumps({"message": f"Hello, {name}!"}), "application/json; charset=utf-8")
        elif url.path == "/api/echo":
            self.send(405, "405 - GET is not allowed for /api/echo", "text/plain; charset=utf-8")
        else:
            self.send(404, f"404 - Page not found: {url.path}", "text/plain; charset=utf-8")

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/api/echo":
            self.send(404, f"404 - Page not found: {url.path}", "text/plain; charset=utf-8")
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {}
        value = data.get("text", "") if isinstance(data, dict) else ""
        self.send(201, json.dumps({"you_sent": value}), "application/json; charset=utf-8")


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
print(f"Python web server: http://127.0.0.1:{port}", flush=True)
HTTPServer(("127.0.0.1", port), Handler).serve_forever()
