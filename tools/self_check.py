"""Self check: verify that Bibo works with one command.

Usage (from the project root):

    python tools/self_check.py

It checks, in order:
  1. Python version (3.10+)
  2. The automated test suite (python -m unittest)
  3. Core and v0.4.0 features (VM, flexible syntax, lenient operators, ...)
  4. Example files
  5. The REPL

The exit code is 0 when everything passes. Step-by-step Turkish test guide:
docs/tr/testing-guide.md
"""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo import __version__, run  # noqa: E402
from bibo.repl import run_repl  # noqa: E402


def run_source(source: str, stdin: str = "") -> str:
    out = io.StringIO()
    run(source, stdout=out, stdin=io.StringIO(stdin))
    return out.getvalue()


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
    passed &= check(f"Tests: {summary}", proc.returncode == 0, "(for details run: python -m unittest)")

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
            lambda: run_source('print("Yas: " + 18, "ab" * 3, [1, 2] * 2)')
            == "Yas: 18 ababab [1, 2, 1, 2]\n",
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
    ]
    for name, test in checks:
        try:
            passed &= check(name, bool(test()))
        except Exception as error:  # noqa: BLE001
            passed &= check(name, False, f"-> {type(error).__name__}: {error}")

    print("\n4) Example files")
    examples = [
        ("examples/hello.bibo", "", "Hello, Bibo!\nI'm Axdesh and I'm building this language in the open.\n"),
        ("examples/recursion.bibo", "", "5! = 120\n10! = 3628800\nfib(10) = 55\n"),
        (
            "examples/lists.bibo",
            "",
            '["apple", "banana", "cherry"]\napple cherry\n["apple", "blueberry", "cherry"] 3 date\n',
        ),
        ("examples/for_loop.bibo", "", "sum: 8\n"),
        ("examples/times_table.bibo", "", "".join(f"7 x {n} = {7 * n}\n" for n in range(1, 11))),
        ("examples/string_loop.bibo", "", "programming has 3 vowels\nfirst letter: p | last letter: g\n"),
        ("examples/todo_list.bibo", "buy milk\nlist\ndone\n", "> Added: buy milk\n> - buy milk\n> TODO: buy milk\n"),
        ("examples/even_or_odd.bibo", "14\n", "Enter a number: 14 is even.\n"),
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
    ]
    for filename, stdin, expected in examples:
        try:
            source = (ROOT / filename).read_text(encoding="utf-8")
            passed &= check(filename, run_source(source, stdin) == expected)
        except Exception as error:  # noqa: BLE001
            passed &= check(filename, False, f"-> {type(error).__name__}: {error}")

    print("\n5) REPL (interactive shell)")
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
        ]
    )
    passed &= check(
        "Lists, for loops and line continuation work in the REPL",
        "4\n" in repl_output and "1\n2\n" in repl_output and "7\n" in repl_output,
    )

    print("\n" + "=" * 40)
    if passed:
        print("All good! Bibo works.")
    else:
        print("Some checks failed. For details run: python -m unittest")
    print("\nNow it is your turn:")
    print("  python -m bibo                             # open the REPL and try things")
    print("  python -m bibo examples/flexible_syntax.bibo # see the relaxed syntax")
    print("  python -m bibo first_program.bibo          # run your first program")
    print("  docs/tr/testing-guide.md                   # Turkish test guide with exercises")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
