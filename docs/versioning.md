# Versioning policy

Bibo follows [Semantic Versioning 2.0.0](https://semver.org/) for releases from
`1.0.0` onward. A version has the form `MAJOR.MINOR.PATCH` (for example
`2.9.0`). The current release line is `2.11.x`.

The rule is simple: **the version number describes compatibility, not how many
commits or how exciting a change is.**

| Part | When it increases | Meaning for users |
|---|---|---|
| **MAJOR** (`X.0.0`) | A change breaks existing Bibo programs, data or workflows | Existing code, sessions or install scripts may need to be updated. The release notes must list breaking changes and how to migrate. |
| **MINOR** (`x.Y.0`) | New backward-compatible feature or API | Existing programs keep working without edits. New behavior is additive or opt-in. |
| **PATCH** (`x.y.Z`) | Backward-compatible bug or security fix | Existing programs keep working. No new public feature is added. |

## What counts as MAJOR

Use a major release when any of these happens:

- Language syntax or semantics change in a way that old programs cannot run unchanged.
- A standard library function changes its return type, required arguments, error behavior or defaults in a way that breaks existing code. Example: `sqlite.query` returning BLOBs as bytes instead of decoded text.
- A security or default behavior change requires existing applications to be edited. Example: `web.sessions` requiring an explicit secret of at least 32 characters and invalidating old session files.
- `web.fetch` starts rejecting inputs or responses that it used to accept.
- A CLI command or flag is removed, renamed or changed incompatibly.
- The Windows installer or uninstaller changes its folder rules, registry contract, shortcut behavior or file layout incompatibly.
- The minimum supported Python version is raised.
- A deprecated feature is removed.

Breaking changes are still allowed in a major release, but they must be clearly
listed in the `Breaking changes` section of `CHANGELOG.md` and in the release
notes, with migration steps.

## What counts as MINOR

Use a minor release for additive, backward-compatible work:

- A new language feature that does not change the meaning of existing programs.
- A new standard library module or function, or a new optional parameter whose default preserves the old behavior.
- A new CLI command or option.
- New web/installer features that do not require existing projects to change.
- A new Python version in the test matrix, or supported platform addition.
- Deprecating something while it still works and warning users. The removal itself comes later in a major release.

## What counts as PATCH

Use a patch release for fixes that preserve the public contract:

- A bug fix that makes the implementation match the documentation.
- A security fix that closes a hole without breaking valid existing programs. If a secure fix must break existing behavior, it is a MAJOR release instead, or the new secure behavior must be optional until a major release.
- Documentation, example or error-message corrections that ship with the code.
- A behavior-preserving performance improvement or internal refactor.

## What does not need a Bibo version bump

Changes that are not part of the installed language product stay in
`[Unreleased]` until they ship with a real release:

- Website copy and blog posts, which are deployed independently.
- CI configuration, tests, benchmarks, release tooling and repository housekeeping.
- Documentation-only changes.

They still get committed and tested, but they do not justify a new version
number on their own. Do not bump the version for every commit or every small
fix; release when there is a coherent, user-visible reason.

The VS Code extension has its own SemVer number (currently `0.8.0`). Its
rules are the same: MAJOR for breaking commands/settings/activation behavior,
MINOR for new features, PATCH for fixes. A Bibo major release does not
automatically require an extension major release.

## Recent decisions

| Change | Version | Why |
|---|---|---|
| `1.0.0` -> `1.1.0` | MINOR | Blog, website redesign, installer wizard, file icon and repository layout; existing language code stayed compatible. |
| `1.1.0` -> `2.0.0` | MAJOR | Session secret and session file format changed; `web.fetch` restrictions; generic default 500 page; SQLite BLOB return type changed; installer refuses non-empty foreign folders. |
| `2.2.0` -> `2.9.0` | MINOR | Python bridge and systems modules (`py`, `process`, `net`, `native`), production `web.serve`, `gui`/`media`/`game`/`numeric`, project tools (`bibo new`, `bibo doctor`, `bibo build`), VM debugger/profiler and extended fuzzing; existing programs and defaults stay compatible. |
| `2.9.0` -> `2.10.0` | MINOR | Desktop IDE, offline guides, Python API browser, REPL commands and compatible runtime optimizations. |
| `2.10.0` -> `2.11.0` | MINOR | Profiling both engines, lazy ranges, SQLite batches and IDE updates. |
| `2.1.0` -> `2.2.0` | MINOR | `bibo lint`, project test files with built-in assertions, package folders and dotted imports, the browser playground and wheel/sdist packaging; existing imports and programs stay compatible. |
| `2.0.0` -> `2.1.0` | MINOR | Structured error values and `raise`, binary `files` helpers, `bibo fmt`, `bibo lsp`, REPL continuations, fuzzing and lint CI; existing programs and catch-string behavior stay compatible. |
| New `web` helper with an optional default parameter | MINOR | Additive, old calls still work. |
| Fix a typo in an error message | PATCH | No behavior or API change. |
| Add a benchmark test or CI job | No Bibo bump | Not part of the shipped language API. |

The `0.x` releases before `1.0.0` were exploratory: a `0.x` minor bump could
include breaking changes. That is no longer the rule after `1.0.0`.

`2.0.0` was briefly published as `1.2.0`. It was moved to `2.0.0` because the
changes above are breaking; keeping `1.2.0` would have broken the promise that
`1.x` minor releases are backward compatible.

## Release checklist

1. Keep changes under `## [Unreleased]` in `CHANGELOG.md` and classify each one using the table above.
2. Choose the next version from the highest-risk change in the release: any breaking change means MAJOR, otherwise any new feature means MINOR, otherwise PATCH.
3. Update version strings together: `bibo/__init__.py`, `pyproject.toml`, tests that assert the version, `CHANGELOG.md` (dated section, `Breaking changes` for major), release notes in `docs/github/release-vX.Y.Z.md`, README/README.tr and `SECURITY.md` supported line.
4. For a user-facing major or minor release, update the blog post metadata in `docs/website/site.bibo` and its social card, then build the site and run `python tools/check_site.py _site --external`.
5. Run the release checks: `python tools/quality_check.py`, `python -m unittest`, `python tools/self_check.py`, `python tools/release_check.py --tests --installer`, and on Windows `python tools/test_installer.py`. Run `python tools/benchmarks/run_runtime_benchmarks.py` and `python tools/benchmarks/check_regression.py` when performance-sensitive code changed.
6. Commit, push, wait for CI (Ubuntu, Windows, macOS, VS Code Extension Host and performance gate) to pass, build `dist/BiboSetup.exe` and the VSIX, and record their SHA-256 hashes.
7. Create the immutable tag `vX.Y.Z` and GitHub release, upload the assets, verify the published hashes, update the repository About description and check the live website.
8. Never move or delete a published tag once users have it. If a release is wrong after publication, keep the tag, mark it as deprecated or yanked, and issue the corrected version as a new release. Before a wide announcement, a mis-numbered release may be renumbered once with an explicit note in the changelog and release notes (as was done for `2.0.0`).

See [`CHANGELOG.md`](../CHANGELOG.md) for the history and
[`CONTRIBUTING.md`](../CONTRIBUTING.md) for how to propose changes. Turkish
edition: [`tr/surumlendirme.md`](tr/surumlendirme.md).
