"""Self check: verify that Bibo works with one command.

Usage (from the project root):

    python tools/self_check.py

It checks, in order:
  1. Python version (3.10+)
  2. The automated test suite (python -m unittest)
  3. Language features (VM, modules, standard library, ...)
  4. Example files
  5. The project website build
  6. The REPL

The exit code is 0 when everything passes. Step-by-step Turkish test guide:
docs/tr/testing-guide.md
"""

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo import BiboError, __version__, run  # noqa: E402
from bibo.repl import run_repl  # noqa: E402


def run_source(source: str, stdin: str = "") -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(stdin))
    return out.getvalue()


def _run_with_backend(source: str, backend: str) -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(""), backend=backend)
    return out.getvalue()


def run_expecting_error(source: str) -> str:
    """Run source that must fail and return its error message."""
    try:
        run_source(source)
    except BiboError as error:
        return error.message
    return "<no error>"


def run_repl_text(lines: list[str]) -> str:
    out = io.StringIO()
    run_repl(stdin=io.StringIO("".join(lines)), stdout=out)
    return out.getvalue()


def check(name: str, condition: bool, detail: str = "") -> bool:
    if condition:
        print(f"  [OK]   {name}")
    else:
        print(f"  [FAIL] {name} {detail}".rstrip())
    return condition


def main() -> int:
    # Make sure Unicode output never crashes on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass

    passed = True
    print(f"Bibo {__version__} - self check")
    print("=" * 40)

    print("\n1) Python version")
    version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    passed &= check(f"Python {version} (3.10 or newer required)", sys.version_info >= (3, 10))

    print("\n2) Automated tests (python -m unittest)")
    proc = subprocess.run(
        [sys.executable, "-m", "unittest"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        errors="replace",
    )
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    summary_lines = [line.strip() for line in output.splitlines() if line.strip().startswith("Ran ")]
    summary = summary_lines[-1] if summary_lines else "summary not found"
    outcomes = [line.strip() for line in output.splitlines() if line.startswith(("OK", "FAILED ("))]
    if outcomes:
        summary += " - " + outcomes[-1]
    passed &= check(f"Tests: {summary}", proc.returncode == 0, "(for details run: python -m unittest)")
    if proc.returncode:
        for line in output.splitlines():
            if line.startswith(("FAIL: ", "ERROR: ")):
                print("        " + line)

    print("\n3) Version features")
    checks = [
        ("Creating and printing a list", lambda: run_source("print([1, 2, 3])") == "[1, 2, 3]\n"),
        (
            "Indexing (first and last item)",
            lambda: run_source('items = ["a", "b", "c"]\nprint(items[0], items[-1])') == "a c\n",
        ),
        (
            "Assigning to an index",
            lambda: run_source("items = [1, 2]\nitems[0] = 9\nprint(items)") == "[9, 2]\n",
        ),
        (
            "append and pop",
            lambda: run_source("items = [1]\nappend(items, 2)\nprint(pop(items), items)") == "2 [1]\n",
        ),
        (
            "for loop with range",
            lambda: run_source("total = 0\nfor n in range(1, 5) {\n    total = total + n\n}\nprint(total)")
            == "10\n",
        ),
        (
            "for loop and indexing on strings",
            lambda: run_source('word = "bibo"\nprint(word[0], word[-1], len(word))\nfor ch in "ab" { print(ch) }')
            == "b o 4\na\nb\n",
        ),
        (
            "Functions, closures and recursion",
            lambda: run_source(
                "fn make(n) {\n"
                "    fn add(x) { return x + n }\n"
                "    return add\n"
                "}\n"
                "add5 = make(5)\n"
                "fn fact(n) {\n"
                "    if n <= 1 { return 1 }\n"
                "    return n * fact(n - 1)\n"
                "}\n"
                "print(add5(3), fact(5))"
            )
            == "8 120\n",
        ),
        (
            "Hash comments, elif, True/False/None",
            lambda: run_source(
                "# hash comment\n"
                "n = 2 # trailing comment\n"
                'if n == 1 { print("one") } elif n == 2 { print("two") } else { print("three") }\n'
                "print(True, False, None)"
            )
            == "two\ntrue false null\n",
        ),
        (
            "Multiline expressions after operators and inside brackets",
            lambda: run_source("x = (1\n     + 2\n     * 3)\ny =\n    4 +\n    5\nprint(x, y)") == "7 9\n",
        ),
        (
            "Text join and repeat",
            lambda: run_source('print("Age: " + 18, "ab" * 3, [1, 2] * 2)')
            == "Age: 18 ababab [1, 2, 1, 2]\n",
        ),
        (
            "Truthiness and operand logic",
            lambda: run_source(
                'if 1 { print("one") }\n'
                'if [] { print("no") } else { print("empty") }\n'
                'print(0 or "fallback", "a" and 2, not "")'
            )
            == "one\nempty\nfallback 2 true\n",
        ),
        (
            "Modules and the standard library",
            lambda: run_source(
                "import math, text\n"
                "import lists as l\n"
                "from random import seed, randint\n"
                'print(math.sqrt(144), text.upper("ok"), l.sum([1, 2, 3]))\n'
                "seed(99)\n"
                "print(randint(1, 6))"
            )
            == "12 OK 6\n4\n",
        ),
        (
            "Maps and slicing",
            lambda: run_source(
                'm = {"a": 1, "b": 2}\n'
                'print(m["a"], len(m), [1, 2, 3][1:], "bibo"[1:3])'
            )
            == "1 2 [2, 3] ib\n",
        ),
        (
            "Augmented assignment, in and **",
            lambda: run_source(
                "x = 1\nx += 2\n"
                'print(x, 2 in [1, 2], "bi" in "bibo", 2 ** 3, 0 < x < 10)'
            )
            == "3 true true 8 true\n",
        ),
        (
            "try/catch and f-strings",
            lambda: run_source(
                'try {\n    error("boom")\n} catch e {\n    print(f"caught {e}")\n}'
            )
            == "caught boom\n",
        ),
        (
            "Default parameters and unpacking",
            lambda: run_source(
                "fn add(a, b = 10) { return a + b }\n"
                "x, y = [1, 2]\n"
                "print(add(5), add(1, 2), x + y)"
            )
            == "15 3 3\n",
        ),
        (
            "error() stops the program with a message",
            lambda: run_expecting_error("error(\"stop here\")") == "stop here",
        ),
        (
            "Web module handles requests without a server",
            lambda: run_source(
                "import web\n"
                "fn home(req) {\n"
                "    name = web.input(req, \"name\", \"world\")\n"
                "    return web.html(web.render(\"<h1>{{ name }}</h1>\", {\"name\": name}))\n"
                "}\n"
                "app = web.app({\"GET /users/{name}\": home})\n"
                "r = web.handle(app, \"GET\", \"/users/<Ada>\")\n"
                "print(r[\"status\"], r[\"body\"])\n"
            )
            == "200 <h1>&lt;Ada&gt;</h1>\n",
        ),
        (
            "Template engine escapes values and runs loops and filters",
            lambda: run_source(
                "import web\n"
                "tpl = \"{% for n in items %}{{ n | upper }}{% endfor %}\"\n"
                "print(web.render(tpl, {\"items\": [\"a\", \"<b>\"]}))\n"
            )
            == "A&lt;B&gt;\n",
        ),
        (
            "SQLite module stores and reads rows",
            lambda: run_source(
                "import sqlite\n"
                "db = sqlite.open(\":memory:\")\n"
                "sqlite.execute(db, \"CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)\")\n"
                "sqlite.execute(db, \"INSERT INTO t (name) VALUES (?)\", [\"Ada\"])\n"
                "print(sqlite.query(db, \"SELECT name FROM t\")[0][\"name\"])\n"
                "sqlite.close(db)\n"
            )
            == "Ada\n",
        ),
        (
            "Fast backend and reference VM agree",
            lambda: _run_with_backend("print(1 + 2, [1, 2][1:])", "python")
            == _run_with_backend("print(1 + 2, [1, 2][1:])", "vm")
            == "3 [2]\n",
        ),
        (
            "--emit-python produces generated Python code",
            lambda: "Generated by the Bibo Python backend"
            in __import__("bibo.pybackend", fromlist=["emit_python"]).emit_python("print(1)"),
        ),
    ]
    for name, test in checks:
        try:
            passed &= check(name, bool(test()))
        except Exception as error:  # noqa: BLE001
            passed &= check(name, False, f"-> {type(error).__name__}: {error}")

    print("\n4) Example files")
    examples = [
        ("examples/hello.bibo", "", "Hello, Bibo!\nI'm Axdesh and I'm building this language in the open.\n"),
        ("examples/factorial.bibo", "", "5 factorial = 120\n"),
        ("examples/even_or_odd.bibo", "14\n", "Enter a number: 14 is even.\n"),
        ("examples/stream_rows.bibo", "", "4\n9\n2\n"),
        ("examples/star_triangle.bibo", "", "*\n**\n***\n****\n*****\n"),
        ("examples/sum_1_to_10.bibo", "", "The sum of numbers from 1 to 10 is 55\n"),
        (
            "examples/fizzbuzz.bibo",
            "",
            "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n",
        ),
        (
            "examples/functions.bibo",
            "",
            "Hello, Bibo!\nHello, world!\n2 + 3 = 5\ndouble twice: 20\n",
        ),
        ("examples/recursion.bibo", "", "5! = 120\n10! = 3628800\nfib(10) = 55\n"),
        ("examples/closures.bibo", "", "3 + 5 = 8\n3 + 10 = 13\n"),
        ("examples/break_continue.bibo", "", "1\n3\n5\n7\n"),
        (
            "examples/lists.bibo",
            "",
            '["apple", "banana", "cherry"]\napple cherry\n["apple", "blueberry", "cherry"] 3 date\n',
        ),
        ("examples/for_loop.bibo", "", "sum: 8\n"),
        ("examples/times_table.bibo", "", "".join(f"7 x {n} = {7 * n}\n" for n in range(1, 11))),
        ("examples/todo_list.bibo", "buy milk\nlist\ndone\n", "> Added: buy milk\n> - buy milk\n> TODO: buy milk\n"),
        ("examples/string_loop.bibo", "", "programming has 3 vowels\nfirst letter: p | last letter: g\n"),
        (
            "examples/flexible_syntax.bibo",
            "",
            "Hello, Bibo! Age: 7\nGrade: B\nNumbers: [3, 12]\nThe list is empty.\nText is truthy: true\n",
        ),
        (
            "examples/repeat_and_join.bibo",
            "",
            "------------------------\n Bibo v0.4 \n------------------------\n*** ready ***\n"
            "Level 4 unlocked\nStart: [0, 0, 0, 0, 0]\nAfter: [0, 0, 0, 0, 0, 1, 2, 1, 2]\nItems: 9\n",
        ),
        (
            "examples/modules.bibo",
            "",
            "sqrt(144) = 12\n2^10 = 1024\ngcd(84, 30) = 6\n"
            "BIBO MAKES PROGRAMMING FRIENDLY\nBibo | makes | programming | friendly\n"
            "sum: 24\nsorted: [2, 2, 4, 7, 9]\nunique: [7, 2, 9, 4]\nmax: 9\n"
            "dice: 4, 6\npick: lists\n",
        ),
        (
            "examples/word_stats.bibo",
            "",
            "Sentence: Bibo has a compiler and its own virtual machine\n"
            "Words: 9\nLongest word: compiler (8 letters)\n"
            "Reversed: enihcam lautriv nwo sti dna relipmoc a sah obiB\n"
            "Upper: BIBO HAS A COMPILER AND ITS OWN VIRTUAL MACHINE\n",
        ),
        (
            "examples/guess_number.bibo",
            "99\n40\n70\n95\n",
            "I picked a number from 1 to 100. Can you guess it?\n"
            "Your guess: Too high.\nYour guess: Too low.\nYour guess: Too low.\n"
            "Your guess: Correct! You needed 4 tries.\n",
        ),
        (
            "examples/maps.bibo",
            "",
            "Ada: 90\nSam: 80\nLee: 84\nKai: 88\n"
            'names: ["Ada", "Sam", "Lee", "Kai"]\naverage: 85.5\n',
        ),
        (
            "examples/word_frequency.bibo",
            "",
            "and: 2\nbird: 1\ncat: 1\ndog: 1\nthe: 3\n",
        ),
        (
            "examples/try_catch.bibo",
            "",
            "5\nCannot divide: Division by zero is not allowed.\nnull\n",
        ),
    ]
    for filename, stdin, expected in examples:
        try:
            source = (ROOT / filename).read_text(encoding="utf-8")
            passed &= check(filename, run_source(source, stdin) == expected)
        except Exception as error:  # noqa: BLE001
            passed &= check(filename, False, f"-> {type(error).__name__}: {error}")
    listed = {filename for filename, _, _ in examples}
    present = {f"examples/{path.name}" for path in (ROOT / "examples").glob("*.bibo")}
    passed &= check(
        "Every example file is covered",
        listed == present,
        f"missing: {sorted(present - listed)} extra: {sorted(listed - present)}",
    )

    print("\n5) Project website (built by docs/website/site.bibo)")
    site_message = "docs/website/site.bibo builds the GitHub Pages site"
    try:
        with tempfile.TemporaryDirectory() as website_dir:
            result = subprocess.run(
                [sys.executable, "-m", "bibo", "run", "docs/website/site.bibo", "build", website_dir],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            index_file = Path(website_dir) / "index.html"
            showcase_file = Path(website_dir) / "showcase.html"
            built = index_file.is_file() and showcase_file.is_file()
            by_bibo = built and "generated by Bibo itself" in index_file.read_text(encoding="utf-8")
            passed &= check(
                site_message,
                result.returncode == 0 and by_bibo and "Bibo website built with Bibo" in result.stdout,
                (result.stdout + result.stderr).strip()[-200:],
            )
    except Exception as error:  # noqa: BLE001
        passed &= check(site_message, False, f"-> {type(error).__name__}: {error}")

    print("\n6) REPL (interactive shell)")
    repl_output = run_repl_text(
        [
            "numbers = [1, 2, 3]\n",
            "append(numbers, 4)\n",
            "numbers[-1]\n",
            "for n in [1, 2] {\n",
            "    print(n)\n",
            "}\n",
            "1 +\n",
            "2 * 3\n",
            "import math\n",
            "math.floor(2.9)\n",
        ]
    )
    passed &= check(
        "Lists, for loops, line continuation and imports work in the REPL",
        "4\n" in repl_output
        and "1\n2\n" in repl_output
        and "7\n" in repl_output
        and "2\n" in repl_output,
    )

    print("\n" + "=" * 40)
    if passed:
        print("All good! Bibo works.")
    else:
        print("Some checks failed. For details run: bibo test (or python -m unittest)")
    print("\nNow it is your turn:")
    print("  bibo run examples/modules.bibo             # see the standard library")
    print("  bibo run examples/guess_number.bibo        # play a small game")
    print("  bibo serve examples/web/notes_site.bibo 8080  # the notes website")
    print("  bibo run docs/website/site.bibo build _site     # build the website with Bibo")
    print("  bibo test                                  # run the tests with the bibo command")
    print("  python -m bibo first_program.bibo          # run your first program (or: bibo first_program.bibo)")
    print("  python tools/build_vscode_extension.py     # build the VS Code extension (.vsix)")
    print("  python tools/build_installer.py            # build dist/BiboSetup.exe")
    print("  docs/tr/testing-guide.md                   # Turkish test guide with exercises")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
