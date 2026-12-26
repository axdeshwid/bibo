# Project website

Bibo has a static website at **https://axdeshwid.github.io/bibo/**.

The website is built by Bibo itself. `website/site.bibo` is a Bibo program
that reads this repository, fills the templates in `website/templates/` with
Bibo's own template engine and writes the static files to `_site/`. GitHub
Pages then serves those files. There is no separate Python site generator.

## What the site shows

- **Home:** current version, project numbers, a short web sample, speed and
  ease highlights, website previews and the latest release.
- **Releases (`timeline.html`):** every entry read from `CHANGELOG.md`.
- **Web showcase (`showcase.html`):** every website release with a live
  browser preview, a feature list and a tabbed source browser. The v0.8.0
  first web module, the v0.9.0 Bibo Notes website, the v0.10.0
  `bibo-website` entry and the v0.12.0 `web-hardening` entry are included.
  The v0.10.0 preview explains the build pipeline itself (repository ->
  `site.bibo` -> templates -> `_site/`) with real template and output
  samples, and its code browser lists `website/site.bibo` and the seven
  main HTML templates. The v0.12.0 preview shows body limits, CSRF tokens,
  `for-else` and password helpers, with the notes app, `web.bibo` and
  `files.bibo` as sources.
- **Comparisons (`comparisons.html`):** the speed table from
  `benchmarks/results/` and the ease comparison from `comparisons/`.
- **Learn (`learn.html`):** a small language tour.

Previews under `showcase/<slug>/` are static demos that run entirely in the
browser, so they work on GitHub Pages without a server. The real apps live in
`examples/web/` and run with `bibo serve examples/web/notes_site.bibo 8080`.

## Files

- `website/site.bibo`: the whole site builder, written in Bibo. It uses
  `files` to read, copy and write files, `json.parse` to read benchmark
  results, `web.render_file` to fill the templates and `web.today` for the
  sitemap date. It also contains `showcase_entries()`, the list of web
  releases shown on the showcase page.
- `website/templates/`: every page template: `base.html`, `index.html`,
  `timeline.html`, `showcase.html`, `comparisons.html`, `learn.html`,
  `404.html`, and the preview pages `previews/hello-site.html`,
  `previews/notes.html`, `previews/bibo-website.html` and
  `previews/web-hardening.html`.
- `website/assets/`: shared CSS, JavaScript, logo and favicon.
- `website/previews/notes/preview.js`: the browser-side script for the static
  Notes preview. The Notes preview HTML shell is
  `website/templates/previews/notes.html`; it uses the real example's
  stylesheet, which the builder copies.
- `.github/workflows/pages.yml`: runs
  `python -m bibo run website/site.bibo build _site` and deploys `_site` with
  the official GitHub Pages actions.

All HTML pages, including the preview shells, are rendered by Bibo templates.
The comparison pages read the current `benchmarks/results/v1.0.0-python.json`
and `v1.0.0-vm.json` files; the fast-backend rows use the `bibo` launcher.
CSS and JavaScript stay static assets, as on any static website.

## Build it yourself

From the project root:

```bash
bibo run website/site.bibo                 # build _site
bibo run website/site.bibo build _site     # the same, with explicit arguments
```

From a source checkout without installing the `bibo` command, use
`python -m bibo run website/site.bibo build _site` or, on Windows,
`bibo.cmd run website/site.bibo build _site`.

To look at the result locally, serve the `_site` folder with any static
server, for example `python -m http.server 8000 --directory _site`, then open
`http://127.0.0.1:8000/`. The generated `_site/` folder is ignored by git.

## How to add a future website release

1. Put the new runnable app in the repository, for example
   `examples/web/<name>_site.bibo` with its templates and static files.
2. Add a preview template at `website/templates/previews/<name>.html`. Keep it
   self-contained: no CDNs and no external requests. It is rendered with
   `version`, `github`, `site_url`, `open_braces`, `close_braces`, `py_lines`
  and `tests` values.
3. Add one entry to `showcase_entries()` in `website/site.bibo` with the
   version, date, slug, title, tagline, summary, tags, highlights,
   `code_version`, `preview_template` and `sources` (`name` and `path` in the
   repository). The builder copies every source under `code/<code_version>/`,
   adds a code browser tab and stops with a clear error when a source file or
   preview template is missing.
4. Add any new static file copies to `build_site()` in `website/site.bibo`.
5. Update `CHANGELOG.md`. The release timeline, the test count and the latest
   release box are read from it automatically.
6. Build and test:

   ```bash
   bibo run website/site.bibo build _site
   bibo test website -v
   ```

7. Commit and push to `main`. The Website workflow rebuilds the site with
   Bibo and deploys it automatically.

`tests/test_website.py` builds the site with `website/site.bibo` in a
temporary folder and checks the pages, local links, showcase previews and
copied sources, timeline and benchmark numbers, preview scripts, personal
data and the Pages workflow. `tools/release_check.py` also validates the
release files and numbers before a release.

## Why Bibo?

The site is a working Bibo project: it reads files, parses JSON, builds HTML
with templates, escapes values and writes folders and files with the same
standard library that Bibo programs use. Building it grew the `files` module
(`make_dir`, `list_dir`, `copy`, `remove`) and the `web` module (`json_parse`,
`escape`, `today`), so the website is both documentation and a test bed for
the language.
