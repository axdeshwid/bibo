"""User-facing test runner for Bibo test files (``bibo test`` in a project).

A test file uses the built-in ``test(name, fn)`` helper together with
``assert``, ``assert_true``, ``assert_false``, ``assert_equal``,
``assert_not_equal`` and ``fail``. Each registered function runs in its own
try/except block, so one failing test does not stop the others.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from .errors import BiboError, BiboExit, format_error
from .lexer import Lexer
from .parser import Parser
from .pybackend import PyBackend


def discover_test_files(tests_dir: Path, target: str | None = None) -> list[Path]:
    """Find Bibo test files for a target file, name, folder or the whole tests dir."""
    if target is not None:
        direct = Path(target)
        if direct.is_file() and direct.suffix.lower() == ".bibo":
            return [direct]
        if direct.is_dir():
            return sorted(path for path in direct.rglob("*.bibo") if path.is_file())
        candidate = tests_dir / f"test_{target}.bibo"
        if candidate.is_file():
            return [candidate]
        candidate = tests_dir / target
        if candidate.is_file() and candidate.suffix.lower() == ".bibo":
            return [candidate]
        candidate = tests_dir / f"{target}.bibo"
        if candidate.is_file():
            return [candidate]
        return []
    return sorted(
        path
        for path in tests_dir.rglob("*.bibo")
        if path.is_file() and path.name.startswith("test_")
    )


def run_bibo_tests(paths: list[Path], project_root: Path, verbose: bool = False, stdout=None) -> int:
    """Run Bibo test files and return 0 on success, 1 on any failure."""
    out = stdout if stdout is not None else sys.stdout
    passed = 0
    failed = 0
    for path in paths:
        path = path.resolve()
        try:
            source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        except OSError as error:
            out.write(f"  FAIL {path}: could not read file: {error}\n")
            failed += 1
            continue
        try:
            program = Parser(Lexer(source).tokenize()).parse()
        except BiboError as error:
            out.write(f"  FAIL {path}\n")
            for line in format_error(error, source, str(path)).splitlines():
                out.write("      " + line + "\n")
            failed += 1
            continue

        captured = io.StringIO()
        base_dir = project_root if project_root.is_dir() else path.parent
        engine = PyBackend(stdout=captured, stdin=io.StringIO(""), base_dir=base_dir)
        registry: list = []
        engine.test_registry = registry
        try:
            engine.run(program, source)
        except BiboExit as stop:
            out.write(f"  FAIL {path}: exit({stop.code}) during top-level test code\n")
            failed += 1
            continue
        except BiboError as error:
            out.write(f"  FAIL {path}: error while loading tests\n")
            error_source = error.source if error.source is not None else source
            error_file = error.filename if error.filename is not None else str(path)
            for line in format_error(error, error_source, error_file).splitlines():
                out.write("      " + line + "\n")
            failed += 1
            continue

        if not registry:
            # A file without test() calls is a single implicit test.
            if path.name.startswith("test_"):
                out.write(f"  PASS {path} (no test() calls; ran as a script)\n")
                passed += 1
            else:
                out.write(f"  PASS {path}\n")
                passed += 1
            continue

        for title, func, line, col in registry:
            previous_stdout = engine.stdout
            engine.stdout = io.StringIO()
            try:
                engine.call_function(func, [], line, col)
            except BiboExit as stop:
                failed += 1
                out.write(f"  FAIL {path}: {title} (exit {stop.code})\n")
                continue
            except BiboError as error:
                failed += 1
                out.write(f"  FAIL {path}: {title}\n")
                for text in format_error(error, source, str(path)).splitlines():
                    out.write("      " + text + "\n")
                continue
            except Exception as error:  # noqa: BLE001
                failed += 1
                out.write(f"  FAIL {path}: {title}: {type(error).__name__}: {error}\n")
                continue
            finally:
                engine.stdout = previous_stdout
            passed += 1
            if verbose:
                out.write(f"  PASS {path}: {title}\n")
            else:
                out.write(f"  PASS {path}: {title}\n")
    out.write(f"\n{passed} passed, {failed} failed.\n")
    return 0 if failed == 0 else 1
