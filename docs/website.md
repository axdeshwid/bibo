# Project website

Bibo has a static website at **https://axdeshwid.github.io/bibo/**.

The website is built by Bibo itself. `docs/website/site.bibo` is a Bibo program
that reads this repository, fills the templates in `docs/website/templates/` with
Bibo's own template engine and writes the static files to `_site/`. GitHub
Pages then serves those files. There is no separate Python site generator.

The site is bilingual. English pages live at the root (`index.html`,
`timeline.html`, `showcase.html`, `comparisons.html`, `learn.html`,
`404.html`) and the Turkish edition lives under `tr/` with the same page
names. Every page has a language switch in the navigation bar; the
Turkish pages use their own templates in `docs/website/templates/tr/` and
share the same data, assets, previews and copied showcase sources.

The whole site uses Bibo's own developer-blog design system from
`docs/website/assets/release.css`. Main pages extend `base.html` and load
`release.css` plus `site.css`: a compact sticky header with the Bibo logo and
pill navigation, a circular theme switch, Manrope body text, Space Grotesk
display headings, teal and mint accents, rounded cards, dark syntax-colored
code blocks and a dark teal footer. `release-theme.js` stores the
Light/Dark/System choice once for the main site and the blog.

## What the site shows

- **Home:** current version, project numbers, a short web sample, speed and
  ease highlights, website previews and the latest release (English at
  `index.html`, Turkish at `tr/index.html`).
- **Releases (`timeline.html`):** every entry read from `CHANGELOG.md`.
- **Blog (`blog/index.html`, `tr/blog/index.html`):** a separate blog landing
  page with the Bibo Blog header and theme switch, a short hero
  (`[ Bibo Blog ]` kicker, Space Grotesk headline and Manrope summary), three
  pill links and a card-based **Latest posts** list. It currently lists
  **Announcing Bibo 1.0.0** (`26 Dec 2026`) and **Bibo 1.0.0 duyuruldu**
  (`26 Ara 2026`) in English and Turkish.
- **Release post (`blog/2026/12/26/Bibo-1.0.0/`,
  `tr/blog/2026/12/26/Bibo-1.0.0/`):** the release announcement as a
  date-based blog post with a soft teal hero band: a back link to the blog, a
  release kicker, a Space Grotesk title, a short summary and the author line.
  Below it sits a readable Manrope article with Space Grotesk section
  headings, teal links, syntax-colored code blocks in rounded panels, bullet
  lists and a dark teal footer. The fonts are self-hosted in `assets/fonts/`
  (Manrope and Space Grotesk woff2 files with their OFL license texts),
  `assets/release-theme.js` switches the theme and saves it in local storage,
  and the footer icons are in `assets/icons/`. The post includes Open Graph and
  Twitter `summary_large_image` tags that point to the 1200x630 social card
  `assets/release-v1.0.0-card.png`, so posting the English link to Bluesky
  shows the card with the teal `[B]` logo, the **Bibo 1.0.0** title and the
  tagline. The old `releases/v1.0.0.html` and `tr/releases/v1.0.0.html` pages
  redirect to the blog post and keep the card tags for old links. The main
  site navigation has a **Blog** link, the home page latest-release box has a
  **Bibo Blog** button and the sitemap lists the blog index and both post URLs.
- **Web showcase (`showcase.html`):** every website milestone with a live
  browser preview, a feature list and a tabbed source browser. Each card keeps
  the version that introduced the web feature, not the current release: the
  v0.8.0 first web module, the v0.9.0 Bibo Notes website, the v0.10.0
  `bibo-website` entry and the v0.12.0 `web-hardening` entry are all included
  in v1.0.0. The home page version pill, footer and timeline latest badge are
  read from `bibo/__init__.py` when the site is built.
  The v0.10.0 preview explains the build pipeline itself (repository ->
  `site.bibo` -> templates -> `_site/`) with real template and output
  samples, and its code browser lists `docs/website/site.bibo` and the seven
  main HTML templates. The v0.12.0 preview shows body limits, CSRF tokens,
  `for-else` and password helpers, with the notes app, `web.bibo` and
  `files.bibo` as sources. The Turkish pages translate the showcase
  titles, summaries, tags and highlights from `showcase_translations()`
  in `site.bibo`; the browser previews themselves stay the same static
  demos.
- **Comparisons (`comparisons.html`):** the speed table from
  `tools/benchmarks/results/` and the ease comparison from `docs/comparisons/`.
- **Learn (`learn.html`, `tr/learn.html`):** a small language tour.

Previews under `showcase/<slug>/` are static demos that run entirely in the
browser, so they work on GitHub Pages without a server. The real apps live in
`examples/web/` and run with `bibo serve examples/web/notes_site.bibo 8080`.

## Files

- `docs/website/site.bibo`: the whole site builder, written in Bibo. It uses
  `files` to read, copy and write files, `json.parse` to read benchmark
  results, `web.render_file` to fill the templates and `web.today` for the
  sitemap date. It also contains `showcase_entries()`, the list of web
  releases shown on the showcase page, `showcase_translations()` with the
  Turkish showcase text, and the `link_values()` helpers for English,
  Turkish and 404 pages. `build_site()` writes both language trees and
  lists both in `sitemap.xml`.
- `docs/website/templates/`: every page template: `base.html`, `index.html`,
  `timeline.html`, `showcase.html`, `comparisons.html`, `learn.html`,
  `404.html`, `blog-index.html`, `release-v1.0.0.html`,
  `release-redirect.html`, the Turkish templates in `tr/` (`base.html`,
  `index.html`, `timeline.html`, `showcase.html`, `comparisons.html`,
  `learn.html`, `404.html`, `blog-index.html`, `release-v1.0.0.html`), and
  the preview pages `previews/hello-site.html`, `previews/notes.html`,
  `previews/bibo-website.html` and `previews/web-hardening.html`. The blog
  index and `release-v1.0.0.html` templates are full standalone documents
  (they do not extend `base.html`) so the blog keeps its own header, theme
  switch and footer; `release-redirect.html` is the small redirect page used
  by both `/releases/v1.0.0.html` URLs.
- `docs/website/assets/`: shared CSS, JavaScript, logo, favicon, the
  `release-v1.0.0-card.png` social card, `release.css` (the shared Bibo header,
  theme variables, fonts, blog landing cards, release post hero and dark teal
  footer), `site.css` (cards, hero, stats, showcase, tables, timeline, code
  browser and snippets for the main pages in the same palette), `release-theme.js`,
  `icons/` (`github.svg`, `bluesky.svg`) and `fonts/` (Manrope and Space
  Grotesk woff2 subsets plus `OFL-Manrope.txt` and `OFL-SpaceGrotesk.txt`). The
  card is 1200x630 with a dark teal gradient, the `[B]` logo on the left and
  the **Bibo 1.0.0** title and tagline on the right.
- `docs/website/previews/notes/preview.js`: the browser-side script for the static
  Notes preview. The Notes preview HTML shell is
  `docs/website/templates/previews/notes.html`; it uses the real example's
  stylesheet, which the builder copies.
- `.github/workflows/pages.yml`: runs
  `python -m bibo run docs/website/site.bibo build _site` and deploys `_site` with
  the official GitHub Pages actions.

All HTML pages, including the Turkish pages and the preview shells, are
rendered by Bibo templates. `site.js` switches the copy-button messages
according to the page language.
The comparison pages read the current `tools/benchmarks/results/v1.0.0-python.json`
and `v1.0.0-vm.json` files; the fast-backend rows use the `bibo` launcher.
CSS and JavaScript stay static assets, as on any static website.

## Build it yourself

From the project root:

```bash
bibo run docs/website/site.bibo                 # build _site
bibo run docs/website/site.bibo build _site     # the same, with explicit arguments
```

From a source checkout without installing the `bibo` command, use
`python -m bibo run docs/website/site.bibo build _site` or, on Windows,
`bibo.cmd run docs/website/site.bibo build _site`.

To look at the result locally, serve the `_site` folder with any static
server, for example `python -m http.server 8000 --directory _site`, then open
`http://127.0.0.1:8000/`. The generated `_site/` folder is ignored by git.

## How to add a future website release

1. Put the new runnable app in the repository, for example
   `examples/web/<name>_site.bibo` with its templates and static files.
2. Add a preview template at `docs/website/templates/previews/<name>.html`. Keep it
   self-contained: no CDNs and no external requests. It is rendered with
   `version`, `github`, `site_url`, `open_braces`, `close_braces`, `py_lines`
  and `tests` values.
3. Add one entry to `showcase_entries()` in `docs/website/site.bibo` with the
   version, date, slug, title, tagline, summary, tags, highlights,
   `code_version`, `preview_template` and `sources` (`name` and `path` in the
   repository). Add the Turkish title, tagline, summary, tags and highlights
   to `showcase_translations()` for the `tr/` pages. The builder copies every
   source under `code/<code_version>/`, adds a code browser tab and stops
   with a clear error when a source file or preview template is missing.
4. Add any new static file copies to `build_site()` in `docs/website/site.bibo`.
   Keep new page templates in both `docs/website/templates/` and
   `docs/website/templates/tr/` so the two editions stay in sync.
5. Update `CHANGELOG.md`. The release timeline, the test count and the latest
   release box are read from it automatically.
6. Build and test:

   ```bash
   bibo run docs/website/site.bibo build _site
   bibo test website -v
   ```

7. Commit and push to `main`. The Website workflow rebuilds the site with
   Bibo and deploys it automatically.

`tests/test_website.py` builds the site with `docs/website/site.bibo` in a
temporary folder and checks the English and Turkish pages, language
switches, local links, showcase previews and copied sources, timeline and
benchmark numbers, preview scripts, personal data and the Pages workflow. `tools/release_check.py` also validates the
release files and numbers before a release.

## Why Bibo?

The site is a working Bibo project: it reads files, parses JSON, builds HTML
with templates, escapes values and writes folders and files with the same
standard library that Bibo programs use. Building it grew the `files` module
(`make_dir`, `list_dir`, `copy`, `remove`) and the `web` module (`json_parse`,
`escape`, `today`), so the website is both documentation and a test bed for
the language.
