# Bibo 2.10.0

[Download BiboSetup.exe for Windows](https://github.com/axdeshwid/bibo/releases/download/v2.10.0/BiboSetup.exe) · [Türkçe](https://github.com/axdeshwid/bibo/blob/v2.10.0/docs/github/release-v2.10.0-tr.md) · [IDE guide](https://github.com/axdeshwid/bibo/blob/v2.10.0/docs/ide.md)

## Start a project

Run Windows Setup, open **Bibo IDE** from the Bibo folder in the Start menu and select **New Project**. Press F5 to run the starter. Use **Open Folder** to work on an existing project.

- The desktop IDE includes tabs, project search, formatting, breakpoints, single stepping and a terminal.
- Browse the offline manual with `bibo docs` and the Python API with `bibo docs api`. Both the installer and Python packages include the manual.
- Run `bibo repl` for interactive sessions with `:help`, `:vars` and `:quit`.
- Startup, the fast backend, template rendering, SQLite row conversion, web requests and VM execution have performance improvements.
- The bilingual website, playground, blog and example apps have a new design.

Python 3.10 or later is required. The IDE uses Tkinter. The VS Code extension is versioned independently and stays at 0.8.0. The test suite has 873 tests.

## Packages

Install the wheel with `python -m pip install bibo_lang-2.10.0-py3-none-any.whl`. The source distribution is available as a tarball. Verify the installed version with `bibo --version`.

## File verification

| File | SHA-256 |
| --- | --- |
| BiboSetup.exe | `5880f393365eab95df39c366fa5f0f19e41e7eb258b851c93369365ab82d0027` |
| bibo-0.8.0.vsix | `afc1c6bf4f541fdf919ac70f11ff8528387ed2426f467ced4901f566af84dcb4` |
| bibo_lang-2.10.0-py3-none-any.whl | `3324fa3766f2004b004294c43d3f108d315584b7bb72c5193b3c708df8a19096` |
| bibo_lang-2.10.0.tar.gz | `9a5a4a6225b7477e4bbfe04f86e7b042d483b99ee901c961a4283721b88e4c0f` |
