# Security policy

## Supported versions

Security fixes are applied to the latest release line (currently 2.11.x). Please upgrade to the latest release before reporting a problem.

## Reporting a vulnerability

Do not open a public issue for security problems. Use GitHub's private vulnerability reporting:

https://github.com/axdeshwid/bibo/security/advisories/new

Please include:

- the affected Bibo version (`bibo --version`);
- the component, such as the interpreter, standard library, web toolkit, Windows installer or VS Code extension;
- steps to reproduce the problem;
- the impact and any suggested fix.

You should get an initial response within a few days. Fixes are released as soon as practical, and reporters are credited unless they prefer otherwise.

## Scope

In scope:

- the Bibo interpreter, compiler and virtual machine in `bibo/`;
- the standard library in `bibo/lib/`;
- the web toolkit (`bibo/websupport.py`, `bibo/webtemplate.py`, `bibo/lib/web.bibo`);
- the Windows installer and uninstaller in `tools/installer/`;
- the VS Code extension in `tools/vscode/`.

Out of scope: vulnerabilities in Python, VS Code, GitHub or other third-party software, and denial of service caused by running untrusted Bibo programs that the user chose to run.
