"""Build the Windows installer (dist/BiboSetup.exe).

Usage (from the project root):

    python tools/build_installer.py

What it does:
  1. Reads the version from bibo/__init__.py.
  2. Packs the files people need (the bibo package with its standard library,
     examples, Turkish guides, READMEs, CHANGELOG, LICENSE, bibo.cmd,
     first_program.bibo) into bibo_payload.zip.
  3. Builds the VS Code extension (dist/bibo-<extension version>.vsix) with
     tools/build_vscode_extension.py.
  4. Fills in the version in tools/installer/BiboSetup.cs.
  5. Compiles it with the C# compiler that comes with .NET Framework 4.x and
     embeds the zip and the extension as resources. The result is one file:
     dist/BiboSetup.exe.

No third-party tools are needed. dist/ is ignored by git; the exe and the vsix
are uploaded to the GitHub release instead.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_vscode_extension import build_vsix, extension_version  # noqa: E402

ROOT = TOOLS_DIR.parent
BUILD_DIR = ROOT / "build" / "installer"
DIST_DIR = ROOT / "dist"
PAYLOAD_NAME = "bibo_payload.zip"
RESOURCE_NAME = "bibo_payload.zip"
VSIX_RESOURCE = "bibo_vscode.vsix"
ICON_PATH = TOOLS_DIR / "installer" / "bibo.ico"
MANIFEST_PATH = TOOLS_DIR / "installer" / "app.manifest"
CSC_CANDIDATES = (
    Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
    Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
)

TOP_LEVEL_FILES = (
    "bibo.cmd",
    "README.md",
    "README.tr.md",
    "CHANGELOG.md",
    "ARCHITECTURE.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    "docs/comparisons.md",
    "LICENSE",
    "first_program.bibo",
    "docs/language.md",
    "docs/language-roadmap.md",
    "docs/core-212.md",
    "docs/github/release-v2.12.0.md",
    "docs/github/release-v2.12.0-tr.md",
    "docs/github/release-v2.12.1.md",
    "docs/github/release-v2.12.1-tr.md",
    "docs/grammar.md",
    "docs/web.md",
    "docs/getting-started.md",
    "docs/testing-guide.md",
    "docs/stdlib.md",
    "docs/github/release-v2.12.2.md",
    "docs/github/release-v2.12.2-tr.md",
    "docs/examples.md",
    "docs/website.md",
    "docs/python-interop.md",
    "docs/process-net.md",
    "docs/native-ffi.md",
    "docs/gui-media-game.md",
    "docs/numeric-ml.md",
    "docs/project-tools.md",
    "docs/debug-profile.md",
    "docs/offline-docs.md",
    "docs/ide.md",
    "docs/performance-plan.md",
    "docs/versioning.md",
    "docs/platform-roadmap.md",
    "tools/vscode/package.json",
)

TOP_LEVEL_FOLDERS = (
    "bibo",
    "examples",
    "docs/comparisons",
    "docs/website",
    "tools/benchmarks",
    "docs/tr",
)

SKIP_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini"}
SKIP_SUFFIXES = (".pyc", ".pyo")

# A fixed timestamp keeps the zip identical when the files do not change.
ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def read_version() -> str:
    text = (ROOT / "bibo" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("Could not read __version__ from bibo/__init__.py")
    return match.group(1)


def collect_payload_files() -> list[Path]:
    files: list[Path] = []
    for name in TOP_LEVEL_FILES:
        path = ROOT / name
        if not path.is_file():
            raise SystemExit(f"Missing file for the installer payload: {name}")
        files.append(path)
    for folder in TOP_LEVEL_FOLDERS:
        base = ROOT / folder
        if not base.is_dir():
            raise SystemExit(f"Missing folder for the installer payload: {folder}")
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            relative_parts = path.relative_to(ROOT).parts
            if any(part in SKIP_NAMES for part in relative_parts):
                continue
            if path.name.endswith(SKIP_SUFFIXES):
                continue
            files.append(path)
    # Sort by the path stored inside the zip so builds are repeatable.
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def build_payload(zip_path: Path) -> list[tuple[str, int]]:
    entries: list[tuple[str, int]] = []
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in collect_payload_files():
            arcname = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0
            archive.writestr(info, data)
            entries.append((arcname, len(data)))
    return entries


def find_csc() -> Path:
    override = None
    for index, arg in enumerate(sys.argv[1:]):
        if arg == "--csc" and index + 2 < len(sys.argv):
            override = Path(sys.argv[index + 2])
    candidates = [override] if override else list(CSC_CANDIDATES)
    for candidate in candidates:
        if candidate and candidate.is_file():
            return candidate
    raise SystemExit(
        "Could not find csc.exe. This script builds a Windows installer and "
        "needs the C# compiler from .NET Framework 4.x."
    )


def write_assembly_info(path: Path, version: str) -> None:
    parts = version.split(".")
    if not all(part.isdigit() for part in parts) or not (1 <= len(parts) <= 4):
        raise SystemExit(f"Cannot use version {version!r} in assembly metadata; use dotted numbers like 2.0.0")
    numeric = ".".join((parts + ["0", "0", "0"])[:4])
    content = (
        "using System.Reflection;\n"
        '[assembly: AssemblyTitle("Bibo Setup")]\n'
        '[assembly: AssemblyDescription("Installer for the Bibo programming language")]\n'
        '[assembly: AssemblyCompany("Bibo Language")]\n'
        '[assembly: AssemblyProduct("Bibo")]\n'
        '[assembly: AssemblyCopyright("Copyright (c) Bibo Language contributors")]\n'
        f'[assembly: AssemblyVersion("{numeric}")]\n'
        f'[assembly: AssemblyFileVersion("{numeric}")]\n'
        f'[assembly: AssemblyInformationalVersion("{version}")]\n'
    )
    path.write_text(content, encoding="utf-8")


def compile_installer(source: Path, assembly_info: Path, zip_path: Path, vsix_path: Path, exe_path: Path) -> None:
    csc = find_csc()
    if exe_path.exists():
        exe_path.unlink()
    command = [
        str(csc),
        "/nologo",
        "/target:winexe",
        "/optimize+",
        f"/out:{exe_path}",
        f"/resource:{zip_path},{RESOURCE_NAME}",
        f"/resource:{vsix_path},{VSIX_RESOURCE}",
        f"/win32icon:{ICON_PATH}",
        f"/win32manifest:{MANIFEST_PATH}",
        "/r:System.Windows.Forms.dll",
        "/r:System.Drawing.dll",
        "/r:System.IO.Compression.dll",
        "/r:System.IO.Compression.FileSystem.dll",
        str(assembly_info),
        str(source),
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, errors="replace")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    if result.returncode != 0 or not exe_path.is_file():
        raise SystemExit(f"csc.exe failed with exit code {result.returncode}")


def main() -> int:
    version = read_version()
    print(f"Building Bibo {version} installer...")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = BUILD_DIR / PAYLOAD_NAME
    entries = build_payload(zip_path)
    total = sum(size for _, size in entries)
    print(f"Payload: {len(entries)} files, {total / 1024:.1f} KB before zip, {zip_path.stat().st_size / 1024:.1f} KB zipped")

    ext_version, vsix_entries = build_vsix(DIST_DIR / f"bibo-{extension_version()}.vsix")
    vsix_dist = DIST_DIR / f"bibo-{ext_version}.vsix"
    vsix_path = BUILD_DIR / VSIX_RESOURCE
    shutil.copy2(vsix_dist, vsix_path)
    print(f"VS Code extension: {len(vsix_entries)} files, {vsix_dist.stat().st_size / 1024:.1f} KB ({vsix_dist.name})")

    template = (ROOT / "tools" / "installer" / "BiboSetup.cs").read_text(encoding="utf-8")
    if "@@VERSION@@" not in template:
        raise SystemExit("tools/installer/BiboSetup.cs does not contain @@VERSION@@")
    source = BUILD_DIR / "BiboSetup.cs"
    source.write_text(template.replace("@@VERSION@@", version), encoding="utf-8")
    assembly_info = BUILD_DIR / "AssemblyInfo.cs"
    write_assembly_info(assembly_info, version)

    exe_path = DIST_DIR / "BiboSetup.exe"
    compile_installer(source, assembly_info, zip_path, vsix_path, exe_path)
    if os.environ.get("BIBO_SIGN_CERT", "").strip():
        from sign_installer import sign_exe

        sign_exe(exe_path)
    else:
        print("Code signing skipped (set BIBO_SIGN_CERT and BIBO_SIGN_PASSWORD to sign with signtool).")
    print(f"Built: {exe_path} ({exe_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
