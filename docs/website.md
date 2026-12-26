# Project website

Bibo has a static website at **https://axdeshwid.github.io/bibo/**.

It is generated from this repository by `tools/build_website.py` and deployed
to GitHub Pages by `.github/workflows/pages.yml` on every push to `main`.

## What the site shows

- **Home:** current version, project numbers, a short web sample, speed and
  ease highlights, website previews and the latest release.
- **Releases (`timeline.html`):** every entry read from `CHANGELOG.md`.
- **Web showcase (`showcase.html`):** every website release with a live
  browser preview, a feature list and a tabbed source browser. The v0.8.0
  first web module and the v0.9.0 Bibo Notes website are both included.
- **Comparisons (`comparisons.html`):** the speed table from
  `benchmarks/results/` and the ease comparison from `comparisons/`.
- **Learn (`learn.html`):** a small language tour.

Previews under `website/previews/<slug>/` are static demos that run entirely
in the browser, so they work on GitHub Pages without a server. The real apps
live in `examples/web/` and run with `python -m bibo`.

## Files

- `tools/build_website.py`: the generator. It reads the version from
  `bibo/__init__.py`, releases from `CHANGELOG.md`, benchmark numbers from
  `benchmarks/results/` and line counts from `comparisons/`.
- `website/assets/`: shared CSS, JavaScript, logo and favicon.
- `website/previews/<slug>/`: static browser previews for each showcase
  entry.
- `.github/workflows/pages.yml`: builds the site and deploys it with the
  official GitHub Pages actions.

## How to add a future website release

1. Put the new runnable app in the repository, for example
   `examples/web/<name>_site.bibo` with its templates and static files.
2. If you want a browser preview, add `website/previews/<slug>/index.html`
   plus any local CSS or JS it needs. Keep it self-contained: no CDNs and no
   external requests.
3. Add one entry to `SHOWCASE` in `tools/build_website.py` with the version,
   date, slug, preview path, tags, highlights, `code_version` and the source
   files to publish under `code/<code_version>/`.
4. Update `CHANGELOG.md`.
5. Run the build and tests from the project root:

   ```bash
   python tools/build_website.py --output _site
   python -m unittest tests.test_website -v
   ```

6. Commit and push to `main`. The Website workflow rebuilds the site and
   deploys it automatically.

`tests/test_website.py` checks that every `SHOWCASE` entry has a preview and
copied source files, that local links work, that the timeline and comparison
numbers come from the repository files and that the built site contains no
personal data.

## Local preview

```bash
python tools/build_website.py --output _site
python -m http.server 8000 --directory _site
```

Then open `http://127.0.0.1:8000/`. The generated `_site/` folder is ignored
by git.
