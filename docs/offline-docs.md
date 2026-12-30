# Offline manual and Python API docs (`bibo docs`)

Bibo's own documentation is in Markdown under `docs/` (English) and `docs/tr/`
(Turkish), plus `README.md` and `README.tr.md`. `bibo docs` turns those files
into a local, searchable manual and `bibo docs api` shows the Python API of the
`bibo` package. Both commands need only Python 3.10+ and the standard library:
there is no Sphinx, no third-party Markdown package and no internet connection.

## Quick start

```bash
bibo docs                      # serve the manual on 127.0.0.1 and open the browser
bibo docs --lang tr            # start with the Turkish home page
bibo docs --no-browser         # print the URL; open it yourself
bibo docs --search debugger    # search from the terminal
bibo docs api                  # browse the Python modules of the bibo package
bibo docs api runtime          # open one module directly
bibo docs --build manual-site  # write a static offline manual (no server needed)
```

From a source checkout without installing, use `python -m bibo docs` instead of
`bibo docs`.

## `bibo docs`: the offline manual

`bibo docs` loads the guides when it starts and serves them from a small HTTP
server bound to `127.0.0.1`. It prints the address (for example
`http://127.0.0.1:54321/`) and opens the default browser unless
`--no-browser` is given. Press `Ctrl+C` in the terminal to stop it.

Pages and navigation:

- `/` redirects to `/en/`. English pages live at `/en/<slug>` and Turkish pages
  at `/tr/<slug>`.
- The home page of each language is the README. The remaining pages come from
  `docs/*.md` and `docs/tr/*.md`; their titles are the first Markdown heading
  (or the file name when there is no heading).
- A sidebar lists every guide in the current language, a table of contents is
  added when a page has at least two level-2 or level-3 headings, and
  previous/next links follow the sidebar order.
- Relative links between guides (`language.md`, `tr/getting-started.md`,
  `README.tr.md`, anchors such as `language.md#operators`) are rewritten to
  manual routes. Links to other repository files (`examples/`, `tools/`,
  `CHANGELOG.md`, ...) open the matching GitHub page. External links are left
  unchanged.
- The language buttons switch between English and Turkish. If the same slug
  exists in the other language it opens that page; otherwise it opens the other
  language's home page.
- The search box runs a server-side search. The Turkish search fold treats
  `I`, `İ` and `ı` as the same letter and `ç`, `ğ`, `ö`, `ş`, `ü` as their
  ASCII counterparts, so typing `hata ayiklama` finds `hata ayıklama`.

When the page is stopped with `Ctrl+C`, the server closes the socket. Starting
it again on the default port `0` picks a new free port.

### Markdown support

The manual uses Bibo's own renderer in `bibo/markdown.py`, which covers the
Markdown used by the Bibo docs:

- ATX headings (`#` to `######`) with stable anchor ids, paragraphs, hard line
  breaks (two trailing spaces or a trailing backslash) and horizontal rules;
- fenced code blocks with an optional language class (```` ```bibo ````), all
  HTML-escaped;
- pipe tables with header alignment (`:---`, `---:`, `---:`) and pipes inside
  inline code such as `` `|` ``;
- ordered and unordered lists, nested lists, continuation lines and task list
  checkboxes (`- [ ]`, `- [x]`);
- blockquotes with nested Markdown, inline code, bold, italic, strikethrough,
  links, images, autolinks (`<https://...>`) and bare URLs;
- raw HTML lines such as `<details>`, `<summary>` and `</details>`, which the
  Turkish testing guide uses for collapsible solutions. Markdown between those
  lines is still rendered normally.

All HTML in code spans, code blocks, headings and search snippets is escaped.
The documentation files themselves are trusted local files, so raw HTML lines
are passed through unchanged.

### Search from the terminal

```bash
bibo docs --search "native ffi"
bibo docs --search "hata ayıklama" --lang tr
```

- All terms must appear somewhere in the page title, a heading or the body
  (case-insensitive, Turkish-aware). Title matches score higher than heading
  matches, which score higher than body matches.
- Each hit prints the language/slug, page title, repository path and a short
  snippet with the matched text.
- Exit code is `0` when there are matches and `1` when there are none, so the
  command can be used in scripts. Unknown options and a missing query exit with
  `2`.
- `--lang en` or `--lang tr` limits the search to one language; without it both
  languages are searched.

### Static export

```bash
bibo docs --build site
bibo docs --build site --force
```

`--build DIR` writes a complete static manual; it does not start a server.

- `DIR` must be missing or empty. With `--force`, existing files are
  overwritten in place.
- Output layout: `index.html` (redirects to `en/index.html`), `en/*.html`,
  `tr/*.html`, `style.css`, `search.html`, `search-index.js`.
- `search.html` works without a server and without internet: it loads
  `search-index.js` with a `<script>` tag (so `file://` is enough) and filters
  pages in the browser. It has a language selector and the same multi-term
  matching as the terminal search.
- All links between exported pages are relative. Links to non-document
  repository files point to GitHub, as in the server.

### Options

| Option | Meaning |
|---|---|
| `--lang en\|tr` | Start language for the server (default `en`); also filters `--search` |
| `--port N` | Port for the local server, `0` to `65535` (default `0`: any free port) |
| `--no-browser` | Do not open the default browser |
| `--docs-dir DIR` | Use another folder containing `*.md` (and an optional `tr/` folder) instead of the bundled docs |
| `--build DIR` | Write a static manual to `DIR` instead of serving |
| `--force` | Allow `--build` to write into a non-empty folder |
| `--search QUERY` | Search from the terminal; cannot be combined with `--build` |
| `-h`, `--help` | Show the command help |

The server and the build use the docs folder next to the installed `bibo`
package (or next to the source checkout). If that folder is missing, pass
`--docs-dir`.

## `bibo docs api`: Python API reference

`bibo docs api` is the Bibo equivalent of Python's Module Docs: a local
browser for the Python source modules of the `bibo` package itself. It is not
a reference for Bibo's own standard library (`math`, `web`, `text`, ...); for
those see the [offline manual](#bibo-docs-the-offline-manual) and
[`language.md`](language.md).

```bash
bibo docs api              # module index
bibo docs api runtime      # open bibo.runtime directly
bibo docs api --port 8123 --no-browser
```

What it shows:

- The index lists every module found in the `bibo` package with the first line
  of its docstring.
- A module page shows its docstring, public functions and public classes with
  signatures and docstrings, plus a link to the source file on GitHub. Methods
  defined on each class are listed with their signatures and docstrings.
  Private names (starting with `_`) and inherited methods are omitted.
- Page URLs are `/api` and `/api/<module>` (`.html` is accepted too). The
  `/style.css` route is shared with the manual.
- The API server also serves the offline manual on the same port, so the
  **Manual** link in the header opens the manual directly without starting a
  second server. If the docs folder is unavailable, the API pages still work
  and manual routes return `404`.

Security and limits:

- The server binds to `127.0.0.1` only. There is no write endpoint and no
  arbitrary file access: module names are looked up against the package module
  list, so a path such as `/api/../../secret` returns `404`.
- Pages are generated from docstrings and `inspect.signature`; the local file
  path of the installed package is never shown. The **Source** link points to
  `github.com/axdeshwid/bibo`.
- Importing every module for the index is fast for the small `bibo` package.
  Third-party packages are not imported, so the long stalls that `pydoc` can
  hit on large packages such as NumPy do not apply here.
- API pages are available only from the server; the static manual export
  contains the Markdown guides, not the API pages.

## Architecture

- `bibo/markdown.py`: self-contained Markdown renderer (`render_markdown`,
  `slugify`, `html_to_text`). It returns HTML, the page title, heading anchors
  and plain text for search.
- `bibo/manual.py`: `DocCatalog` loads and searches the pages, rewrites links,
  renders HTML pages and the search page; `ManualServer` serves them on a
  background thread or the main loop; `build_static_site` writes the static
  export; `run_docs_command` implements the CLI options.
- `bibo/apidocs.py`: generates API pages from `pkgutil`/`inspect` and serves
  them with the manual on the same loopback port.

The commands are wired into `bibo/__main__.py` (`bibo docs`, `bibo docs api`),
so they work the same from a checkout (`python -m bibo docs`) and from an
installation (`bibo docs`).

## Related tools

- `bibo ide` opens a Tkinter editor, shell and debugger with a **Help -> Bibo
  Manual** entry that starts this manual; see [docs/ide.md](ide.md).
- `bibo repl` starts the interactive shell; see
  [`language.md`](language.md#interactive-mode-repl).
- `bibo profile` and `bibo debug` report and step through programs; see
  [docs/debug-profile.md](debug-profile.md).
