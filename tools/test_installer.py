"""Smoke-test the built Windows installer in a temporary folder.

Usage (on Windows after tools/build_installer.py):

    python tools/test_installer.py

The test never touches PATH, the Start Menu, the registry or the VS Code
installation because it passes /NOREG /NOPATH /NOSTARTMENU /NOVSCODE. It
checks version metadata, a silent install, manifest-based removal that keeps
user files, rejection of foreign folders, upgrade cleanup and rollback on an
untracked file. On other operating systems it prints a skip message and
exits successfully.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "dist" / "BiboSetup.exe"


def run(exe: Path, *args: str, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(exe), *args],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
    )


def install(exe: Path, target: Path, *extra: str) -> subprocess.CompletedProcess:
    return run(exe, "/S", f"/D={target}", "/NOREG", "/NOPATH", "/NOSTARTMENU", "/NOVSCODE", *extra)


def uninstall(exe: Path, target: Path) -> subprocess.CompletedProcess:
    return run(
        exe, "/UNINSTALL", "/S", f"/D={target}", "/NOREG", "/NOPATH", "/NOSTARTMENU", "/NOVSCODE"
    )


def read_version() -> str:
    text = (ROOT / "bibo" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("Could not read bibo.__version__")
    return match.group(1)


def version_info(exe: Path) -> dict:
    command = (
        f"(Get-Item -LiteralPath '{exe}').VersionInfo | "
        "Select-Object FileDescription,ProductName,FileVersion,ProductVersion | ConvertTo-Json -Compress"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    if result.returncode != 0:
        return {}
    try:
        return json.loads(result.stdout.strip())
    except ValueError:
        return {}


def main() -> int:
    if os.name != "nt":
        print("Installer test skipped: this script checks the Windows installer.")
        return 0
    if not EXE.is_file():
        print(f"Missing installer: {EXE}. Run python tools/build_installer.py first.", file=sys.stderr)
        return 1
    version = read_version()
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if condition:
            print(f"  ok    {name}")
        else:
            failures.append(name + (f": {detail}" if detail else ""))
            print(f"  FAIL  {name}" + (f": {detail}" if detail else ""))

    print(f"Testing installer {EXE.name} for Bibo {version}")
    info = version_info(EXE)
    check("FileDescription is Bibo Setup", info.get("FileDescription") == "Bibo Setup", str(info))
    check("ProductName is Bibo", info.get("ProductName") == "Bibo", str(info))
    check("FileVersion starts with the release version", str(info.get("FileVersion", "")).startswith(version), str(info))
    check("ProductVersion is the release version", info.get("ProductVersion") == version, str(info))

    with tempfile.TemporaryDirectory(prefix="bibo-installer-test-") as folder:
        root = Path(folder)
        target = root / "BiboInstall"
        result = install(EXE, target)
        check("silent install exits 0", result.returncode == 0, f"rc={result.returncode}")
        check("marker file is written", (target / ".bibo-install").is_file())
        check("manifest file is written", (target / "bibo-manifest.txt").is_file())
        check("uninstaller is installed", (target / "uninstall.exe").is_file())
        if result.returncode == 0:
            run_bibo = subprocess.run(
                ["cmd", "/c", str(target / "bibo.cmd"), "--version"],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=60,
            )
            check(
                "installed bibo.cmd reports the version",
                run_bibo.returncode == 0 and f"Bibo {version}" in run_bibo.stdout,
                (run_bibo.stdout + run_bibo.stderr).strip()[:200],
            )

        # Upgrade over the same folder removes files tracked by the old
        # manifest that are no longer part of the new payload.
        if (target / "bibo-manifest.txt").is_file():
            old_file = target / "old-only.txt"
            old_file.write_text("old tracked file", encoding="utf-8")
            with (target / "bibo-manifest.txt").open("a", encoding="utf-8") as handle:
                handle.write("\nold-only.txt\n")
            upgraded = install(EXE, target)
            check("upgrade exits 0", upgraded.returncode == 0, f"rc={upgraded.returncode}")
            check("upgrade removes files from the old manifest", not old_file.exists())

        # An untracked file blocks an upgrade and is left alone (rollback).
        user_note = target / "user-note.txt"
        if target.exists():
            user_note.write_text("keep me", encoding="utf-8")
        blocked = install(EXE, target)
        check("upgrade with an untracked file is refused", blocked.returncode != 0, f"rc={blocked.returncode}")
        check("untracked file survives the refused upgrade", user_note.is_file() and user_note.read_text(encoding="utf-8") == "keep me")
        check("existing installation still has bibo.cmd", (target / "bibo.cmd").is_file())

        # The installed uninstaller deletes only tracked files, keeps the
        # user's file, and removes itself.
        if (target / "uninstall.exe").is_file():
            removed = uninstall(target / "uninstall.exe", target)
            check("installed uninstaller exits 0", removed.returncode == 0, f"rc={removed.returncode}")
            check("uninstall keeps user data", user_note.is_file())
            check("uninstall removes Bibo files", not (target / "bibo.cmd").exists() and not (target / ".bibo-install").exists())
            deadline = time.time() + 12
            while time.time() < deadline and (target / "uninstall.exe").exists():
                time.sleep(0.25)
            check("uninstaller removes itself", not (target / "uninstall.exe").exists())

        # A foreign folder is never modified or removed.
        victim = root / "Victim"
        victim.mkdir()
        precious = victim / "precious.txt"
        precious.write_text("do not delete", encoding="utf-8")
        refused = uninstall(EXE, victim)
        check("uninstall refuses a foreign folder", refused.returncode != 0, f"rc={refused.returncode}")
        check("foreign folder file survives uninstall", precious.is_file() and precious.read_text(encoding="utf-8") == "do not delete")
        refused_install = install(EXE, victim)
        check("install refuses a non-empty foreign folder", refused_install.returncode != 0, f"rc={refused_install.returncode}")
        check("foreign folder file survives refused install", precious.is_file() and precious.read_text(encoding="utf-8") == "do not delete")
        check("no Bibo marker is left in the foreign folder", not (victim / ".bibo-install").exists())

        # A folder from a pre-manifest (1.1.x or older) install is upgraded in
        # place: Bibo files are replaced, the manifest is added and user files
        # are kept.
        legacy = root / "LegacyBibo"
        (legacy / "bibo").mkdir(parents=True)
        (legacy / "bibo.cmd").write_text("@echo old\r\n", encoding="utf-8")
        (legacy / "bibo" / "__init__.py").write_text('__version__ = "1.1.0"\n', encoding="utf-8")
        (legacy / "uninstall.exe").write_bytes(b"old uninstaller")
        (legacy / "old-extra.txt").write_text("old tracked or extra file", encoding="utf-8")
        (legacy / "user-note.txt").write_text("legacy user data", encoding="utf-8")
        upgraded_legacy = install(EXE, legacy)
        check("legacy folder upgrade exits 0", upgraded_legacy.returncode == 0, f"rc={upgraded_legacy.returncode}")
        check("legacy upgrade adds the marker and manifest", (legacy / ".bibo-install").is_file() and (legacy / "bibo-manifest.txt").is_file())
        check(
            "legacy upgrade keeps user files",
            (legacy / "user-note.txt").read_text(encoding="utf-8") == "legacy user data"
            and (legacy / "old-extra.txt").read_text(encoding="utf-8") == "old tracked or extra file",
        )
        if upgraded_legacy.returncode == 0:
            legacy_version = subprocess.run(
                ["cmd", "/c", str(legacy / "bibo.cmd"), "--version"],
                capture_output=True, text=True, errors="replace", timeout=60,
            )
            check("legacy upgrade installs the new bibo.cmd", legacy_version.returncode == 0 and f"Bibo {version}" in legacy_version.stdout)
        legacy_removed = uninstall(EXE, legacy)
        check("legacy upgraded folder uninstalls cleanly", legacy_removed.returncode == 0, f"rc={legacy_removed.returncode}")
        check(
            "legacy uninstall keeps user files and removes Bibo files",
            (legacy / "user-note.txt").is_file()
            and (legacy / "old-extra.txt").is_file()
            and not (legacy / "bibo.cmd").exists()
            and not (legacy / ".bibo-install").exists(),
        )

    if failures:
        print(f"Installer test FAILED: {len(failures)} checks failed.")
        for failure in failures:
            print("  -", failure)
        return 1
    print("Installer test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
