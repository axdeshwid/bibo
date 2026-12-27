# GitHub language recognition (Linguist submission)

GitHub's language bar is powered by
[github-linguist/linguist](https://github.com/github-linguist/linguist). A file
extension is included in repository language statistics only when it is listed
in Linguist's `languages.yml` and the language type is `programming` or
`markup`.

## Current status

`.bibo` is not registered in Linguist yet, so GitHub ignores every `.bibo` file
in this repository. The repository language API currently returns only:

```text
Python, C#, JavaScript, Batchfile, HTML
```

The repository has 55 `.bibo` files with about 4,940 lines (about 159 KB)
alongside 69 `.py` files with about 27,729 lines (about 1.16 MB). Once Bibo is
registered, the bar will show a Bibo slice next to Python; Python remains the
largest language because the interpreter itself is written in Python.

What has been prepared:

- [x] `*.bibo linguist-detectable=true` in `.gitattributes` (takes effect after
  Linguist registration; it cannot invent a new language on its own).
- [x] Dedicated TextMate grammar repository:
  [axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar) (MIT,
  `scopeName: source.bibo`, extension `.bibo`). The same grammar is bundled
  with the VS Code extension at `tools/vscode/syntaxes/bibo.tmLanguage.json`.
- [x] Draft `languages.yml` entry in
  [`linguist/languages-entry.yml`](../linguist/languages-entry.yml).
- [x] Representative MIT-licensed samples in [`linguist/samples/`](../linguist/samples).
- [x] Filled-in pull request body in [`linguist/pr-body.md`](../linguist/pr-body.md).
- [x] Repository topics include `bibo` and the About description starts with
  "Bibo is a small programming language...".
- [x] README badge shows the Bibo version without mislabelling `.bibo` files as
  another language.

## Why the pull request is not open yet

Linguist only accepts new languages with enough real-world usage. From the
[Linguist contributing guide](https://github.com/github-linguist/linguist/blob/main/CONTRIBUTING.md):

- at least **2,000 files per extension** indexed by GitHub Code Search in the
  last year, excluding forks, for an extension that appears multiple times per
  repository (as `.bibo` does);
- a reasonable spread across unique owners and repositories; files from one
  dominant owner are filtered with `-user:<name>` during review;
- PRs for very new or hobby languages are closed.

Current usage can be checked with:

```bash
python tools/check_linguist_usage.py
python tools/check_linguist_usage.py --json
```

The script queries `extension:bibo NOT is:fork` through the GitHub code search
API and reports the count, threshold and sampled owners/repositories. The web
equivalent is:

https://github.com/search?q=extension%3Abibo+NOT+is%3Afork&type=code

At the last check (27 December 2026) the count is **57 / 2000 (2.9%)** with 3
owners in the sampled results. One owner dominates the results and some
matching projects may be unrelated code that happens to use `.bibo`; review
semantic relevance before citing them. This is still far below the threshold,
so submitting now would be rejected. Do not pad the count with artificial
files, generated copies or duplicate repositories.

## Growing genuine usage

1. Publish small, real Bibo projects and starter templates under separate
   repositories: web apps, CLI scripts, algorithm exercises, tutorials and
   course materials.
2. Encourage independent users to publish their own `.bibo` projects and keep
   the `.bibo` extension consistent.
3. Publish the language package and documentation so new users can install
   `bibo` quickly, and share project examples on the website and Bluesky.
4. Re-run `python tools/check_linguist_usage.py` after releases and track the
   count and unique owners. Aim for 2,000 indexed files spread across multiple
   owners, not just one account.

## Ready-to-run Linguist checklist (when the threshold is met)

Run these steps in a fork of `github-linguist/linguist`:

```bash
git clone https://github.com/<you>/linguist.git
cd linguist
script/bootstrap

# 1. Register the grammar as a vendored submodule.
script/add-grammar https://github.com/axdeshwid/bibo-grammar

# 2. Add the Bibo entry to lib/linguist/languages.yml, keeping keys in
#    alphabetical order. Omit language_id for now; the next command assigns it.
#    Copy the entry from linguist/languages-entry.yml.

# 3. Copy the samples (MIT licensed, from axdeshwid/bibo).
mkdir -p samples/Bibo
cp <bibo-checkout>/linguist/samples/todo_list.bibo samples/Bibo/
cp <bibo-checkout>/linguist/samples/guestbook.bibo samples/Bibo/

# 4. Assign a language_id and update generated grammar metadata.
script/update-ids

# 5. Run the test suite (or let GitHub Actions run it on the PR).
bundle exec rake test
```

Then open the pull request with the template. The filled-in draft in
[`linguist/pr-body.md`](../linguist/pr-body.md) has the right section, search
evidence link, sample license, grammar URL and color rationale. Replace the
`<SEARCH_URL>` and `<COUNT>` placeholders with the current results.

After the PR is merged, GitHub only sees the change after a new Linguist release
is deployed to GitHub.com (usually once every few months), and repository
statistics update when a new commit is pushed. Code search takes a few more
weeks to months to pick up new languages. The full process is documented in
Linguist's `docs/troubleshooting.md`.

## Important rules

- Do not add `*.bibo linguist-language=Python` (or another language); that
  mislabels the code and still does not show "Bibo". `linguist-language` can
  only select a language already present in Linguist.
- Do not remove or hide the Python implementation from statistics to make Bibo
  look bigger. The honest result is a Python + Bibo bar.
- Keep `.bibo` files as real, runnable Bibo code; Linguist review checks real
  usage across independent owners.
