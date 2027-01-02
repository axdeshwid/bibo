"""One-command pre-release check for Bibo.

Usage (from the project root):

    python tools/release_check.py               # fast consistency checks
    python tools/release_check.py --tests       # also run the full suite and self_check
    python tools/release_check.py --installer   # also build the installer and print SHA-256 hashes

The fast checks compare the version in the source, packaging, tests and
changelog; check that the files a release needs exist; compare README test and
line counts with the repository; compare the benchmark tables with the saved
JSON results; run every documented example in docs/examples.md and
docs/tr/examples.md and compare its output; and scan tracked text files for
personal data. The flags add the slow steps that need a release machine.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FENCE = "```"

EXPECTED_FILES = [
    "README.md",
    "README.tr.md",
    "CHANGELOG.md",
    "ARCHITECTURE.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "docs/comparisons.md",
    "docs/language.md",
    "docs/tr/dil-rehberi.md",
    "docs/versioning.md",
    "tools/benchmarks/bench_libraries.py",
    "examples/libraries/court.bibo",
    "examples/libraries/routes.bibo",
    "docs/tr/surumlendirme.md",
    "docs/grammar.md",
    "docs/getting-started.md",
    "docs/testing-guide.md",
    "docs/packaging.md",
    "docs/python-interop.md",
    "docs/tr/python-koprusu.md",
    "docs/process-net.md",
    "docs/tr/surec-ve-ag.md",
    "docs/native-ffi.md",
    "docs/tr/yerel-ffi.md",
    "docs/gui-media-game.md",
    "docs/tr/gui-medya-oyun.md",
    "docs/numeric-ml.md",
    "docs/tr/sayisal-ml.md",
    "docs/project-tools.md",
    "docs/tr/proje-araclari.md",
    "docs/debug-profile.md",
    "docs/tr/hata-ayiklama-profiler.md",
    "docs/offline-docs.md",
    "docs/tr/cevrimdisi-kilavuz.md",
    "docs/ide.md",
    "docs/tr/ide.md",
    "bibo/ide_ui.py",
    "bibo/assets/bibo.ico",
    "bibo/assets/logo-96.png",
    "docs/performance-plan.md",
    "docs/tr/performans-plani.md",
    "tools/benchmarks/compare_results.py",
    "docs/platform-roadmap.md",
    "docs/tr/platform-yol-haritasi.md",
    "docs/github/release-v2.9.0-tr.md",
    "docs/github/release-v2.10.0-tr.md",
    "docs/website/templates/release-v2.10.0.html",
    "docs/website/templates/tr/release-v2.10.0.html",
    "docs/website/assets/release-v2.10.0-card.png",
    "docs/github/release-v2.11.0-tr.md",
    "docs/github/release-v2.12.0-tr.md",
    "docs/stdlib.md",
    "docs/tr/stdlib.md",
    "tools/check_stdlib.py",
    "examples/libraries/records.bibo",
    "docs/core-212.md",
    "docs/language-roadmap.md",
    "docs/tr/dil-yol-haritasi.md",
    "tools/benchmarks/bench_scale.py",
    "tools/benchmarks/results/v2.12.0-windows.json",
    "bibo/bindings.py",
    "bibo/embedded.py",
    "tests/test_v212_core.py",
    "docs/website/templates/release-v2.11.0.html",
    "docs/website/templates/tr/release-v2.11.0.html",
    "docs/website/assets/release-v2.11.0-card.png",
    "docs/linguist-submission.md",
    "docs/tr/linguist-basvurusu.md",
    "linguist/README.md",
    "linguist/languages-entry.yml",
    "linguist/pr-body.md",
    "linguist/samples/todo_list.bibo",
    "linguist/samples/guestbook.bibo",
    "tools/check_linguist_usage.py",
    "packaging/scoop/bibo.json",
    "packaging/winget/Axdesh.Bibo.yaml",
    "packaging/winget/Axdesh.Bibo.installer.yaml",
    "packaging/winget/Axdesh.Bibo.locale.en-US.yaml",
    "pyproject.toml",
    "bibo/__init__.py",
    "bibo/__main__.py",
    "bibo/formatter.py",
    "bibo/jsonmodule.py",
    "bibo/linter.py",
    "bibo/lsp.py",
    "bibo/testrunner.py",
    "bibo/timemodule.py",
    "bibo/lib/files.bibo",
    "bibo/lib/json.bibo",
    "bibo/lib/lists.bibo",
    "bibo/lib/maps.bibo",
    "bibo/lib/math.bibo",
    "bibo/lib/random.bibo",
    "bibo/lib/sqlite.bibo",
    "bibo/lib/text.bibo",
    "bibo/lib/time.bibo",
    "bibo/lib/web.bibo",
    "bibo.cmd",
    "bibo/launcher.py",
    "docs/web.md",
    "docs/tr/web.md",
    "docs/website.md",
    "docs/examples.md",
    "docs/tr/examples.md",
    "docs/github/announcement.md",
    "docs/tr/announcement.md",
    "docs/website/site.bibo",
    "docs/website/templates/base.html",
    "docs/website/templates/index.html",
    "docs/website/templates/timeline.html",
    "docs/website/templates/showcase.html",
    "docs/website/templates/comparisons.html",
    "docs/website/templates/learn.html",
    "docs/website/templates/playground.html",
    "docs/website/templates/404.html",
    "docs/website/templates/blog-index.html",
    "docs/website/templates/tr/blog-index.html",
    "docs/website/templates/release-v1.0.0.html",
    "docs/website/templates/tr/release-v1.0.0.html",
    "docs/website/templates/release-v2.0.0.html",
    "docs/website/templates/tr/release-v2.0.0.html",
    "docs/website/templates/release-v2.1.0.html",
    "docs/website/templates/tr/release-v2.1.0.html",
    "docs/website/templates/release-v2.2.0.html",
    "docs/website/templates/tr/release-v2.2.0.html",
    "docs/website/templates/release-redirect.html",
    "docs/website/templates/dev-counter.html",
    "docs/website/templates/tr/dev-counter.html",
    "docs/website/templates/tr/playground.html",
    "docs/website/templates/previews/hello-site.html",
    "docs/website/templates/previews/notes.html",
    "docs/website/templates/previews/bibo-website.html",
    "docs/website/templates/previews/web-hardening.html",
    "docs/website/assets/site.css",
    "docs/website/assets/site.js",
    "docs/website/assets/dev-counter.js",
    "docs/website/assets/playground.js",
    "docs/website/assets/logo.svg",
    "docs/website/assets/favicon.svg",
    "docs/website/assets/release-v1.0.0-card.png",
    "docs/website/assets/release-v2.0.0-card.png",
    "docs/website/assets/release-v2.1.0-card.png",
    "docs/website/assets/release-v2.2.0-card.png",
    "docs/website/assets/social-card.png",
    "docs/website/assets/release.css",
    "docs/website/assets/release-theme.js",
    "docs/website/assets/icons/github.svg",
    "docs/website/assets/icons/bluesky.svg",
    "docs/website/assets/fonts/Manrope-latin.woff2",
    "docs/website/assets/fonts/Manrope-latin-ext.woff2",
    "docs/website/assets/fonts/SpaceGrotesk-700-latin.woff2",
    "docs/website/assets/fonts/SpaceGrotesk-700-latin-ext.woff2",
    "docs/website/assets/fonts/OFL-Manrope.txt",
    "docs/website/assets/fonts/OFL-SpaceGrotesk.txt",
    "docs/website/previews/notes/preview.js",
    "tools/benchmarks/run_benchmarks.py",
    "tools/benchmarks/results/v0.10.0-python.json",
    "tools/benchmarks/results/v0.10.0-vm.json",
    "tools/benchmarks/results/v1.0.0-python.json",
    "tools/benchmarks/results/v1.0.0-vm.json",
    "tools/build_installer.py",
    "tools/test_installer.py",
    "tools/sign_installer.py",
    "tools/quality_check.py",
    "tools/check_site.py",
    "tools/make_social_card.py",
    "tools/fuzz.py",
    "tools/build_package.py",
    "tools/vscode-test/package.json",
    "tools/vscode-test/package-lock.json",
    "tools/vscode-test/runTest.js",
    "tools/vscode-test/suite/index.js",
    "tools/vscode-test/fixture/hello.bibo",
    "tests/test_check_site.py",
    "tests/test_runtime_benchmarks.py",
    "tests/test_v21.py",
    "tests/test_v22.py",
    "tests/fuzz_corpus.json",
    "tools/benchmarks/run_runtime_benchmarks.py",
    "tools/benchmarks/check_regression.py",
    "tools/benchmarks/measure_memory.py",
    "tools/benchmarks/performance_gate.json",
    "tools/benchmarks/memory_list.bibo",
    "tools/benchmarks/memory_list.py",
    "tools/benchmarks/memory_map.bibo",
    "tools/benchmarks/memory_map.py",
    "tools/benchmarks/template_inline.bibo",
    "tools/benchmarks/template_inline.py",
    "tools/benchmarks/template_file.bibo",
    "tools/benchmarks/template_file.py",
    "tools/benchmarks/templates/base.html",
    "tools/benchmarks/templates/page.html",
    "tools/benchmarks/sqlite_bench.bibo",
    "tools/benchmarks/sqlite_bench.py",
    "tools/benchmarks/results/v2.0.0-runtime-windows.json",
    "tools/benchmarks/results/v2.0.0-runtime-linux.json",
    "tools/installer/BiboSetup.cs",
    "tools/installer/app.manifest",
    "tools/installer/bibo.ico",
    "tools/vscode/package.json",
    "tools/vscode/extension.js",
    "tools/vscode/icon.png",
    "tools/test_vscode_extension.js",
    "tools/test_vscode_activation.js",
    "tests/test_hardening.py",
    ".github/workflows/ci.yml",
    ".github/workflows/pages.yml",
    ".github/workflows/codeql.yml",
    ".github/dependabot.yml",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    "SECURITY.md",
]


class Check:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.count = 0

    def ok(self, condition: bool, message: str, detail: str = "") -> bool:
        self.count += 1
        if condition:
            print(f"  ok    {message}")
            return True
        self.failures.append(message + (f": {detail}" if detail else ""))
        print(f"  FAIL  {message}" + (f": {detail}" if detail else ""))
        return False


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def current_version() -> str:
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', read("bibo/__init__.py"), re.MULTILINE)
    return match.group(1) if match else ""


def discover_test_count() -> int:
    suite = unittest.TestLoader().discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    return suite.countTestCases()


def documented_examples(doc: str):
    text = read(doc)
    parts = re.split(r"^## (.+?)\n", text, flags=re.MULTILINE)
    for index in range(1, len(parts), 2):
        name = parts[index].strip()
        body = parts[index + 1]
        if not name.endswith(".bibo"):
            continue
        output = re.search("Output:\\n\\n" + FENCE + "text\\n(.*?)\\n" + FENCE, body, re.S)
        if output is None:
            output = re.search("Çıktı:\\n\\n" + FENCE + "text\\n(.*?)\\n" + FENCE, body, re.S)
        sample = re.search("Sample input:\\n\\n" + FENCE + "text\\n(.*?)\\n" + FENCE, body, re.S)
        if sample is None:
            sample = re.search("Örnek girdi:\\n\\n" + FENCE + "text\\n(.*?)\\n" + FENCE, body, re.S)
        yield name, (output.group(1) if output else None), (sample.group(1) if sample else "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Bibo before a release.")
    parser.add_argument("--tests", action="store_true", help="also run the full test suite and self_check")
    parser.add_argument("--installer", action="store_true", help="also build the installer and print SHA-256 hashes")
    args = parser.parse_args(argv)

    check = Check()
    version = current_version()
    print(f"Bibo release check for version {version or '?'}\n")

    print("Version and changelog")
    check.ok(bool(version), "bibo/__init__.py has a version", f"found {version!r}")
    packaging = re.search(r'^version\s*=\s*"([^"]+)"', read("pyproject.toml"), re.MULTILINE)
    check.ok(packaging is not None and packaging.group(1) == version, "pyproject.toml version matches")
    check.ok(f'"Bibo {version}\\n"' in read("tests/test_bibo.py"), "tests/test_bibo.py expects this version")
    sections = re.findall(r"^## \[([^\]]+)\](?: - (\d{4}-\d{2}-\d{2}))?", read("CHANGELOG.md"), re.MULTILINE)
    released = [item for item in sections if re.match(r"^\d", item[0])]
    check.ok(bool(released) and released[0][0] == version and bool(released[0][1]), "CHANGELOG.md has a dated section for this version")
    dates = [item[1] for item in sections if re.match(r"^\d", item[0])]
    check.ok(all(dates), "every released CHANGELOG.md section has a date")

    print("\nRelease files")
    expected = EXPECTED_FILES + [f"docs/github/release-v{version}{suffix}.md" for suffix in ("", "-tr")]
    missing = [name for name in expected if not (ROOT / name).is_file()]
    check.ok(not missing, f"{len(expected)} required project and release files exist", ", ".join(missing))

    print("\nDocumentation numbers")
    test_count = str(discover_test_count())
    for name, pattern, label in [
        ("README.md", r"test suite has (\d+) tests", "README.md test count"),
        ("README.tr.md", r"test sayısı (\d+)", "README.tr.md test count"),
        ("docs/tr/testing-guide.md", r"(\d+) otomatik testi", "docs/tr/testing-guide.md test count"),
        ("docs/tr/getting-started.md", r"otomatik testler \((\d+) test", "docs/tr/getting-started.md test count"),
    ]:
        match = re.search(pattern, read(name))
        check.ok(match is not None and match.group(1) == test_count, f"{label} matches the suite ({test_count})", match.group(1) if match else "missing")
    readme = read("README.md")
    command_match = re.search(r"bibo test\s+# all (\d+) tests", readme)
    check.ok(command_match is not None and command_match.group(1) == test_count, "README.md test command count matches")
    py_files = sorted((ROOT / "bibo").glob("*.py"))
    py_lines = sum(len(path.read_text(encoding="utf-8").splitlines()) for path in py_files)
    rounded = int(round(py_lines, -2))
    match = re.search(r"about ([\d,]+) lines of Python", readme)
    check.ok(match is not None and match.group(1) == f"{rounded:,}", f"README.md Python line count is about {rounded:,}", f"{py_lines} actual, {match.group(1) if match else 'missing'}")
    match = re.search(r"yaklaşık ([\d.]+) satır", read("README.tr.md"))
    check.ok(match is not None and int(match.group(1).replace(".", "")) == rounded, f"README.tr.md Python line count is about {rounded}")
    tr_readme = read("README.tr.md")
    module_count = len(list((ROOT / "bibo" / "lib").glob("*.bibo")))
    for doc, source, files_label, modules_label in (
        ("README.md", readme, "Python files", "modules written in Bibo"),
        ("README.tr.md", tr_readme, "Python dosyası", "modül bulunur"),
    ):
        # Keep console output portable even when matching Turkish source text.
        for count, label, category in (
            (len(py_files), files_label, "runtime files"),
            (module_count, modules_label, "Bibo library modules"),
        ):
            check.ok(
                re.search(rf"\b{count} {re.escape(label)}\b", source) is not None,
                f"{doc} reports {count} {category}",
            )
        check.ok(
            any(
                f"| Bibo v{version} |" in row and f"| Bibo VM v{version} |" in row
                and "| Python " in row and "(Python)" not in row
                for row in source.splitlines() if row.startswith("| Program |")
            ),
            f"{doc} distinguishes Bibo and Bibo VM in comparisons",
        )
    node_checks = len(re.findall(r"^test\(", read("tools/test_vscode_extension.js"), re.MULTILINE))
    check.ok(
        node_checks == 16 and "16 Node.js checks" in readme and "16 kontrolü" in read("README.tr.md"),
        f"READMEs name the {node_checks} VS Code extension checks",
        f"test(...) calls={node_checks}",
    )

    print("\nBenchmark tables")
    prefix = f"tools/benchmarks/results/v{version}-"
    snapshots = {}
    for engine in ("python", "vm", "libraries"):
        report = json.loads(read(prefix + engine + ".json"))
        expected_backend = "vm" if engine == "vm" else "python"
        check.ok(report["version"] == version and report["backend"] == expected_backend
                 and report["repeats"] >= 5 and report["warmups"] >= 1, f"{engine} measurements match v{version}")
        snapshots[engine] = report["results"]
    fast, virtual = snapshots["python"], snapshots["vm"]
    check.ok(len(fast) >= 9 and [r["label"] for r in fast] == [r["label"] for r in virtual], "Both engines cover the same workloads")
    paired = json.loads(read(prefix + "paired.json"))
    check.ok(paired["versions"][-1] == version and len(paired["results"]) == len(fast) - 1, "Paired runs match release")
    check.ok(paired["repeats"] >= 18 and all(
        len(row["samples_ms"][v]) == paired["repeats"] for row in paired["results"] for v in paired["versions"]
    ), "All three checkouts have complete launch samples")
    vm_pair = json.loads(read(prefix + "vm-paired.json"))
    check.ok(vm_pair["versions"][-1] == version and len(vm_pair["results"]) == 3, "VM follow-up matches release")
    imports = json.loads(read(prefix + "imports.json"))
    check.ok(len(imports[version]["process_ms"]) >= 21, "Startup import profile present")
    runtime = json.loads(read(prefix + "runtime-windows.json"))
    check.ok(all(runtime.get(k) for k in ("web", "memory", "template", "sqlite")), "Runtime measurements present")
    for lang in ("", "tr/"):
        check.ok((ROOT / f"docs/website/templates/{lang}release-v{version}.html").is_file(), f"Blog template {lang}v{version}")
    for name, record in snapshots["libraries"].items():
        check.ok(len(record["samples_ms"]) >= 5 and record["median_ms"] > 0
                 and f"{record['median_ms']:.3f}" in readme, f"Current library benchmark for {name}")
    benchmarks_readme = read("tools/benchmarks/README.md")
    comparisons = read("docs/comparisons.md")
    turkish = read("docs/tr/karsilastirma.md")
    readme_tr = read("README.tr.md")
    for item in fast:
        bibo = item["bibo"]["median"]
        cpython = item["cpython"]["median"]
        bibo_text = f"{bibo:.3f}"
        cpython_text = f"{cpython:.3f}"
        row = next((value for value in virtual if value["label"] == item["label"]), None)
        check.ok(bibo_text in benchmarks_readme and cpython_text in benchmarks_readme, f"tools/benchmarks/README.md has current numbers for {item['label']}")
        check.ok(bibo_text in readme and bibo_text.replace(".", ",") in readme_tr, f"READMEs have current fast time for {item['label']}")
        check.ok(bibo_text in comparisons and bibo_text.replace(".", ",") in turkish, f"comparison pages have current fast time for {item['label']}")
        if row is not None:
            check.ok(f"{row['bibo']['median']:.3f}" in benchmarks_readme and f"{row['bibo']['median']:.3f}" in readme, f"current VM time for {item['label']}")

    print("\nDocumented examples")
    for doc, label in [("docs/examples.md", "English examples"), ("docs/tr/examples.md", "Turkish examples")]:
        total = 0
        bad = []
        for name, expected_output, sample in documented_examples(doc):
            total += 1
            source = ROOT / "examples" / name
            if expected_output is None or not source.is_file():
                bad.append(name)
                continue
            result = subprocess.run(
                [sys.executable, "-m", "bibo", "run", str(source)],
                input=(sample + "\n") if sample else "",
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=str(ROOT),
                timeout=60,
            )
            if result.returncode != 0 or result.stdout.rstrip("\n") != expected_output:
                bad.append(name)
        check.ok(total >= 20 and not bad, f"{label}: {total} documented outputs match", ", ".join(bad))

    print("\nPersonal data")
    if shutil.which("git"):
        listed = subprocess.run(["git", "ls-files"], cwd=str(ROOT), capture_output=True, text=True)
        files = listed.stdout.splitlines() if listed.returncode == 0 else []
    else:
        files = []
    sensitive = ["un" + "alm", "axdesh3" + "@" + "gmail", "ghp" + "_", "github" + "_pat_"]
    # Documentation names the sync service. Flag local paths and account names.
    private_path = (
        r"(?i:[\\/]OneDrive(?=\W|$)|OneDrive(?:[\\/]| - )|"
        r"[a-z]:[\\/]+Users[\\/]+(?!(?:me|you)[\\/])[\w.-]+)"
    )
    pattern = re.compile("|".join([private_path, *map(re.escape, sensitive)]))
    leaks = []
    for name in files:
        path = ROOT / name
        if not path.is_file() or path.suffix.lower() not in {".py", ".md", ".bibo", ".html", ".js", ".css", ".json", ".toml", ".yml", ".yaml", ".txt", ".cmd", ".cs", ".svg"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if pattern.search(text):
            leaks.append(name)
    check.ok(not leaks, "no personal data in tracked text files", ", ".join(leaks[:5]))

    if args.tests:
        print("\nTest suite")
        result = subprocess.run([sys.executable, "-m", "unittest"], cwd=str(ROOT))
        check.ok(result.returncode == 0, "python -m unittest")
        result = subprocess.run([sys.executable, "tools/self_check.py"], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        check.ok(result.returncode == 0, "tools/self_check.py")

    if args.installer:
        print("\nInstaller")
        result = subprocess.run([sys.executable, "tools/build_installer.py"], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        check.ok(result.returncode == 0, "tools/build_installer.py", result.stderr[-200:])
        if result.returncode == 0:
            extension_version = json.loads(read("tools/vscode/package.json"))["version"]
            for name in ("BiboSetup.exe", f"bibo-{extension_version}.vsix"):
                path = ROOT / "dist" / name
                if check.ok(path.is_file(), f"dist/{name} exists"):
                    data = path.read_bytes()
                    print(f"        {name}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}")

    print()
    if check.failures:
        print(f"Release check FAILED: {len(check.failures)} of {check.count} checks failed.")
        for failure in check.failures:
            print("  -", failure)
        return 1
    print(f"Release check passed for Bibo {version}: {check.count} checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
