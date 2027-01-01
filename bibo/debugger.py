"""Interactive VM debugger and function profiler for Bibo.

``bibo debug`` steps through a program on the reference stack VM with
breakpoints, stepping, variable inspection and a call stack view.
``bibo profile`` runs a program on either engine and reports calls, total time and
self time per Bibo function.

Both helpers drive hooks on ``bibo.vm.VM``: ``vm.debugger`` receives a line
event when execution enters a new source line, and ``vm.profiler`` receives
function call and return events. When the hooks are ``None`` the VM loop does
no timing or prompting work.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TextIO

from . import ast_nodes as ast
from .errors import BiboError, BiboExit
from .runtime import UNBOUND, BuiltinFunction, format_repr


class DebuggerQuit(Exception):
    """Raised when the user leaves the interactive debugger."""


def _value_text(value: Any) -> str:
    try:
        return format_repr(value)
    except Exception:  # noqa: BLE001
        return repr(value)


def _frame_name(code: Any) -> str:
    return "main" if code.name == "<module>" else str(code.name)


class Debugger:
    """Line-oriented interactive debugger for the reference VM."""

    def __init__(
        self,
        main_path: Path,
        source: str,
        stdin: TextIO,
        stdout: TextIO,
        initial_breakpoints: "list[int] | None" = None,
    ) -> None:
        self.main_path = Path(main_path)
        self.main_file = str(self.main_path)
        self.main_name = self.main_path.name
        self.source = source
        self.stdin = stdin
        self.stdout = stdout
        self.initial_breakpoints = sorted(set(initial_breakpoints or []))
        self.breakpoints: set[int] = set()
        self.step_mode: "str | None" = None
        self.step_depth = 0
        self.current_depth = 0
        self.current_line = 0
        self.current_filename = self.main_file
        self.current_source = source
        self.current_locals: "dict[str, Any]" = {}
        self.current_globals: "dict[str, Any]" = {}
        self.current_frames: "list[str]" = []

    # --- output -------------------------------------------------------------
    def _write(self, text: str) -> None:
        self.stdout.write(text)
        self.stdout.flush()

    # --- line events --------------------------------------------------------
    def on_line(
        self,
        line: int,
        local_values: "list[Any]",
        local_names: "list[str]",
        globals_dict: "dict[str, Any]",
        code: Any,
        call_stack: "list[tuple[Any, ...]]",
        depth: int,
    ) -> None:
        is_main = code.filename is None or code.filename == self.main_file
        reason = None
        if is_main and line in self.breakpoints:
            reason = "breakpoint"
        elif self.step_mode == "any":
            reason = "step"
        elif self.step_mode == "next" and depth <= self.step_depth:
            reason = "next"
        if reason is None:
            return
        self.step_mode = None
        filename = code.filename or self.main_file
        self.current_line = line
        self.current_depth = depth
        self.current_filename = filename
        self.current_source = code.source or self.source
        self.current_locals = {}
        for index, name in enumerate(local_names):
            if index >= len(local_values):
                break
            if name.startswith("_"):
                continue
            value = local_values[index]
            if value is not UNBOUND:
                self.current_locals[name] = value
        self.current_globals = globals_dict
        frames = [f"#0 in {_frame_name(code)} at {Path(filename).name}:{line}"]
        number = 1
        for saved in reversed(call_stack):
            caller_code = saved[0]
            saved_ip = saved[4]
            if not caller_code.positions or saved_ip <= 0 or saved_ip > len(caller_code.positions):
                continue
            caller_line = caller_code.positions[saved_ip - 1][0]
            caller_file = Path(caller_code.filename).name if caller_code.filename else self.main_name
            frames.append(f"#{number} in {_frame_name(caller_code)} at {caller_file}:{caller_line}")
            number += 1
        self.current_frames = frames
        self._write(f"Stopped at {Path(filename).name}:{line} [{reason}]\n")
        source_lines = self.current_source.split("\n")
        if 1 <= line <= len(source_lines) and source_lines[line - 1].strip():
            self._write(f"  {line}: {source_lines[line - 1].strip()}\n")
        self._prompt(running=True)

    # --- commands -----------------------------------------------------------
    def start(self) -> None:
        self._write("Bibo debugger (VM). Type help for commands.\n")
        for line in self.initial_breakpoints:
            self.breakpoints.add(line)
            self._write(f"Breakpoint at line {line}.\n")
        self._prompt(running=False)

    def _help(self) -> None:
        self._write(
            "Commands:\n"
            "  break <line>      set a breakpoint on a line in the main file\n"
            "  clear <line>      remove a breakpoint\n"
            "  breakpoints       list breakpoints\n"
            "  run               start the program\n"
            "  continue          run until the next breakpoint\n"
            "  step              stop at the next line, entering function calls\n"
            "  next              stop at the next line in the current or outer frame\n"
            "  print <name>      show a local or global variable\n"
            "  locals, globals   list variables\n"
            "  bt                show the call stack\n"
            "  list              show source around the current line\n"
            "  quit              leave the debugger\n"
        )

    def _set_breakpoint(self, line: int) -> None:
        if line in self.breakpoints:
            self._write(f"Breakpoint at line {line} is already set.\n")
            return
        self.breakpoints.add(line)
        self._write(f"Breakpoint at line {line}.\n")

    def _break(self, rest: "list[str]") -> None:
        if len(rest) != 1 or not rest[0].isdigit():
            self._write("Usage: break <line>\n")
            return
        line = int(rest[0])
        total = len(self.source.split("\n"))
        if line < 1 or line > total:
            self._write(f"Line {line} is outside the file (1-{total}).\n")
            return
        self._set_breakpoint(line)

    def _clear(self, rest: "list[str]") -> None:
        if len(rest) != 1 or not rest[0].isdigit():
            self._write("Usage: clear <line>\n")
            return
        line = int(rest[0])
        if line in self.breakpoints:
            self.breakpoints.remove(line)
            self._write(f"Cleared breakpoint at line {line}.\n")
        else:
            self._write(f"No breakpoint at line {line}.\n")

    def _list_breakpoints(self) -> None:
        if not self.breakpoints:
            self._write("No breakpoints.\n")
            return
        for line in sorted(self.breakpoints):
            self._write(f"Breakpoint at line {line}.\n")

    def _print(self, rest: "list[str]") -> None:
        name = " ".join(rest).strip()
        if not name or not name.isidentifier():
            self._write("Usage: print <name>\n")
            return
        if name in self.current_locals:
            self._write(f"{name} = {_value_text(self.current_locals[name])}\n")
        elif name in self.current_globals:
            self._write(f"{name} = {_value_text(self.current_globals[name])}\n")
        else:
            self._write(f"Name '{name}' is not defined.\n")

    def _show_locals(self) -> None:
        if not self.current_locals:
            self._write("No local variables.\n")
            return
        for name in sorted(self.current_locals):
            self._write(f"  {name} = {_value_text(self.current_locals[name])}\n")

    def _show_globals(self) -> None:
        names = [
            name
            for name, value in self.current_globals.items()
            if not name.startswith("_") and not isinstance(value, BuiltinFunction)
        ]
        if not names:
            self._write("No global variables.\n")
            return
        for name in sorted(names):
            self._write(f"  {name} = {_value_text(self.current_globals[name])}\n")

    def _backtrace(self) -> None:
        if not self.current_frames:
            self._write("No stack frames.\n")
            return
        for frame in self.current_frames:
            self._write(frame + "\n")

    def _list_source(self) -> None:
        lines = self.current_source.split("\n")
        if not self.current_line:
            self._write("No source available.\n")
            return
        start = max(1, self.current_line - 2)
        end = min(len(lines), self.current_line + 2)
        for number in range(start, end + 1):
            marker = ">" if number == self.current_line else " "
            self._write(f"{marker} {number:4} | {lines[number - 1]}\n")

    def _prompt(self, running: bool) -> bool:
        while True:
            self._write("(bibo) ")
            raw = self.stdin.readline()
            if raw == "":
                self._write("\n")
                raise DebuggerQuit()
            text = raw.strip()
            if not text:
                continue
            parts = text.split()
            command = parts[0]
            rest = parts[1:]
            if command in ("quit", "q"):
                self._write("\n")
                raise DebuggerQuit()
            if command in ("help", "h", "?"):
                self._help()
            elif command in ("break", "b"):
                self._break(rest)
            elif command == "clear":
                self._clear(rest)
            elif command in ("breakpoints", "info"):
                self._list_breakpoints()
            elif command in ("list", "l"):
                self._list_source()
            elif command in ("print", "p"):
                if not running:
                    self._write("The program has not started. Use run first.\n")
                else:
                    self._print(rest)
            elif command == "locals":
                if not running:
                    self._write("The program has not started. Use run first.\n")
                else:
                    self._show_locals()
            elif command == "globals":
                if not running:
                    self._write("The program has not started. Use run first.\n")
                else:
                    self._show_globals()
            elif command in ("bt", "where", "backtrace"):
                if not running:
                    self._write("The program has not started. Use run first.\n")
                else:
                    self._backtrace()
            elif command in ("run", "r", "continue", "c", "step", "s", "next", "n"):
                if command in ("run", "r"):
                    if not running:
                        self.step_mode = None
                        self._write("\n")
                        return True
                    self.step_mode = None
                elif command in ("continue", "c"):
                    if not running:
                        self._write("The program has not started. Use run first.\n")
                        continue
                    self.step_mode = None
                elif command in ("step", "s"):
                    if not running:
                        self._write("The program has not started. Use run first.\n")
                        continue
                    self.step_mode = "any"
                else:
                    if not running:
                        self._write("The program has not started. Use run first.\n")
                        continue
                    self.step_mode = "next"
                    self.step_depth = self.current_depth
                self._write("\n")
                return True
            else:
                self._write(f"Unknown command '{command}'. Type help for commands.\n")


def debug_program(
    program: ast.Program,
    source: str,
    main_path: Path,
    program_dir: str,
    script_args: "list[str]",
    stdin: TextIO,
    stdout: TextIO,
    initial_breakpoints: "list[int] | None" = None,
) -> int:
    """Run a program on the VM under the interactive debugger."""
    from .compiler import compile_program
    from .vm import VM

    code = compile_program(program, echo=False)
    code.filename = str(main_path)
    code.source = source
    vm = VM(stdin=stdin, stdout=stdout, base_dir=program_dir, argv=script_args)
    debugger = Debugger(main_path, source, stdin, stdout, initial_breakpoints)
    vm.debugger = debugger
    try:
        debugger.start()
    except DebuggerQuit:
        stdout.write("Debugger quit.\n")
        stdout.flush()
        return 0
    try:
        vm.run_code(code, None)
    except DebuggerQuit:
        stdout.write("Debugger quit.\n")
        stdout.flush()
        return 0
    except BiboExit as stop:
        stdout.write(f"Program exited with code {stop.code}.\n")
        stdout.flush()
        return stop.code
    stdout.write("Program finished.\n")
    stdout.flush()
    return 0


class Profiler:
    """Collect calls, total time and self time per Bibo function."""

    def __init__(self) -> None:
        self.stats: "dict[str, list[float]]" = {}
        self.stack: "list[list[Any]]" = []

    def on_call(self, name: str, now: float) -> None:
        entry = self.stats.get(name)
        if entry is None:
            entry = [0.0, 0.0, 0.0]
            self.stats[name] = entry
        entry[0] += 1
        self.stack.append([name, now, 0.0])

    def on_return(self, now: float) -> None:
        if not self.stack:
            return
        name, started, children = self.stack.pop()
        elapsed = now - started
        entry = self.stats[name]
        entry[1] += elapsed
        entry[2] += max(0.0, elapsed - children)
        if self.stack:
            self.stack[-1][2] += elapsed

    def rows(self, sort: str = "total", limit: int = 20) -> "list[dict[str, Any]]":
        raw = []
        for name, entry in self.stats.items():
            calls, total, own = entry
            raw.append((name, int(calls), total, own))
        if sort == "name":
            raw.sort(key=lambda item: item[0])
        elif sort == "calls":
            raw.sort(key=lambda item: (-item[1], item[0]))
        elif sort == "self":
            raw.sort(key=lambda item: (-item[3], item[0]))
        else:
            raw.sort(key=lambda item: (-item[2], item[0]))
        if limit > 0:
            raw = raw[:limit]
        rows = []
        for name, calls, total, own in raw:
            average = (total / calls) if calls else 0.0
            rows.append(
                {
                    "name": name,
                    "calls": calls,
                    "total_ms": round(total * 1000.0, 3),
                    "self_ms": round(own * 1000.0, 3),
                    "average_ms": round(average * 1000.0, 3),
                }
            )
        return rows


def format_profile(
    rows: "list[dict[str, Any]]", label: str, as_json: bool = False,
    backend: str = "vm", memory: dict | None = None,
) -> str:
    if as_json:
        report: dict[str, Any] = {"file": label, "functions": rows, "backend": backend}
        if memory is not None:
            report["memory"] = memory
        return json.dumps(report, indent=2) + "\n"
    title = "VM" if backend == "vm" else "Python"
    lines = [f"Bibo profile ({title}): {label}", ""]
    if memory:
        lines.append(f"Traced bytes ({memory['scope']}): current {memory['current_bytes']}, "
                     f"peak {memory['peak_bytes']}")
    if not rows:
        lines.append("No function calls were recorded.")
        return "\n".join(lines) + "\n"
    lines.append(f"{'Function':<24} {'Calls':>6} {'Total ms':>11} {'Self ms':>10} {'Avg ms':>9}")
    lines.append("-" * 64)
    for row in rows:
        lines.append(
            f"{row['name']:<24} {row['calls']:>6} {row['total_ms']:>11.3f} "
            f"{row['self_ms']:>10.3f} {row['average_ms']:>9.3f}"
        )
    return "\n".join(lines) + "\n"


def _python_hook(engine, profiler: Profiler):
    from time import perf_counter

    def hook(frame, event, arg):
        if event != "call" and event != "return":
            return
        code = frame.f_code
        info = engine._infos.get(code.co_filename)
        if info is None or not code.co_name.startswith("__bibo_fn_"):
            return
        # Integer dispatch enters a second frame for the same Bibo call.
        parent = frame.f_back
        if parent and code.co_name.endswith("__int"):
            caller = parent.f_code
            if (caller.co_filename == code.co_filename
                    and caller.co_name + "__int" == code.co_name
                    and info.line_map[caller.co_firstlineno + 1].func_name
                    == info.line_map[code.co_firstlineno + 1].func_name):
                return
        if event == "call":
            profiler.on_call(info.line_map[code.co_firstlineno + 1].func_name, perf_counter())
        else:
            profiler.on_return(perf_counter())

    return hook


def profile_program(
    program: ast.Program,
    source: str,
    main_path: Path,
    program_dir: str,
    script_args: "list[str]",
    stdin: TextIO,
    stdout: TextIO,
    sort: str = "total",
    limit: int = 20,
    as_json: bool = False,
    backend: str = "vm",
    memory: bool = False,
) -> int:
    """Profile execution, restoring any caller-owned instrumentation on exit."""
    import sys
    from time import perf_counter

    profiler = Profiler()
    hook = None
    if backend == "python":
        from .pybackend import PyBackend, generate_python

        engine = PyBackend(stdin=stdin, stdout=stdout, base_dir=program_dir, argv=script_args)
        generated = generate_python(program)
        hook = _python_hook(engine, profiler)
    elif backend == "vm":
        from .compiler import compile_program
        from .vm import VM

        code = compile_program(program, echo=False)
        code.filename = str(main_path)
        code.source = source
        vm = VM(stdin=stdin, stdout=stdout, base_dir=program_dir, argv=script_args)
        vm.profiler = profiler
    else:
        raise ValueError("Unknown profiling backend")
    exit_code = 0
    failure: "BiboError | None" = None
    allocation = None
    if memory:
        import tracemalloc

        owned = not tracemalloc.is_tracing()
        if owned:
            tracemalloc.start()
    try:
        if hook is None:
            vm.run_code(code, None)
        else:
            previous = sys.getprofile()
            try:
                sys.setprofile(hook)
                engine.run_generated(generated, source)
            finally:
                sys.setprofile(previous)
    except BiboExit as stop:
        exit_code = stop.code
    except BiboError as error:
        failure = error
    finally:
        if memory:
            current, peak = tracemalloc.get_traced_memory()
            if owned:
                tracemalloc.stop()
            allocation = {"current_bytes": current, "peak_bytes": peak,
                          "scope": "run" if owned else "existing session"}
    while profiler.stack:
        profiler.on_return(perf_counter())
    stdout.write(format_profile(profiler.rows(sort, limit), main_path.name, as_json, backend, allocation))
    stdout.flush()
    if failure is not None:
        raise failure
    return exit_code
