"""Build the Bibo extension for VS Code (dist/bibo-<extension version>.vsix).

Usage (from the project root):

    python tools/build_vscode_extension.py

A .vsix file is a zip with an OPC manifest. This script writes the package
without npm or vsce, so it works offline with only Python:

  [Content_Types].xml
  extension.vsixmanifest
  extension/package.json
  extension/extension.js
  extension/language-configuration.json
  extension/syntaxes/bibo.tmLanguage.json
  extension/media/play-light.svg, play-dark.svg
  extension/icon.png
  extension/README.md, LICENSE.txt

tools/build_installer.py also calls build_vsix() and embeds the result in
dist/BiboSetup.exe, so the installer can add the extension to VS Code.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
EXT_DIR = ROOT / "tools" / "vscode"
DIST_DIR = ROOT / "dist"

SKIP_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini"}
ZIP_DATE = (2026, 1, 1, 0, 0, 0)

CONTENT_TYPES = {
    ".vsixmanifest": "text/xml",
    ".json": "application/json",
    ".js": "application/javascript",
    ".md": "text/markdown",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".txt": "text/plain",
}


def read_package() -> dict:
    return json.loads((EXT_DIR / "package.json").read_text(encoding="utf-8"))


def extension_version() -> str:
    return str(read_package()["version"])


def content_types_xml() -> str:
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
    ]
    for extension, content_type in CONTENT_TYPES.items():
        lines.append(f'  <Default Extension="{extension}" ContentType="{content_type}" />')
    lines.append("</Types>")
    return "\n".join(lines) + "\n"


def manifest_xml(package: dict) -> str:
    engine = package["engines"]["vscode"]
    tags = ",".join(package.get("keywords", []))
    categories = ",".join(package.get("categories", []))
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">',
        "  <Metadata>",
        '    <Identity Language="en-US" Id="{0}" Version="{1}" Publisher="{2}" />'.format(
            xml_escape(package["name"]),
            xml_escape(package["version"]),
            xml_escape(package["publisher"]),
        ),
        f"    <DisplayName>{xml_escape(package['displayName'])}</DisplayName>",
        f'    <Description xml:space="preserve">{xml_escape(package["description"])}</Description>',
        f"    <Tags>{xml_escape(tags)}</Tags>",
        f"    <Categories>{xml_escape(categories)}</Categories>",
        "    <Properties>",
        f'      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{xml_escape(engine)}" />',
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value="" />',
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionPack" Value="" />',
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace" />',
        '      <Property Id="Microsoft.VisualStudio.Code.LocalizedLanguages" Value="" />',
        "    </Properties>",
        "  </Metadata>",
        "  <Installation>",
        '    <InstallationTarget Id="Microsoft.VisualStudio.Code" />',
        "  </Installation>",
        "  <Dependencies />",
        "  <Assets>",
        '    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true" />',
        '    <Asset Type="Microsoft.VisualStudio.Code.Readme" Path="extension/README.md" Addressable="true" />',
        "  </Assets>",
        "</PackageManifest>",
    ]
    return "\n".join(lines) + "\n"


def collect_extension_files() -> list[tuple[str, bytes]]:
    entries: list[tuple[str, bytes]] = []
    for path in sorted(EXT_DIR.rglob("*")):
        if not path.is_file():
            continue
        relative_parts = path.relative_to(EXT_DIR).parts
        if any(part in SKIP_NAMES for part in relative_parts):
            continue
        if path.name.endswith((".pyc", ".pyo")):
            continue
        arcname = "extension/" + path.relative_to(EXT_DIR).as_posix()
        entries.append((arcname, path.read_bytes()))

    license_path = ROOT / "LICENSE"
    if license_path.is_file():
        entries.append(("extension/LICENSE.txt", license_path.read_bytes()))
    return sorted(entries, key=lambda item: item[0])


def write_entry(archive: zipfile.ZipFile, arcname: str, data: bytes) -> None:
    info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0
    archive.writestr(info, data)


def build_vsix(output_path: Path) -> tuple[str, list[tuple[str, int]]]:
    """Write a .vsix file to output_path and return (version, entries)."""
    package = read_package()
    entries: list[tuple[str, int]] = []
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        fixed = [
            ("[Content_Types].xml", content_types_xml().encode("utf-8")),
            ("extension.vsixmanifest", manifest_xml(package).encode("utf-8")),
        ]
        for arcname, data in fixed:
            write_entry(archive, arcname, data)
            entries.append((arcname, len(data)))
        for arcname, data in collect_extension_files():
            write_entry(archive, arcname, data)
            entries.append((arcname, len(data)))

    return str(package["version"]), entries


def main() -> int:
    version, entries = build_vsix(DIST_DIR / f"bibo-{extension_version()}.vsix")
    output = DIST_DIR / f"bibo-{version}.vsix"
    total = sum(size for _, size in entries)
    print(f"Built: {output} ({output.stat().st_size / 1024:.1f} KB)")
    print(f"Files: {len(entries)}, {total / 1024:.1f} KB before zip")
    for arcname, _ in entries:
        print(f"  {arcname}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
