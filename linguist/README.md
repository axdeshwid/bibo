# Linguist submission package

This folder contains the ready-to-submit pieces for adding Bibo to
[github-linguist/linguist](https://github.com/github-linguist/linguist):

| File | Purpose |
|---|---|
| `languages-entry.yml` | Draft entry for `lib/linguist/languages.yml` |
| `samples/todo_list.bibo` | Representative console program (MIT, from `examples/todo_list.bibo`) |
| `samples/guestbook.bibo` | Representative `web` app with routes, templates and storage (MIT, from `examples/web/guestbook.bibo`) |
| `pr-body.md` | Filled-in pull request body with placeholders for the search URL and count |

The dedicated grammar repository is
[axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar).

Read [`docs/linguist-submission.md`](../docs/linguist-submission.md) (Turkish:
[`docs/tr/linguist-basvurusu.md`](../docs/tr/linguist-basvurusu.md)) before
opening the PR. Do not submit until `python tools/check_linguist_usage.py`
shows the 2,000-file threshold with a healthy spread across independent
owners; Linguist closes PRs for very new languages that do not meet the usage
requirements.
