"""Command-line interface for Bibo.

Usage:
    bibo file.bibo
    bibo run file.bibo [arguments...]
    bibo serve app.bibo [arguments...]
    bibo test [target] [-v]
    bibo
    python -m bibo file.bibo   (from the source folder, without installing)
"""

import os
import sys

from . import __version__
from .errors import BiboError, BiboExit, format_error

USAGE = f"""Bibo {__version__} - a small, beginner-friendly programming language

Usage:
  bibo <file.bibo> [arguments...]        Run a Bibo program ('args' holds the arguments)
  bibo run <file.bibo> [arguments...]    The same, with an explicit run command
  bibo serve <file.bibo> [arguments...]  Run a web program (for example a small web server)
  bibo fmt [--check] <file.bibo...>      Format .bibo files (or a folder) in place
  bibo lint [--json] <file.bibo...>      Check source for unused names and other issues
  bibo lsp                               Start the Bibo language server (stdio)
  bibo test [target] [-v]                Run Python project tests or Bibo test files
  bibo new <kind> <folder>               Create a project from a template (--list shows kinds)
  bibo doctor [--json] [--strict]        Check Python, optional packages and external tools
  bibo build <desktop|mobile> [folder]   Plan or build a desktop/mobile package (--dry-run, --name, --tool, --release)
  bibo debug [--break LINE] <file.bibo>  Step through a program on the reference VM
  bibo profile [--python|--vm] [--memory] [--sort S] [--limit N] [--json] <file.bibo>
                                         Report calls and time per function (reference VM)
  bibo docs [options]                    Browse, search or export the offline manual (docs api: Python API)
  bibo ide [file.bibo]                   Open the Tkinter editor, shell, runner and debugger
  bibo repl                              Start the interactive shell (REPL); 'bibo' with no arguments does the same
  bibo --vm <file.bibo> [arguments...]   Run with the reference stack VM
  bibo --emit-python <file.bibo>         Print the generated Python code and exit
  bibo --version                         Show the version
  bibo --help                            Show this help message

Options (place them before the file name):
  --python          Use the fast Python backend (the default)
  --vm              Use the reference bytecode VM instead
  --emit-python     Show what the fast backend compiles the program to

Test targets for 'bibo test': bibo, v06, v07, v08, v09, v10, v11, v12, v21, v22, website, all
Run 'bibo test --help' for details.

From the source folder without installing, use 'python -m bibo' instead of 'bibo'.

Examples:
  bibo run examples/hello.bibo
  bibo serve examples/web/guestbook.bibo 8000
  bibo test v08 -v
"""

TEST_USAGE = """Run the Bibo test suite or Bibo project test files.

Usage:
  bibo test                 Run every test in tests/
  bibo test <target>        Run a group (bibo, v06, v07, v08, v09, v10, v11, v12, v21, v22, website)
  bibo test <target> -v     Show each test name (for example: bibo test v08 -v)
  bibo test test_math.bibo  Run one Bibo test file (or a folder of test_*.bibo files)
  bibo test math            Run tests/test_math.bibo in a Bibo project
  bibo test all -v          Run every test and show each name

<target> may also be a dotted test name such as tests.test_v08.TestWebServer.
In this repository, tests/ holds Python tests and the full suite runs with unittest.
In a Bibo project, put tests/test_*.bibo files under tests/ and use the built-in
test(name, fn), assert, assert_true, assert_false, assert_equal, assert_not_equal
and fail() helpers. The reference VM is the semantic contract; the runner uses
the fast backend for speed.
Run the command from the project folder (the folder that contains tests/).
"""

FMT_USAGE = """Format Bibo source files.

Usage:
  bibo fmt <file.bibo...>        Format files (or folders) in place
  bibo fmt --check <file...>     Check only; exit 1 when a file needs formatting
  bibo fmt --stdin               Read source from stdin and print formatted code
  bibo fmt -h                    Show this help

Formatting is canonical and idempotent; comments and multi-line strings are
kept. Files with syntax errors are reported and left unchanged.
"""


def _run_fmt_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .errors import BiboSyntaxError
    from .formatter import format_file, format_source, parse_for_format

    check = False
    use_stdin = False
    targets: list[str] = []
    for token in arguments:
        if token in ("-h", "--help"):
            print(FMT_USAGE)
            return 0
        if token in ("--check", "-c"):
            check = True
            continue
        if token == "--stdin":
            use_stdin = True
            continue
        if token.startswith("-"):
            print(f"Error: unknown option for bibo fmt: {token}\n", file=sys.stderr)
            print(FMT_USAGE, file=sys.stderr)
            return 2
        targets.append(token)

    if use_stdin:
        if targets:
            print("Error: --stdin cannot be combined with file names.\n", file=sys.stderr)
            print(FMT_USAGE, file=sys.stderr)
            return 2
        source = sys.stdin.read()
        try:
            parse_for_format(source)
        except BiboSyntaxError as error:
            print(format_error(error, source, "<stdin>"), file=sys.stderr)
            return 1
        formatted = format_source(source)
        sys.stdout.write(formatted)
        return 0

    if not targets:
        print("Error: missing file name.\n", file=sys.stderr)
        print(FMT_USAGE, file=sys.stderr)
        return 2

    files: list[Path] = []
    for target in targets:
        path = Path(target)
        if path.is_dir():
            files.extend(sorted(candidate for candidate in path.rglob("*.bibo") if candidate.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            print(f"Error: file not found: {target}", file=sys.stderr)
            return 2
    if not files:
        print("Error: no .bibo files found.", file=sys.stderr)
        return 2

    changed_count = 0
    failed = False
    for path in files:
        try:
            source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            parse_for_format(source)
        except BiboSyntaxError as error:
            print(format_error(error, source, str(path)), file=sys.stderr)
            failed = True
            continue
        changed, formatted = format_file(path, in_place=False)
        if changed:
            changed_count += 1
            if check:
                print(f"Would reformat {path}")
            else:
                path.write_text(formatted, encoding="utf-8", newline="\n")
                print(f"Formatted {path}")
        elif not check:
            print(f"Already formatted {path}")
    if failed:
        return 1
    if check and changed_count:
        return 1
    return 0


LINT_USAGE = """Check Bibo source files for common issues.

Usage:
  bibo lint <file.bibo...>        Check files (or folders) recursively
  bibo lint --stdin               Read source from stdin
  bibo lint --json <file...>      Print diagnostics as JSON
  bibo lint -h                    Show this help

Warnings: W001 unused import, W002 unused local variable, W003 unreachable
code, W004 local or parameter shadows a built-in, W005 duplicate map key.
The command exits with status 1 when it reports a problem.
"""


def _run_lint_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .errors import BiboSyntaxError
    from .linter import Diagnostic, lint_source, lint_to_json

    as_json = False
    use_stdin = False
    targets: list[str] = []
    for token in arguments:
        if token in ("-h", "--help"):
            print(LINT_USAGE)
            return 0
        if token == "--json":
            as_json = True
            continue
        if token == "--stdin":
            use_stdin = True
            continue
        if token.startswith("-"):
            print(f"Error: unknown option for bibo lint: {token}\n", file=sys.stderr)
            print(LINT_USAGE, file=sys.stderr)
            return 2
        targets.append(token)

    if use_stdin:
        if targets:
            print("Error: --stdin cannot be combined with file names.\n", file=sys.stderr)
            return 2
        source = sys.stdin.read()
        try:
            diagnostics = lint_source(source, "<stdin>")
        except BiboSyntaxError as error:
            print(format_error(error, source, "<stdin>"), file=sys.stderr)
            return 1
        if as_json:
            sys.stdout.write(lint_to_json(diagnostics))
        else:
            for diagnostic in diagnostics:
                print(diagnostic.format())
        return 1 if diagnostics else 0

    if not targets:
        print("Error: missing file name.\n", file=sys.stderr)
        print(LINT_USAGE, file=sys.stderr)
        return 2

    files: list[Path] = []
    for target in targets:
        path = Path(target)
        if path.is_dir():
            files.extend(sorted(candidate for candidate in path.rglob("*.bibo") if candidate.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            print(f"Error: file not found: {target}", file=sys.stderr)
            return 2

    all_diagnostics: list[Diagnostic] = []
    syntax_failed = False
    for path in files:
        try:
            source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            diagnostics = lint_source(source, str(path))
        except BiboSyntaxError as error:
            source = path.read_text(encoding="utf-8-sig", errors="replace")
            print(format_error(error, source, str(path)), file=sys.stderr)
            syntax_failed = True
            continue
        all_diagnostics.extend(diagnostics)
    if as_json:
        sys.stdout.write(lint_to_json(all_diagnostics))
    else:
        for diagnostic in all_diagnostics:
            print(diagnostic.format())
    return 1 if syntax_failed or all_diagnostics else 0


TEST_GROUPS = {
    "bibo": "tests.test_bibo",
    "v06": "tests.test_v06",
    "v07": "tests.test_v07",
    "v08": "tests.test_v08",
    "v09": "tests.test_v09",
    "v10": "tests.test_v10",
    "v11": "tests.test_v11",
    "v12": "tests.test_v12",
    "v21": "tests.test_v21",
    "v22": "tests.test_v22",
    "website": "tests.test_website",
}


def _run_test_command(arguments: list[str]) -> int:
    import unittest
    from pathlib import Path

    target = None
    verbosity = 1
    for token in arguments:
        if token in ("-v", "--verbose"):
            verbosity = 2
        elif token in ("-h", "--help"):
            print(TEST_USAGE)
            return 0
        elif token.startswith("-"):
            print(f"Error: unknown option for bibo test: {token}\n", file=sys.stderr)
            print(TEST_USAGE, file=sys.stderr)
            return 2
        elif target is None:
            target = token
        else:
            print(
                f"Error: bibo test takes one test name, but got '{target}' and '{token}'.\n",
                file=sys.stderr,
            )
            print(TEST_USAGE, file=sys.stderr)
            return 2

    project = Path.cwd()
    tests_dir = project / "tests"

    # A direct .bibo test file (or a folder of them) always uses the Bibo test runner.
    if target is not None:
        direct = Path(target)
        if direct.is_file() and direct.suffix.lower() == ".bibo":
            from .testrunner import run_bibo_tests

            print(f"Bibo {__version__} test file: {direct}")
            return run_bibo_tests([direct], project, verbosity > 1)
        if direct.is_dir() and not tests_dir.is_dir():
            from .testrunner import discover_test_files, run_bibo_tests

            files = discover_test_files(direct, None)
            if not files:
                print(f"Error: no .bibo test files found in {direct}", file=sys.stderr)
                return 2
            print(f"Bibo {__version__} test files: {direct}")
            return run_bibo_tests(files, project, verbosity > 1)

    python_tests = (
        tests_dir.is_dir()
        and any(tests_dir.rglob("test_*.py"))
    )
    if not python_tests:
        from .testrunner import discover_test_files, run_bibo_tests

        if not tests_dir.is_dir():
            # A target folder may still be given from another location.
            if target is not None:
                direct = Path(target)
                if direct.is_dir():
                    files = discover_test_files(direct, None)
                    if files:
                        print(f"Bibo {__version__} test files: {direct}")
                        return run_bibo_tests(files, project, verbosity > 1)
            print(
                "Error: the tests folder was not found here. Run bibo test from the Bibo project folder.",
                file=sys.stderr,
            )
            return 2
        files = discover_test_files(tests_dir, target)
        if not files:
            if target is not None:
                print(f"Error: no Bibo test file found for '{target}' in tests/.", file=sys.stderr)
            else:
                print("Error: no .bibo test files found in tests/.", file=sys.stderr)
            return 2
        print(f"Bibo {__version__} test files" + (f" - {target}" if target else ""))
        return run_bibo_tests(files, project, verbosity > 1)

    project_text = str(project)
    if project_text not in sys.path:
        sys.path.insert(0, project_text)

    loader = unittest.TestLoader()
    try:
        if target is None or target == "all":
            suite = loader.discover("tests", top_level_dir=project_text)
        else:
            module_name = TEST_GROUPS.get(target, target)
            suite = loader.loadTestsFromNames([module_name])
    except Exception as error:  # noqa: BLE001
        print(f"Error: could not load tests: {error}", file=sys.stderr)
        return 2

    print(f"Bibo {__version__} tests" + (f" - {target}" if target else ""))
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


NEW_USAGE = """Create a Bibo project from a template.

Usage:
  bibo new --list
  bibo new <kind> <folder>

Kinds: cli, web, api, gui, game2d, game3d, mobile, ml
"""

DOCTOR_USAGE = """Check Python, optional packages and external tools for Bibo projects.

Usage:
  bibo doctor [--json] [--strict]

Options:
  --json    Print the report as JSON
  --strict  Exit with code 1 when any optional package or external tool is missing
"""

BUILD_USAGE = """Plan or build a desktop or mobile package for a Bibo project.

Usage:
  bibo build desktop [folder] [--name Name] [--windowed] [--dry-run]
  bibo build mobile [folder] [--tool buildozer|briefcase] [--release] [--dry-run]

Desktop builds use PyInstaller; mobile builds use Buildozer (default) or Briefcase.
"""


def _run_new_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .devtools import KIND_DESCRIPTIONS, KINDS, create_project

    if not arguments:
        print(NEW_USAGE, file=sys.stderr)
        return 2
    if arguments[0] in ("-h", "--help"):
        print(NEW_USAGE, end="")
        return 0
    if arguments[0] in ("--list", "-l"):
        for kind in KINDS:
            print(f"{kind:8} {KIND_DESCRIPTIONS[kind]}")
        return 0
    if len(arguments) != 2:
        print("Error: usage: bibo new <kind> <folder>\n", file=sys.stderr)
        print(NEW_USAGE, file=sys.stderr)
        return 2
    kind, folder_text = arguments
    folder = Path(folder_text)
    try:
        written = create_project(kind, folder)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(f"Created {kind} project in {folder}")
    for path in sorted(written):
        print("  " + path.relative_to(folder).as_posix())
    print(f"\nNext: cd {folder} && bibo run main.bibo")
    if kind in ("cli", "web", "api", "game2d", "game3d", "ml"):
        print("Tests: bibo test")
    return 0


def _run_doctor_command(arguments: list[str]) -> int:
    from .devtools import doctor_report, doctor_strict_failure, format_doctor

    as_json = False
    strict = False
    for argument in arguments:
        if argument in ("-h", "--help"):
            print(DOCTOR_USAGE, end="")
            return 0
        if argument == "--json":
            as_json = True
        elif argument == "--strict":
            strict = True
        else:
            print(f"Error: unknown option for 'bibo doctor': {argument}", file=sys.stderr)
            return 2
    report = doctor_report()
    sys.stdout.write(format_doctor(report, as_json))
    if strict and doctor_strict_failure(report):
        return 1
    return 0


def _run_build_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .devtools import build_desktop, build_mobile

    if not arguments:
        print(BUILD_USAGE, file=sys.stderr)
        return 2
    if arguments[0] in ("-h", "--help"):
        print(BUILD_USAGE, end="")
        return 0
    kind = arguments[0]
    if kind not in ("desktop", "mobile"):
        print("Error: usage: bibo build <desktop|mobile> [folder] [options]\n", file=sys.stderr)
        print(BUILD_USAGE, file=sys.stderr)
        return 2
    folder_text = "."
    name = None
    tool = "buildozer"
    tool_given = False
    dry_run = False
    windowed = False
    release = False
    index = 1
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--dry-run":
            dry_run = True
        elif argument == "--windowed":
            windowed = True
        elif argument == "--release":
            release = True
        elif argument in ("--name", "--tool"):
            index += 1
            if index >= len(arguments):
                print(f"Error: {argument} needs a value.", file=sys.stderr)
                return 2
            if argument == "--name":
                name = arguments[index]
            else:
                tool = arguments[index]
                tool_given = True
        elif argument.startswith("-"):
            print(f"Error: unknown option for 'bibo build': {argument}", file=sys.stderr)
            return 2
        else:
            folder_text = argument
        index += 1
    if kind == "desktop" and (tool_given or release):
        print("Error: --tool and --release are only for mobile builds.", file=sys.stderr)
        return 2
    if kind == "mobile" and (name is not None or windowed):
        print("Error: --name and --windowed are only for desktop builds.", file=sys.stderr)
        return 2
    if tool not in ("buildozer", "briefcase"):
        print("Error: --tool must be 'buildozer' or 'briefcase'.", file=sys.stderr)
        return 2
    try:
        if kind == "desktop":
            code, message = build_desktop(Path(folder_text), name=name, dry_run=dry_run, windowed=windowed)
        else:
            code, message = build_mobile(Path(folder_text), tool=tool, release=release, dry_run=dry_run)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    stream = sys.stdout if code == 0 else sys.stderr
    stream.write(message)
    return code


DEBUG_USAGE = """Debug a Bibo program on the reference VM.

Usage:
  bibo debug [--break LINE] <file.bibo> [arguments...]

Commands at the (bibo) prompt:
  break <line>, clear <line>, breakpoints, run, continue, step, next,
  print <name>, locals, globals, bt, list, quit
"""

PROFILE_USAGE = """Profile Bibo function calls on either engine.

Usage:
  bibo profile [--python|--vm] [--memory] [--sort total|self|calls|name] [--limit N] [--json] <file.bibo> [arguments...]

Options:
  --python  Profile generated Python functions (inlined calls have no frame)
  --vm      Profile the reference VM (default)
  --memory  Include traced allocation totals and peak bytes
  --sort    Sort rows by total time (default), self time, calls or name
  --limit   Show at most N functions (0 shows all, default 20)
  --json    Print a JSON report with calls, total_ms, self_ms and average_ms
"""


def _read_script_file(first: str) -> "tuple[str | None, str | None]":
    if not os.path.isfile(first):
        return None, f"Error: file not found: {first}"
    try:
        with open(first, "rb") as handle:
            data = handle.read()
    except OSError as error:
        return None, f"Error: could not read '{first}': {error}"
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        source = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, f"Error: '{first}' is not valid UTF-8. Save it with UTF-8 encoding."
    if "\r" in source:
        source = source.replace("\r\n", "\n").replace("\r", "\n")
    return source, None


def _run_debug_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .debugger import debug_program

    initial_breakpoints: list[int] = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument in ("-h", "--help"):
            print(DEBUG_USAGE, end="")
            return 0
        if argument in ("-b", "--break"):
            if index + 1 >= len(arguments):
                print("Error: --break needs a line number.", file=sys.stderr)
                return 2
            try:
                line = int(arguments[index + 1])
            except ValueError:
                print("Error: --break needs a line number.", file=sys.stderr)
                return 2
            if line < 1:
                print("Error: --break needs a positive line number.", file=sys.stderr)
                return 2
            initial_breakpoints.append(line)
            index += 2
            continue
        if argument == "--":
            index += 1
            break
        if argument.startswith("-"):
            print(f"Error: unknown option for 'bibo debug': {argument}", file=sys.stderr)
            return 2
        break
    if index >= len(arguments):
        print("Error: missing file name.\n", file=sys.stderr)
        print(DEBUG_USAGE, file=sys.stderr)
        return 2
    first = arguments[index]
    script_args = arguments[index + 1:]
    source, error_message = _read_script_file(first)
    if source is None:
        print(error_message, file=sys.stderr)
        return 2
    try:
        from .lexer import Lexer
        from .parser import Parser

        program = Parser(Lexer(source).tokenize()).parse()
        line_count = len(source.split("\n"))
        for line in initial_breakpoints:
            if line > line_count:
                print(
                    f"Error: breakpoint line {line} is outside the file (1-{line_count}).",
                    file=sys.stderr,
                )
                return 2
        main_path = Path(os.path.abspath(first))
        return debug_program(
            program,
            source,
            main_path,
            os.path.dirname(str(main_path)),
            script_args,
            sys.stdin,
            sys.stdout,
            initial_breakpoints,
        )
    except BiboError as error:
        error_source = error.source if error.source is not None else source
        error_file = error.filename if error.filename is not None else first
        print(format_error(error, error_source, error_file), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped (Ctrl+C).", file=sys.stderr)
        return 130


def _run_profile_command(arguments: list[str]) -> int:
    from pathlib import Path

    from .debugger import profile_program

    as_json = False
    backend = None
    memory = False
    sort = "total"
    limit = 20
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument in ("-h", "--help"):
            print(PROFILE_USAGE, end="")
            return 0
        if argument in ("--python", "--vm", "--memory"):
            if argument == "--memory":
                memory = True
            elif backend and backend != argument[2:]:
                print("Error: choose either --python or --vm.", file=sys.stderr)
                return 2
            else:
                backend = argument[2:]
            index += 1
            continue
        if argument == "--json":
            as_json = True
            index += 1
            continue
        if argument == "--sort":
            if index + 1 >= len(arguments):
                print("Error: --sort needs total, self, calls or name.", file=sys.stderr)
                return 2
            sort = arguments[index + 1]
            if sort not in ("total", "self", "calls", "name"):
                print("Error: --sort must be total, self, calls or name.", file=sys.stderr)
                return 2
            index += 2
            continue
        if argument == "--limit":
            if index + 1 >= len(arguments):
                print("Error: --limit needs a whole number.", file=sys.stderr)
                return 2
            try:
                limit = int(arguments[index + 1])
            except ValueError:
                print("Error: --limit needs a whole number.", file=sys.stderr)
                return 2
            if limit < 0:
                print("Error: --limit must be zero or greater.", file=sys.stderr)
                return 2
            index += 2
            continue
        if argument == "--":
            index += 1
            break
        if argument.startswith("-"):
            print(f"Error: unknown option for 'bibo profile': {argument}", file=sys.stderr)
            return 2
        break
    if index >= len(arguments):
        print("Error: missing file name.\n", file=sys.stderr)
        print(PROFILE_USAGE, file=sys.stderr)
        return 2
    first = arguments[index]
    script_args = arguments[index + 1:]
    source, error_message = _read_script_file(first)
    if source is None:
        print(error_message, file=sys.stderr)
        return 2
    try:
        from .lexer import Lexer
        from .parser import Parser

        program = Parser(Lexer(source).tokenize()).parse()
        main_path = Path(os.path.abspath(first))
        return profile_program(
            program,
            source,
            main_path,
            os.path.dirname(str(main_path)),
            script_args,
            sys.stdin,
            sys.stdout,
            sort,
            limit,
            as_json,
            backend or "vm",
            memory,
        )
    except BiboError as error:
        error_source = error.source if error.source is not None else source
        error_file = error.filename if error.filename is not None else first
        print(format_error(error, error_source, error_file), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped (Ctrl+C).", file=sys.stderr)
        return 130


def main(argv: list[str] | None = None) -> int:
    # Make sure Unicode characters never crash output on redirected Windows
    # streams whose encoding may not cover them.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass

    args = sys.argv[1:] if argv is None else argv

    if not args:
        from .repl import run_repl

        try:
            return run_repl()
        except KeyboardInterrupt:
            print()
            return 0

    # Bibo's own commands. 'run' and 'serve' both run a program; 'serve' just
    # reads better for web examples. Plain 'bibo file.bibo' keeps working.
    if args[0] == "test":
        return _run_test_command(args[1:])
    if args[0] == "fmt":
        return _run_fmt_command(args[1:])
    if args[0] == "lint":
        return _run_lint_command(args[1:])
    if args[0] == "lsp":
        from .lsp import run_lsp_stdio

        return run_lsp_stdio()
    if args[0] == "new":
        return _run_new_command(args[1:])
    if args[0] == "doctor":
        return _run_doctor_command(args[1:])
    if args[0] == "build":
        return _run_build_command(args[1:])
    if args[0] == "debug":
        return _run_debug_command(args[1:])
    if args[0] == "profile":
        return _run_profile_command(args[1:])
    if args[0] == "docs":
        from .manual import run_docs_command

        return run_docs_command(args[1:])
    if args[0] == "ide":
        from .ide import run_ide

        return run_ide(args[1:])
    if args[0] == "repl":
        from .repl import REPL_USAGE, run_repl

        repl_arguments = args[1:]
        if repl_arguments:
            if repl_arguments[0] in ("-h", "--help"):
                print(REPL_USAGE, end="")
                return 0
            print(f"Error: unknown option for 'bibo repl': {repl_arguments[0]}", file=sys.stderr)
            print(REPL_USAGE, file=sys.stderr)
            return 2
        try:
            return run_repl()
        except KeyboardInterrupt:
            print()
            return 0
    if args[0] in ("run", "serve"):
        args = args[1:]
        if not args:
            print("Error: missing file name.\n", file=sys.stderr)
            print(USAGE, file=sys.stderr)
            return 2

    backend = "python"
    emit_python_code = False
    index = 0
    while index < len(args):
        token = args[index]
        if token in ("--version", "-v"):
            print(f"Bibo {__version__}")
            return 0
        if token in ("--help", "-h"):
            print(USAGE)
            return 0
        if token == "--vm":
            backend = "vm"
            index += 1
            continue
        if token in ("--python", "--fast"):
            backend = "python"
            index += 1
            continue
        if token == "--emit-python":
            emit_python_code = True
            index += 1
            continue
        if token.startswith("-"):
            print(f"Error: unknown option: {token}\n", file=sys.stderr)
            print(USAGE, file=sys.stderr)
            return 2
        break

    if index >= len(args):
        print("Error: missing file name.\n", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2

    first = args[index]
    script_args = args[index + 1:]
    if not os.path.isfile(first):
        print(f"Error: file not found: {first}", file=sys.stderr)
        return 2
    try:
        with open(first, "rb") as handle:
            data = handle.read()
    except OSError as error:
        print(f"Error: could not read '{first}': {error}", file=sys.stderr)
        return 2
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        source = data.decode("utf-8")
    except UnicodeDecodeError:
        print(f"Error: '{first}' is not valid UTF-8. Save the file with UTF-8 encoding.", file=sys.stderr)
        return 2
    if "\r" in source:
        # Keep the same line endings as text mode's universal newlines.
        source = source.replace("\r\n", "\n").replace("\r", "\n")

    try:
        from .lexer import Lexer
        from .parser import Parser

        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse()
        if emit_python_code:
            from .pybackend import generate_python

            sys.stdout.write(generate_python(program, echo=False).source)
            return 0
        program_dir = os.path.dirname(os.path.abspath(first))
        if backend == "vm":
            from .vm import VM

            # Local modules are looked for next to the program file.
            VM(base_dir=program_dir, argv=script_args).run(program)
        else:
            from .pybackend import PyBackend

            PyBackend(base_dir=program_dir, argv=script_args).run(program, source)
    except BiboExit as stop:
        return stop.code
    except BiboError as error:
        # Errors inside an imported module carry that module's file and source.
        error_source = error.source if error.source is not None else source
        error_file = error.filename if error.filename is not None else first
        print(format_error(error, error_source, error_file), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped (Ctrl+C).", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
