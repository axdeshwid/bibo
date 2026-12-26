"""Build the static Bibo website for GitHub Pages.

Usage (from the project root):

    python tools/build_website.py --output _site

The website is generated from the repository itself:

- the current version from bibo/__init__.py
- the full release history from CHANGELOG.md
- speed results from benchmarks/results/*.json
- the web showcase entries in SHOWCASE below (source files + live previews)
- comparisons/ease content and source line counts
- the preview pages and assets under website/

To add a future website innovation:
  1. Put its runnable code in the repository (examples/..., bibo/lib/...).
  2. Add a preview page under website/previews/<slug>/ if you want a browser
     preview.
  3. Add an entry to SHOWCASE with its version, title, highlights and source
     files. The generator copies the files under code/<code_version>/ and
     embeds them in the showcase code browser.
  4. Update CHANGELOG.md and run this script. The GitHub Actions workflow
     .github/workflows/pages.yml deploys the built site on every push to main.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / "website"
GITHUB = "https://github.com/axdeshwid/bibo"
RELEASES = f"{GITHUB}/releases"
LATEST_DOWNLOAD = f"{RELEASES}/latest/download"
SITE_URL = "https://axdeshwid.github.io/bibo/"

SHOWCASE = [
    {
        "version": "v0.8.0",
        "date": "2026-12-26",
        "slug": "hello-site",
        "title": "The first web module",
        "tagline": "One tiny module, a route map, a safe template value and a built-in server.",
        "summary": (
            "v0.8.0 added the first web module. Routes were a Bibo map, handlers were ordinary "
            "functions and templates escaped values by default. The example site was deliberately "
            "small: an HTML greeting, a JSON API and a file-backed guestbook."
        ),
        "preview": "showcase/hello-site/index.html",
        "preview_label": "showcase/hello-site/",
        "iframe_class": "",
        "tags": ["route map", "web.input", "web.render", "JSON API", "handle / serve", "web.fetch"],
        "highlights": [
            "Routes are a plain map: \"GET /api/greet\": greet",
            "One helper for query, form and JSON input: web.input(req, \"name\", \"guest\")",
            "Safe HTML by default with web.render and web.page",
            "No port needed for tests: web.handle(app, \"GET\", \"/\")",
            "Outbound requests with web.get, web.post and web.fetch",
        ],
        "code_version": "v08",
        "sources": [
            ("hello_site.bibo", "examples/web/hello_site.bibo"),
            ("guestbook.bibo", "examples/web/guestbook.bibo"),
            ("comparison_hello_web.bibo", "comparisons/bibo/hello_web.bibo"),
        ],
    },
    {
        "version": "v0.9.0",
        "date": "2026-12-26",
        "slug": "notes",
        "title": "Bibo Notes and the full web toolkit",
        "tagline": "Templates with inheritance, static files, sessions, middleware, uploads and SQLite.",
        "summary": (
            "v0.9.0 turned the small web module into a complete little toolkit. Bibo Notes is a real "
            "notebook app with a base template, child templates, static CSS and JavaScript, SQLite "
            "storage, flash messages, search, edit and delete pages, a JSON API and a custom 404 page."
        ),
        "preview": "showcase/notes/index.html",
        "preview_label": "showcase/notes/",
        "iframe_class": "tall",
        "tags": [
            "templates", "inheritance", "static files", "sessions", "flash",
            "middleware", "custom errors", "uploads", "SQLite", "JSON API",
        ],
        "highlights": [
            "Templates: {{ value }} escaping, filters, {% if %}, {% for %}, {% include %}, {% extends %}, {% block %}",
            "Static files via web.static with content types, binary files and path traversal protection",
            "Signed server-side sessions with web.sessions, flash messages with web.flash and web.flashes",
            "web.before, web.after, web.on_error and web.log_requests",
            "Multipart uploads with web.upload, web.upload_text and web.save_upload",
            "SQLite module: sqlite.open, execute, query, last_id, close",
        ],
        "code_version": "v09",
        "sources": [
            ("notes_site.bibo", "examples/web/notes_site.bibo"),
            ("base.html", "examples/web/notes_templates/base.html"),
            ("index.html", "examples/web/notes_templates/index.html"),
            ("note.html", "examples/web/notes_templates/note.html"),
            ("form.html", "examples/web/notes_templates/form.html"),
            ("404.html", "examples/web/notes_templates/404.html"),
            ("style.css", "examples/web/notes_static/style.css"),
            ("app.js", "examples/web/notes_static/app.js"),
        ],
    },
]

SPEED_LABELS = {
    "fib(25)": "Recursive fib(25)",
    "loop 200000": "while loop, 200,000",
    "loop local 200000": "while loop in a function",
    "for range 200000": "for over range(200000)",
    "closures 100000": "100,000 closure calls",
    "string build 4000": "String build, 4,000 steps",
    "map ops 50000": "Map fill and lookup, 50,000 keys",
    "startup": "Empty program (startup)",
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def current_version() -> str:
    text = read_text(ROOT / "bibo" / "__init__.py")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else "0.0.0"


def count_lines(path: Path) -> tuple[int, int]:
    lines = read_text(path).splitlines()
    total = len(lines)
    code = [
        line for line in lines
        if line.strip() and not line.strip().startswith("#") and not line.strip().startswith("//")
    ]
    return total, len(code)


def implementation_stats() -> dict:
    py_files = sorted((ROOT / "bibo").glob("*.py"))
    lib_files = sorted((ROOT / "bibo" / "lib").glob("*.bibo"))
    return {
        "py_files": len(py_files),
        "py_lines": sum(len(read_text(path).splitlines()) for path in py_files),
        "lib_files": len(lib_files),
        "lib_lines": sum(len(read_text(path).splitlines()) for path in lib_files),
    }


# ---------------------------------------------------------------------------
# Markdown-ish conversion for CHANGELOG entries
# ---------------------------------------------------------------------------

def inline_md(text: str) -> str:
    text = esc(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def render_changelog_body(lines: list[str]) -> str:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("### "):
            out.append("<h4>" + inline_md(line[4:].strip()) + "</h4>")
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + esc("\n".join(code_lines)) + "</code></pre>")
            continue
        if line.startswith("- "):
            items: list[tuple[str, list[str]]] = []
            while i < len(lines):
                current = lines[i]
                if current.startswith("- "):
                    items.append((current[2:].strip(), []))
                    i += 1
                elif current.startswith("  - ") and items:
                    items[-1][1].append(current[4:].strip())
                    i += 1
                elif current.startswith("  ") and current.strip() and items:
                    text, subs = items[-1]
                    if subs:
                        subs[-1] += " " + current.strip()
                    else:
                        items[-1] = (text + " " + current.strip(), subs)
                    i += 1
                elif not current.strip():
                    break
                else:
                    break
            parts = []
            for text, subs in items:
                html_item = "<li>" + inline_md(text)
                if subs:
                    html_item += "<ul>" + "".join("<li>" + inline_md(sub) + "</li>" for sub in subs) + "</ul>"
                parts.append(html_item + "</li>")
            out.append("<ul>" + "".join(parts) + "</ul>")
            continue
        paragraph = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("- ", "### ", "```")):
            paragraph.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline_md(" ".join(paragraph)) + "</p>")
    return "\n".join(out)


def parse_changelog() -> list[dict]:
    lines = read_text(ROOT / "CHANGELOG.md").splitlines()
    releases: list[dict] = []
    current = None
    for line in lines:
        match = re.match(r"^## \[([^\]]+)\](?: - (\d{4}-\d{2}-\d{2}))?", line)
        if match:
            if current is not None:
                current["html"] = render_changelog_body(current["lines"])
                releases.append(current)
            current = {"version": match.group(1), "date": match.group(2) or "", "lines": []}
        elif current is not None:
            current["lines"].append(line)
    if current is not None:
        current["html"] = render_changelog_body(current["lines"])
        releases.append(current)
    return releases


def test_count(releases: list[dict]) -> str:
    for release in releases:
        text = "\n".join(release["lines"])
        match = re.search(r"(?:suite now has|suite has|has)\s+(\d+)\s+tests", text)
        if match:
            return match.group(1)
    return "?"


# ---------------------------------------------------------------------------
# Benchmarks and comparisons
# ---------------------------------------------------------------------------

def load_benchmarks() -> list[dict]:
    results_dir = ROOT / "benchmarks" / "results"
    base = json.loads(read_text(results_dir / "v0.6.0.json"))
    fast = json.loads(read_text(results_dir / "v0.7.0-python.json"))
    virtual = json.loads(read_text(results_dir / "v0.7.0-vm.json"))
    base_map = {item["label"]: item for item in base["results"]}
    fast_map = {item["label"]: item for item in fast["results"]}
    vm_map = {item["label"]: item for item in virtual["results"]}
    rows = []
    for label, display in SPEED_LABELS.items():
        if label not in base_map or label not in fast_map:
            continue
        b = base_map[label]["bibo"]["best"]
        f = fast_map[label]["bibo"]["best"]
        c = fast_map[label]["cpython"]["best"]
        v = vm_map[label]["bibo"]["best"] if label in vm_map else 0.0
        rows.append(
            {
                "label": label,
                "display": display,
                "v06": b,
                "v09": f,
                "vm": v,
                "cpython": c,
                "speedup": b / f if f else 0.0,
                "ratio": f / c if c else 0.0,
                "median": fast_map[label]["bibo"].get("median", 0.0),
                "mad": fast_map[label]["bibo"].get("mad", 0.0),
            }
        )
    return rows


def ease_line_counts() -> dict:
    bibo_file = ROOT / "comparisons" / "bibo" / "hello_web.bibo"
    python_file = ROOT / "comparisons" / "python" / "hello_web.py"
    bibo_total, bibo_code = count_lines(bibo_file)
    python_total, python_code = count_lines(python_file)
    return {
        "bibo_total": bibo_total,
        "bibo_code": bibo_code,
        "python_total": python_total,
        "python_code": python_code,
    }


# ---------------------------------------------------------------------------
# Shared page shell
# ---------------------------------------------------------------------------

def page(title: str, description: str, active: str, body: str, version: str, footer_note: str = "") -> str:
    nav_items = [
        ("index.html", "Home", "home"),
        ("timeline.html", "Releases", "timeline"),
        ("showcase.html", "Web showcase", "showcase"),
        ("comparisons.html", "Comparisons", "comparisons"),
        ("learn.html", "Learn", "learn"),
    ]
    nav_html = "".join(
        '<a href="' + href + '"' + (' class="active"' if key == active else "") + ">" + esc(label) + "</a>"
        for href, label, key in nav_items
    )
    nav_html += f'<a class="nav-github" href="{GITHUB}" rel="noopener">GitHub</a>'
    year = datetime.date.today().year
    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(description)}">
    <meta property="og:type" content="website">
    <meta property="og:url" content="{SITE_URL}">
    <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
    <link rel="stylesheet" href="assets/site.css">
</head>
<body>
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="site-header">
        <div class="wrap header-inner">
            <a class="brand" href="index.html" aria-label="Bibo home">
                <img src="assets/logo.svg" alt="">
                <span>Bibo<em>.</em></span>
            </a>
            <nav class="site-nav" aria-label="Main navigation">{nav_html}</nav>
        </div>
    </header>
    <main id="main">
{body}
    </main>
    <footer class="site-footer">
        <div class="wrap footer-grid">
            <div>
                <a class="brand" href="index.html" style="font-size:1.1rem"><img src="assets/logo.svg" alt="" style="width:1.6rem;height:1.6rem">Bibo<em>.</em></a>
                <p style="margin:.5rem 0 0;max-width:26rem">A small, beginner-friendly language written from scratch in Python. Small enough to read, real enough to build things.</p>
                <p style="margin:.4rem 0 0">v{esc(version)} · {year}{(" · " + esc(footer_note)) if footer_note else ""}</p>
            </div>
            <div class="footer-links">
                <a href="{GITHUB}" rel="noopener">GitHub</a>
                <a href="{RELEASES}" rel="noopener">Releases</a>
                <a href="showcase.html">Web showcase</a>
                <a href="comparisons.html">Comparisons</a>
                <a href="{GITHUB}/blob/main/docs/web.md" rel="noopener">Web guide</a>
                <a href="{GITHUB}/blob/main/CHANGELOG.md" rel="noopener">Changelog</a>
            </div>
        </div>
    </footer>
    <script src="assets/site.js"></script>
</body>
</html>
"""


def code_window(title: str, code: str, output: str = "") -> str:
    output_html = f'<div class="output">{output}</div>' if output else ""
    return (
        '<div class="window code-window">'
        '<div class="window-bar"><span class="window-dot red"></span><span class="window-dot yellow"></span>'
        f'<span class="window-dot green"></span><span class="window-title">{esc(title)}</span></div>'
        f"<pre><code>{code}</code></pre>{output_html}</div>"
    )


def code_browser(entry: dict, sources_html: list[tuple[str, str, str, str]]) -> str:
    """sources_html is a list of (label, raw_relative_path, repo_path, escaped_code)."""
    tabs = "".join(
        f'<button class="code-tab{" active" if index == 0 else ""}" data-tab="code-{esc(entry["slug"])}-{index}" type="button">{esc(label)}</button>'
        for index, (label, _raw, _repo, _code) in enumerate(sources_html)
    )
    panes = "".join(
        f'<section class="code-pane{" active" if index == 0 else ""}" id="code-{esc(entry["slug"])}-{index}">'
        f'<div class="code-head"><span>{esc(label)}</span>'
        f'<span><a href="{GITHUB}/blob/main/{esc(repo)}" style="color:#7dd3fc;margin-right:.7rem" rel="noopener">GitHub</a>'
        f'<a href="{esc(raw)}" style="color:#7dd3fc;margin-right:.7rem">Raw file</a>'
        f'<button class="copy-button" data-copy type="button">Copy</button></span></div>'
        f"<pre><code>{code}</code></pre></section>"
        for index, (label, raw, repo, code) in enumerate(sources_html)
    )
    return f'<div class="code-browser" data-code-browser><div class="code-tabs">{tabs}</div><div class="code-panes">{panes}</div></div>'


def snippet(title: str, code: str) -> str:
    return (
        '<div class="snippet">'
        f'<div class="snippet-head"><span>{esc(title)}</span>'
        '<button class="copy-button" data-copy type="button">Copy</button></div>'
        f"<pre><code>{esc(code)}</code></pre></div>"
    )


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def build_index(version: str, stats: dict, releases: list[dict], speed: list[dict], ease: dict) -> str:
    latest_release = next((release for release in releases if re.match(r"^\d", release["version"])), None)
    best_speedup = max((row["speedup"] for row in speed), default=1.0)
    fib = next((row for row in speed if row["label"] == "fib(25)"), None)
    startup = next((row for row in speed if row["label"] == "startup"), None)
    tests = test_count(releases)

    showcases_html = ""
    for index, entry in enumerate(SHOWCASE):
        current = entry["version"].lstrip("v") == version
        preview = (
            f'<div class="browser {entry["iframe_class"]}">'
            '<div class="browser-bar"><span class="window-dot red"></span><span class="window-dot yellow"></span>'
            f'<span class="window-dot green"></span><span class="browser-url">axdeshwid.github.io/bibo/{esc(entry["preview_label"])}</span></div>'
            f'<iframe src="{esc(entry["preview"])}" title="{esc(entry["title"])} preview" loading="lazy"></iframe>'
            "</div>"
        )
        tags = "".join(f'<span class="tag">{esc(tag)}</span>' for tag in entry["tags"][:8])
        showcases_html += (
            f'<article class="showcase-card">{preview}'
            f'<div class="showcase-body"><span class="version{" current" if current else ""}">{esc(entry["version"])}{" · current" if current else ""}</span>'
            f'<h3>{esc(entry["title"])}</h3><p>{esc(entry["summary"])}</p>'
            f'<div class="tag-list">{tags}</div>'
            f'<div class="button-row"><a class="button small" href="{esc(entry["preview"])}">Open live preview</a>'
            f'<a class="button small secondary" href="showcase.html#{esc(entry["slug"])}">Code and details</a></div></div></article>'
        )

    quick_rows = ""
    for row in speed:
        if row["label"] not in ("fib(25)", "loop 200000", "closures 100000", "startup"):
            continue
        quick_rows += (
            f'<tr><td>{esc(row["display"])}</td>'
            f'<td class="num">{row["v06"]:.3f} s</td>'
            f'<td class="num"><strong>{row["v09"]:.3f} s</strong></td>'
            f'<td class="num">{row["cpython"]:.3f} s</td>'
            f'<td class="num"><strong>{row["speedup"]:.1f}x</strong></td>'
            f'<td class="num">{row["ratio"]:.1f}x slower</td></tr>'
        )

    latest_html = latest_release["html"] if latest_release else ""
    if latest_release and len(latest_html) > 5200:
        latest_html = latest_html[:5200].rsplit("</li>", 1)[0] + "</li></ul>"
    testing_note = ""
    if latest_release:
        match = re.search(
            r"(?:suite now has|suite has|has)\s+(\d+)\s+tests",
            " ".join(latest_release["lines"]),
        )
        shipped_tests = match.group(1) if match else ""
        if shipped_tests and shipped_tests != tests:
            testing_note = (
                f'<p class="muted" style="margin:.45rem 0 0;font-size:.9rem">The v{esc(latest_release["version"])} notes below mention {esc(shipped_tests)} tests, the count when that version shipped. '
                f"The current main branch has {esc(tests)} tests, including the website and self-check tests added afterwards.</p>"
            )
    hero_code = """<span class="kw">fn</span> <span class="fn">hello</span>(req) {
    name = web.<span class="fn">input</span>(req, <span class="str">"name"</span>, <span class="str">"world"</span>)
    body = web.<span class="fn">render</span>(<span class="str">"&lt;h1&gt;Hello, {{ name }}!&lt;/h1&gt;"</span>, {<span class="str">"name"</span>: name})
    <span class="kw">return</span> web.<span class="fn">html</span>(web.<span class="fn">page</span>(<span class="str">"Home"</span>, body))
}

app = web.<span class="fn">app</span>({
    <span class="str">"GET /"</span>: hello,
    <span class="str">"GET /api/hello"</span>: hello
})
web.<span class="fn">serve</span>(app, <span class="num">8080</span>)"""
    hero_output = "<strong>$ python -m bibo app.bibo</strong>\nBibo web server: http://127.0.0.1:8080"

    body = f"""
<section class="hero">
    <div class="wrap hero-grid">
        <div>
            <div class="pill-row">
                <span class="pill accent">v{esc(version)}</span>
                <span class="pill">Python 3.10+</span>
                <span class="pill amber">No dependencies</span>
            </div>
            <p class="eyebrow">A programming language built in public</p>
            <h1>A small language you can <span>read from top to bottom.</span></h1>
            <p class="lead">Bibo is written from scratch in Python: a lexer, parser, bytecode VM, fast Python backend, templates, SQLite and a web toolkit in about {stats["py_lines"]:,} lines. Small enough to study, real enough to build a website.</p>
            <div class="button-row">
                <a class="button" href="showcase.html">Explore the web showcase</a>
                <a class="button secondary" href="{RELEASES}/latest" rel="noopener">Download v{esc(version)}</a>
                <a class="button secondary" href="comparisons.html">Speed &amp; ease comparisons</a>
            </div>
        </div>
        <div>
            {code_window("app.bibo", hero_code, hero_output)}
        </div>
    </div>
</section>

<section class="wrap" aria-label="Project numbers">
    <div class="stats">
        <div class="stat"><strong>{stats["py_lines"]:,}</strong><span>lines of Python</span></div>
        <div class="stat"><strong>{stats["py_files"]}</strong><span>core Python files</span></div>
        <div class="stat"><strong>{stats["lib_lines"]:,}</strong><span>lines of Bibo stdlib</span></div>
        <div class="stat"><strong>{esc(tests)}</strong><span>automated tests</span></div>
        <div class="stat"><strong>0</strong><span>dependencies</span></div>
    </div>
</section>

<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Why Bibo</p>
            <h2>Built to be understood, not hidden behind magic.</h2>
            <p>Bibo is for learning, small scripts and complete little websites. Every layer is plain Python and plain Bibo you can open and read.</p>
        </div>
        <div class="feature-grid">
            <div class="card"><span class="icon">01</span><h3>Readable by design</h3><p>The whole implementation is {stats["py_files"]} small Python files and {stats["lib_files"]} Bibo standard library modules. No parser generators, no hidden packages.</p></div>
            <div class="card"><span class="icon">02</span><h3>Friendly errors</h3><p>Errors show the file, line, column, source line and a caret. Typos get hints like <code>Did you mean 'total'?</code> and uncaught errors show call sites.</p></div>
            <div class="card"><span class="icon">03</span><h3>Two engines, one language</h3><p>A reference stack VM with <code>--vm</code> and a fast Python backend by default. <code>--emit-python</code> shows exactly what the fast backend generates.</p></div>
            <div class="card"><span class="icon">04</span><h3>Complete web toolkit</h3><p>Route maps, URL parameters, static files, templates with inheritance, sessions, flash messages, middleware, uploads and custom error pages.</p></div>
            <div class="card"><span class="icon">05</span><h3>SQLite included</h3><p>The <code>sqlite</code> standard library module wraps Python's built-in sqlite3, so small websites can keep real data without installing anything.</p></div>
            <div class="card"><span class="icon">06</span><h3>Built for learning</h3><p>Braces instead of indentation rules, braces-friendly syntax, type-lenient operators and a REPL that continues lines naturally.</p></div>
        </div>
    </div>
</section>

<section class="section" id="website-evolution">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Website evolution</p>
            <h2>From one small route map to a complete notes website.</h2>
            <p>Every web release is kept here with a browser preview and the real source code. The previews are static demos; the real apps run on Bibo and SQLite.</p>
        </div>
        <div class="showcase-grid">{showcases_html}</div>
        <div class="button-row mt-2"><a class="button secondary" href="showcase.html">Read all web showcase code</a><a class="button secondary" href="timeline.html">See the release timeline</a></div>
    </div>
</section>

<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Speed &amp; ease</p>
            <h2>Honest numbers, visible improvements.</h2>
            <p>Benchmarks run in fresh processes with startup included. Bibo is not faster than CPython, but the fast backend is {best_speedup:.1f}x faster than v0.6.0 on the best benchmark and within 1.7 to 4.2x of CPython across the suite.</p>
        </div>
        <div class="compare-grid">
            <div class="compare-card">
                <h3>Speed</h3>
                <p class="big-number">{best_speedup:.1f}x <small>faster than v0.6.0 on fib(25)</small></p>
                <p>Fast backend: fib(25) {fib["v09"]:.3f} s vs CPython {fib["cpython"]:.3f} s. Startup: {startup["v09"]:.3f} s vs {startup["cpython"]:.3f} s. <a href="comparisons.html">Full table</a></p>
            </div>
            <div class="compare-card">
                <h3>Ease</h3>
                <p class="big-number">{ease["bibo_total"]} <small>vs {ease["python_total"]} lines for the same small web app</small></p>
                <p>Bibo uses {ease["bibo_code"]} code lines against {ease["python_code"]} for Python's standard library version. Templates escape values by default and one <code>web.input</code> call reads params, query, form and JSON. <a href="comparisons.html">Full comparison</a></p>
            </div>
        </div>
        <div class="table-wrap mt-2">
            <table>
                <thead><tr><th>Benchmark</th><th class="num">v0.6.0 VM</th><th class="num">v0.9.0 fast</th><th class="num">CPython 3.11</th><th class="num">Faster than v0.6</th><th class="num">vs CPython</th></tr></thead>
                <tbody>{quick_rows}</tbody>
            </table>
        </div>
        <p class="muted mt-1" style="font-size:.86rem">Best wall-clock times, Windows, Python 3.11.6, process startup included. Raw medians and MAD are in benchmarks/results/ in the repository.</p>
    </div>
</section>

<section class="section" id="latest-release">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Latest release</p>
            <h2>Bibo v{esc(version)}</h2>
            <p>{esc(latest_release["date"]) if latest_release and latest_release["date"] else ""} · everything from the language to the web toolkit is in one release.</p>
            {testing_note}
        </div>
        <div class="release" open style="box-shadow:var(--shadow)">
            <details open>
                <summary><span class="ver">v{esc(version)}</span><span class="date">{esc(latest_release["date"]) if latest_release and latest_release["date"] else ""}</span></summary>
                <div class="release-body">{latest_html}</div>
            </details>
        </div>
        <div class="button-row mt-2">
            <a class="button" href="{LATEST_DOWNLOAD}/BiboSetup.exe" rel="noopener">Download BiboSetup.exe</a>
            <a class="button secondary" href="{LATEST_DOWNLOAD}/bibo-0.3.0.vsix" rel="noopener">VS Code extension</a>
            <a class="button secondary" href="{RELEASES}/latest" rel="noopener">Release page</a>
            <a class="button secondary" href="timeline.html">All releases</a>
        </div>
    </div>
</section>
"""
    return page(
        "Bibo - a small language you can read from top to bottom",
        "Bibo is a beginner-friendly programming language written from scratch in Python, with a fast backend, templates, SQLite and a complete web toolkit.",
        "home", body, version,
    )


def build_timeline(version: str, releases: list[dict]) -> str:
    entries = ""
    for index, release in enumerate(releases):
        ver = release["version"]
        is_unreleased = ver == "Unreleased"
        tag = "" if is_unreleased else f"v{ver}"
        date = release["date"]
        link = ""
        if not is_unreleased:
            link = f'<a class="button small secondary" href="{GITHUB}/releases/tag/{esc(tag)}" rel="noopener">Release page</a>'
        latest_badge = ' <span class="pill accent" style="margin-left:.35rem">latest</span>' if index == 0 and not is_unreleased else ""
        if releases and index == 1 and releases[0]["version"] == "Unreleased":
            latest_badge = ' <span class="pill accent" style="margin-left:.35rem">latest release</span>'
        link_block = ('<div class="button-row mt-1">' + link + "</div>") if link else ""
        entries += (
            f'<details class="release{" unreleased" if is_unreleased else ""}"{" open" if index == 0 else ""}>'
            f'<summary><span class="ver">{esc(tag or "Unreleased")}</span><span class="date">{esc(date)}</span>{latest_badge}</summary>'
            f'<div class="release-body">{release["html"]}{link_block}</div></details>'
        )
    body = f"""
<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Release history</p>
            <h2>Every version, generated from CHANGELOG.md.</h2>
            <p>Bibo grows one release at a time. This timeline is read straight from the repository changelog, so the website always follows the code.</p>
        </div>
        <div class="timeline">{entries}</div>
    </div>
</section>
"""
    return page("Releases - Bibo", "The full release history of Bibo, from v0.1.0 to the latest web toolkit.", "timeline", body, version)


def build_showcase(version: str, releases: list[dict]) -> str:
    sections = ""
    for entry in SHOWCASE:
        current = entry["version"].lstrip("v") == version
        tags = "".join(f'<span class="tag">{esc(tag)}</span>' for tag in entry["tags"])
        highlights = "".join(f"<li>{esc(item)}</li>" for item in entry["highlights"])
        sources_html = []
        for code_name, relative in entry["sources"]:
            source_path = ROOT / relative
            if not source_path.is_file():
                continue
            raw_relative = f"code/{entry['code_version']}/{code_name}"
            sources_html.append((code_name, raw_relative, relative, esc(read_text(source_path))))
        browser = code_browser(entry, sources_html) if sources_html else ""
        preview_url = entry["preview"]
        sections += f"""
<section class="section" id="{esc(entry["slug"])}">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">{esc(entry["version"])} · {esc(entry["date"])}{" · current" if current else ""}</p>
            <h2>{esc(entry["title"])}</h2>
            <p>{esc(entry["summary"])}</p>
        </div>
        <div class="showcase-grid">
            <div class="showcase-card">
                <div class="browser {entry["iframe_class"]}">
                    <div class="browser-bar"><span class="window-dot red"></span><span class="window-dot yellow"></span><span class="window-dot green"></span><span class="browser-url">axdeshwid.github.io/bibo/{esc(entry["preview_label"])}</span></div>
                    <iframe src="{esc(preview_url)}" title="{esc(entry["title"])} live preview" loading="lazy"></iframe>
                </div>
                <div class="showcase-body">
                    <span class="version{" current" if current else ""}">{esc(entry["version"])}{" · current" if current else ""}</span>
                    <h3>Live browser preview</h3>
                    <p>{esc(entry["tagline"])}</p>
                    <div class="button-row"><a class="button small" href="{esc(preview_url)}">Open full preview</a></div>
                </div>
            </div>
            <div class="card">
                <h3>What this release added</h3>
                <ul style="margin:.6rem 0 0;padding-left:1.15rem;color:var(--muted)">{highlights}</ul>
                <div class="tag-list" style="margin-top:1rem">{tags}</div>
                <p style="font-size:.88rem;margin-top:.5rem">The browser previews are static demos. The real code below runs with Bibo, the built-in web server and SQLite.</p>
            </div>
        </div>
        <div class="mt-3">
            <h3 style="letter-spacing:-.03em;margin-bottom:.7rem">Source code from {esc(entry["version"])}</h3>
            {browser}
        </div>
    </div>
</section>
"""
    body = f"""
<section class="section" style="padding-bottom:0">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Web showcase</p>
            <h2>See every website innovation and its code.</h2>
            <p>The previous simple website from v0.8.0 and the complete Bibo Notes site from v0.9.0 are both here, with live browser previews and the actual source files. Future web releases will be added to this page.</p>
        </div>
        <div class="callout"><div><strong>How to run the real sites</strong><p>From the Bibo folder: <code>python -m bibo examples/web/hello_site.bibo 8080</code> for the v0.8 example, or <code>python -m bibo examples/web/notes_site.bibo 8080</code> for the v0.9 notes site. Then open <code>http://127.0.0.1:8080/</code>.</p></div></div>
    </div>
</section>
{sections}
<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Under the hood</p>
            <h2>Small pieces, easy to follow.</h2>
        </div>
        <div class="feature-grid">
            <div class="card"><span class="icon">W</span><h3>bibo/lib/web.bibo</h3><p>Routes, static registration, input helper, sessions wiring, flash, middleware, responses, dispatch and error handling, written in Bibo.</p></div>
            <div class="card"><span class="icon">P</span><h3>bibo/websupport.py</h3><p>HTTP parsing, multipart uploads, cookies, signed session files, static file reading, the local server and the HTTP client.</p></div>
            <div class="card"><span class="icon">T</span><h3>bibo/webtemplate.py</h3><p>A safe template parser and evaluator: inheritance, loops, conditions, filters and HTML escaping by default, with no arbitrary Python calls.</p></div>
            <div class="card"><span class="icon">S</span><h3>bibo/sqlitemodule.py</h3><p>SQLite helpers behind the sqlite module: connections, parameterized queries, row maps and readable SQL errors.</p></div>
        </div>
        <div class="callout mt-3"><div><strong>Future website releases</strong><p>This page is generated from the repository by <code>tools/build_website.py</code>. Adding a new entry to its <code>SHOWCASE</code> list adds a new preview, feature card and code browser tab automatically.</p></div></div>
    </div>
</section>
"""
    return page("Web showcase - Bibo", "Browser previews and source code for every Bibo website release, from the first web module to the complete notes site.", "showcase", body, version)


def build_comparisons(version: str, speed: list[dict], ease: dict) -> str:
    max_value = max((row["v09"] for row in speed), default=1.0)
    speed_rows = ""
    for row in speed:
        width = max(3.0, row["v09"] / max_value * 55)
        speed_rows += (
            f'<tr><td>{esc(row["display"])}</td>'
            f'<td class="num">{row["v06"]:.3f} s</td>'
            f'<td class="num">{row["vm"]:.3f} s</td>'
            f'<td class="num" style="white-space:nowrap"><span class="bar" style="width:{width:.1f}%"></span><strong>{row["v09"]:.3f} s</strong></td>'
            f'<td class="num">{row["cpython"]:.3f} s</td>'
            f'<td class="num"><strong>{row["speedup"]:.1f}x</strong></td>'
            f'<td class="num">{row["ratio"]:.1f}x slower</td></tr>'
        )
    best_speedup = max((row["speedup"] for row in speed), default=1.0)
    best_ratio = min((row["ratio"] for row in speed), default=1.0)
    worst_ratio = max((row["ratio"] for row in speed), default=1.0)
    body = f"""
<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Bibo vs Python</p>
            <h2>Speed and ease, side by side.</h2>
            <p>Honest measurements and the same small web app in both languages. Bibo is not trying to replace Python; it is a small, readable language for learning and small projects.</p>
        </div>
        <div class="compare-grid">
            <div class="compare-card"><h3>Speed improvement</h3><p class="big-number">{best_speedup:.1f}x <small>faster than v0.6.0 on fib(25)</small></p><p>The v0.7.0 fast backend compiles Bibo to Python source, with guarded integer fast paths and direct Bibo function calls. The reference VM also got faster.</p></div>
            <div class="compare-card"><h3>Gap to CPython</h3><p class="big-number">{best_ratio:.1f}&ndash;{worst_ratio:.1f}x <small>slower than CPython 3.11</small></p><p>CPython is still faster and has a huge ecosystem. Bibo's fast backend is about 2 to 4 times slower on these programs, instead of 9 to 20 times slower in v0.6.0.</p></div>
        </div>
        <h3 class="mt-3" style="font-size:1.35rem;letter-spacing:-.03em">Speed comparison</h3>
        <p class="muted" style="margin-top:.2rem">Best wall-clock time in fresh processes, Windows with Python 3.11.6, process startup included. The engine is unchanged since v0.7.0.</p>
        <div class="table-wrap mt-1">
            <table>
                <thead><tr><th>Benchmark</th><th class="num">v0.6.0 VM</th><th class="num">v0.9.0 VM</th><th class="num">v0.9.0 fast backend</th><th class="num">CPython 3.11</th><th class="num">Faster than v0.6</th><th class="num">Fast vs CPython</th></tr></thead>
                <tbody>{speed_rows}</tbody>
            </table>
        </div>
        <p class="muted mt-1" style="font-size:.86rem">Medians: {", ".join(f"{row['label']} {row['median']:.3f}s (MAD {row['mad']:.3f}s)" for row in speed[:3])}. Full JSON results live in benchmarks/results/ in the repository.</p>
    </div>
</section>

<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Ease comparison</p>
            <h2>The same small web app in Bibo and Python.</h2>
            <p>HTML page, JSON greeting and JSON echo. Python's version uses only the standard library; a framework like Flask can be shorter, but needs an installed dependency.</p>
        </div>
        <div class="table-wrap">
            <table>
                <thead><tr><th>What</th><th>Bibo</th><th>Python standard library</th></tr></thead>
                <tbody>
                    <tr><td>Route table</td><td>One map: <code>"GET /api/greet": greet</code></td><td><code>BaseHTTPRequestHandler</code> subclass with <code>do_GET</code> / <code>do_POST</code></td></tr>
                    <tr><td>Query, form and JSON input</td><td><code>web.input(req, "name", "guest")</code></td><td><code>parse_qs</code>, form parsing and <code>json.loads</code> separately</td></tr>
                    <tr><td>Safe HTML values</td><td><code>web.render("&lt;h1&gt;{{{{ name }}}}&lt;/h1&gt;", values)</code> escapes by default</td><td><code>html.escape(name)</code> for every value</td></tr>
                    <tr><td>JSON response</td><td><code>return web.json({{"ok": true}})</code></td><td><code>json.dumps(...)</code>, headers and length yourself</td></tr>
                    <tr><td>Local server</td><td><code>web.serve(app, 8080)</code></td><td><code>HTTPServer</code>, handler class, <code>serve_forever()</code></td></tr>
                    <tr><td>Dependencies</td><td>None; <code>web</code> is built in</td><td>Standard library only in the compared file; Flask/FastAPI need pip</td></tr>
                    <tr><td>Code size of the example</td><td><strong>{ease["bibo_total"]} lines ({ease["bibo_code"]} code lines)</strong></td><td><strong>{ease["python_total"]} lines ({ease["python_code"]} code lines)</strong></td></tr>
                </tbody>
            </table>
        </div>
        <div class="button-row mt-2">
            <a class="button small" href="{GITHUB}/blob/main/comparisons/bibo/hello_web.bibo" rel="noopener">Bibo app source</a>
            <a class="button small secondary" href="{GITHUB}/blob/main/comparisons/python/hello_web.py" rel="noopener">Python app source</a>
            <a class="button small secondary" href="showcase.html#notes">See the full Bibo Notes site</a>
        </div>
        <div class="callout mt-3"><div><strong>Where Python is still better</strong><p>Libraries and ecosystem, raw speed, classes and large-program tooling, async, type checkers and production web frameworks. Bibo's web server is a single-threaded local development server, not a production server. The comparison pages say this clearly.</p></div></div>
    </div>
</section>
"""
    return page("Comparisons - Bibo", "Bibo vs Python: measured speed benchmarks and ease comparison for the same small web app.", "comparisons", body, version)


def build_learn(version: str) -> str:
    hello = '''print("Hello, Bibo!")

age = 18
print("Age: " + age)          // text joining without str()

items = [1, 2, 3]
user = {"name": "Ada", "age": 36}
print(items, user["name"])'''
    functions = '''fn greet(name, greeting = "Hello") {
    return greeting + ", " + name + "!"
}

fn factorial(n) {
    if n <= 1 { return 1 }
    return n * factorial(n - 1)
}

print(greet("Sam"), factorial(5))'''
    errors = '''try {
    print(10 / 0)
} catch err {
    print("Caught:", err)
}

import text
print(text.upper("bibo"))'''
    web_code = '''import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render_file("home.html", {"name": name})
    return web.html(web.page("Home", body))
}

app = web.app({
    "GET /": home,
    "GET /api/greet": greet
})
web.serve(app, 8080)'''
    template = '''{% extends "base.html" %}
{% block content %}
<h1>{{ title }}</h1>
{% if notes %}
    {% for note in notes %}
    <article>
        <a href="/notes/{{ note.id }}">{{ note.title }}</a>
    </article>
    {% endfor %}
{% else %}
    <p>No notes yet.</p>
{% endif %}
{% endblock %}'''
    database = '''import sqlite

db = sqlite.open("notes.db")
sqlite.execute(db, "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT)")
sqlite.execute(db, "INSERT INTO notes (title) VALUES (?)", ["Hello"])
print(sqlite.query(db, "SELECT id, title FROM notes"))
sqlite.close(db)'''
    body = f"""
<section class="section">
    <div class="wrap">
        <div class="section-head">
            <p class="eyebrow">Learn Bibo</p>
            <h2>A five-minute tour of the language.</h2>
            <p>Everything here runs with <code>python -m bibo file.bibo</code>. The full guides are in <a href="{GITHUB}/blob/main/README.md" rel="noopener">README.md</a>, <a href="{GITHUB}/blob/main/docs/web.md" rel="noopener">docs/web.md</a> and the Turkish guides in docs/tr/.</p>
        </div>
        <div class="snippet-grid">
            {snippet("hello.bibo - values and text joining", hello)}
            {snippet("functions.bibo - functions, defaults and recursion", functions)}
            {snippet("try.bibo - friendly errors and standard library", errors)}
            {snippet("app.bibo - a route map and safe template", web_code)}
            {snippet("home.html - template inheritance, loops and escaped values", template)}
            {snippet("notes.bibo - SQLite with parameterized queries", database)}
        </div>
        <div class="button-row mt-3">
            <a class="button" href="{GITHUB}/tree/main/examples" rel="noopener">Browse all examples</a>
            <a class="button secondary" href="{GITHUB}/blob/main/docs/web.md" rel="noopener">Web guide</a>
            <a class="button secondary" href="showcase.html">Web showcase</a>
        </div>
    </div>
</section>
"""
    return page("Learn Bibo", "A short tour of Bibo: values, functions, errors, web routes, templates and SQLite.", "learn", body, version)


def build_404(version: str) -> str:
    body = """
<section class="section">
    <div class="wrap">
        <div class="empty" style="text-align:center;padding:4rem 1rem">
            <p class="eyebrow">404</p>
            <h1 style="font-size:clamp(2rem,6vw,3.4rem);letter-spacing:-.05em">We could not find that page.</h1>
            <p class="muted" style="max-width:34rem;margin:0 auto 1.2rem">The link may be old, or the page moved. Try the showcase or go back to the home page.</p>
            <div class="button-row" style="justify-content:center">
                <a class="button" href="/bibo/">Home</a>
                <a class="button secondary" href="/bibo/showcase.html">Web showcase</a>
            </div>
        </div>
    </div>
</section>
"""
    # 404 uses absolute /bibo/ links because GitHub Pages can serve it under any path.
    html_text = page("Page not found - Bibo", "Page not found", "", body, version)
    html_text = html_text.replace('href="index.html"', 'href="/bibo/"').replace('src="assets/', 'src="/bibo/assets/').replace('href="assets/', 'href="/bibo/assets/')
    html_text = html_text.replace('href="showcase.html"', 'href="/bibo/showcase.html"')
    return html_text


# ---------------------------------------------------------------------------
# Build and validation
# ---------------------------------------------------------------------------

def copy_asset(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def build(output: Path) -> None:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    version = current_version()
    stats = implementation_stats()
    releases = parse_changelog()
    speed = load_benchmarks()
    ease = ease_line_counts()

    # Static assets and previews.
    copy_asset(WEB_ROOT / "assets" / "site.css", output / "assets" / "site.css")
    copy_asset(WEB_ROOT / "assets" / "site.js", output / "assets" / "site.js")
    copy_asset(WEB_ROOT / "assets" / "logo.svg", output / "assets" / "logo.svg")
    copy_asset(WEB_ROOT / "assets" / "favicon.svg", output / "assets" / "favicon.svg")
    for preview in ("hello-site", "notes"):
        source_dir = WEB_ROOT / "previews" / preview
        target_dir = output / "showcase" / preview
        target_dir.mkdir(parents=True, exist_ok=True)
        for path in sorted(source_dir.rglob("*")):
            if path.is_file():
                copy_asset(path, target_dir / path.relative_to(source_dir))
    copy_asset(ROOT / "examples" / "web" / "notes_static" / "style.css", output / "showcase" / "notes" / "notes.css")

    # Raw source files for every showcase entry.
    for entry in SHOWCASE:
        for code_name, relative in entry["sources"]:
            source_path = ROOT / relative
            if source_path.is_file():
                copy_asset(source_path, output / "code" / entry["code_version"] / code_name)

    pages = {
        "index.html": build_index(version, stats, releases, speed, ease),
        "timeline.html": build_timeline(version, releases),
        "showcase.html": build_showcase(version, releases),
        "comparisons.html": build_comparisons(version, speed, ease),
        "learn.html": build_learn(version),
        "404.html": build_404(version),
    }
    for name, content in pages.items():
        write_text(output / name, content)
    write_text(output / ".nojekyll", "")
    write_text(output / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    today = datetime.date.today().isoformat()
    sitemap_urls = "".join(
        f"<url><loc>{SITE_URL}{name}</loc><lastmod>{today}</lastmod></url>"
        for name in ("", "timeline.html", "showcase.html", "comparisons.html", "learn.html")
    )
    write_text(
        output / "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + sitemap_urls + "</urlset>\n",
    )


LOCAL_LINK = re.compile(r'(?:href|src)="([^"]+)"')


def check_site(output: Path) -> list[str]:
    problems: list[str] = []
    for page_path in sorted(output.rglob("*.html")):
        if page_path.name == "404.html":
            continue
        if "code" in page_path.relative_to(output).parts:
            continue
        content = read_text(page_path)
        for target in LOCAL_LINK.findall(content):
            if target.startswith(("http://", "https://", "mailto:", "#", "javascript:", "data:")):
                continue
            clean = target.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            base = (page_path.parent / clean).resolve()
            candidates = [base, base / "index.html"] if clean.endswith("/") else [base]
            if not any(candidate.exists() for candidate in candidates):
                problems.append(f"{page_path.relative_to(output)} -> missing {target}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the static Bibo website for GitHub Pages.")
    parser.add_argument("--output", default="_site", help="output folder (default: _site)")
    parser.add_argument("--no-check", action="store_true", help="skip the local link check")
    args = parser.parse_args(argv)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    build(output)
    files = [path for path in output.rglob("*") if path.is_file()]
    print(f"Website built: {output} ({len(files)} files)")
    if not args.no_check:
        problems = check_site(output)
        if problems:
            print("Broken local links:")
            for problem in problems:
                print("  " + problem)
            return 1
        print("Local link check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
