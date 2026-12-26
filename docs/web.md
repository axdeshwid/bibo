# Web apps with Bibo

Bibo v0.8.0 adds a `web` module to the standard library. It is a small,
beginner-friendly way to build local websites and JSON APIs using only Bibo
and Python's standard library. No packages need to be installed.

Bibo's web style has no classes and no decorators. A route table is an
ordinary Bibo map, route handlers are ordinary Bibo functions, and templates
escape values by default:

```bibo
import web

fn home(req) {
    name = web.input(req, "name", "world")
    page = web.render("<h1>Hello, {{ name }}!</h1>", {"name": name})
    return web.html(web.page("Home", page))
}

fn hello(req) {
    return web.json({"message": "Hello, " + web.input(req, "name", "world") + "!"})
}

app = web.app({
    "GET /": home,
    "GET /api/hello": hello
})

web.serve(app, 8000)
```

Open `http://127.0.0.1:8000/` in a browser. Press Ctrl+C in the terminal to
stop the server.

Two complete examples are in [`examples/web/`](../examples/web/):

- [`hello_site.bibo`](../examples/web/hello_site.bibo): HTML page, JSON
  greeting and JSON echo.
- [`guestbook.bibo`](../examples/web/guestbook.bibo): a small guestbook that
  saves messages to a text file and escapes them in HTML.

## Creating an app

`web.app(routes)` creates an app. `routes` is a map whose keys look like
`"METHOD /path"` and whose values are handler functions:

```bibo
app = web.app({
    "GET /": home,
    "GET /users/{name}": user_page,
    "POST /api/echo": echo
})
```

- Route patterns can contain `{name}` segments. Their values are URL-decoded
  and put in `req["params"]["name"]`.
- The first matching route wins.
- A path that matches but uses the wrong method returns `405 Method Not
  Allowed`; an unknown path returns `404 Page not found`.
- `web.route(app, "GET", "/later", handler)` adds a route after creation.

## Handler request map

Every handler receives a request map with these keys:

| Key | Type | Meaning |
|---|---|---|
| `"method"` | string | `"GET"`, `"POST"`, ... |
| `"path"` | string | Decoded URL path, for example `"/users/Ada"` |
| `"query"` | map | Query string values, for example `?name=Ada` becomes `{"name": "Ada"}` |
| `"params"` | map | Values captured from `{name}` route patterns |
| `"headers"` | map | Request headers, names in lowercase |
| `"body"` | string | Raw request body |
| `"form"` | map | Parsed form body when the content type is `application/x-www-form-urlencoded` |
| `"json"` | value or null | Parsed JSON body, or null when there is none or it is invalid |

The helper `web.input(req, key, default)` looks for a value in this order:
route parameters, query string, form data, JSON object. It returns `default`
when the key is not found:

```bibo
name = web.input(req, "name", "guest")
```

## Responses

A handler can return plain text, a response map, or use one of these helpers:

| Helper | Result |
|---|---|
| `web.html(body, status = 200)` | HTML response with `text/html; charset=utf-8` |
| `web.text(body, status = 200)` | Plain-text response |
| `web.json(value, status = 200)` | JSON response with `application/json; charset=utf-8` |
| `web.redirect(url, status = 302)` | Redirect with a `Location` header |

A handler that returns a plain string is treated as a `200` HTML response.
A response map has `"status"`, `"headers"` and `"body"` keys, so you can set
your own headers:

```bibo
fn api(req) {
    response = web.json({"ok": true}, 201)
    response["headers"]["X-Bibo"] = "yes"
    return response
}
```

## Templates and escaping

`web.render(template, values)` replaces `{{ key }}` placeholders with
`values[key]`, HTML-escaped:

```bibo
body = web.render("<p>Hello, {{ name }}!</p>", {"name": name})
```

If `name` is `<b>Ada</b>`, the page contains `&lt;b&gt;Ada&lt;/b&gt;`, not
raw HTML. A missing key gives a clear error (`web.render has no value for
'name'.`) instead of silently showing an empty value.

`web.page(title, body)` wraps a title and a body in a small complete HTML
document. The title is escaped; the body is inserted as HTML, so use
`web.render` for user values inside it:

```bibo
return web.html(web.page("Home", body))
```

`web.render` is a simple placeholder renderer, not a full template language.
For loops, build HTML with Bibo's `for` loops and join pieces with `+`.

## Testing without starting a server

`web.handle(app, method, path, body = "", headers = {})` handles one request
inside the current program and returns the response map. This is useful for
tests and for trying routes quickly:

```bibo
import web

app = web.app({"GET /hello": home})
response = web.handle(app, "GET", "/hello?name=Ada")
print(response["status"])
print(response["body"])
```

The test suite uses the same helper, and the real server uses the same
routing code.

## Running the server

```bibo
web.serve(app, 8000)
```

`web.serve(app)` uses port 8000 by default. It listens on `127.0.0.1` (local
machine only) and prints:

```text
Bibo web server: http://127.0.0.1:8000
```

Errors inside a handler are caught by `dispatch` and returned as a `500`
response with the error message, so one broken page does not stop the server.
Ctrl+C stops the server.

The server is single-threaded and is meant for learning, small local tools
and prototypes. It is not a production web server: there is no HTTPS, no
user system, no sessions and no static file layer. For a public site, use a
production framework and server.

## Client requests

Bibo can also make HTTP requests:

```bibo
import web

response = web.get("https://example.com/")
print(response["status"])
print(len(response["body"]))

response = web.post(
    "http://127.0.0.1:8000/api/echo",
    '{"text": "hi"}',
    {"Content-Type": "application/json"}
)
print(response["json"]["you_sent"])
```

`web.fetch(url, method = "GET", body = "", headers = {})` returns a map with
`"status"`, `"headers"`, `"body"` and `"json"`. `web.get(url, headers = {})`
and `web.post(url, body = "", headers = {})` are short forms. Connection
errors become Bibo errors with a readable message.

## How it is built

- `bibo/lib/web.bibo` contains the Bibo part: apps, routes, matching,
  `input`, templates, responses and dispatch.
- `bibo/websupport.py` contains the Python standard-library part: HTTP
  parsing, JSON, HTML escaping, the local server and the HTTP client.
- Both engines (the fast Python backend and the reference VM) run the same
  `web.bibo`, and `tests/test_v08.py` checks both.

## Comparison with Python

See [`COMPARISONS.md`](../COMPARISONS.md) for speed and ease tables, and
[`comparisons/ease.md`](../comparisons/ease.md) for the same web app written
in Bibo and in Python's standard library.
