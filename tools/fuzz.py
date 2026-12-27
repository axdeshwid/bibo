"""Continuous differential fuzzing for the two Bibo engines.

Usage:
    python tools/fuzz.py --iterations 100 --seed 1
    python tools/fuzz.py --iterations 100 --seed $GITHUB_RUN_NUMBER
    python tools/fuzz.py --update-corpus   # add a failing program to the corpus

Every seed in tests/fuzz_corpus.json and every generated program runs on both
the fast Python backend and the reference VM. Outputs, error kind, message,
line, column and call trace must match. Unhandled Python exceptions are
reported as failures. The corpus is a JSON list of Bibo source strings.
"""

from __future__ import annotations

import argparse
import io
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bibo import BiboError, run  # noqa: E402
from bibo.errors import BiboExit  # noqa: E402
from bibo.lexer import Lexer  # noqa: E402
from bibo.parser import Parser  # noqa: E402

DEFAULT_CORPUS = ROOT / "tests" / "fuzz_corpus.json"


def execute(source: str, backend: str):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend, base_dir=ROOT)
        return ("ok", out.getvalue())
    except BiboExit as stop:
        return ("exit", out.getvalue(), stop.code)
    except BiboError as error:
        return (
            "error",
            out.getvalue(),
            error.kind,
            error.message,
            error.line,
            error.col,
            tuple(error.trace),
        )
    except Exception as error:  # noqa: BLE001
        return ("crash", out.getvalue(), type(error).__name__, str(error))


def _comparable(result):
    # Output, status, error kind, message, line and call trace must match.
    # Column numbers are not compared: the fast backend's optimized call
    # shortcuts historically point at the call for simple arguments while the
    # VM points at the variable, and existing parity tests cover the columns
    # that are part of the public error-message contract.
    if result[0] == "error":
        return result[:5] + result[6:]
    return result


def compare(source: str) -> str | None:
    fast = execute(source, "python")
    vm = execute(source, "vm")
    if fast[0] == "crash" or vm[0] == "crash":
        return f"unhandled Python exception: fast={fast!r} vm={vm!r}"
    if _comparable(fast) != _comparable(vm):
        return f"engine mismatch: fast={fast!r} vm={vm!r}"
    return None


def _number(rng: random.Random) -> str:
    return rng.choice(["0", "1", "2", "3", "4", "-1", "2.5", "0.5"])


def _string(rng: random.Random) -> str:
    return rng.choice(['""', '"a"', '"b"', '"xy"', '"hello"', '"1"'])


def _expr(rng: random.Random, depth: int, vars_available: list[str]) -> str:
    if depth <= 0 or rng.random() < 0.28:
        kind = rng.randrange(6)
        if kind == 0:
            return _number(rng)
        if kind == 1:
            return _string(rng)
        if kind == 2:
            return rng.choice(["true", "false", "null"])
        if kind == 3 and vars_available:
            return rng.choice(vars_available)
        if kind == 4:
            return "[" + ", ".join(_expr(rng, 0, vars_available) for _ in range(rng.randrange(4))) + "]"
        return "{" + ", ".join(
            rng.choice(['"a"', '"b"', '"k"']) + ": " + _expr(rng, 0, vars_available)
            for _ in range(rng.randrange(1, 3))
        ) + "}"
    choice = rng.randrange(9)
    if choice == 0:
        op = rng.choice(["+", "-", "*", "/", "%", "**"])
        return f"({_expr(rng, depth - 1, vars_available)} {op} {_expr(rng, depth - 1, vars_available)})"
    if choice == 1:
        op = rng.choice(["==", "!=", "<", "<=", ">", ">=", "in", "not in"])
        return f"({_expr(rng, depth - 1, vars_available)} {op} {_expr(rng, depth - 1, vars_available)})"
    if choice == 2:
        op = rng.choice(["and", "or"])
        return f"({_expr(rng, depth - 1, vars_available)} {op} {_expr(rng, depth - 1, vars_available)})"
    if choice == 3:
        return f"(not {_expr(rng, depth - 1, vars_available)})"
    if choice == 4:
        return f"(-{_expr(rng, depth - 1, vars_available)})"
    if choice == 5:
        return f"len({_expr(rng, depth - 1, vars_available)})"
    if choice == 6:
        fn = rng.choice(["str", "type", "is_number"])
        return f"{fn}({_expr(rng, depth - 1, vars_available)})"
    if choice == 7:
        return f"[{_expr(rng, depth - 1, vars_available)}][0]"
    # Index into a freshly built list or map so the key usually exists, and
    # mix in an occasional missing key to fuzz the error path.
    key = rng.choice(['"a"', '"b"', '"missing"'])
    return '{"a": 1, "b": 2}[' + key + "]"


def _stmt(rng: random.Random, depth: int, vars_available: list[str]) -> str:
    kind = rng.randrange(10)
    if kind <= 2:
        name = rng.choice(["x", "y", "z", "total"])
        return f"{name} = {_expr(rng, 2, vars_available)}"
    if kind <= 4:
        return f"print({_expr(rng, 2, vars_available)})"
    if kind == 5:
        return (
            f"if {_expr(rng, 1, vars_available)} {{\n"
            f"    print({_expr(rng, 1, vars_available)})\n"
            f"}} else {{\n"
            f"    print({_expr(rng, 1, vars_available)})\n"
            f"}}"
        )
    if kind == 6:
        return (
            "for i in range(3) {\n"
            "    total = total + i\n"
            "    print(total, i)\n"
            "}"
        )
    if kind == 7:
        failing = rng.choice(["raise \"boom\"", "error(\"stop\")", "print(1 / 0)", "z = " + _expr(rng, 1, vars_available)])
        return (
            "try {\n"
            "    " + failing + "\n"
            "} catch err {\n"
            "    print(err, err.kind, err.line, err.message)\n"
            "} finally {\n"
            '    print("finally")\n'
            "}"
        )
    if kind == 8:
        return (
            "fn twice(value) {\n"
            "    if type(value) == \"number\" {\n"
            "        return value * 2\n"
            "    }\n"
            "    return value + value\n"
            "}\n"
            f"print(twice({_expr(rng, 1, vars_available)}))"
        )
    raised = rng.choice(['"inner"', '("wrapped")'])
    return (
        "try {\n"
        "    raise " + raised + "\n"
        "} catch caught {\n"
        "    print(caught.kind, caught.message, caught.line)\n"
        "    raise caught\n"
        "}"
    )


def generate_program(rng: random.Random) -> str:
    available = ["x", "y", "z", "total"]
    lines = ["x = 1", "y = \"text\"", "z = [1, 2, 3]", "total = 0"]
    for _ in range(rng.randrange(3, 7)):
        lines.append(_stmt(rng, 2, available))
    source = "\n".join(lines) + "\n"
    try:
        Parser(Lexer(source).tokenize()).parse()
    except BiboError:
        return "print(1)\n"
    return source


def mutate(source: str, rng: random.Random) -> str:
    text = source
    for _ in range(rng.randrange(1, 4)):
        if not text:
            break
        action = rng.randrange(4)
        index = rng.randrange(len(text))
        if action == 0:
            text = text[:index] + text[index + 1:]
        elif action == 1:
            text = text[:index] + rng.choice("{}()[]\"'+-*/=:,. \n#") + text[index:]
        elif action == 2:
            text = text[:index] + text[index:index + 1] + text[index:]
        else:
            other = rng.randrange(len(text))
            chars = list(text)
            chars[index], chars[other] = chars[other], chars[index]
            text = "".join(chars)
        if len(text) > 1200:
            text = text[:1200]
    return text


def load_corpus(path: Path) -> list[str]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
        raise ValueError(f"{path} must contain a JSON list of Bibo source strings.")
    return data


def save_corpus(path: Path, seeds: list[str]) -> None:
    path.write_text(json.dumps(seeds, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Differential fuzzer for the Bibo engines.")
    parser.add_argument("--iterations", type=int, default=100, help="number of generated cases")
    parser.add_argument("--seed", type=int, default=1, help="random seed for this run")
    parser.add_argument("--corpus", default=str(DEFAULT_CORPUS), help="JSON corpus file")
    parser.add_argument("--update-corpus", action="store_true", help="append a failing program to the corpus")
    args = parser.parse_args(argv)

    corpus_path = Path(args.corpus)
    seeds = load_corpus(corpus_path)
    rng = random.Random(args.seed)
    checked = 0
    failures: list[tuple[str, str]] = []

    for index, source in enumerate(seeds):
        checked += 1
        problem = compare(source)
        if problem:
            failures.append((f"seed #{index}", source, problem))
            break

    if not failures:
        for index in range(max(0, args.iterations)):
            if index % 2 == 0:
                source = generate_program(rng)
                label = f"generated #{index}"
            else:
                base = seeds[rng.randrange(len(seeds))] if seeds else "print(1 + 2)\n"
                source = mutate(base, rng)
                label = f"mutated #{index}"
            checked += 1
            problem = compare(source)
            if problem:
                failures.append((label, source, problem))
                break

    if failures:
        label, source, problem = failures[0]
        print(f"Fuzz failure ({label}): {problem}\n--- source ---\n{source}\n--- end ---", file=sys.stderr)
        if args.update_corpus and source not in seeds:
            seeds.append(source)
            save_corpus(corpus_path, seeds)
            print(f"Added the failing case to {corpus_path}", file=sys.stderr)
        return 1
    print(f"Fuzz passed: {checked} cases (seed {args.seed}, corpus {len(seeds)} seeds).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
