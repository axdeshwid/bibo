"""Build a pure-Python wheel and source distribution for Bibo (standard library only).

Usage:
    python tools/build_package.py [--output dist]

Creates dist/bibo_lang-<version>-py3-none-any.whl and
dist/bibo_lang-<version>.tar.gz. The wheel can be installed with
``pip install bibo_lang-<version>-py3-none-any.whl``.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo import __version__  # noqa: E402

NAME = "bibo-lang"
DIST_NAME = "bibo_lang"
SUMMARY = "Bibo - a small, beginner-friendly programming language written from scratch in Python"
ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def package_files() -> list[tuple[str, bytes]]:
    files: list[tuple[str, bytes]] = []
    for path in sorted((ROOT / "bibo").rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        relative = path.relative_to(ROOT).as_posix()
        files.append((relative, path.read_bytes()))
    # Keep the manual next to the installed package, separate from site-packages/docs.
    guides = [ROOT / "README.md", ROOT / "README.tr.md"]
    guides.extend(sorted((ROOT / "docs").glob("*.md")))
    guides.extend(sorted((ROOT / "docs" / "tr").glob("*.md")))
    guides.extend(sorted((ROOT / "docs" / "github").glob("release-v2.12.0*.md")))
    for guide in guides:
        files.append(("bibo/manual_data/" + guide.relative_to(ROOT).as_posix(), guide.read_bytes()))
    return files


def metadata_text() -> str:
    return (
        "Metadata-Version: 2.1\n"
        f"Name: {NAME}\n"
        f"Version: {__version__}\n"
        f"Summary: {SUMMARY}\n"
        "Home-page: https://axdeshwid.github.io/bibo/\n"
        "License: MIT\n"
        "Requires-Python: >=3.10\n"
        'Provides-Extra: dev\n'
        'Requires-Dist: coverage; extra == "dev"\n'
        'Requires-Dist: mypy; extra == "dev"\n'
        'Requires-Dist: ruff; extra == "dev"\n'
        "Description-Content-Type: text/markdown\n"
        "Classifier: Programming Language :: Python :: 3\n"
        "Classifier: License :: OSI Approved :: MIT License\n"
        "Classifier: Operating System :: OS Independent\n"
        "Classifier: Education\n"
        "\n"
        + (ROOT / "README.md").read_text(encoding="utf-8")
    )


def record_line(name: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    return f"{name},sha256={digest},{len(data)}"


def build_wheel(output_dir: Path) -> Path:
    wheel_name = f"{DIST_NAME}-{__version__}-py3-none-any.whl"
    target = output_dir / wheel_name
    dist_info = f"{DIST_NAME}-{__version__}.dist-info"
    entries = package_files()
    entries.extend(
        [
            (f"{dist_info}/METADATA", metadata_text().encode("utf-8")),
            (
                f"{dist_info}/WHEEL",
                (
                    "Wheel-Version: 1.0\n"
                    "Generator: bibo-build-package\n"
                    "Root-Is-Purelib: true\n"
                    "Tag: py3-none-any\n"
                ).encode("utf-8"),
            ),
            (
                f"{dist_info}/entry_points.txt",
                "[console_scripts]\nbibo = bibo.__main__:main\n".encode("utf-8"),
            ),
            (f"{dist_info}/top_level.txt", b"bibo\n"),
            (f"{dist_info}/licenses/LICENSE", (ROOT / "LICENSE").read_bytes()),
        ]
    )
    record_path = f"{dist_info}/RECORD"
    records = [record_line(name, data) for name, data in entries]
    records.append(f"{record_path},,")
    entries.append((record_path, ("\n".join(records) + "\n").encode("utf-8")))

    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return target


def build_sdist(output_dir: Path) -> Path:
    sdist_name = f"{DIST_NAME}-{__version__}.tar.gz"
    target = output_dir / sdist_name
    root_name = f"{DIST_NAME}-{__version__}"
    files = package_files()
    for extra in ("pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md"):
        path = ROOT / extra
        if path.is_file():
            files.append((extra, path.read_bytes()))
    files.append(("PKG-INFO", metadata_text().encode("utf-8")))
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                for name, data in sorted(files):
                    info = tarfile.TarInfo(f"{root_name}/{name}")
                    info.size = len(data)
                    info.mode = 0o644
                    info.mtime = 0
                    archive.addfile(info, io.BytesIO(data))
    return target


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Bibo wheel and source distribution.")
    parser.add_argument("--output", default=str(ROOT / "dist"), help="output folder (default: dist)")
    args = parser.parse_args(argv)
    output_dir = Path(args.output)
    wheel = build_wheel(output_dir)
    sdist = build_sdist(output_dir)
    for path in (wheel, sdist):
        print(f"Built: {path} ({path.stat().st_size} bytes, SHA-256 {sha256(path)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
