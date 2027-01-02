"""Compare public Bibo declarations with the editor and bilingual API indexes."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from bibo.ast_nodes import FunctionDef
from bibo.lexer import Lexer
from bibo.lsp import STDLIB_MODULE_DOCS, _module_symbols
from bibo.parser import Parser


def inventory():
    modules = {}
    for path in sorted((ROOT / "bibo/lib").glob("*.bibo")):
        source = path.read_text(encoding="utf8")
        program = Parser(Lexer(source).tokenize()).parse()
        symbols = _module_symbols(path)
        functions = {}
        for stmt in program.statements:
            if not isinstance(stmt, FunctionDef) or stmt.name.startswith("_"):
                continue
            if stmt.name in functions:
                raise ValueError(f"Duplicate export {path.stem}.{stmt.name}")
            signature = source.splitlines()[stmt.line - 1].strip()
            if not signature.startswith("fn ") or not signature.endswith("{"):
                raise ValueError(f"Update signature extraction for {path.stem}.{stmt.name}")
            if not symbols or symbols.members.get(stmt.name, {}).get("kind") != "function":
                raise ValueError(f"Missing editor completion for {path.stem}.{stmt.name}")
            functions[stmt.name] = signature[3:-1].strip()
        modules[path.stem] = functions
    if set(modules) != set(STDLIB_MODULE_DOCS):
        raise ValueError(f"Editor module mismatch: {sorted(set(modules) ^ set(STDLIB_MODULE_DOCS))}")
    return modules


def index(modules):
    lines = []
    for name, functions in modules.items():
        lines.extend([f"### {name}", "", "```bibo"])
        lines.extend(name + "." + signature for signature in functions.values())
        lines.extend(["```", ""])
    return "\n".join(lines)


def check():
    modules = inventory()
    count = len(modules)
    total = sum(map(len, modules.values()))
    for name, unit in (("README.md", "modules"), ("README.tr.md", "modül"), ("docs/tr/getting-started.md", "modül")):
        source = (ROOT / name).read_text(encoding="utf8")
        if not any("lib/" in line and f"({count} {unit})" in line for line in source.splitlines()):
            raise ValueError(f"Outdated library tree in {name}")
    for name in ("docs/language.md", "docs/tr/dil-rehberi.md"):
        source = (ROOT / name).read_text(encoding="utf8")
        links = {line.split("(stdlib.md#")[1].split(")")[0] for line in source.splitlines()
                 if line.startswith("| [`") and "(stdlib.md#" in line}
        if links != set(modules):
            raise ValueError(f"Module table mismatch in {name}: {sorted(links ^ set(modules))}")
    for guide in ("docs/stdlib.md", "docs/tr/stdlib.md"):
        source = (ROOT / guide).read_text(encoding="utf8")
        for name, functions in modules.items():
            if f"| [`{name}`](#{name}) | {len(functions)} |" not in source:
                raise ValueError(f"Outdated {name} summary in {guide}")
        if not source.endswith(index(modules)):
            raise ValueError(f"Outdated public API in {guide}. Compare with python tools/check_stdlib.py --index")
    print(f"Verified {count} modules and {total} public functions.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--index"]:
        print(index(inventory()), end="")
    else:
        check()
