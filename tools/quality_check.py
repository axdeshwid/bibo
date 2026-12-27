"""Fast static checks that need only the Python standard library.

Usage (from the project root):

    python tools/quality_check.py

It parses every Python file with ast, checks every JSON file, checks that
GitHub Actions in workflows are pinned to full commit SHAs, checks JavaScript
syntax when Node.js is available, and looks for leftover conflict markers or
the old hardcoded session secret. The full test suite and self_check cover
behaviour; this script catches cheap mistakes before they reach CI.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "dist", "build", "_site", "__pycache__", "node_modules", ".vscode-test", ".venv", "venv"}
PINNED_ACTION = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
CONFLICT = re.compile(r"^(<{7}|={7}|>{7})( |$)", re.MULTILINE)


def iter_files(suffixes: tuple[str, ...]):
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in suffixes:
            yield path


def main() -> int:
    failures: list[str] = []
    checks = 0

    def check(name: str, condition: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if condition:
            print(f"  ok    {name}")
        else:
            failures.append(name + (f": {detail}" if detail else ""))
            print(f"  FAIL  {name}" + (f": {detail}" if detail else ""))

    print("Static quality check")
    python_files = list(iter_files((".py",)))
    syntax_errors = []
    for path in python_files:
        try:
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        except SyntaxError as error:
            syntax_errors.append(f"{path.relative_to(ROOT)}:{error.lineno}: {error.msg}")
    check(f"Python syntax ({len(python_files)} files)", not syntax_errors, "; ".join(syntax_errors[:5]))

    json_files = list(iter_files((".json",)))
    json_errors = []
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            json_errors.append(f"{path.relative_to(ROOT)}: {error}")
    check(f"JSON files parse ({len(json_files)} files)", not json_errors, "; ".join(json_errors[:5]))

    workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    unpinned = []
    for workflow in workflows:
        for number, line in enumerate(workflow.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            if not stripped.startswith("uses:") and " uses:" not in stripped:
                continue
            match = re.search(r"\buses:\s*([^\s#]+)", stripped)
            if match is None:
                continue
            action = match.group(1).strip("'\"")
            if action.startswith("./"):
                continue
            if not PINNED_ACTION.match(action):
                unpinned.append(f"{workflow.name}:{number} {action}")
    check(f"workflow actions pinned to commit SHAs ({len(workflows)} workflows)", not unpinned, ", ".join(unpinned[:5]))

    conflict_files = []
    for path in iter_files((".py", ".bibo", ".md", ".html", ".css", ".js", ".json", ".yml", ".yaml", ".cs", ".toml")):
        if CONFLICT.search(path.read_text(encoding="utf-8", errors="replace")):
            conflict_files.append(str(path.relative_to(ROOT)))
    check("no leftover conflict markers", not conflict_files, ", ".join(conflict_files[:5]))

    web_library = (ROOT / "bibo" / "lib" / "web.bibo").read_text(encoding="utf-8")
    check("no hardcoded session secret in web standard library", "bibo-dev-secret" not in web_library)
    examples_web = ROOT / "examples" / "web"
    hardcoded_examples = [
        path.name
        for path in examples_web.glob("*.bibo")
        if "demo-secret" in path.read_text(encoding="utf-8")
    ]
    check("no hardcoded demo session secret in web examples", not hardcoded_examples, ", ".join(hardcoded_examples))

    node = shutil.which("node")
    if node:
        scripts = [
            ROOT / "tools" / "vscode" / "extension.js",
            ROOT / "tools" / "test_vscode_extension.js",
            ROOT / "tools" / "test_vscode_activation.js",
            ROOT / "tools" / "vscode-test" / "runTest.js",
            ROOT / "tools" / "vscode-test" / "suite" / "index.js",
            ROOT / "docs" / "website" / "assets" / "site.js",
            ROOT / "docs" / "website" / "assets" / "release-theme.js",
            ROOT / "docs" / "website" / "assets" / "dev-counter.js",
            ROOT / "docs" / "website" / "assets" / "playground.js",
            ROOT / "docs" / "website" / "previews" / "notes" / "preview.js",
        ]
        scripts = [path for path in scripts if path.suffix == ".js"]
        bad_js = []
        for script in scripts:
            result = subprocess.run([node, "--check", str(script)], capture_output=True, text=True)
            if result.returncode != 0:
                bad_js.append(script.name)
        check(f"JavaScript syntax ({len(scripts)} scripts)", not bad_js, ", ".join(bad_js))
    else:
        print("  skip  JavaScript syntax (Node.js is not installed)")

    print()
    if failures:
        print(f"Static quality check FAILED: {len(failures)} of {checks} checks failed.")
        for failure in failures:
            print("  -", failure)
        return 1
    print(f"Static quality check passed: {checks} checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
