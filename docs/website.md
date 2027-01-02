# Project website

Bibo has a static website at [Bibo](https://axdeshwid.github.io/bibo/).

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

In both languages, use **Bibo vX.Y.Z** for a default-engine run and
**Bibo VM vX.Y.Z** for a virtual machine run. **Python X.Y** identifies
a separate Python program. Explain code generation and the CPython version
in the methodology. Keep mobile `data-title` values aligned with table headers.
The homepage counts lines in `bibo/lib/*.bibo` and lists the desktop runtime
requirement next to the download link.

The main site and the blog share a design system in
`docs/website/assets/release.css`. Main pages extend `base.html` and load
`release.css` plus `site.css`. The home page pairs the Bibo island illustration
with links to the playground and the tagged release. Shared navigation and
footer templates keep both languages and all article pages in sync. On narrow
screens the navigation opens with a button and closes with Escape. With
JavaScript disabled the links remain visible. `release-theme.js` stores the
Light/Dark/System choice once for the main site and the blog. Every page also
starts with a slim development counter strip showing days, hours, minutes and
seconds since 25 December 2026 (UTC+3); `dev-counter.js` updates it every
second from the `data-start` timestamp, and `site.bibo` renders a build-time
fallback so the counter still shows sensible values without JavaScript.

The homepage uses the v2.11.0 release figures while the site-building preview
measures the local source tree. The test count comes from the release notes in
the changelog. The greeting opens at `playground.html#hello`. On desktop the
editable source and output sit side by side. They stack on small screens.
Use Ctrl+Enter or Command+Enter to run, and Reset to restore the example.
A failed runtime download offers a retry without losing the edited code.

## What the site shows

- **Home:** current version, release figures, a runnable greeting, speed and
  ease highlights, website previews and the latest release (English at
  `index.html`, Turkish at `tr/index.html`).
- **Playground (`playground.html`, `tr/playground.html`):** a browser editor
  and output box that run small Bibo programs with a pinned Pyodide build from
  jsDelivr. `build_site()` writes `assets/playground-sources.json` from the
  `bibo/*.py` and `bibo/lib/*.bibo` files; `assets/playground.js` loads that
  bundle into Pyodide's virtual file system and calls `bibo.run` in the page.
- **Releases (`timeline.html`):** every entry read from `CHANGELOG.md`.
- **Blog (`blog/index.html`, `tr/blog/index.html`):** a separate blog landing
  page with the Bibo Blog header and theme switch, a short hero
  (`[ Bibo Blog ]` kicker, Manrope headline and Manrope summary), three
  quick links and a chronological **Latest posts** list. The list is generated from
  `blog_posts()` in `site.bibo`; it currently shows **Bibo 2.2.0: linter, project tests, packages and a
  playground** (`27 Dec 2026`), **Bibo 2.1.0: formatter, language server and
  structured errors** (`27 Dec 2026`), **Bibo 2.0.0: a security and reliability
  release** (`27 Dec 2026`) and **Announcing Bibo 1.0.0**
  (`26 Dec 2026`), with Turkish versions on the `tr/` side. Every post page
  includes Open Graph and Twitter `summary_large_image` tags, a canonical URL,
  JSON-LD `BlogPosting` data and an RSS discovery link.
- **Release posts (`blog/YYYY/MM/DD/Slug/`, `tr/blog/YYYY/MM/DD/Slug/`):**
  date-based posts with a soft teal hero band, a Manrope title, a short
  summary, an author line, a readable Manrope article with syntax-colored code,
  and the shared footer. The fonts are self-hosted in `assets/fonts/`
  (Manrope and Space Grotesk woff2 files with their OFL license texts),
  `assets/release-theme.js` switches the theme and saves it in local storage,
  and the footer icons are in `assets/icons/`. The v1.0.0 post uses
  `assets/release-v1.0.0-card.png`; the v2.0.0 post uses
  `assets/release-v2.0.0-card.png`; the v2.1.0 post uses
  `assets/release-v2.1.0-card.png`; the v2.2.0 post uses
  `assets/release-v2.2.0-card.png`. All are 1200x630 and can be regenerated
  with `tools/make_social_card.py` (optional Pillow). The old
  `releases/v1.0.0.html` and `tr/releases/v1.0.0.html` pages redirect to the
  blog post and keep the card tags for old links. The main site navigation has
  a **Blog** link, the home page latest-release box has a **Bibo Blog** button,
  and the sitemap lists the blog index, all post URLs and both feeds.
- **Feeds, metadata and accessibility:** `feed.xml` and `tr/feed.xml` are RSS
  2.0 feeds generated from the same post list. Normal pages and posts set their
  own canonical URL and `og:url`; every page has `assets/social-card.png` as a
  default social card unless it has its own, plus `theme-color` and an RSS
  link. The 404 pages are `noindex` and have no canonical URL. The theme menu
  uses `aria-controls`, menu roles, `aria-checked`, arrow keys, Home, End and
  Escape; both stylesheets honour `prefers-reduced-motion`.
- **Web showcase (`showcase.html`):** every website milestone with a live
  browser preview, a feature list and a tabbed source browser. Each card keeps
  the version that introduced the web feature, not the current release: the
  v0.8.0 first web module, the v0.9.0 Bibo Notes website, the v0.10.0
  `bibo-website` entry and the v0.12.0 `web-hardening` entry are all included
  in v1.0.0. The home page download label, footer and timeline latest badge are
  read from `bibo/__init__.py` when the site is built.
  The v0.10.0 preview explains the build pipeline itself (repository ->
  `site.bibo` -> templates -> `_site/`) with real template and output
  samples, and its code browser lists `docs/website/site.bibo` and the nine
  main HTML templates. The v0.12.0 preview shows body limits, CSRF tokens,
  `for-else` and password helpers, with the notes app, `web.bibo` and
  `files.bibo` as sources. The Turkish pages translate the showcase
  titles, summaries, tags and highlights from `showcase_translations()`
  in `site.bibo`; the browser previews themselves stay the same static
  demos.
- **Comparisons (`comparisons.html`):** the speed table from
  `tools/benchmarks/results/` and the ease comparison from `docs/comparisons/`.
- **Learn (`learn.html`, `tr/learn.html`):** a tour of Bibo syntax.

Previews under `showcase/<slug>/` are static demos that run entirely in the
browser, so they work on GitHub Pages without a server. The real apps live in
`examples/web/` and run with `bibo serve examples/web/notes_site.bibo 8080`.

## Files

- `docs/website/site.bibo`: the whole site builder, written in Bibo. It uses
  `files` to read, copy and write files, `json.parse` to read benchmark
  results, `web.render_file` to fill the templates and `web.today` for the
  sitemap date, and `blog_posts()` with the metadata for every blog post. The
  blog index, post pages, RSS feeds, sitemap and JSON-LD are all generated from
  `blog_posts()`. It also contains `showcase_entries()`, the list of web
  releases shown on the showcase page, `showcase_translations()` with the
  Turkish showcase text, `page_values()` and the `link_values()` helpers for
  English, Turkish and 404 pages. `build_site()` writes both language trees and
  lists both in `sitemap.xml`.
- `docs/website/templates/`: every page template: `base.html`, `navigation.html`, `footer.html`, `index.html`,
  `timeline.html`, `showcase.html`, `comparisons.html`, `learn.html`,
  `404.html`, `blog-index.html`, `release-v1.0.0.html`,
  `release-v2.0.0.html`, `release-v2.1.0.html`, `release-v2.2.0.html`, `release-redirect.html`, `dev-counter.html`, `playground.html`, the
  Turkish templates in `tr/` (`base.html`, `navigation.html`, `footer.html`, `index.html`, `timeline.html`,
  `showcase.html`, `comparisons.html`, `learn.html`, `404.html`,
  `blog-index.html`, `release-v1.0.0.html`, `release-v2.0.0.html`,
  `release-v2.1.0.html`, `release-v2.2.0.html`, `dev-counter.html`, `playground.html`), and the preview pages
  `previews/hello-site.html`, `previews/notes.html`,
  `previews/bibo-website.html` and `previews/web-hardening.html`. The blog
  index and release post templates are full standalone documents (they do not
  extend `base.html`) and use the shared navigation, theme switch and
  footer. `release-redirect.html` is the small redirect page used by the
  `/releases/v1.0.0.html` URLs.
- `docs/website/assets/`: shared CSS, JavaScript, logo, favicon, `bibo-island.webp`, the
  `release-v1.0.0-card.png`, `release-v2.0.0-card.png`, `release-v2.1.0-card.png`, `release-v2.2.0-card.png` and
  `social-card.png` social cards, `release.css` (the shared Bibo header, theme variables, fonts,
  blog landing cards, release post hero and dark teal footer), `site.css`
  (cards, hero, stats, showcase, tables, timeline, code browser and snippets
  for the main pages in the same palette), `release-theme.js` (theme choice
  and keyboard-accessible theme menu), `dev-counter.js` (live top-of-page
  development counter since 25 December 2026), `playground.js` (browser
  playground), `icons/` (`github.svg`,
  `bluesky.svg`) and `fonts/` (Manrope and Space Grotesk woff2 subsets plus
  `OFL-Manrope.txt` and `OFL-SpaceGrotesk.txt`). The cards are 1200x630 with a
  dark teal gradient, the `[B]` logo and the release title or site tagline.
- `docs/website/previews/notes/preview.js`: the browser-side script for the static
  Notes preview. The Notes preview HTML shell is
  `docs/website/templates/previews/notes.html`; it uses the real example's
  stylesheet, which the builder copies.
- `.github/workflows/pages.yml`: runs the test suite and quality checks first,
  then `python -m bibo run docs/website/site.bibo build _site`, then
  `python tools/check_site.py _site --external` and deploys `_site` with the
  official GitHub Pages actions. A failing test, HTML/accessibility problem or
  broken local/external link blocks the deployment.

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
   `version`, `github`, `site_url`, `open_braces`, `close_braces`, `lib_lines`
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
5. For a blog post, add one map to `blog_posts()` (version, slug, date, titles,
   summaries, descriptions, card file, RSS date and template names), add the
   two templates, generate the social card with
   `python tools/make_social_card.py release <version> "<tagline>"`, and add
   the card file to the copy list in `build_site()`. The blog index, feeds,
   sitemap and JSON-LD follow automatically.
6. Update `CHANGELOG.md`. The release timeline, the test count and the latest
   release box are read from it automatically.
7. Build and test:

   ```bash
   bibo run docs/website/site.bibo build _site
   bibo test website -v
   ```

8. Commit and push to `main`. The Website workflow runs the tests, rebuilds the
   site with Bibo and deploys it automatically.

`tests/test_website.py` builds the site with `docs/website/site.bibo` in a
temporary folder and checks the English and Turkish pages, language switches,
local links, showcase previews and copied sources, timeline and benchmark
numbers, blog posts, RSS feeds, canonical URLs, JSON-LD, social cards, preview
scripts, personal data, the site checker and the test-gated Pages/CI workflows.
`tools/release_check.py` also validates the release files and numbers before a
release. `tools/quality_check.py` checks the workflow action pins.

`tools/check_site.py` is the website quality gate. It checks every generated
HTML page (except copied templates under `code/`) for document metadata,
landmarks, headings, skip links, canonical URLs, unique ids, image alt text,
iframe titles, accessible names, ARIA references and form labels. It validates
local links, fragments and assets, maps own-site absolute URLs back to the
build and checks GitHub repository links against the local checkout. With
`--external` it also requests independent external URLs with retries;
`--all-external` checks every external URL over the network. The checker has
its own unit tests in `tests/test_check_site.py` and runs on Ubuntu CI and
before the Pages deployment.

## Why Bibo?

The site is a working Bibo project: it reads files, parses JSON, builds HTML
with templates, escapes values and writes folders and files with the same
standard library that Bibo programs use. Building it grew the `files` module
(`make_dir`, `list_dir`, `copy`, `remove`) and the `web` module (`json_parse`,
`escape`, `today`), so the website is both documentation and a test bed for
the language.
