# Release post for v0.8.0 (GitHub Discussions -> Announcements)

Create it at: repository -> Discussions -> New discussion -> Announcements.
If the Discussions tab is missing, enable it in Settings -> Features.

**Title:** Bibo v0.8.0: web apps with a route map and safe templates

---

Hi, I'm Axdesh. I'm learning how programming languages work by building one
from scratch in Python. The latest release is v0.8.0, and this time Bibo
learned web programming.

The standard library now has a `web` module for small local websites and
JSON APIs. You only need Bibo and Python's standard library; there is
nothing to install. Bibo's web code has its own style: no classes and no
decorators. A route table is an ordinary Bibo map, and handlers are ordinary
Bibo functions.

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    body = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", body))
}

fn greet(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /greet": greet
})

web.serve(app, 8000)
```

A few things I wanted to make easy:

- `web.input(req, "name", "guest")` reads from route parameters, query
  strings, form bodies and JSON bodies in one call.
- `web.render("...{{ name }}...", {"name": name})` escapes values for HTML
  by default, so `<script>` does not become a script tag by accident.
- `web.json(...)`, `web.html(...)`, `web.text(...)` and `web.redirect(...)`
  build whole responses, including the status and content type.
- `web.handle(app, "GET", "/greet?name=Ada")` handles a request without
  opening a port, which is nice for tests and for learning.
- `web.serve(app, 8000)` starts a local server. `web.get`, `web.post` and
  `web.fetch` make outbound HTTP requests.

There are two complete web examples: `examples/web/hello_site.bibo` and
`examples/web/guestbook.bibo` (it saves messages to a text file and escapes
them in HTML). The guide is in `docs/web.md` and `docs/tr/web.md`.

I also added a comparison hub so people can see Bibo vs Python quickly on
GitHub:

- `COMPARISONS.md` is linked near the top of the README with speed and ease
  tables.
- `comparisons/ease.md` shows the same small web app in Bibo and in Python's
  standard library side by side. The Bibo version is 36 lines (22 code lines)
  and the Python version is 63 lines (52 code lines). Python with Flask can
  be shorter, but it needs an installed package.
- The speed numbers from v0.7.0 are in the same table: `fib(25)` takes
  0.217 s in Bibo against 0.078 s in CPython 3.11, the 200,000-iteration loop
  takes 0.189 s against 0.090 s, and startup takes 0.106 s against 0.062 s.
  Bibo is about 1.7 to 4.2 times slower than CPython on those benchmarks, not
  faster. The page says that clearly.

There are now 563 Python tests. The 17 new tests in `tests/test_v08.py` run
the web app in both engines, open real HTTP servers, check escaping and JSON
and form data, test 404/405/500 responses, run the guestbook example and
check the Python comparison app.

Bibo is still a small learning language, not a Python replacement. The web
server is a local development server, not a production server. But it is now
a more complete little world: you can write a small site, open it in a
browser and read every part of how it works.

Try `examples/web/hello_site.bibo` and tell me:

1. What would you build first with the `web` module?
2. Which web feature should come next: static files, cookies/sessions or a
   browser playground?

Repo: https://github.com/axdeshwid/bibo
Release: https://github.com/axdeshwid/bibo/releases/tag/v0.8.0

---

The Turkish version of this post is in
[docs/tr/announcement.md](../tr/announcement.md).
