"""Tests for tools/check_site.py, the website HTML/accessibility/link checker."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = PROJECT_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check_site  # noqa: E402

SITE_URL = "https://axdeshwid.github.io/bibo/"


def valid_page(canonical: str = SITE_URL, extra_head: str = "", extra_body: str = "") -> str:
    return (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '    <meta charset="utf-8">\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "    <title>Test page</title>\n"
        '    <meta name="description" content="A test page.">\n'
        f'    <link rel="canonical" href="{canonical}">\n'
        f'    <meta property="og:url" content="{canonical}">\n'
        f"{extra_head}"
        "</head>\n"
        "<body>\n"
        '    <a class="skip-link" href="#main-content">Skip to content</a>\n'
        '    <nav><a href="index.html">Home</a></nav>\n'
        '    <main id="main-content">\n'
        "        <h1>Test page</h1>\n"
        '        <img src="pixel.png" alt="A small image">\n'
        '        <button type="button" aria-label="Close">x</button>\n'
        '        <a href="#section">Jump</a>\n'
        '        <h2 id="section">Section</h2>\n'
        f"{extra_body}"
        "    </main>\n"
        "</body>\n"
        "</html>\n"
    )


class SiteCheckerTests(unittest.TestCase):
    def make_site(self, folder: Path, pages: dict[str, str], assets: tuple[str, ...] = ("pixel.png",)) -> Path:
        site = folder / "site"
        site.mkdir()
        for name, text in pages.items():
            path = site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        for name in assets:
            path = site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x")
        return site

    def test_valid_page_passes_all_html_and_accessibility_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            site = self.make_site(Path(folder), {"index.html": valid_page()})
            result = check_site.run_checks(site)
            self.assertEqual(result["pages"], 1)
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["local_links"], 4)  # index.html, pixel.png, #main-content, #section

    def test_html_and_accessibility_problems_are_reported(self):
        broken = valid_page(
            canonical=SITE_URL + "timeline.html",
            extra_body=(
                '        <img src="pixel.png">\n'
                '        <button type="button"></button>\n'
                '        <a href="index.html"></a>\n'
                '        <a href="https://example.com" target="_blank">External</a>\n'
                '        <span id="section">duplicate id</span>\n'
                '        <div aria-controls="missing-control">x</div>\n'
                '        <div tabindex="3">positive</div>\n'
                '        <input type="text" id="unlabelled">\n'
            ),
        )
        # Add a duplicate id, break og:url and remove the skip link.
        broken = broken.replace('<h2 id="section">Section</h2>', '<h2 id="section">Section</h2><span id="section">dup</span>')
        broken = broken.replace(f'<meta property="og:url" content="{SITE_URL}timeline.html">', f'<meta property="og:url" content="{SITE_URL}other.html">')
        broken = broken.replace('    <a class="skip-link" href="#main-content">Skip to content</a>\n', "")
        with tempfile.TemporaryDirectory() as folder:
            site = self.make_site(Path(folder), {"index.html": broken})
            result = check_site.run_checks(site)
            errors = "\n".join(result["errors"])
            for expected in (
                "missing alt",
                "button has no accessible name",
                "link href='index.html' has no accessible name",
                "target=_blank link needs rel=noopener",
                "duplicate id 'section'",
                "aria-controls points to missing id 'missing-control'",
                "positive tabindex is discouraged",
                "form control input id='unlabelled' needs a label",
                "page with navigation needs a skip link",
                "og:url does not match the canonical URL",
            ):
                self.assertIn(expected, errors)

    def test_own_site_local_links_fragments_and_external_urls(self):
        page = valid_page(
            extra_body=(
                '        <a href="missing.html">Missing</a>\n'
                '        <a href="#nope">Missing fragment</a>\n'
                f'        <a href="{SITE_URL}missing-own.html">Own missing</a>\n'
                f'        <a href="{SITE_URL}">Own home</a>\n'
                '        <a href="https://example.com/page">Example</a>\n'
                '        <a href="https://github.com/axdeshwid/bibo/blob/main/docs/guide.md">Guide</a>\n'
                '        <a href="https://github.com/axdeshwid/bibo/tree/main/examples">Examples</a>\n'
                '        <a href="https://github.com/axdeshwid/bibo/releases/tag/v1.2.0">Release</a>\n'
                '        <a href="https://github.com/axdeshwid/bibo/blob/main/docs/missing.md">Missing guide</a>\n'
            )
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "repo"
            (root / "docs").mkdir(parents=True)
            (root / "examples").mkdir()
            (root / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            (root / "CHANGELOG.md").write_text("## [1.2.0] - 2026-12-27\n", encoding="utf-8")
            site = self.make_site(Path(folder), {"index.html": page})
            requested = []

            def fake_network(url: str):
                requested.append(url)
                return ("fail.example" not in url), "HTTP 200"

            result = check_site.run_checks(
                site, root=root, check_external=True, all_external=False, network_check=fake_network
            )
            errors = "\n".join(result["errors"])
            for expected in (
                "local a[href] target does not exist: missing.html",
                "fragment #nope not found",
                "own-site URL is missing from the build",
                "repository link check failed (local file docs/missing.md):",
            ):
                self.assertIn(expected, errors)
            self.assertEqual(requested, ["https://example.com/page"])
            self.assertEqual(result["network_checked"], 1)
            self.assertEqual(result["own_site_urls"], 2)
            self.assertEqual(result["repo_urls_local"], 3)

    def test_missing_site_and_external_failure(self):
        result = check_site.run_checks(Path("does-not-exist-site-folder"))
        self.assertTrue(any("site folder not found" in error for error in result["errors"]))
        page = valid_page(extra_body='        <a href="https://example.com/broken">Broken</a>\n')
        with tempfile.TemporaryDirectory() as folder:
            site = self.make_site(Path(folder), {"index.html": page})
            result = check_site.run_checks(
                site, check_external=True, network_check=lambda url: (False, "HTTP 503")
            )
            self.assertTrue(any("external URL failed (HTTP 503): https://example.com/broken" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
