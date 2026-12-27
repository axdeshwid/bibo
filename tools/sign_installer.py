"""Sign dist/BiboSetup.exe with signtool and an Authenticode certificate.

Usage:

    set BIBO_SIGN_CERT=C:\\path\\to\\certificate.pfx
    set BIBO_SIGN_PASSWORD=...            (optional, for password-protected PFX)
    python tools/sign_installer.py dist\\BiboSetup.exe

Or pass the certificate path explicitly:

    python tools/sign_installer.py dist\\BiboSetup.exe certificate.pfx

The certificate and its password are never stored in the repository. Without
a certificate the installer still builds, but Windows shows an unsigned
publisher warning (SmartScreen). SignTool comes with the Windows SDK; set
BIBO_SIGNTOOL to its full path if it is not on PATH.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TIMESTAMP = "http://timestamp.digicert.com"


def find_signtool() -> str:
    override = os.environ.get("BIBO_SIGNTOOL", "").strip()
    if override:
        if Path(override).is_file():
            return override
        found = shutil.which(override)
        if found:
            return found
        raise SystemExit(f"BIBO_SIGNTOOL points to a missing file: {override}")
    found = shutil.which("signtool")
    if found:
        return found
    program_files = os.environ.get("ProgramFiles(x86)") or os.environ.get("ProgramFiles") or ""
    kits = Path(program_files) / "Windows Kits" / "10" / "bin"
    if kits.is_dir():
        candidates = sorted(kits.glob("*/x64/signtool.exe"), reverse=True)
        candidates += sorted(kits.glob("*/x86/signtool.exe"), reverse=True)
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    raise SystemExit(
        "signtool.exe was not found. Install the Windows SDK or set BIBO_SIGNTOOL "
        "to the full path of signtool.exe."
    )


def sign_exe(exe_path: Path, cert_path: Path | None = None, password: str | None = None) -> None:
    exe_path = Path(exe_path).resolve()
    if not exe_path.is_file():
        raise SystemExit(f"Installer not found: {exe_path}")
    cert_value = str(cert_path) if cert_path is not None else os.environ.get("BIBO_SIGN_CERT", "").strip()
    if not cert_value:
        raise SystemExit("Set BIBO_SIGN_CERT to the .pfx certificate path or pass it as the second argument.")
    cert = Path(cert_value).expanduser().resolve()
    if not cert.is_file():
        raise SystemExit(f"Certificate file not found: {cert}")
    secret = password if password is not None else os.environ.get("BIBO_SIGN_PASSWORD", "")
    timestamp = os.environ.get("BIBO_SIGN_TIMESTAMP", DEFAULT_TIMESTAMP).strip() or DEFAULT_TIMESTAMP
    command = [
        find_signtool(),
        "sign",
        "/fd",
        "SHA256",
        "/tr",
        timestamp,
        "/td",
        "SHA256",
        "/f",
        str(cert),
    ]
    if secret:
        command += ["/p", secret]
    command.append(str(exe_path))
    result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    if result.returncode != 0:
        raise SystemExit(f"signtool failed with exit code {result.returncode}")
    print(f"Signed: {exe_path}")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        raise SystemExit("Usage: python tools/sign_installer.py <installer.exe> [certificate.pfx]")
    exe_path = Path(argv[1])
    cert_path = Path(argv[2]) if len(argv) > 2 else None
    sign_exe(exe_path, cert_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
