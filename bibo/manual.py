"""Offline manual browser for Bibo: local server, search and static export.

``bibo docs`` renders the Markdown guides in ``docs/`` (English) and
``docs/tr/`` (Turkish), plus the two READMEs, into a small offline manual. It
can serve the manual on 127.0.0.1 with full-text search, export it as static
HTML, or search from the terminal. Only the Python standard library is used.
"""

from __future__ import annotations

import html
import http.server
import json
import posixpath
import re
import sys
import threading
import urllib.parse
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, TextIO

from .markdown import Heading, render_markdown

GITHUB_BASE = "https://github.com/axdeshwid/bibo"
LANGS = ("en", "tr")
LANG_LABELS = {"en": "English", "tr": "Türkçe"}

_TR_FOLD = str.maketrans(
    {
        "İ": "i",
        "I": "i",
        "ı": "i",
        "Ş": "s",
        "ş": "s",
        "Ğ": "g",
        "ğ": "g",
        "Ç": "c",
        "ç": "c",
        "Ö": "o",
        "ö": "o",
        "Ü": "u",
        "ü": "u",
    }
)

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "site": "Bibo Manual",
        "search_placeholder": "Search the manual",
        "search_button": "Search",
        "search_title": "Search results",
        "results_for": "Results for",
        "no_results": "No results found. Try a shorter or different query.",
        "empty_query": "Type a word or phrase to search the Bibo manual.",
        "all_languages": "All languages",
        "home": "Home",
        "guides": "Guides",
        "on_this_page": "On this page",
        "previous": "Previous",
        "next": "Next",
        "github": "GitHub",
        "footer": "Bibo Manual · offline guide for the Bibo programming language",
        "not_found": "Page not found",
        "not_found_body": "This page does not exist in the Bibo manual.",
        "back_home": "Back to the manual",
        "matches": "matches",
    },
    "tr": {
        "site": "Bibo Kılavuzu",
        "search_placeholder": "Kılavuzda ara",
        "search_button": "Ara",
        "search_title": "Arama sonuçları",
        "results_for": "Arama sonuçları",
        "no_results": "Sonuç bulunamadı. Daha kısa ya da farklı bir kelime dene.",
        "empty_query": "Bibo kılavuzunda aramak için bir kelime ya da cümle yaz.",
        "all_languages": "Tüm diller",
        "home": "Ana Sayfa",
        "guides": "Rehberler",
        "on_this_page": "Bu sayfada",
        "previous": "Önceki",
        "next": "Sonraki",
        "github": "GitHub",
        "footer": "Bibo Kılavuzu · Bibo programlama dili için çevrimdışı rehber",
        "not_found": "Sayfa bulunamadı",
        "not_found_body": "Bu sayfa Bibo kılavuzunda yok.",
        "back_home": "Kılavuza dön",
        "matches": "eşleşme",
    },
}

_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
    '<rect width="32" height="32" rx="7" fill="#0f766e"/>'
    '<path fill="white" d="M10 7h7a5 5 0 0 1 3 9 5 5 0 0 1-3 9h-7zm4 3v4h3a2 2 0 0 0 0-4z'
    'm0 8v4h3a2 2 0 0 0 0-4z"/></svg>'
)
_ICON = f'<link rel="icon" href="data:image/svg+xml,{urllib.parse.quote(_ICON_SVG)}">\n'

_STYLE = """
:root {
  color-scheme: light dark;
  --bg: #ffffff;
  --panel: #ffffff;
  --text: #091120;
  --muted: #495d71;
  --line: #d5e0e9;
  --accent: #006e62;
  --accent-soft: #dcf7ff;
  --code-bg: #eff5fa;
  --pre-bg: #101b2b;
  --pre-text: #e8f6f3;
  --mark: #fde68a;
  --mark-text: #3a2c00;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0d1622;
    --panel: #0d1622;
    --text: #f5f9ff;
    --muted: #b1c3d3;
    --line: #31455a;
    --accent: #5eead4;
    --accent-soft: #122b39;
    --code-bg: #1c2a3b;
    --pre-bg: #09111e;
    --pre-text: #d6f5ef;
    --mark: #a16207;
    --mark-text: #fff8e1;
  }
}
* { box-sizing: border-box; }
html { scroll-padding-top: 6rem; }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 3px; }
body { overflow-wrap: anywhere; }
h1, h2, h3 { letter-spacing: -.035em; }
.topbar .brand { font-size: 1.35rem; letter-spacing: -.04em; font-weight: 800; }
.topbar .brand::before {
  content: "[B]"; background: #006e62; color: white; padding: .4em; font: 700 1rem monospace;
  border-radius: 7px; margin-right: .6em; vertical-align: .1em;
}
.search-form button[type="submit"], .search-box button { background: #006e62; color: white; font-weight: 600; }
.search-box input, .search-form, .top-links, .pager a { min-width: 0; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font: 16px/1.65 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
a { color: var(--accent); text-decoration: none; }
a:hover, .doc p a, .doc li a { text-decoration: underline; text-underline-offset: .18em; }
.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 12px max(4%, (100% - 1320px)/2);
  background: var(--accent-soft);
  border-bottom: 1px solid var(--line);
}
.brand { font-weight: 700; font-size: 18px; letter-spacing: 0.01em; color: var(--text); }
.brand span { color: var(--accent); }
.search-form { display: flex; flex: 1 1 280px; gap: 6px; max-width: 520px; }
.search-form input[type="search"] {
  flex: 1;
  min-width: 0;
  padding: 8px 11px;
  border: 1px solid var(--line);
  border-radius: 7px;
  background: var(--bg);
  color: var(--text);
  font: inherit;
}
.search-form button, .lang-link {
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: 7px;
  background: var(--panel);
  color: var(--text);
  font: inherit;
  cursor: pointer;
}
.search-form button:hover, .lang-link:hover { border-color: var(--accent); text-decoration: none; }
.top-links { display: flex; gap: 8px; align-items: center; margin-left: auto; font-size: 14px; }
.layout { display: flex; max-width: 1320px; margin: 0 auto; align-items: flex-start; }
.sidebar {
  flex: 0 0 276px;
  border-right: 1px solid var(--line);
  position: sticky;
  top: 70px;
  max-height: calc(100vh - 70px);
  overflow-y: auto;
  padding: 20px 16px 28px 22px;
  font-size: 14px;
}
.sidebar h2 { margin: 18px 0 6px; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
.sidebar ul { list-style: none; margin: 0; padding: 0; }
.sidebar li { margin: 1px 0; }
.sidebar a { display: block; padding: 7px 10px; border-radius: 6px; color: var(--text); }
.sidebar a:hover { background: var(--accent-soft); text-decoration: none; }
.sidebar a.active { background: var(--accent-soft); color: var(--accent); font-weight: 600; }
.content { flex: 1 1 auto; min-width: 0; padding: 2.5rem clamp(2rem, 5vw, 5rem) 4rem; }
article.doc {
  background: var(--panel);
  max-width: 84ch;
  margin: auto;
  overflow-wrap: anywhere;
}
article.doc h1 { margin-top: 0; font-size: clamp(2rem,4vw,3rem); line-height: 1.1; }
article.doc h2 { margin-top: 2.1em; padding-bottom: 0.25em; border-bottom: 1px solid var(--line); font-size: 1.65rem; }
article.doc h3 { margin-top: 1.6em; font-size: 1.15rem; }
article.doc h4 { margin-top: 1.4em; font-size: 1.02rem; }
article.doc p, article.doc li { line-height: 1.68; }
article.doc img { max-width: 100%; height: auto; }
article.doc code {
  padding: 0.14em 0.38em;
  border-radius: 5px;
  background: var(--code-bg);
  font: 0.9em/1.45 ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
}
article.doc pre {
  margin: 1em 0;
  padding: 14px 16px;
  border-radius: 9px;
  background: var(--pre-bg);
  color: var(--pre-text);
  overflow-x: auto;
  line-height: 1.5;
  tab-size: 4;
}
article.doc pre code { padding: 0; background: transparent; color: inherit; font-size: 0.88em; }
article.doc table { width: 100%; border-collapse: collapse; margin: 1.1em 0; font-size: 0.94em; display: block; overflow-x: auto; }
article.doc th, article.doc td { padding: 7px 10px; border: 1px solid var(--line); text-align: left; vertical-align: top; }
article.doc th { background: var(--code-bg); font-weight: 600; }
article.doc blockquote {
  margin: 1em 0;
  padding: 0.5em 1em;
  border-left: 4px solid var(--accent);
  background: var(--accent-soft);
  border-radius: 0 8px 8px 0;
}
article.doc blockquote p { margin: 0.35em 0; }
article.doc ul, article.doc ol { padding-left: 1.5em; }
article.doc li > ul, article.doc li > ol { margin: 0.25em 0; }
article.doc hr { border: 0; border-top: 1px solid var(--line); margin: 2em 0; }
article.doc details { margin: 0.9em 0; padding: 8px 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); }
article.doc summary { cursor: pointer; font-weight: 600; }
article.doc input[type="checkbox"] { margin-right: 0.4em; }
.toc { margin: 1.2em 0 1.8em; padding: 16px 20px; border-left: 4px solid var(--accent); background: var(--code-bg); font-size: 0.92em; }
.toc strong { display: block; margin-bottom: 4px; }
.toc ul { margin: 0; padding-left: 1.2em; }
.toc li { margin: 1px 0; }
.pager { display: flex; justify-content: space-between; gap: 16px; margin-top: 22px; font-size: 0.94em; }
.pager a { display: block; padding: 10px 14px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); flex: 1; }
.pager a.next { text-align: right; }
.pager span { display: block; color: var(--muted); font-size: 0.78em; text-transform: uppercase; letter-spacing: 0.05em; }
.results { list-style: none; padding: 0; margin: 1em 0 0; }
.results li { padding: 14px 0; border-bottom: 1px solid var(--line); }
.results li:last-child { border-bottom: 0; }
.results h3 { margin: 0 0 4px; font-size: 1.08rem; }
.results .meta { color: var(--muted); font-size: 0.82em; margin-bottom: 4px; }
.results p { margin: 0; color: var(--text); }
.badge { display: inline-block; padding: 1px 7px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-size: 0.78em; font-weight: 600; }
mark { background: var(--mark); color: var(--mark-text); padding: 0 2px; border-radius: 3px; }
.search-box { display: flex; gap: 8px; flex-wrap: wrap; margin: 1em 0 0.4em; }
.search-box input[type="search"] { flex: 1 1 260px; padding: 10px 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--bg); color: var(--text); font: inherit; }
.search-box button, .search-box select { padding: 10px 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); color: var(--text); font: inherit; }
.muted { color: var(--muted); }
footer.site-footer { padding: 18px 22px 30px; text-align: center; color: var(--muted); font-size: 13px; }
@media (max-width: 860px) {
  html { scroll-padding-top: 1rem; }
  .layout { display: block; }
  .topbar { position: static; gap: .6rem; padding: .8rem 5%; }
  .topbar .search-form { order: 3; max-width: none; flex-basis: 100%; }
  .topbar .top-links { flex-wrap: wrap; margin-left: auto; gap: .7rem; }
  .topbar .lang-link { background: none; border: 0; padding: .25rem 0; }
  .sidebar { border: 0; border-bottom: 1px solid var(--line); }
  .sidebar summary { font-size: 1rem; font-weight: 700; cursor: pointer; padding: .75em 0; }
  .sidebar details[open] { padding-bottom: 1rem; }
  .sidebar { position: static; max-height: none; padding: 0 5%; }
  .sidebar ul { display: grid; gap: 2px; }
  .sidebar a { padding: 4px 8px; }
  .content { padding: 1.6rem 5% 3rem; }
  .top-links { margin-left: 0; }
}
@media (min-width: 861px) {
  .sidebar summary { font-size: .9rem; font-weight: 700; padding-bottom: .6rem; cursor: pointer; }
}
@media (max-width: 440px) {
  .topbar .top-links { margin-left: 0; }
  .pager { flex-direction: column; }
}
"""

_STATIC_SEARCH_JS = """
(function () {
  var index = window.BIBO_SEARCH_INDEX || [];
  var params = new URLSearchParams(window.location.search);
  var input = document.getElementById("search-q");
  var langSelect = document.getElementById("search-lang");
  var results = document.getElementById("search-results");
  var status = document.getElementById("search-status");
  function fold(text) {
    return text.replace(/[İIıŞşĞğÇçÖöÜü]/g, function (ch) {
      return ({ "İ": "i", "I": "i", "ı": "i", "Ş": "s", "ş": "s", "Ğ": "g", "ğ": "g",
        "Ç": "c", "ç": "c", "Ö": "o", "ö": "o", "Ü": "u", "ü": "u" })[ch];
    }).toLowerCase();
  }
  function escapeHtml(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function terms(query) {
    return fold(query).split(/\\s+/).filter(function (t) { return t.length > 0; });
  }
  function highlight(text, words) {
    if (!words.length) return escapeHtml(text);
    var folded = fold(text);
    var ranges = [];
    words.forEach(function (word) {
      var start = 0;
      while (word && (start = folded.indexOf(word, start)) !== -1) {
        ranges.push([start, start + word.length]);
        start += word.length;
      }
    });
    ranges.sort(function (a, b) { return a[0] - b[0]; });
    var out = "", cursor = 0;
    ranges.forEach(function (range) {
      if (range[0] < cursor) { cursor = Math.max(cursor, range[1]); return; }
      out += escapeHtml(text.slice(cursor, range[0])) + "<mark>" + escapeHtml(text.slice(range[0], range[1])) + "</mark>";
      cursor = range[1];
    });
    return out + escapeHtml(text.slice(cursor));
  }
  function snippet(text, words) {
    var folded = fold(text), position = -1;
    words.forEach(function (word) {
      var found = folded.indexOf(word);
      if (found !== -1 && (position === -1 || found < position)) position = found;
    });
    if (position === -1) position = 0;
    var start = Math.max(0, position - 70), end = Math.min(text.length, position + 150);
    return (start > 0 ? "… " : "") + highlight(text.slice(start, end), words) + (end < text.length ? " …" : "");
  }
  function run() {
    var query = input ? input.value.trim() : "";
    var lang = langSelect ? langSelect.value : "all";
    var words = terms(query);
    results.innerHTML = "";
    if (!words.length) { status.textContent = results.dataset.empty || ""; return; }
    var hits = [];
    index.forEach(function (doc) {
      if (lang !== "all" && doc.lang !== lang) return;
      var haystack = fold(doc.title + " " + doc.headings.join(" ") + " " + doc.text);
      if (!words.every(function (word) { return haystack.indexOf(word) !== -1; })) return;
      var titleFold = fold(doc.title);
      var score = 0;
      words.forEach(function (word) {
        if (titleFold.indexOf(word) !== -1) score += 10;
        score += (haystack.split(word).length - 1) * 2;
      });
      hits.push({ doc: doc, score: score });
    });
    hits.sort(function (a, b) { return b.score - a.score || a.doc.title.localeCompare(b.doc.title); });
    if (!hits.length) { status.textContent = results.dataset.none || ""; return; }
    status.textContent = hits.length + " " + (results.dataset.matches || "matches") + ": " + query;
    hits.forEach(function (hit) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.href = hit.doc.url;
      var heading = document.createElement("h3");
      heading.textContent = hit.doc.title;
      link.appendChild(heading);
      item.appendChild(link);
      var meta = document.createElement("div");
      meta.className = "meta";
      meta.innerHTML = '<span class="badge">' + escapeHtml(hit.doc.lang.toUpperCase()) + "</span> " + escapeHtml(hit.doc.path);
      item.appendChild(meta);
      var paragraph = document.createElement("p");
      paragraph.innerHTML = snippet(hit.doc.text, words);
      item.appendChild(paragraph);
      results.appendChild(item);
    });
  }
  if (input) {
    input.value = params.get("q") || "";
    input.addEventListener("input", run);
  }
  if (langSelect) {
    langSelect.value = params.get("lang") || "all";
    langSelect.addEventListener("change", run);
  }
  run();
})();
"""


def _fold(text: str) -> str:
    """Lowercase for search while keeping a 1:1 character mapping (Turkish aware)."""
    return text.translate(_TR_FOLD).lower()


@dataclass
class DocPage:
    """One manual page."""

    lang: str
    slug: str
    title: str
    source: Path
    rel_path: str
    text: str
    plain: str
    headings: list[Heading] = field(default_factory=list)


@dataclass
class SearchHit:
    """One search result."""

    page: DocPage
    score: int
    snippet_html: str


class DocCatalog:
    """All manual pages, loaded from a docs folder."""

    def __init__(self, docs_dir: Path) -> None:
        self.docs_dir = docs_dir.resolve()
        self.repo_root = self.docs_dir.parent
        self.pages: dict[str, dict[str, DocPage]] = {"en": {}, "tr": {}}
        self.order: dict[str, list[str]] = {"en": [], "tr": []}
        self._load()
        if not self.pages["en"] and not self.pages["tr"]:
            raise FileNotFoundError(f"No Markdown guides found in {self.docs_dir}")

    def _add(self, lang: str, slug: str, path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        rendered = render_markdown(text)
        title = rendered.title or ("Home" if slug == "index" else slug.replace("-", " ").title())
        rel = path.resolve().relative_to(self.repo_root).as_posix()
        page = DocPage(
            lang=lang,
            slug=slug,
            title=title,
            source=path,
            rel_path=rel,
            text=text,
            plain=rendered.plain_text,
            headings=rendered.headings,
        )
        self.pages[lang][slug] = page

    def _load(self) -> None:
        readme = self.repo_root / "README.md"
        if readme.is_file():
            self._add("en", "index", readme)
        for path in sorted(self.docs_dir.glob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            self._add("en", path.stem, path)
        readme_tr = self.repo_root / "README.tr.md"
        if readme_tr.is_file():
            self._add("tr", "index", readme_tr)
        tr_dir = self.docs_dir / "tr"
        if tr_dir.is_dir():
            for path in sorted(tr_dir.glob("*.md")):
                self._add("tr", path.stem, path)
        for lang in LANGS:
            slugs = list(self.pages[lang].keys())
            home = [slug for slug in slugs if slug == "index"]
            rest = sorted((slug for slug in slugs if slug != "index"), key=lambda s: self.pages[lang][s].title.casefold())
            self.order[lang] = home + rest

    def get(self, lang: str, slug: str) -> Optional[DocPage]:
        return self.pages.get(lang, {}).get(slug)

    def page_url(
        self,
        lang: str,
        slug: str,
        mode: str = "server",
        current_lang: Optional[str] = None,
        current_slug: Optional[str] = None,
    ) -> str:
        if mode == "server":
            return f"/{lang}/" if slug == "index" else f"/{lang}/{slug}"
        if current_lang is None:
            target = f"{lang}/" + ("index.html" if slug == "index" else f"{slug}.html")
            return target
        prefix = "" if current_lang == lang else f"../{lang}/"
        filename = "index.html" if slug == "index" else f"{slug}.html"
        if prefix:
            return prefix + filename
        if current_slug == "index":
            return filename
        return filename

    def resolve_url(self, url: str, page: DocPage, mode: str) -> str:
        if not url:
            return url
        if url.startswith("#") or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url) or url.startswith("//"):
            return url
        path, _, anchor = url.partition("#")
        if not path:
            return url
        if path.startswith("/"):
            return url
        base = posixpath.dirname(page.rel_path)
        target = posixpath.normpath(posixpath.join(base, path))
        if target.startswith(".."):
            return url
        trailing = path.endswith("/")
        for lang in LANGS:
            for slug, candidate in self.pages[lang].items():
                if candidate.rel_path == target:
                    link = self.page_url(lang, slug, mode=mode, current_lang=page.lang, current_slug=page.slug)
                    return link + (f"#{anchor}" if anchor else "")
        suffix = "tree" if trailing or "." not in posixpath.basename(target) else "blob"
        github = f"{GITHUB_BASE}/{suffix}/main/{urllib.parse.quote(target)}"
        if trailing and not github.endswith("/"):
            github += "/"
        return github + (f"#{anchor}" if anchor else "")

    def render_page(self, page: DocPage, mode: str) -> tuple[str, list[Heading]]:
        resolved = self._resolve(page, mode)
        rendered = render_markdown(page.text, link_resolver=resolved)
        return rendered.html, rendered.headings

    def _resolve(self, page: DocPage, mode: str):
        return lambda url: self.resolve_url(url, page, mode)

    def search(self, query: str, lang: Optional[str] = None) -> list[SearchHit]:
        terms = [word for word in _fold(query).split() if word]
        if not terms:
            return []
        hits: list[SearchHit] = []
        langs = [lang] if lang in LANGS else list(LANGS)
        for current in langs:
            for slug in self.order[current]:
                page = self.pages[current][slug]
                title_fold = _fold(page.title)
                headings_fold = _fold(" ".join(heading.text for heading in page.headings))
                body_fold = _fold(page.plain)
                haystack = title_fold + " " + headings_fold + " " + body_fold
                if not all(term in haystack for term in terms):
                    continue
                score = 0
                for term in terms:
                    score += title_fold.count(term) * 12
                    score += headings_fold.count(term) * 5
                    score += body_fold.count(term) * 2
                hits.append(SearchHit(page=page, score=score, snippet_html=_make_snippet(page.plain, terms)))
        hits.sort(key=lambda hit: (-hit.score, hit.page.lang, hit.page.title.casefold()))
        return hits


def _make_snippet(text: str, terms: list[str], width: int = 78) -> str:
    folded = _fold(text)
    positions = [folded.find(term) for term in terms]
    positions = [position for position in positions if position != -1]
    position = min(positions) if positions else 0
    start = max(0, position - width // 2)
    end = min(len(text), position + width)
    snippet = text[start:end]
    highlighted = _highlight_html(snippet, terms)
    prefix = "… " if start > 0 else ""
    suffix = " …" if end < len(text) else ""
    return prefix + highlighted + suffix


def _highlight_html(text: str, terms: list[str]) -> str:
    folded = _fold(text)
    ranges: list[tuple[int, int]] = []
    for term in terms:
        start = 0
        while term and (position := folded.find(term, start)) != -1:
            ranges.append((position, position + len(term)))
            start = position + len(term)
    ranges.sort()
    out: list[str] = []
    cursor = 0
    for start, end in ranges:
        if start < cursor:
            cursor = max(cursor, end)
            continue
        out.append(html.escape(text[cursor:start]))
        out.append("<mark>" + html.escape(text[start:end]) + "</mark>")
        cursor = end
    out.append(html.escape(text[cursor:]))
    return "".join(out)


def _strings(lang: str) -> dict[str, str]:
    return STRINGS.get(lang, STRINGS["en"])


def _sidebar(catalog: DocCatalog, ui_lang: str, active_lang: str, active_slug: str, mode: str) -> str:
    strings = _strings(ui_lang)
    parts = ['<nav class="sidebar" aria-label="Manual">']
    parts.append(f"<details open><summary>{html.escape(strings['guides'])}</summary><ul>")
    for lang in LANGS:
        for slug in catalog.order[lang]:
            page = catalog.pages[lang][slug]
            if lang != active_lang:
                continue
            label = strings["home"] if slug == "index" else page.title
            url = catalog.page_url(lang, slug, mode=mode, current_lang=active_lang, current_slug=active_slug)
            css = ' class="active"' if slug == active_slug and lang == active_lang else ""
            parts.append(f'<li><a href="{html.escape(url, quote=True)}"{css}>{html.escape(label)}</a></li>')
    parts.append("</ul></details></nav>")
    return "\n".join(parts) + _SIDEBAR_SCRIPT


_SIDEBAR_SCRIPT = """
<script>
(function () {
  var list = document.querySelector(".sidebar details");
  var small = window.matchMedia("(max-width: 860px)");
  function adjust() { list.open = !small.matches; }
  adjust();
  small.addEventListener("change", adjust);
})();
</script>"""


def _topbar(
    ui_lang: str,
    mode: str,
    query: str = "",
    show_search: bool = True,
    other_href: Optional[str] = None,
) -> str:
    strings = _strings(ui_lang)
    action = "/search" if mode == "server" else "../search.html"
    home = f"/{ui_lang}/" if mode == "server" else "index.html"
    other = "tr" if ui_lang == "en" else "en"
    other_label = LANG_LABELS[other]
    if other_href is None:
        other_href = "/" + other + "/" if mode == "server" else "../" + other + "/index.html"
    parts = ['<header class="topbar">']
    parts.append(f'<a class="brand" href="{home}">Bibo <span>Manual</span></a>')
    if show_search:
        parts.append(
            f'<form class="search-form" action="{action}" method="get" role="search">'
            f'<input type="search" name="q" value="{html.escape(query, quote=True)}" '
            f'placeholder="{html.escape(strings["search_placeholder"], quote=True)}" aria-label="{html.escape(strings["search_placeholder"], quote=True)}">'
            f'<button type="submit">{html.escape(strings["search_button"])}</button></form>'
        )
    parts.append(
        f'<div class="top-links"><a class="lang-link" href="{home}">{html.escape(LANG_LABELS[ui_lang])}</a>'
        f'<a class="lang-link" href="{other_href}">{html.escape(other_label)}</a>'
        f'<a href="{GITHUB_BASE}" rel="noopener">{html.escape(strings["github"])}</a></div>'
    )
    parts.append("</header>")
    return "\n".join(parts)


def _shell(
    catalog: DocCatalog,
    *,
    title: str,
    body: str,
    ui_lang: str,
    active_lang: str,
    active_slug: str,
    mode: str,
    query: str = "",
    show_search: bool = True,
) -> str:
    strings = _strings(ui_lang)
    icon = '<link rel="icon" href="../favicon.svg">\n' if mode == "static" else _ICON
    css_href = "../style.css" if mode == "static" else "/style.css"
    sidebar = _sidebar(catalog, ui_lang, active_lang, active_slug, mode) if mode == "static" or active_lang else ""
    other = "tr" if ui_lang == "en" else "en"
    if active_slug not in ("search", "404") and active_slug in catalog.pages[other]:
        other_href = catalog.page_url(other, active_slug, mode=mode, current_lang=ui_lang, current_slug=active_slug)
    else:
        other_href = f"/{other}/" if mode == "server" else f"../{other}/index.html"
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{ui_lang}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"{icon}"
        f"<title>{html.escape(title)} · {html.escape(strings['site'])}</title>\n"
        f'<link rel="stylesheet" href="{css_href}">\n'
        "</head>\n<body>\n"
        + _topbar(ui_lang, mode, query=query, show_search=show_search, other_href=other_href)
        + '\n<div class="layout">\n'
        + sidebar
        + '\n<main class="content">\n'
        + body
        + "\n</main>\n</div>\n"
        + f'<footer class="site-footer">{html.escape(strings["footer"])}</footer>\n'
        + "</body>\n</html>\n"
    )


def render_doc_page(catalog: DocCatalog, lang: str, slug: str, mode: str = "server") -> Optional[str]:
    page = catalog.get(lang, slug)
    if page is None:
        return None
    strings = _strings(lang)
    rendered_html, headings = catalog.render_page(page, mode)
    # Scrollable samples and narrow tables must be reachable without a pointer.
    rendered_html = rendered_html.replace("<pre>", '<pre tabindex="0">').replace("<table>", '<table tabindex="0">')
    toc = ""
    toc_headings = [heading for heading in headings if 2 <= heading.level <= 3]
    if len(toc_headings) >= 2:
        items = "".join(
            f'<li class="toc-level-{heading.level}"><a href="#{heading.anchor}">{html.escape(heading.text)}</a></li>'
            for heading in toc_headings
        )
        toc = f'<aside class="toc"><strong>{html.escape(strings["on_this_page"])}</strong><ul>{items}</ul></aside>'
    order = catalog.order[lang]
    position = order.index(slug)
    pager_parts: list[str] = []
    if position > 0:
        previous = catalog.pages[lang][order[position - 1]]
        url = catalog.page_url(lang, previous.slug, mode=mode, current_lang=lang, current_slug=slug)
        label = strings["home"] if previous.slug == "index" else previous.title
        pager_parts.append(
            f'<a class="prev" href="{html.escape(url, quote=True)}"><span>{html.escape(strings["previous"])}</span>{html.escape(label)}</a>'
        )
    if position + 1 < len(order):
        following = catalog.pages[lang][order[position + 1]]
        url = catalog.page_url(lang, following.slug, mode=mode, current_lang=lang, current_slug=slug)
        pager_parts.append(
            f'<a class="next" href="{html.escape(url, quote=True)}"><span>{html.escape(strings["next"])}</span>{html.escape(following.title)}</a>'
        )
    pager = f'<nav class="pager" aria-label="Pages">{"".join(pager_parts)}</nav>' if pager_parts else ""
    if toc:
        heading_end = rendered_html.find("</h1>")
        if heading_end != -1:
            rendered_html = rendered_html[: heading_end + 5] + "\n" + toc + rendered_html[heading_end + 5 :]
        else:
            rendered_html = toc + "\n" + rendered_html
    body = f'<article class="doc">\n{rendered_html}\n</article>\n{pager}'
    return _shell(
        catalog,
        title=page.title,
        body=body,
        ui_lang=lang,
        active_lang=lang,
        active_slug=slug,
        mode=mode,
    )


def _search_results_html(catalog: DocCatalog, query: str, lang: Optional[str], ui_lang: str, mode: str) -> str:
    strings = _strings(ui_lang)
    hits = catalog.search(query, lang)
    parts = [f"<h1>{html.escape(strings['search_title'])}</h1>"]
    if query.strip():
        if hits:
            parts.append(
                f'<p class="muted">{len(hits)} {html.escape(strings["matches"])}: '
                f'<strong>{html.escape(query)}</strong></p>'
            )
            parts.append('<ul class="results">')
            for hit in hits:
                page = hit.page
                url = catalog.page_url(page.lang, page.slug, mode=mode, current_lang=ui_lang, current_slug="search")
                parts.append(
                    "<li>"
                    f'<h3><a href="{html.escape(url, quote=True)}">{html.escape(page.title)}</a></h3>'
                    f'<div class="meta"><span class="badge">{page.lang.upper()}</span> {html.escape(page.rel_path)}</div>'
                    f"<p>{hit.snippet_html}</p>"
                    "</li>"
                )
            parts.append("</ul>")
        else:
            parts.append(f'<p class="muted">{html.escape(strings["no_results"])}</p>')
    else:
        parts.append(f'<p class="muted">{html.escape(strings["empty_query"])}</p>')
    return "\n".join(parts)


def render_search_page(catalog: DocCatalog, query: str, lang: Optional[str] = None, ui_lang: str = "en", mode: str = "server") -> str:
    body_inner = _search_results_html(catalog, query, lang, ui_lang, mode)
    body = f'<article class="doc">\n{body_inner}\n</article>'
    return _shell(
        catalog,
        title=_strings(ui_lang)["search_title"],
        body=body,
        ui_lang=ui_lang,
        active_lang=ui_lang,
        active_slug="search",
        mode=mode,
        query=query,
    )


def render_not_found(catalog: DocCatalog, ui_lang: str = "en", mode: str = "server") -> str:
    strings = _strings(ui_lang)
    home = f"/{ui_lang}/" if mode == "server" else "../index.html"
    body = (
        f'<article class="doc"><h1>{html.escape(strings["not_found"])}</h1>'
        f'<p>{html.escape(strings["not_found_body"])}</p>'
        f'<p><a href="{home}">{html.escape(strings["back_home"])}</a></p></article>'
    )
    return _shell(
        catalog,
        title=strings["not_found"],
        body=body,
        ui_lang=ui_lang,
        active_lang=ui_lang,
        active_slug="404",
        mode=mode,
    )


class _ManualHandler(http.server.BaseHTTPRequestHandler):
    server_version = "BiboManual/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8", head: bool = False) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not head:
            self.wfile.write(data)

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle(head=True)

    def do_GET(self) -> None:  # noqa: N802
        self._handle(head=False)

    def _handle(self, head: bool) -> None:
        server = self.server
        catalog: DocCatalog = getattr(server, "catalog")
        parsed = urllib.parse.urlsplit(self.path)
        segments = [urllib.parse.unquote(segment) for segment in parsed.path.split("/") if segment]
        query = urllib.parse.parse_qs(parsed.query)
        if not segments:
            self.send_response(302)
            self.send_header("Location", "/en/")
            self.end_headers()
            return
        if segments == ["style.css"]:
            self._send(200, _STYLE, "text/css; charset=utf-8", head=head)
            return
        if segments == ["search"]:
            q = query.get("q", [""])[0]
            lang_value = query.get("lang", [""])[0]
            lang = lang_value if lang_value in LANGS else None
            ui = query.get("ui", ["en"])[0]
            ui_lang = ui if ui in LANGS else "en"
            self._send(200, render_search_page(catalog, q, lang, ui_lang, "server"), head=head)
            return
        if segments == ["api"] or segments[:1] == ["api"]:
            # ``bibo docs api`` serves the API guide on the same port; requests
            # outside its routes are handled by that server, not this one.
            self._send(404, render_not_found(catalog, "en"), head=head)
            return
        lang = segments[0] if segments[0] in LANGS else None
        if lang is None:
            self._send(404, render_not_found(catalog, "en"), head=head)
            return
        if len(segments) == 1:
            page_html = render_doc_page(catalog, lang, "index", "server")
        elif len(segments) == 2:
            page_html = render_doc_page(catalog, lang, segments[1], "server")
        else:
            page_html = None
        if page_html is None:
            self._send(404, render_not_found(catalog, lang), head=head)
            return
        self._send(200, page_html, head=head)


class ManualServer(http.server.ThreadingHTTPServer):
    """Local HTTP server for the manual, always bound to 127.0.0.1."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, port: int, catalog: DocCatalog) -> None:
        super().__init__(("127.0.0.1", port), _ManualHandler)
        self.catalog = catalog


def serve_manual(catalog: DocCatalog, port: int = 0, open_browser: bool = True, stdout: TextIO = sys.stdout) -> int:
    try:
        server = ManualServer(port, catalog)
    except OSError as error:
        print(f"Error: could not start the manual server: {error}", file=sys.stderr)
        return 2
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"Bibo manual: {url}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


def build_static_site(catalog: DocCatalog, output_dir: Path, force: bool = False, stdout: TextIO = sys.stdout) -> list[Path]:
    if output_dir.exists():
        if not output_dir.is_dir():
            raise FileExistsError(f"{output_dir} is not a folder")
        if any(output_dir.iterdir()) and not force:
            raise FileExistsError(f"{output_dir} is not empty (use --force to overwrite)")
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    def write(relative: str, content: str) -> None:
        path = output_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)

    write("favicon.svg", _ICON_SVG)
    write("style.css", _STYLE.lstrip("\n"))
    write(
        "index.html",
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta http-equiv="refresh" content="0; url=en/index.html">'
        '<title>Bibo Manual</title></head><body>'
        '<p><a href="en/index.html">Open the Bibo Manual</a></p></body></html>\n',
    )
    for lang in LANGS:
        for slug in catalog.order[lang]:
            page_html = render_doc_page(catalog, lang, slug, "static")
            if page_html is not None:
                write(f"{lang}/{'index' if slug == 'index' else slug}.html", page_html)
    index_entries = []
    for lang in LANGS:
        for slug in catalog.order[lang]:
            page = catalog.pages[lang][slug]
            index_entries.append(
                {
                    "lang": lang,
                    "slug": slug,
                    "title": page.title,
                    "path": page.rel_path,
                    "url": f"{lang}/" + ("index.html" if slug == "index" else f"{slug}.html"),
                    "headings": [heading.text for heading in page.headings],
                    "text": page.plain,
                }
            )
    index_json = json.dumps(index_entries, ensure_ascii=False).replace("</", "<\\/")
    write("search-index.js", "window.BIBO_SEARCH_INDEX = " + index_json + ";\n")
    strings = _strings("en")
    write(
        "search.html",
        "<!DOCTYPE html>\n"
        '<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<link rel="icon" href="favicon.svg">\n'
        "<title>Search · Bibo Manual</title>\n"
        '<link rel="stylesheet" href="style.css">\n</head><body>\n'
        f'<header class="topbar"><a class="brand" href="en/index.html">Bibo <span>Manual</span></a>'
        f'<a class="lang-link" href="index.html">{html.escape(strings["home"])}</a></header>\n'
        '<div class="layout"><main class="content"><article class="doc">\n'
        "<h1>Search the manual</h1>\n"
        '<div class="search-box"><input id="search-q" type="search" placeholder="Search the manual" aria-label="Search the manual">'
        '<select id="search-lang" aria-label="Language"><option value="all">All languages</option>'
        '<option value="en">English</option><option value="tr">Türkçe</option></select></div>\n'
        '<p id="search-status" class="muted"></p>\n'
        '<p class="muted">This page works offline: it searches the embedded index on this computer, without a server.</p>\n'
        '<ul id="search-results" class="results" data-empty="Type a word or phrase to search the Bibo manual." '
        'data-none="No results found. Try a shorter or different query." data-matches="matches"></ul>\n'
        "</article></main></div>\n"
        '<script src="search-index.js"></script>\n'
        "<script>" + _STATIC_SEARCH_JS + "</script>\n"
        "</body></html>\n",
    )
    print(f"Wrote {len(written)} files to {output_dir}", file=stdout)
    return written


def default_docs_dir() -> Optional[Path]:
    candidates = [
        Path(__file__).resolve().parent / "manual_data" / "docs",
        Path(__file__).resolve().parent.parent / "docs",
        Path.cwd() / "docs",
    ]
    for candidate in candidates:
        if candidate.is_dir() and any(candidate.glob("*.md")):
            return candidate
    return None


DOCS_USAGE = """Browse the offline Bibo manual, search it or export it as static HTML.

Usage:
  bibo docs [options]                Serve the manual on 127.0.0.1 and open it
  bibo docs --search QUERY           Search the manual from the terminal
  bibo docs --build DIR [--force]    Write a static offline manual to DIR
  bibo docs api [options]            Open the Python API docs for the bibo package

Options:
  --lang en|tr       Start language (default: en); also filters --search
  --port N           Port for the local server (default: 0, any free port)
  --no-browser       Do not open the default browser
  --docs-dir DIR     Use another docs folder instead of the bundled docs
  --build DIR        Write static HTML pages, search page and search index
  --force            Allow --build to write into a non-empty folder
  --search QUERY     Search page titles, headings and text (all languages by default)
  -h, --help         Show this help

The server listens on 127.0.0.1 only and stops with Ctrl+C. The static export
needs no server: open index.html or search.html directly from the folder.
"""


def _print_search(hits: list[SearchHit], query: str, stdout: TextIO = sys.stdout) -> int:
    if not hits:
        print(f"No matches for {query!r}.", file=stdout)
        return 1
    for hit in hits:
        page = hit.page
        print(f"{page.lang}/{page.slug}: {page.title}", file=stdout)
        print(f"  {page.rel_path}", file=stdout)
        snippet = html.unescape(re.sub(r"<[^>]+>", "", hit.snippet_html))
        print(f"  {snippet}", file=stdout)
    print(f"{len(hits)} match(es).", file=stdout)
    return 0


def run_docs_command(arguments: list[str]) -> int:
    if arguments and arguments[0] == "api":
        from .apidocs import run_api_command

        return run_api_command(arguments[1:])
    lang: Optional[str] = None
    port = 0
    open_browser = True
    docs_dir_arg: Optional[str] = None
    build_dir: Optional[str] = None
    force = False
    search_words: list[str] = []
    search_mode = False
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if token in ("-h", "--help"):
            print(DOCS_USAGE, end="")
            return 0
        if token == "--lang":
            if index + 1 >= len(arguments) or arguments[index + 1] not in LANGS:
                print("Error: --lang must be 'en' or 'tr'.", file=sys.stderr)
                return 2
            lang = arguments[index + 1]
            index += 2
            continue
        if token == "--port":
            if index + 1 >= len(arguments):
                print("Error: --port needs a number between 0 and 65535.", file=sys.stderr)
                return 2
            try:
                port = int(arguments[index + 1])
            except ValueError:
                print("Error: --port needs a number between 0 and 65535.", file=sys.stderr)
                return 2
            if port < 0 or port > 65535:
                print("Error: --port must be between 0 and 65535.", file=sys.stderr)
                return 2
            index += 2
            continue
        if token == "--no-browser":
            open_browser = False
            index += 1
            continue
        if token == "--docs-dir":
            if index + 1 >= len(arguments):
                print("Error: --docs-dir needs a folder.", file=sys.stderr)
                return 2
            docs_dir_arg = arguments[index + 1]
            index += 2
            continue
        if token == "--build":
            if index + 1 >= len(arguments):
                print("Error: --build needs a folder.", file=sys.stderr)
                return 2
            build_dir = arguments[index + 1]
            index += 2
            continue
        if token == "--force":
            force = True
            index += 1
            continue
        if token == "--search":
            search_mode = True
            index += 1
            if index < len(arguments) and not arguments[index].startswith("-"):
                search_words.append(arguments[index])
                index += 1
            continue
        if token.startswith("-"):
            print(f"Error: unknown option for 'bibo docs': {token}", file=sys.stderr)
            print(DOCS_USAGE, file=sys.stderr)
            return 2
        if search_mode:
            search_words.append(token)
            index += 1
            continue
        print(f"Error: unexpected argument for 'bibo docs': {token}", file=sys.stderr)
        print(DOCS_USAGE, file=sys.stderr)
        return 2
    if search_mode and build_dir is not None:
        print("Error: --search cannot be combined with --build.", file=sys.stderr)
        return 2
    docs_dir = Path(docs_dir_arg).expanduser() if docs_dir_arg else default_docs_dir()
    if docs_dir is None or not docs_dir.is_dir():
        print("Error: docs folder not found. Run from the Bibo folder or pass --docs-dir DIR.", file=sys.stderr)
        return 2
    try:
        catalog = DocCatalog(docs_dir)
    except OSError as error:
        print(f"Error: could not read the docs folder: {error}", file=sys.stderr)
        return 2
    if search_mode:
        query = " ".join(search_words).strip()
        if not query:
            print("Error: --search needs a query.", file=sys.stderr)
            return 2
        return _print_search(catalog.search(query, lang), query)
    if build_dir is not None:
        try:
            build_static_site(catalog, Path(build_dir), force=force)
        except OSError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2
        return 0
    return serve_manual(catalog, port=port, open_browser=open_browser)


def start_background_server(catalog: DocCatalog, port: int = 0) -> tuple[ManualServer, threading.Thread]:
    """Start the manual server in a daemon thread and return it (used by tests)."""
    server = ManualServer(port, catalog)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    return server, thread
