# GitHub release: v0.9.0

Create it at: repository -> Releases -> "Draft a new release".
Choose the new tag `v0.9.0`, paste the title and the notes below, and upload
`dist/BiboSetup.exe` and `dist/bibo-0.3.0.vsix` as release assets (both are
built with `python tools/build_installer.py`).

**Title:** Bibo v0.9.0 - a full web toolkit with templates, sessions, SQLite and a real notes site

---

## What's new

v0.9.0 turns Bibo's small web module into a complete little web toolkit,
still with zero external packages. It adds templates with inheritance, loops
and filters, static files, cookies, signed sessions, flash messages,
middleware, custom error pages, uploads, route groups, wildcard routes,
SQLite storage and a complete example website.

Bibo's style stays the same: no classes and no decorators. Routes are a Bibo
map, handlers are ordinary functions, and templates escape values by default.

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    return web.html(web.render_file("home.html", {"name": name}))
}

app = web.app({
    "GET /": home,
    "GET /api/hello": hello
})

web.serve(app, 8080)
```

### Added

- **Template engine**: `web.render` and `web.render_file`, configured with
  `web.set_templates(folder)`.
  - `{{ value }}` escaped by default, `{{ value | raw }}`, dotted access
    (`user.name`) and indexing.
  - Filters: `raw`/`safe`, `escape`, `upper`, `lower`, `title`, `trim`,
    `length`/`len`, `default(value)`, `join(separator)`, `replace(old, new)`.
  - `{% if %}` / `{% elif %}` / `{% else %}` / `{% endif %}`,
    `{% for item in items %}` with `loop.index`, `index0`, `first`, `last`,
    `length`, and `{% for key, value in map %}`.
  - `{% include "partial.html" %}`, `{% extends "base.html" %}` and
    `{% block name %}...{% endblock %}` inheritance, plus `{# comments #}`.
  - Safe expression evaluator: no function calls or arbitrary Python.
- **Static files**: `web.static(app, "/static", "public")` with content
  types, binary files, index.html, path traversal blocking and custom 404s.
- **Better routing**: `{path...}` wildcards, `web.mount(app, prefix, routes)`
  route groups and automatic `HEAD` support for `GET` routes.
- **Cookies and sessions**: request `cookies` map, `web.cookie`,
  `web.delete_cookie`, signed server-side JSON sessions with
  `web.sessions(app, folder, secret)`, `req["session"]`, and one-time
  messages with `web.flash` / `web.flashes`.
- **Middleware and errors**: `web.before`, `web.after`,
  `web.on_error(app, status, handler)` for custom 404/500 pages and
  `web.log_requests(app, true)`.
- **Uploads**: multipart parsing into `req["files"]`, plus `web.upload`,
  `web.upload_text` and `web.save_upload`.
- **SQLite standard library module**: `sqlite.open`, `sqlite.execute`,
  `sqlite.query`, `sqlite.last_id` and `sqlite.close`, with safe `?`
  parameters and readable SQL errors.
- **Complete Bibo Notes website**: `examples/web/notes_site.bibo` with
  templates, static CSS/JS, SQLite storage, sessions, flash messages, search,
  create/edit/delete, a JSON API, security headers, request logging and a
  custom 404 page. Run it from the project root:

  ```bash
  python -m bibo examples/web/notes_site.bibo 8080
  ```

- **Guides**: `docs/web.md` and `docs/tr/web.md` rewritten with every
  feature, syntax and example.
- **Tests**: `tests/test_v09.py` adds 12 tests for templates, static files,
  sessions, flash, middleware, errors, uploads, SQLite and the notes website
  on both engines. The suite now has 575 tests.

### Compatibility

All v0.8 code keeps working: `web.app`, `web.route`, `web.input`,
`web.render`, `web.page`, `web.html`, `web.text`, `web.json`, `web.redirect`,
`web.handle`, `web.serve`, `web.get`, `web.post` and `web.fetch`. The old
friendly `web.render` error messages for unclosed `{{`, empty placeholders
and missing values are preserved.

### Performance

The compiler and both engines are unchanged from v0.7.0, so the speed numbers
are the same. They remain visible in `docs/comparisons.md` and
`tools/benchmarks/results/`. Bibo's fast backend is about 1.7 to 4.2 times slower
than CPython on the benchmark programs, while the web toolkit now does much
more than v0.8.

### Upgrading

Run the new `BiboSetup.exe` and install over the existing folder. All
programs from v0.8.0 keep working. The `web` and `sqlite` modules work with
both the default fast backend and `--vm`.

**Compare:** [v0.8.0...v0.9.0](https://github.com/axdeshwid/bibo/compare/v0.8.0...v0.9.0)
