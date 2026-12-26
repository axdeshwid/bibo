"""Tests for the static project website and its GitHub Pages workflow."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_builder():
    path = PROJECT_ROOT / "tools" / "build_website.py"
    spec = importlib.util.spec_from_file_location("bibo_build_website", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder = load_builder()
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / "_site"
        cls.result = subprocess.run(
            [sys.executable, "tools/build_website.py", "--output", str(cls.output)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )
        cls.pages = {}
        if cls.result.returncode == 0:
            for page in ("index.html", "timeline.html", "showcase.html", "comparisons.html", "learn.html", "404.html"):
                cls.pages[page] = (cls.output / page).read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_builds_all_pages_and_passes_link_check(self):
        self.assertEqual(self.result.returncode, 0, self.result.stdout + self.result.stderr)
        self.assertIn("Local link check passed.", self.result.stdout)
        for page in ("index.html", "timeline.html", "showcase.html", "comparisons.html", "learn.html", "404.html"):
            self.assertIn(page, self.pages)
        self.assertTrue((self.output / ".nojekyll").is_file())
        self.assertTrue((self.output / "sitemap.xml").is_file())
        self.assertTrue((self.output / "robots.txt").is_file())
        for asset in ("site.css", "site.js", "logo.svg", "favicon.svg"):
            self.assertTrue((self.output / "assets" / asset).is_file(), asset)

    def test_showcase_has_preview_and_source_for_every_entry(self):
        entries = self.builder.SHOWCASE
        self.assertGreaterEqual(len(entries), 2)
        versions = [entry["version"] for entry in entries]
        self.assertIn("v0.8.0", versions)
        self.assertIn("v0.9.0", versions)
        slugs = set()
        for entry in entries:
            for key in ("version", "date", "slug", "title", "tagline", "summary", "preview", "preview_label", "tags", "highlights", "code_version", "sources"):
                self.assertIn(key, entry)
            self.assertRegex(entry["version"], r"^v\d+\.\d+\.\d+$")
            self.assertRegex(entry["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertNotIn(entry["slug"], slugs)
            slugs.add(entry["slug"])
            self.assertTrue((PROJECT_ROOT / "website" / "previews" / entry["slug"] / "index.html").is_file(), entry["slug"])
            self.assertTrue((self.output / entry["preview"]).is_file(), entry["preview"])
            self.assertIn(f'id="{entry["slug"]}"', self.pages["showcase.html"])
            for code_name, relative in entry["sources"]:
                source = PROJECT_ROOT / relative
                self.assertTrue(source.is_file(), relative)
                copied = self.output / "code" / entry["code_version"] / code_name
                self.assertTrue(copied.is_file(), str(copied))
                self.assertEqual(copied.read_text(encoding="utf-8"), source.read_text(encoding="utf-8"))
                self.assertIn(code_name, self.pages["showcase.html"])
                self.assertIn(f"{self.builder.GITHUB}/blob/main/{relative}", self.pages["showcase.html"])

    def test_previews_are_self_contained(self):
        for slug in ("hello-site", "notes"):
            preview_dir = self.output / "showcase" / slug
            preview_text = (preview_dir / "index.html").read_text(encoding="utf-8")
            self.assertNotRegex(preview_text, r'(?:src|href)="https?://')
            self.assertIn("Back to the web showcase", preview_text)
            for path in preview_dir.rglob("*"):
                if path.is_file() and path.suffix in {".html", ".js", ".css"}:
                    text = path.read_text(encoding="utf-8")
                    self.assertNotIn("cdn.", text.lower())
                    self.assertNotIn("googleapis", text.lower())
        notes_dir = self.output / "showcase" / "notes"
        self.assertTrue((notes_dir / "preview.js").is_file())
        self.assertTrue((notes_dir / "notes.css").is_file())
        notes_html = (notes_dir / "index.html").read_text(encoding="utf-8")
        script = (notes_dir / "preview.js").read_text(encoding="utf-8")
        self.assertIn("localStorage", script)
        self.assertIn("localStorage", notes_html)
        self.assertIn("Bibo <span>Notes</span>", notes_html)
        hello_dir = self.output / "showcase" / "hello-site"
        hello_html = (hello_dir / "index.html").read_text(encoding="utf-8")
        self.assertIn("Greet me", hello_html)
        self.assertIn("/api/greet", hello_html)

    def test_timeline_and_comparisons_come_from_repository(self):
        version = self.builder.current_version()
        self.assertIn(f"v{version}", self.pages["index.html"])
        releases = self.builder.parse_changelog()
        timeline = self.pages["timeline.html"]
        for release in releases:
            if release["version"] == "Unreleased":
                self.assertIn("Unreleased", timeline)
            else:
                self.assertIn(f'v{release["version"]}', timeline)
        # Nested changelog bullets become nested list items instead of one long line.
        nested = releases[[r["version"] for r in releases].index("0.9.0")]
        self.assertIn("<ul><li><code>{{ value }}</code> output with HTML escaping by default", nested["html"])
        self.assertIn("<li>Template engine (<code>bibo/webtemplate.py</code>)", nested["html"])
        self.assertNotIn(": - <code>{{ value }}</code>", nested["html"])
        tests = self.builder.test_count(releases)
        latest = next(release for release in releases if re.match(r"^\d", release["version"]))
        match = re.search(r"(?:suite now has|suite has|has)\s+(\d+)\s+tests", " ".join(latest["lines"]))
        if match and match.group(1) != tests:
            self.assertIn("the count when that version shipped", self.pages["index.html"])
        self.assertRegex(tests, r"^\d+$")
        self.assertIn(f"<strong>{tests}</strong>", self.pages["index.html"])
        comparisons = self.pages["comparisons.html"]
        for row in self.builder.load_benchmarks():
            self.assertIn(row["display"], comparisons)
            self.assertIn(f"{row['v09']:.3f} s", comparisons)
            self.assertIn(f"{row['cpython']:.3f} s", comparisons)
        ease = self.builder.ease_line_counts()
        self.assertIn(f"{ease['bibo_total']} lines ({ease['bibo_code']} code lines)", comparisons)
        self.assertIn(f"{ease['python_total']} lines ({ease['python_code']} code lines)", comparisons)
        raw = json.loads((PROJECT_ROOT / "benchmarks" / "results" / "v0.7.0-python.json").read_text(encoding="utf-8"))
        fib = next(item for item in raw["results"] if item["label"] == "fib(25)")
        self.assertIn(f"{fib['bibo']['best']:.3f} s", comparisons)
        self.assertIn(f"{fib['cpython']['best']:.3f} s", comparisons)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_preview_scripts_pass_node_syntax_check(self):
        scripts = [
            PROJECT_ROOT / "website" / "assets" / "site.js",
            PROJECT_ROOT / "website" / "previews" / "notes" / "preview.js",
        ]
        for script in scripts:
            result = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{script.name}: {result.stderr}")

    def test_no_personal_data_in_built_site(self):
        # Build the sensitive words from pieces so this test file itself does
        # not contain any of them.
        sensitive = [
            "un" + "alm",
            "One" + "Drive",
            "axdesh3" + "@" + "gmail",
            "ghp" + "_",
            "github" + "_pat_",
        ]
        pattern = re.compile("|".join(sensitive))
        for path in self.output.rglob("*"):
            if path.is_file() and path.suffix in {".html", ".js", ".css", ".svg", ".json", ".xml", ".txt", ".bibo", ".py"}:
                text = path.read_text(encoding="utf-8", errors="replace")
                self.assertIsNone(pattern.search(text), f"personal data found in {path.relative_to(self.output)}")

    def test_pages_workflow_configuration(self):
        workflow = (PROJECT_ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        for needed in (
            "branches: [main]",
            "workflow_dispatch:",
            "pages: write",
            "id-token: write",
            "actions/configure-pages@",
            "actions/upload-pages-artifact@",
            "actions/deploy-pages@",
            "python tools/build_website.py --output _site",
            "path: _site",
            "name: github-pages",
        ):
            self.assertIn(needed, workflow)
        self.assertIn("needs: build", workflow)
        self.assertIn("environment:", workflow)
        about = (PROJECT_ROOT / "docs" / "github" / "repo-about.md").read_text(encoding="utf-8")
        self.assertIn("https://axdeshwid.github.io/bibo/", about)


if __name__ == "__main__":
    unittest.main()
