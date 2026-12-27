"""Check the built Bibo website: HTML, accessibility, links and external URLs.

Usage (from the project root, after building _site):

    python tools/check_site.py _site
    python tools/check_site.py _site --external
    python tools/check_site.py _site --external --all-external

The offline pass parses every generated HTML page except the copied source
templates under ``code/`` and checks:

- document basics: doctype, html lang, charset, viewport, title, description
- landmarks and headings: one main landmark, one h1 on content pages, skip link
- metadata: canonical, og:url, meta robots noindex on 404 pages
- accessibility basics: unique ids, image alt text, iframe titles, button and
  link accessible names, aria-controls/labelledby/describedby targets, form
  control labels, no positive tabindex, rel=noopener for target=_blank
- local links, fragments and assets (including root-relative /bibo/ links in
  the 404 page)
- own-site absolute URLs, mapped back to the local build

With ``--external`` it also checks real external links. GitHub links into the
``axdeshwid/bibo`` repository (blob/tree/releases tag) are verified against the
local checkout, which keeps the check deterministic and avoids GitHub rate
limits. Other external links are requested with retries. ``--all-external``
requests every external URL over the network instead.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

SITE_URL = "https://axdeshwid.github.io/bibo/"
REPO_URL = "https://github.com/axdeshwid/bibo"
REPO_PREFIX = "/axdeshwid/bibo"
ROOT = Path(__file__).resolve().parent.parent
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
URL_ATTRS = {"href", "src", "poster", "action"}
SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "blob:")
CAPTCHA_OR_BOT_CODES = {403, 405, 406, 429, 500, 502, 503, 504}
USER_AGENT = "Mozilla/5.0 (compatible; BiboLinkChecker/1.0; +https://axdeshwid.github.io/bibo/)"


@dataclass
class Page:
    relative: str
    has_doctype: bool = False
    html_lang: str = ""
    title: str = ""
    has_charset: bool = False
    has_viewport: bool = False
    description: str = ""
    ids: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)
    images: list[dict] = field(default_factory=list)
    iframes: list[dict] = field(default_factory=list)
    anchors: list[dict] = field(default_factory=list)
    buttons: list[dict] = field(default_factory=list)
    controls: list[dict] = field(default_factory=list)
    labels_for: list[str] = field(default_factory=list)
    aria_refs: list[tuple[str, str]] = field(default_factory=list)
    canonicals: list[str] = field(default_factory=list)
    og_urls: list[str] = field(default_factory=list)
    robots: list[str] = field(default_factory=list)
    headings: list[tuple[int, str]] = field(default_factory=list)
    main_count: int = 0
    main_ids: list[str] = field(default_factory=list)
    nav_count: int = 0
    skip_links: list[str] = field(default_factory=list)
    has_refresh: bool = False
    local_targets: list[tuple[str, str, str]] = field(default_factory=list)
    external_urls: set[str] = field(default_factory=set)


class PageParser(HTMLParser):
    def __init__(self, relative: str):
        super().__init__(convert_charrefs=True)
        self.page = Page(relative)
        self._stack: list[dict] = []
        self._id_set: set[str] = set()

    # --- element tracking -------------------------------------------------
    def _attrs(self, attrs) -> dict[str, str]:
        result: dict[str, str] = {}
        for key, value in attrs:
            result[key.lower()] = "" if value is None else value
        return result

    def _note_url(self, tag: str, attr: str, value: str, rel: str = "") -> None:
        value = value.strip()
        if not value:
            return
        lower = value.lower()
        if lower.startswith(("http://", "https://")):
            if tag == "link" and "canonical" in rel.split():
                return
            if tag == "a":
                self.page.external_urls.add(value)
            elif tag in ("img", "iframe", "script", "source", "video", "audio", "embed"):
                self.page.external_urls.add(value)
            elif tag == "link" and not any(part in rel.split() for part in ("canonical", "alternate")):
                self.page.external_urls.add(value)
        elif lower.startswith("//"):
            self.page.external_urls.add("https:" + value)
        elif lower.startswith(SKIP_SCHEMES) or lower.startswith("javascript:"):
            return
        else:
            # Includes same-page fragments such as #main-content so the
            # checker can verify that the target id exists on the page.
            self.page.local_targets.append((tag, attr, value))

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower().startswith("doctype html"):
            self.page.has_doctype = True

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        data = self._attrs(attrs)
        page = self.page
        element_id = data.get("id", "").strip()
        if element_id:
            if element_id in self._id_set:
                if element_id not in page.duplicates:
                    page.duplicates.append(element_id)
            self._id_set.add(element_id)
            page.ids.append(element_id)

        if tag == "html":
            page.html_lang = data.get("lang", "").strip()
        elif tag == "meta":
            if "charset" in data:
                page.has_charset = True
            name = data.get("name", "").strip().lower()
            prop = data.get("property", "").strip().lower()
            content = data.get("content", "")
            if name == "viewport" and content.strip():
                page.has_viewport = True
            elif name == "description":
                page.description = content.strip()
            elif name == "robots":
                page.robots.append(content.strip().lower())
            elif prop == "og:url":
                page.og_urls.append(content.strip())
            if data.get("http-equiv", "").strip().lower() == "refresh":
                page.has_refresh = True
        elif tag == "link":
            rel = data.get("rel", "").lower()
            if "canonical" in rel.split():
                page.canonicals.append(data.get("href", "").strip())
            self._note_url(tag, "href", data.get("href", ""), rel)
        elif tag == "img":
            page.images.append(data)
            self._note_url(tag, "src", data.get("src", ""))
            if data.get("alt", "").strip():
                for parent in reversed(self._stack):
                    if parent["tag"] in ("a", "button"):
                        parent["image_alt"] = True
                        break
        elif tag == "iframe":
            page.iframes.append(data)
            self._note_url(tag, "src", data.get("src", ""))
        elif tag == "script":
            self._note_url(tag, "src", data.get("src", ""))
        elif tag in ("source", "video", "audio", "embed"):
            self._note_url(tag, "src", data.get("src", ""))
        elif tag == "a":
            href = data.get("href", "")
            self._note_url(tag, "href", href)
            if href.strip().startswith("#"):
                if data.get("class", "").find("skip-link") >= 0:
                    page.skip_links.append(href.strip())
        elif tag == "button":
            pass
        elif tag == "label":
            target = data.get("for", "").strip()
            if target:
                page.labels_for.append(target)
        elif tag == "main":
            page.main_count += 1
            page.main_ids.append(element_id)
        elif tag == "nav":
            page.nav_count += 1
        elif tag == "input" or tag == "select" or tag == "textarea":
            page.controls.append({"tag": tag, **data})

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            page.headings.append((int(tag[1]), ""))

        for ref_attr in ("aria-controls", "aria-labelledby", "aria-describedby"):
            value = data.get(ref_attr, "").strip()
            if value:
                for ref in value.split():
                    page.aria_refs.append((ref_attr, ref))

        if "tabindex" in data:
            value = data["tabindex"].strip()
            if re.fullmatch(r"[1-9][0-9]*", value):
                page.aria_refs.append(("positive-tabindex", value))

        if tag not in VOID_TAGS:
            self._stack.append({"tag": tag, "attrs": data, "text": [], "image_alt": False})

    def handle_startendtag(self, tag: str, attrs) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._stack:
            self._stack[-1]["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        index = -1
        for position in range(len(self._stack) - 1, -1, -1):
            if self._stack[position]["tag"] == tag:
                index = position
                break
        if index < 0:
            return
        closed = self._stack[index]
        del self._stack[index:]
        text = "".join(closed["text"] + ([] if not closed.get("child_text") else closed["child_text"]))
        # Child text was appended to this node while children closed.
        text = "".join(closed["text"]).strip()
        page = self.page
        attrs = closed["attrs"]
        if index > 0:
            parent = self._stack[index - 1]
            parent["text"].append(text)
            if closed.get("image_alt") and parent["tag"] == "a":
                parent["image_alt"] = True
        if tag == "title":
            page.title = text
        elif tag == "h1" and page.headings:
            # Record heading text for diagnostics (not required by checks).
            pass
        elif tag == "a":
            page.anchors.append({
                "href": attrs.get("href", "").strip(),
                "text": text,
                "aria_label": attrs.get("aria-label", "").strip(),
                "title": attrs.get("title", "").strip(),
                "has_alt": bool(closed.get("image_alt")),
                "aria_hidden": attrs.get("aria-hidden", "").strip().lower() == "true",
                "target": attrs.get("target", "").strip().lower(),
                "rel": attrs.get("rel", "").lower().split(),
                "class": attrs.get("class", ""),
            })
            if "skip-link" in attrs.get("class", "").split():
                href = attrs.get("href", "").strip()
                if href and href not in page.skip_links:
                    page.skip_links.append(href)
        elif tag == "button":
            page.buttons.append({
                "text": text,
                "aria_label": attrs.get("aria-label", "").strip(),
                "title": attrs.get("title", "").strip(),
                "has_alt": bool(closed.get("image_alt")),
            })
        elif tag == "img":
            alt = attrs.get("alt", "").strip()
            if alt and index > 0:
                for parent in reversed(self._stack[:index]):
                    if parent["tag"] == "a":
                        parent["image_alt"] = True
                        break
                    if parent["tag"] == "button":
                        parent["image_alt"] = True
                        break


def parse_page(relative: str, text: str) -> Page:
    parser = PageParser(relative)
    parser.feed(text)
    parser.close()
    return parser.page


def _strip_bibo_prefix(path: str) -> str:
    if path in ("/bibo", "/bibo/"):
        return ""
    if path.startswith("/bibo/"):
        return path[len("/bibo/"):]
    return path.lstrip("/")


def _resolve_local(site_dir: Path, page_relative: str, value: str) -> tuple[str | None, str]:
    """Return (site-relative target file, fragment). None when it escapes the site."""
    parsed = urllib.parse.urlsplit(value)
    path_part = urllib.parse.unquote(parsed.path)
    fragment = urllib.parse.unquote(parsed.fragment)
    if path_part == "":
        return page_relative, fragment
    if path_part.startswith("/"):
        path_part = _strip_bibo_prefix(path_part)
        combined = posixpath.normpath(path_part) if path_part else "index.html"
    else:
        combined = posixpath.normpath(posixpath.join(posixpath.dirname(page_relative), path_part))
    if combined in ("", "."):
        combined = "index.html"
    if combined.startswith("../") or combined == "..":
        return None, fragment
    target = site_dir / Path(*combined.split("/"))
    if target.is_dir() or path_part.endswith("/"):
        combined = (combined.rstrip("/") + "/index.html").lstrip("./")
        target = site_dir / Path(*combined.split("/"))
    return combined, fragment


def _tag_message(relative: str, message: str) -> str:
    return f"{relative}: {message}"


def check_pages(site_dir: Path) -> tuple[list[Page], list[str]]:
    pages: list[Page] = []
    errors: list[str] = []
    html_files = sorted(
        path for path in site_dir.rglob("*.html")
        if "code" not in path.relative_to(site_dir).parts
    )
    for path in html_files:
        relative = path.relative_to(site_dir).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            errors.append(_tag_message(relative, f"cannot read HTML: {error}"))
            continue
        pages.append(parse_page(relative, text))

    ids_by_page = {page.relative: set(page.ids) for page in pages}

    for page in pages:
        rel = page.relative
        preview = rel.startswith("showcase/")
        redirect = page.has_refresh
        not_found = Path(rel).name == "404.html"

        if not page.has_doctype:
            errors.append(_tag_message(rel, "missing <!doctype html>"))
        if page.html_lang not in ("en", "tr"):
            errors.append(_tag_message(rel, f"html lang must be en or tr, found {page.html_lang!r}"))
        if not page.has_charset:
            errors.append(_tag_message(rel, "missing <meta charset>"))
        if not page.has_viewport:
            errors.append(_tag_message(rel, "missing viewport meta tag"))
        if not page.title.strip():
            errors.append(_tag_message(rel, "missing or empty <title>"))
        for duplicate in page.duplicates:
            errors.append(_tag_message(rel, f"duplicate id {duplicate!r}"))

        if not redirect:
            if page.main_count != 1:
                errors.append(_tag_message(rel, f"expected one <main> landmark, found {page.main_count}"))
            if not preview and "main-content" not in page.main_ids:
                errors.append(_tag_message(rel, "<main> needs id=\"main-content\""))
        if not preview and not redirect:
            if len([heading for heading in page.headings if heading[0] == 1]) != 1:
                errors.append(_tag_message(rel, "content page needs exactly one <h1>"))
            if not page.description.strip():
                errors.append(_tag_message(rel, "missing meta description"))
            if page.nav_count and not page.skip_links:
                errors.append(_tag_message(rel, "page with navigation needs a skip link to #main-content"))
            if page.skip_links and "#main-content" not in page.skip_links:
                errors.append(_tag_message(rel, "skip link must target #main-content"))
            if not_found:
                if not any("noindex" in value for value in page.robots):
                    errors.append(_tag_message(rel, "404 page needs <meta name=\"robots\" content=\"noindex\">"))
                if page.canonicals:
                    errors.append(_tag_message(rel, "404 page must not declare a canonical URL"))
            else:
                if len(page.canonicals) != 1:
                    errors.append(_tag_message(rel, f"expected one canonical link, found {len(page.canonicals)}"))
                else:
                    canonical = page.canonicals[0]
                    if not canonical.startswith(SITE_URL):
                        errors.append(_tag_message(rel, f"canonical URL must start with {SITE_URL}: {canonical}"))
                    if page.og_urls and page.og_urls != [canonical]:
                        errors.append(_tag_message(rel, "og:url does not match the canonical URL"))
        if redirect and len(page.canonicals) > 1:
            errors.append(_tag_message(rel, "redirect page has more than one canonical URL"))

        for image in page.images:
            if "alt" not in image:
                errors.append(_tag_message(rel, f"<img src={image.get('src', '')!r}> is missing alt"))
        for iframe in page.iframes:
            if not iframe.get("title", "").strip():
                errors.append(_tag_message(rel, f"<iframe src={iframe.get('src', '')!r}> needs a non-empty title"))
        for button in page.buttons:
            name = button["text"] or button["aria_label"] or button["title"]
            if not name and not button["has_alt"]:
                errors.append(_tag_message(rel, "button has no accessible name"))
        for anchor in page.anchors:
            if anchor["aria_hidden"]:
                continue
            name = anchor["text"] or anchor["aria_label"] or anchor["title"]
            if not name and not anchor["has_alt"]:
                errors.append(_tag_message(rel, f"link href={anchor['href']!r} has no accessible name"))
            if anchor["target"] == "_blank" and "noopener" not in anchor["rel"]:
                errors.append(_tag_message(rel, f"target=_blank link needs rel=noopener: {anchor['href']}"))
        for attribute, reference in page.aria_refs:
            if attribute == "positive-tabindex":
                errors.append(_tag_message(rel, "positive tabindex is discouraged"))
            elif reference not in ids_by_page[rel]:
                errors.append(_tag_message(rel, f"{attribute} points to missing id {reference!r}"))
        for label_target in page.labels_for:
            if label_target not in ids_by_page[rel]:
                errors.append(_tag_message(rel, f"<label for={label_target!r}> points to a missing id"))
        for control in page.controls:
            control_type = control.get("type", "text").strip().lower()
            if control["tag"] == "input" and control_type in ("hidden", "submit", "button", "reset", "image"):
                continue
            has_label = bool(control.get("aria-label", "").strip())
            labelledby = control.get("aria-labelledby", "").strip()
            if labelledby and any(ref in ids_by_page[rel] for ref in labelledby.split()):
                has_label = True
            control_id = control.get("id", "").strip()
            if control_id and control_id in page.labels_for:
                has_label = True
            if not has_label:
                errors.append(_tag_message(rel, f"form control {control['tag']} id={control_id!r} needs a label or aria-label"))

    # Local links, fragments and assets.
    for page in pages:
        rel = page.relative
        for tag, attr, value in page.local_targets:
            target, fragment = _resolve_local(site_dir, rel, value)
            if target is None:
                errors.append(_tag_message(rel, f"local {tag}[{attr}] escapes the site: {value}"))
                continue
            if not (site_dir / Path(*target.split("/"))).exists():
                errors.append(_tag_message(rel, f"local {tag}[{attr}] target does not exist: {value}"))
                continue
            # Hash routes such as #/new in the static notebook preview are
            # application routes, not element ids.
            if fragment and not fragment.startswith("/") and "?" not in fragment and target in ids_by_page and fragment not in ids_by_page[target]:
                errors.append(_tag_message(rel, f"fragment #{fragment} not found in {target}"))
    return pages, errors


def _changelog_versions(root: Path) -> set[str]:
    path = root / "CHANGELOG.md"
    if not path.is_file():
        return set()
    return set(re.findall(r"^## \[([^\]]+)\]", path.read_text(encoding="utf-8"), re.MULTILINE))


def check_repo_url(url: str, root: Path, changelog_versions: set[str]) -> tuple[bool, str]:
    """Validate a GitHub repository link against the local checkout."""
    parsed = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(parsed.path)
    if not path.startswith(REPO_PREFIX):
        return False, "not a repository URL"
    rest = path[len(REPO_PREFIX):].lstrip("/")
    if rest.startswith("blob/main/"):
        relative = rest[len("blob/main/"):]
        return ((root / relative).is_file(), f"local file {relative}")
    if rest.startswith("tree/main/"):
        relative = rest[len("tree/main/"):].rstrip("/")
        return ((root / relative).is_dir(), f"local folder {relative}")
    if rest.startswith("releases/tag/"):
        tag = rest[len("releases/tag/"):].split("/", 1)[0]
        version = tag[1:] if tag.startswith("v") else tag
        return (version in changelog_versions, f"CHANGELOG version {version}")
    return False, "needs network"


def default_network_check(url: str, timeout: float = 15.0, retries: int = 2) -> tuple[bool, str]:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "*/*",
        "Range": "bytes=0-0",
    }
    opener = urllib.request.build_opener()
    last = ""
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with opener.open(request, timeout=timeout) as response:
                status = getattr(response, "status", 200)
                if 200 <= status < 400:
                    return True, f"HTTP {status}"
                last = f"HTTP {status}"
        except urllib.error.HTTPError as error:
            last = f"HTTP {error.code}"
            try:
                error.close()
            except Exception:
                pass
            if error.code in (404, 410):
                break
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            reason = getattr(error, "reason", None) or str(error)
            last = f"{type(error).__name__}: {reason}"
        if attempt < retries:
            time.sleep(1.0 + attempt)
    return False, last


def run_checks(
    site_dir: Path,
    root: Path | None = None,
    check_external: bool = False,
    all_external: bool = False,
    timeout: float = 15.0,
    retries: int = 2,
    network_check=None,
) -> dict:
    site_dir = Path(site_dir)
    root = Path(root) if root is not None else ROOT
    result = {
        "pages": 0,
        "errors": [],
        "local_links": 0,
        "external_urls": 0,
        "own_site_urls": 0,
        "repo_urls_local": 0,
        "network_checked": 0,
        "network_urls": [],
    }
    if not site_dir.is_dir():
        result["errors"].append(f"site folder not found: {site_dir}")
        return result
    pages, errors = check_pages(site_dir)
    result["pages"] = len(pages)
    result["errors"] = errors
    result["local_links"] = sum(len(page.local_targets) for page in pages)

    external: dict[str, set[str]] = {}
    for page in pages:
        for url in page.external_urls:
            external.setdefault(url, set()).add(page.relative)
    result["external_urls"] = len(external)
    if not external:
        return result

    ids_by_page = {page.relative: set(page.ids) for page in pages}
    versions = _changelog_versions(root)
    checker = network_check or default_network_check

    for url in sorted(external):
        sources = sorted(external[url])
        source_text = ", ".join(sources[:3]) + ("..." if len(sources) > 3 else "")
        parsed = urllib.parse.urlsplit(url)
        # Own-site absolute URLs must exist in the local build.
        if url.startswith(SITE_URL) or url in (SITE_URL.rstrip("/"),):
            result["own_site_urls"] += 1
            relative = url[len(SITE_URL):] if url.startswith(SITE_URL) else ""
            relative = relative.split("#", 1)[0].split("?", 1)[0]
            fragment = urllib.parse.urlsplit(url).fragment
            if relative == "" or relative.endswith("/"):
                relative = relative + "index.html"
            if not (site_dir / Path(*relative.split("/"))).is_file():
                for candidate in (relative.rstrip("/") + "/index.html",):
                    if (site_dir / Path(*candidate.split("/"))).is_file():
                        relative = candidate
                        break
            if not (site_dir / Path(*relative.split("/"))).is_file():
                result["errors"].append(f"{source_text}: own-site URL is missing from the build: {url}")
            elif fragment and not fragment.startswith("/") and "?" not in fragment and relative in ids_by_page and fragment not in ids_by_page[relative]:
                result["errors"].append(f"{source_text}: own-site URL fragment #{fragment} not found: {url}")
            continue
        if not check_external:
            continue
        if not all_external and (url == REPO_URL or url.startswith(REPO_URL + "/")):
            ok, detail = check_repo_url(url, root, versions)
            if ok:
                result["repo_urls_local"] += 1
                continue
            if "needs network" not in detail:
                result["errors"].append(f"{source_text}: repository link check failed ({detail}): {url}")
                continue
        # Network check.
        result["network_checked"] += 1
        result["network_urls"].append(url)
        ok, detail = checker(url, timeout, retries) if network_check is None else checker(url)
        if not ok:
            result["errors"].append(f"{source_text}: external URL failed ({detail}): {url}")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the built Bibo website.")
    parser.add_argument("site", nargs="?", default="_site", help="built site folder (default: _site)")
    parser.add_argument("--external", action="store_true", help="also check external links")
    parser.add_argument("--all-external", action="store_true", help="check every external URL over the network")
    parser.add_argument("--timeout", type=float, default=15.0, help="timeout per external request in seconds")
    parser.add_argument("--retries", type=int, default=2, help="retries per external URL")
    parser.add_argument("--root", default=str(ROOT), help="repository root for local GitHub link checks")
    args = parser.parse_args(argv)

    result = run_checks(
        Path(args.site),
        root=Path(args.root),
        check_external=args.external,
        all_external=args.all_external,
        timeout=args.timeout,
        retries=args.retries,
    )
    print(f"Website checks for {args.site}")
    print(f"  HTML pages checked:       {result['pages']}")
    print(f"  local links/assets:       {result['local_links']}")
    print(f"  external URLs discovered: {result['external_urls']}")
    if result["external_urls"]:
        print(f"  own-site URLs validated:  {result['own_site_urls']}")
        if args.external:
            print(f"  repo URLs local-checked:  {result['repo_urls_local']}")
            print(f"  URLs network-checked:     {result['network_checked']}")
        else:
            print("  external checks skipped (pass --external)")
    if result["errors"]:
        print(f"\nFAILED: {len(result['errors'])} problems found")
        for error in result["errors"][:100]:
            print("  -", error)
        if len(result["errors"]) > 100:
            print(f"  ... and {len(result['errors']) - 100} more")
        return 1
    print("\nWebsite checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
