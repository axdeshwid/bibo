"""Tests for the offline Bibo manual, Markdown renderer and Python API docs."""

from __future__ import annotations

import html
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from bibo.apidocs import (
    ApiServer,
    module_names,
    render_api_index,
    render_docstring,
    render_module_page,
)
from bibo.markdown import render_markdown, slugify
from bibo.manual import (
    DocCatalog,
    build_static_site,
    default_docs_dir,
    start_background_server,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def cli(*args: str, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "bibo", *args],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


def get(port: int, path: str) -> tuple[int, str, str]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=20) as response:
            return response.status, response.read().decode("utf-8", errors="replace"), response.geturl()
    except urllib.error.HTTPError as error:
        try:
            body = error.read().decode("utf-8", errors="replace")
        finally:
            error.close()
        return error.code, body, path


class MarkdownRendererTests(unittest.TestCase):
    def test_headings_anchors_and_metadata(self):
        result = render_markdown("# Title here\n\n## Section One\n\n### Section One\n\ntext\n")
        self.assertEqual(result.title, "Title here")
        self.assertEqual([h.text for h in result.headings], ["Title here", "Section One", "Section One"])
        self.assertEqual([h.anchor for h in result.headings], ["title-here", "section-one", "section-one-2"])
        self.assertIn('<h2 id="section-one">Section One</h2>', result.html)
        self.assertIn('<h3 id="section-one-2">Section One</h3>', result.html)
        self.assertIn("text", result.plain_text)

    def test_slugify_handles_turkish_characters(self):
        self.assertEqual(slugify("İlk Adımlar: Güvenlik ve Ağ"), "ilk-adimlar-guvenlik-ve-ag")
        self.assertEqual(slugify("!!!"), "section")

    def test_inline_formatting(self):
        result = render_markdown(
            'Use `code *not em*` and **bold**, *italic*, ~~strike~~, [link](https://example.com "Title") '
            "and ![alt text](image.png).\n"
        )
        html = result.html
        self.assertIn("<code>code *not em*</code>", html)
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<em>italic</em>", html)
        self.assertIn("<del>strike</del>", html)
        self.assertIn('<a href="https://example.com" title="Title">link</a>', html)
        self.assertIn('<img src="image.png" alt="alt text" loading="lazy">', html)

    def test_links_with_code_in_label_and_placeholder_labels(self):
        result = render_markdown("See [`language.md`](language.md) and [x](a.md#anchor).\n")
        self.assertIn('<a href="language.md"><code>language.md</code></a>', result.html)
        self.assertIn('<a href="a.md#anchor">x</a>', result.html)

    def test_escapes_and_unclosed_code_span(self):
        result = render_markdown("A < B & C, `unclosed and *literal*\n")
        self.assertIn("A &lt; B &amp; C", result.html)
        self.assertIn("`unclosed", result.html)
        self.assertIn("<em>literal</em>", result.html)

    def test_fenced_code_is_escaped_and_tagged(self):
        result = render_markdown("```bibo\nif a < b {\n    print(\"<ok>\")\n}\n```\n")
        self.assertIn('<pre><code class="language-bibo">', result.html)
        self.assertIn("if a &lt; b {", result.html)
        self.assertIn("print(&quot;&lt;ok&gt;&quot;)", result.html)

    def test_tables_support_pipes_in_code_and_alignment(self):
        markdown = (
            "| Command | Note |\n"
            "|:--|--:|\n"
            "| `|` | bitwise or |\n"
            "| `+=` | add |\n"
        )
        result = render_markdown(markdown)
        self.assertIn("<table>", result.html)
        self.assertIn('<th style="text-align: left">Command</th>', result.html)
        self.assertIn('<th style="text-align: right">Note</th>', result.html)
        self.assertIn('<td style="text-align: left"><code>|</code></td>', result.html)
        self.assertEqual(result.html.count("<tr>"), 3)

    def test_lists_nested_and_task_checkboxes(self):
        markdown = (
            "- parent\n"
            "  - child one\n"
            "  - child two\n"
            "- second\n\n"
            "1. first\n"
            "2. second\n\n"
            "- [ ] todo\n"
            "- [x] done\n"
        )
        result = render_markdown(markdown)
        self.assertIn("<li>parent\n<ul>", result.html)
        self.assertIn("<li>child one</li>", result.html)
        self.assertIn('<ol>', result.html)
        self.assertIn('<input type="checkbox" disabled> todo', result.html)
        self.assertIn('<input type="checkbox" disabled checked> done', result.html)

    def test_blockquote_horizontal_rule_and_raw_details(self):
        markdown = (
            "> quoted **bold**\n>\n> second paragraph\n\n"
            "---\n\n"
            "<details>\n<summary>Answer</summary>\n\n"
            "```text\n42\n```\n</details>\n"
        )
        result = render_markdown(markdown)
        self.assertIn("<blockquote>", result.html)
        self.assertIn("<strong>bold</strong>", result.html)
        self.assertIn("<hr>", result.html)
        self.assertIn("<details>", result.html)
        self.assertIn("<summary>Answer</summary>", result.html)
        self.assertIn('<pre><code class="language-text">42</code></pre>', result.html)

    def test_autolinks_bare_urls_and_hard_breaks(self):
        result = render_markdown("Visit https://example.com/docs. Also <https://example.org>.\nLine one  \nLine two\n")
        self.assertIn('<a href="https://example.com/docs">https://example.com/docs</a>.', result.html)
        self.assertIn('<a href="https://example.org">https://example.org</a>', result.html)
        self.assertIn("<br>", result.html)

    def test_emphasis_does_not_touch_identifiers(self):
        result = render_markdown("snake_case_name and _private and 2 * 3\n")
        self.assertNotIn("<em>", result.html)
        self.assertIn("snake_case_name", result.html)

    def test_all_project_docs_render_cleanly(self):
        docs_dir = PROJECT_ROOT / "docs"
        files = [PROJECT_ROOT / "README.md", PROJECT_ROOT / "README.tr.md", *sorted(docs_dir.glob("*.md")), *sorted((docs_dir / "tr").glob("*.md"))]
        self.assertGreaterEqual(len(files), 40)
        for path in files:
            with self.subTest(path=path.relative_to(PROJECT_ROOT).as_posix()):
                result = render_markdown(path.read_text(encoding="utf-8"))
                self.assertNotIn("\x00", result.html)
                self.assertTrue(result.title)
                self.assertEqual(result.html.count("<table>"), result.html.count("</table>"))
                self.assertEqual(result.html.count("<ul>"), result.html.count("</ul>"))
                self.assertEqual(result.html.count("<ol"), result.html.count("</ol>"))
                self.assertEqual(result.html.count("<pre>"), result.html.count("</pre>"))


class DocCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        docs_dir = default_docs_dir()
        assert docs_dir is not None
        cls.catalog = DocCatalog(docs_dir)

    def test_catalog_loads_english_and_turkish_pages(self):
        self.assertEqual(len(self.catalog.pages["en"]), len(self.catalog.order["en"]))
        self.assertGreaterEqual(len(self.catalog.pages["en"]), 20)
        self.assertGreaterEqual(len(self.catalog.pages["tr"]), 20)
        self.assertEqual(self.catalog.order["en"][0], "index")
        self.assertEqual(self.catalog.order["tr"][0], "index")
        self.assertEqual(self.catalog.get("en", "language").title, "Bibo language guide")
        self.assertTrue(self.catalog.get("tr", "dil-rehberi").title.startswith("Bibo"))

    def test_link_resolution_server_and_static(self):
        page = self.catalog.get("en", "getting-started")
        self.assertIsNotNone(page)
        assert page is not None
        self.assertEqual(self.catalog.resolve_url("language.md", page, "server"), "/en/language")
        self.assertEqual(self.catalog.resolve_url("language.md#operators", page, "server"), "/en/language#operators")
        self.assertEqual(self.catalog.resolve_url("tr/getting-started.md", page, "server"), "/tr/getting-started")
        self.assertEqual(self.catalog.resolve_url("language.md", page, "static"), "language.html")
        self.assertEqual(self.catalog.resolve_url("tr/getting-started.md", page, "static"), "../tr/getting-started.html")
        self.assertEqual(self.catalog.resolve_url("https://example.com", page, "server"), "https://example.com")
        self.assertEqual(self.catalog.resolve_url("#local", page, "server"), "#local")
        github = self.catalog.resolve_url("../examples/hello.bibo", page, "server")
        self.assertEqual(github, "https://github.com/axdeshwid/bibo/blob/main/examples/hello.bibo")
        readme = self.catalog.get("en", "index")
        assert readme is not None
        self.assertEqual(self.catalog.resolve_url("docs/language.md", readme, "server"), "/en/language")
        self.assertEqual(self.catalog.resolve_url("README.tr.md", readme, "server"), "/tr/")
        self.assertEqual(self.catalog.resolve_url("docs/tr/getting-started.md", readme, "server"), "/tr/getting-started")
        self.assertEqual(
            self.catalog.resolve_url("examples/", readme, "server"),
            "https://github.com/axdeshwid/bibo/tree/main/examples/",
        )

    def test_search_english_turkish_and_multi_term(self):
        hits = self.catalog.search("debugger")
        self.assertTrue(hits)
        self.assertIn("debug-profile", [hit.page.slug for hit in hits if hit.page.lang == "en"])
        self.assertIn("<mark>", hits[0].snippet_html)
        folded = self.catalog.search("HATA AYIKLAMA", lang="tr")
        self.assertTrue(any(hit.page.slug == "hata-ayiklama-profiler" for hit in folded))
        multi = self.catalog.search("debugger profiler", lang="en")
        self.assertTrue(multi)
        self.assertTrue(all("debugger" in hit.page.plain.lower() and "profiler" in hit.page.plain.lower() for hit in multi))
        self.assertEqual(self.catalog.search("zzzz-not-in-docs"), [])
        self.assertEqual(self.catalog.search(""), [])

    def test_search_snippet_escapes_html(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            docs = root / "docs"
            (docs / "tr").mkdir(parents=True)
            (docs / "sample.md").write_text("# Sample\n\nA <script>alert(1)</script> sample token.\n", encoding="utf-8")
            (root / "README.md").write_text("# Home\n\nWelcome.\n", encoding="utf-8")
            catalog = DocCatalog(docs)
            hits = catalog.search("token")
            self.assertEqual(len(hits), 1)
            self.assertNotIn("<script>", hits[0].snippet_html)
            self.assertIn("&lt;script&gt;", hits[0].snippet_html)
            self.assertIn("<mark>token</mark>", hits[0].snippet_html)

    def test_rendered_pages_have_no_local_paths_and_have_working_links(self):
        server, thread = start_background_server(self.catalog, 0)
        port = server.server_address[1]
        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            opened = {"en/index", "tr/index"}
            for lang in ("en", "tr"):
                for slug in self.catalog.order[lang]:
                    status, body, _ = get(port, f"/{lang}/" if slug == "index" else f"/{lang}/{slug}")
                    self.assertEqual(status, 200, msg=f"{lang}/{slug}")
                    self.assertNotIn(Path.home().as_posix(), body.replace("\\", "/"))
                    self.assertNotIn(PROJECT_ROOT.as_posix(), body.replace("\\", "/"))
                    self.assertIn("<!DOCTYPE html>", body)
                    for href in re.findall(r'(?:href|src)="([^"]+)"', body):
                        target = html.unescape(href)
                        if target.startswith(("http://", "https://", "mailto:", "#")):
                            continue
                        if not target.startswith("/"):
                            continue
                        path = target.split("#", 1)[0]
                        if path in ("/search", "/style.css") or path.startswith(("/en", "/tr")):
                            status_link, _, _ = get(port, path)
                            self.assertEqual(status_link, 200, msg=f"{lang}/{slug} -> {target}")
                            opened.add(path.strip("/"))
            self.assertIn("en/language", opened)
            self.assertIn("tr/dil-rehberi", opened)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_manual_server_routes(self):
        server, thread = start_background_server(self.catalog, 0)
        port = server.server_address[1]
        try:
            status, body, final = get(port, "/")
            self.assertEqual(status, 200)
            self.assertTrue(final.endswith("/en/"))
            self.assertIn("Search the manual", body)
            status, body, _ = get(port, "/en/")
            self.assertEqual(status, 200)
            self.assertIn("Bibo Manual", body)
            self.assertIn('class="active"', body)
            status, body, _ = get(port, "/tr/")
            self.assertEqual(status, 200)
            self.assertIn("Bibo Kılavuzu", body)
            self.assertIn("Kılavuzda ara", body)
            status, body, _ = get(port, "/en/language")
            self.assertEqual(status, 200)
            self.assertIn('class="toc"', body)
            self.assertIn("On this page", body)
            self.assertIn('href="/tr/"', body)
            status, body, _ = get(port, "/en/web")
            self.assertEqual(status, 200)
            self.assertIn('href="/tr/web"', body)
            status, body, _ = get(port, "/tr/web")
            self.assertEqual(status, 200)
            self.assertIn('href="/en/web"', body)
            status, body, _ = get(port, "/en/language#operators")
            self.assertEqual(status, 200)
            status, css, _ = get(port, "/style.css")
            self.assertEqual(status, 200)
            self.assertIn("--accent", css)
            status, body, _ = get(port, "/search?q=debugger")
            self.assertEqual(status, 200)
            self.assertIn("Search results", body)
            self.assertIn("matches:", body)
            self.assertIn("<mark>", body)
            status, body, _ = get(port, "/search?q=zzzz-nothing")
            self.assertEqual(status, 200)
            self.assertIn("No results found", body)
            status, body, _ = get(port, "/search?q=")
            self.assertEqual(status, 200)
            self.assertIn("Type a word or phrase", body)
            for missing in ("/en/no-such-page", "/xx/", "/en/language/extra", "/search/extra"):
                status, body, _ = get(port, missing)
                self.assertEqual(status, 404, msg=missing)
                self.assertIn("Page not found", body)
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            connection.request("HEAD", "/en/")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), b"")
            connection.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_static_build_links_and_search_index(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "manual"
            written = build_static_site(self.catalog, output)
            self.assertGreater(len(written), 40)
            for name in ("index.html", "style.css", "search.html", "search-index.js", "en/index.html", "tr/index.html"):
                self.assertTrue((output / name).is_file(), name)
            self.assertIn('url=en/index.html', (output / "index.html").read_text(encoding="utf-8"))
            # Every relative link in every generated page must exist on disk.
            for path in output.rglob("*.html"):
                text = path.read_text(encoding="utf-8")
                for href in re.findall(r'href="([^"]+)"', text):
                    target = html.unescape(href)
                    if target.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    clean = target.split("#", 1)[0].split("?", 1)[0]
                    if not clean:
                        continue
                    resolved = (path.parent / clean).resolve()
                    self.assertTrue(resolved.is_file(), msg=f"{path.relative_to(output)} -> {target}")
            script = (output / "search-index.js").read_text(encoding="utf-8")
            self.assertTrue(script.startswith("window.BIBO_SEARCH_INDEX = "))
            payload = json.loads(script[len("window.BIBO_SEARCH_INDEX = ") :].rstrip(";\n"))
            self.assertEqual(len(payload), len(self.catalog.pages["en"]) + len(self.catalog.pages["tr"]))
            entry = next(item for item in payload if item["lang"] == "en" and item["slug"] == "language")
            self.assertEqual(entry["url"], "en/language.html")
            self.assertIn("Bibo language guide", entry["title"])
            self.assertTrue((output / "en" / "language.html").is_file())
            document = (output / "en" / "language.html").read_text(encoding="utf-8")
            self.assertNotIn('href="/', document)
            self.assertIn('href="../style.css"', document)
            self.assertIn('href="../tr/index.html"', document)
            web_page = (output / "en" / "web.html").read_text(encoding="utf-8")
            self.assertIn('href="../tr/web.html"', web_page)

    def test_static_build_refuses_non_empty_folder_without_force(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            (output / "keep.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                build_static_site(self.catalog, output)
            self.assertEqual((output / "keep.txt").read_text(encoding="utf-8"), "x")
            build_static_site(self.catalog, output, force=True)
            self.assertTrue((output / "index.html").is_file())


class ApiDocsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        docs_dir = default_docs_dir()
        assert docs_dir is not None
        cls.catalog = DocCatalog(docs_dir)

    def test_module_list_includes_new_modules(self):
        names = module_names()
        for expected in ("bibo", "markdown", "manual", "apidocs", "ide", "repl", "runtime", "vm", "debugger", "devtools"):
            if expected == "bibo":
                continue
            self.assertIn(expected, names)

    def test_docstring_rendering_escapes_html_and_formats_lists(self):
        rendered = render_docstring("Summary with <script>alert(1)</script>.\n\n- one\n- two\n")
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("<ul><li>one</li><li>two</li></ul>", rendered)
        code = render_docstring("Intro.\n\nExample:\n\n    x = 1\n    y = 2\n")
        self.assertIn("<pre><code>x = 1\ny = 2</code></pre>", code)

    def test_api_pages_are_generated_without_local_paths(self):
        index = render_api_index(self.catalog)
        self.assertIn("Bibo Python API", index)
        self.assertIn("manual", index)
        self.assertIn('href="/api/runtime"', index)
        self.assertIn('href="/en/"', index)
        page = render_module_page("runtime", self.catalog)
        self.assertIsNotNone(page)
        assert page is not None
        self.assertIn("<h1>bibo.runtime</h1>", page)
        self.assertIn("Functions (", page)
        self.assertIn("Classes (", page)
        self.assertIn("Function", page)
        self.assertIn('href="https://github.com/axdeshwid/bibo/blob/main/bibo/runtime.py"', page)
        self.assertNotIn("C:\\Users", page)
        self.assertNotIn("OneDrive", page)
        self.assertIsNone(render_module_page("no_such_module", self.catalog))
        repl_page = render_module_page("repl", self.catalog)
        assert repl_page is not None
        self.assertIn("run_repl", repl_page)

    def test_api_server_routes_and_shared_manual(self):
        server = ApiServer(0, self.catalog)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            status, body, _ = get(port, "/api")
            self.assertEqual(status, 200)
            self.assertIn("Bibo Python API", body)
            self.assertIn("bibo.runtime", body)
            status, body, _ = get(port, "/api/runtime")
            self.assertEqual(status, 200)
            self.assertIn("bibo.runtime", body)
            self.assertNotIn("C:\\Users", body)
            status, body, _ = get(port, "/api/repl.html")
            self.assertEqual(status, 200)
            self.assertIn("run_repl", body)
            status, body, _ = get(port, "/api/not_a_module")
            self.assertEqual(status, 404)
            self.assertIn("Module not found", body)
            status, css, _ = get(port, "/style.css")
            self.assertEqual(status, 200)
            self.assertIn(".api-item", css)
            status, body, _ = get(port, "/en/")
            self.assertEqual(status, 200)
            self.assertIn("Bibo Manual", body)
            status, body, _ = get(port, "/search?q=repl")
            self.assertEqual(status, 200)
            self.assertIn("<mark>", body)
            # Unicode module path cannot escape the package lookup.
            status, body, _ = get(port, "/api/..%2F..%2Fsecret")
            self.assertEqual(status, 404)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_api_server_without_manual_catalog(self):
        server = ApiServer(0, None)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            status, body, _ = get(port, "/api")
            self.assertEqual(status, 200)
            self.assertIn("Bibo Python API", body)
            self.assertNotIn(">Manual</a>", body)
            status, body, _ = get(port, "/en/")
            self.assertEqual(status, 404)
            status, body, _ = get(port, "/style.css")
            self.assertEqual(status, 200)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


class DocsCliTests(unittest.TestCase):
    def test_help_and_usage_errors(self):
        helped = cli("docs", "--help")
        self.assertEqual(helped.returncode, 0, helped.stderr)
        self.assertIn("bibo docs --search QUERY", helped.stdout)
        self.assertIn("bibo docs api", helped.stdout)
        main_help = cli("--help")
        self.assertEqual(main_help.returncode, 0)
        self.assertIn("bibo docs [options]", main_help.stdout)
        self.assertIn("bibo ide [file.bibo]", main_help.stdout)
        for args in (
            ("docs", "--lang", "de"),
            ("docs", "--port", "abc"),
            ("docs", "--port", "70000"),
            ("docs", "--docs-dir"),
            ("docs", "--build"),
            ("docs", "--bogus"),
            ("docs", "unexpected"),
            ("docs", "--search", "x", "--build", "out"),
            ("docs", "--search"),
            ("docs", "--docs-dir", str(PROJECT_ROOT / "no-such-docs"), "--search", "x"),
        ):
            with self.subTest(args=args):
                result = cli(*args)
                self.assertEqual(result.returncode, 2, msg=result.stdout + result.stderr)
                self.assertIn("Error:", result.stderr)
        api_help = cli("docs", "api", "--help")
        self.assertEqual(api_help.returncode, 0)
        self.assertIn("bibo docs api [module]", api_help.stdout)
        self.assertEqual(cli("docs", "api", "not_a_module").returncode, 2)
        self.assertEqual(cli("docs", "api", "--port", "abc").returncode, 2)
        self.assertEqual(cli("docs", "api", "--bogus").returncode, 2)
        self.assertEqual(cli("docs", "api", "repl", "vm").returncode, 2)

    def test_search_command(self):
        found = cli("docs", "--search", "debugger")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("en/debug-profile", found.stdout)
        self.assertIn("match(es).", found.stdout)
        turkish = cli("docs", "--search", "hata ayıklama", "--lang", "tr")
        self.assertEqual(turkish.returncode, 0, turkish.stderr)
        self.assertIn("tr/hata-ayiklama-profiler", turkish.stdout)
        none = cli("docs", "--search", "zzzz-also-not-found")
        self.assertEqual(none.returncode, 1)
        self.assertIn("No matches", none.stdout)

    def test_build_command_and_force(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "manual-out"
            built = cli("docs", "--build", str(output))
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            self.assertIn("Wrote", built.stdout)
            self.assertTrue((output / "index.html").is_file())
            self.assertTrue((output / "search.html").is_file())
            self.assertTrue((output / "en" / "index.html").is_file())
            self.assertTrue((output / "tr" / "index.html").is_file())
            again = cli("docs", "--build", str(output))
            self.assertEqual(again.returncode, 2)
            self.assertIn("not empty", again.stderr)
            forced = cli("docs", "--build", str(output), "--force")
            self.assertEqual(forced.returncode, 0, forced.stderr)

    def test_static_build_cleans_up_and_links(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out"
            self.assertEqual(cli("docs", "--build", str(output)).returncode, 0)
            pages = list(output.rglob("*.html"))
            self.assertGreaterEqual(len(pages), 44)
            index = (output / "en" / "getting-started.html").read_text(encoding="utf-8")
            self.assertIn('href="language.html"', index)
            self.assertNotIn(Path.home().as_posix(), index.replace("\\", "/"))


if __name__ == "__main__":
    unittest.main()
