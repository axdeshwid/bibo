# Packaging and distribution

Bibo ships the same release through several channels. All artifacts are built
locally with the Python standard library; no network access is needed to build
them.

## Artifacts

| Artifact | Build command | What it is |
|---|---|---|
| `dist/BiboSetup.exe` | `python tools/build_installer.py` | Windows installer with the runtime, VS Code extension and Start Menu shortcut |
| `dist/bibo-0.8.1.vsix` | `python tools/build_vscode_extension.py` (also called by the installer builder) | VS Code extension with syntax highlighting, run/REPL commands and the language server client |
| `dist/bibo_lang-2.11.0-py3-none-any.whl` | `python tools/build_package.py` | Pure-Python wheel with the `bibo` console script, runtime, standard library and tools |
| `dist/bibo_lang-2.11.0.tar.gz` | `python tools/build_package.py` | Source distribution for `pip install` from source |

The wheel and source distribution can be installed without cloning the
repository:

```bash
pip install bibo_lang-2.11.0-py3-none-any.whl
bibo --version
```

The CI `package` job builds both Python packages on every push, installs the
wheel into a clean virtual environment, checks `bibo --version` and uploads
the files as workflow artifacts. The GitHub release for a version attaches the
installer, VSIX, wheel and sdist together.

## PyPI

The project metadata in `pyproject.toml` is ready for PyPI (`name = "bibo-lang"`,
console script `bibo`, package data `lib/*.bibo`, optional `dev` extra). The
wheel and sdist built by `tools/build_package.py` have the same layout as a
setuptools build.

Publishing needs a PyPI API token or a PyPI Trusted Publisher configured for
this repository; neither is stored in the repository. Once a token is
available on the release machine, publish the two files from `dist/`:

```bash
python -m pip install --upgrade twine
twine upload dist/bibo_lang-2.11.0-py3-none-any.whl dist/bibo_lang-2.11.0.tar.gz
```

For Trusted Publishing, add a GitHub Actions workflow on release tags with
`permissions: id-token: write` and the `pypa/gh-action-pypi-publish` action
pinned to a commit SHA (workflow policy), after registering this repository and
the `pypi` environment on PyPI.

## Winget and Scoop

Ready-to-submit manifests live under `packaging/`:

- `packaging/winget/Axdesh.Bibo.yaml` (version manifest),
  `Axdesh.Bibo.installer.yaml` (installer URL, SHA-256 and switches) and
  `Axdesh.Bibo.locale.en-US.yaml` (description and metadata).
- `packaging/scoop/bibo.json` (URL, hash, silent installer arguments and
  `checkver`/`autoupdate` from the GitHub release).

The manifests point at the `v2.11.0` release asset and its SHA-256. Update the
version, URL and hash in the next release, or let `wingetcreate update` and
Scoop's `checkver` propose an update. Submitting to the public winget catalog
requires a fork of `microsoft/winget-pkgs` and a pull request from the
maintainer account; publishing a Scoop bucket needs a bucket repository. Both
external steps need credentials outside this repository, so the manifests here
are prepared and verified locally but not submitted automatically.

## Release assets

For each release, upload:

1. `dist/BiboSetup.exe`
2. `dist/bibo-<extension version>.vsix`
3. `dist/bibo_lang-<version>-py3-none-any.whl`
4. `dist/bibo_lang-<version>.tar.gz`

Record the SHA-256 of every asset in the release notes. The VS Code extension
is versioned separately (currently `0.8.0`).
