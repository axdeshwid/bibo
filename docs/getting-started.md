# Getting started with Bibo

Bibo is a programming language with its own syntax, compiler, virtual machine and standard library. This guide gets you from zero to a running program. For the full language reference see [`language.md`](language.md); the Turkish edition of this guide is [`tr/getting-started.md`](tr/getting-started.md).

## 1. Install

Bibo needs Python 3.10 or newer.

- **Windows:** download `BiboSetup.exe` from the [latest release](https://github.com/axdeshwid/bibo/releases/latest) and run it. The installer adds `bibo` to your user PATH and can install the VS Code extension. It can also be run silently: `BiboSetup.exe /S /D=C:\Users\you\Programs\Bibo`.
- **From the source folder:** clone the repository and run `bibo.cmd` on Windows, or `python -m bibo` / `python -S bibo/launcher.py` anywhere Python is installed.
- **With pip:** `pip install .` from the repository root puts `bibo` on PATH.

Check the version:

```bash
bibo --version
```

## 2. Your first program

Create `hello.bibo`:

```bibo
name = "world"
print("Hello, " + name + "!")
```

Run it:

```bash
bibo run hello.bibo
```

Output:

```text
Hello, world!
```

You can also run `bibo hello.bibo`, or start the interactive shell with `bibo` and no file name. In the shell, type expressions and statements; press Enter on an empty line or finish a block before waiting for the result.

## 3. A quick tour

```bibo
# Variables, lists and maps
items = [1, 2, 3]
user = {"name": "Ada", "age": 36}
append(items, 4)
print(items, user["name"])

# Functions, defaults and recursion
fn greet(name, greeting = "Hello") {
    return greeting + ", " + name + "!"
}

fn factorial(n) {
    if n <= 1 { return 1 }
    return n * factorial(n - 1)
}

print(greet("Sam"), factorial(5))

# try / catch
try {
    print(10 / 0)
} catch err {
    print("Caught:", err)
}

# Modules
import text
print(text.upper("bibo"))
```

Blocks use `{ }`; indentation is free. Lines can continue after an operator or inside brackets. `+` joins text and numbers, `*` repeats strings and lists, and any value can be used as a condition.

## 4. A small web app

```bibo
import web

web.set_templates("templates")

fn home(req) {
    name = web.input(req, "name", "world")
    return web.html(web.render_file("home.html", {"name": name}))
}

app = web.app({"GET /": home})
web.serve(app, 8080)
```

Open `http://127.0.0.1:8080/?name=Ada` in a browser. The local server is for development: plain HTTP, bound to `127.0.0.1`, and not meant for public production use. The complete Bibo Notes example in [`examples/web/notes_site.bibo`](../examples/web/notes_site.bibo) shows routes, templates, static files, SQLite, sessions and JSON APIs together:

```bash
bibo serve examples/web/notes_site.bibo 8080
```

## 5. Next steps

- Complete language guide: [`language.md`](language.md)
- Web guide and security notes: [`web.md`](web.md)
- Example programs with outputs: [`examples.md`](examples.md)
- Testing guide: [`testing-guide.md`](testing-guide.md)
- Speed and ease comparison with Python: [`comparisons.md`](comparisons.md)
- Offline manual, terminal search, static export and Python API docs: [`offline-docs.md`](offline-docs.md) (`bibo docs`, `bibo docs api`)
- Bibo IDE: editor, shell, runner and debugger in one Tkinter window: [`ide.md`](ide.md) (`bibo ide`)
- Command-line debugger, profiler and fuzzing: [`debug-profile.md`](debug-profile.md)
- Turkish beginner guide: [`tr/getting-started.md`](tr/getting-started.md)
- All runnable examples: [`examples/`](../examples/)
