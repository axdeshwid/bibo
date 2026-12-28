"""Process helpers behind Bibo's ``process`` standard library module.

The user-facing API lives in ``bibo/lib/process.bibo``: ``run``, ``start``,
``wait``, ``poll``, ``kill``, ``pid``, ``release`` and ``which``. External
programs are started as argument lists without a shell unless ``shell`` is
explicitly enabled.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from typing import Any

from .errors import BiboRuntimeError
from .runtime import _check_argc, is_number, type_label

_HANDLE_KEY = "__process_handle__"
_RUN_OPTIONS = ("cwd", "env", "input", "shell", "text", "timeout")
_START_OPTIONS = ("cwd", "env", "shell")

_registry_lock = threading.RLock()
_handles: "dict[int, _ProcessHandle]" = {}
_next_handle = 0


class _ProcessHandle:
    __slots__ = ("process", "lock", "result")

    def __init__(self, process: subprocess.Popen) -> None:
        self.process = process
        self.lock = threading.Lock()
        self.result: "dict[str, Any] | None" = None


def _need_string(value: Any, what: str, line: int, col: int, name: str) -> str:
    if not isinstance(value, str):
        raise BiboRuntimeError(
            f"'{name}' needs {what} as text, but got {type_label(value)}.", line, col
        )
    return value


def _need_options(value: Any, allowed: "tuple[str, ...]", name: str, line: int, col: int) -> dict:
    if not isinstance(value, dict):
        raise BiboRuntimeError(
            f"'{name}' needs options as a map, but got {type_label(value)}.", line, col
        )
    for key in value:
        if not isinstance(key, str):
            raise BiboRuntimeError(
                f"'{name}' option names must be text, but got {type_label(key)}.", line, col
            )
        if key not in allowed:
            choices = ", ".join(allowed)
            raise BiboRuntimeError(
                f"{name} does not recognize option '{key}'. Supported options: {choices}.",
                line,
                col,
            )
    return value


def _bool_option(options: dict, key: str, default: bool, name: str, line: int, col: int) -> bool:
    if key not in options:
        return default
    value = options[key]
    if not isinstance(value, bool):
        raise BiboRuntimeError(
            f"'{name}' option '{key}' must be true or false, but got {type_label(value)}.",
            line,
            col,
        )
    return value


def _timeout_option(options: dict, name: str, line: int, col: int):
    if "timeout" not in options:
        return None
    value = options["timeout"]
    if value is None:
        return None
    if not is_number(value) or value <= 0:
        raise BiboRuntimeError(
            f"'{name}' option 'timeout' must be a positive number of seconds or null.",
            line,
            col,
        )
    return float(value)


def _cwd_option(options: dict, name: str, line: int, col: int):
    if "cwd" not in options:
        return None
    value = options["cwd"]
    if not isinstance(value, str) or not value:
        raise BiboRuntimeError(
            f"'{name}' option 'cwd' must be a non-empty folder path.", line, col
        )
    return value


def _env_option(options: dict, name: str, line: int, col: int):
    if "env" not in options:
        return None
    overrides = options["env"]
    if not isinstance(overrides, dict):
        raise BiboRuntimeError(
            f"'{name}' option 'env' must be a map of environment variable names to values.",
            line,
            col,
        )
    merged = dict(os.environ)
    for key, value in overrides.items():
        if not isinstance(key, str) or not key or "=" in key or "\x00" in key:
            raise BiboRuntimeError(
                f"'{name}' option 'env' has an invalid variable name.", line, col
            )
        if value is None:
            merged.pop(key, None)
        elif isinstance(value, str):
            if "\x00" in value:
                raise BiboRuntimeError(
                    f"'{name}' option 'env' values cannot contain null characters.", line, col
                )
            merged[key] = value
        else:
            raise BiboRuntimeError(
                f"'{name}' option 'env' values must be text or null, but got {type_label(value)}.",
                line,
                col,
            )
    return merged


def _argv(value: Any, shell: bool, name: str, line: int, col: int):
    if isinstance(value, str):
        if shell:
            if not value.strip():
                raise BiboRuntimeError(f"'{name}' needs a non-empty command.", line, col)
            return value
        raise BiboRuntimeError(
            f"'{name}' needs argv as a list of text arguments such as [\"ffmpeg\", \"-version\"]. "
            "Pass the shell option as true to run a command text.",
            line,
            col,
        )
    if not isinstance(value, list) or not value:
        raise BiboRuntimeError(
            f"'{name}' needs argv as a non-empty list of text arguments.", line, col
        )
    result = []
    for item in value:
        if not isinstance(item, str):
            raise BiboRuntimeError(
                f"'{name}' argv items must be text, but got {type_label(item)}.", line, col
            )
        result.append(item)
    if not result[0]:
        raise BiboRuntimeError(f"'{name}' needs a non-empty program name.", line, col)
    return result


def _output_value(data: Any, text_mode: bool):
    if data is None:
        data = b""
    if isinstance(data, str):
        return data if text_mode else list(data.encode("utf-8"))
    if text_mode:
        return bytes(data).decode("utf-8", errors="replace")
    return list(bytes(data))


def _result_map(status: Any, stdout: Any, stderr: Any, timed_out: bool, text_mode: bool) -> dict:
    return {
        "status": status,
        "ok": status == 0 and not timed_out,
        "timed_out": timed_out,
        "stdout": _output_value(stdout, text_mode),
        "stderr": _output_value(stderr, text_mode),
    }


def _register(handle: _ProcessHandle) -> dict:
    global _next_handle
    with _registry_lock:
        _next_handle += 1
        handle_id = _next_handle
        _handles[handle_id] = handle
    return {_HANDLE_KEY: handle_id}


def _require_handle(value: Any, name: str, line: int, col: int) -> _ProcessHandle:
    if not (
        isinstance(value, dict)
        and len(value) == 1
        and _HANDLE_KEY in value
        and type(value[_HANDLE_KEY]) is int
    ):
        raise BiboRuntimeError(
            f"'{name}' needs a process handle returned by process.start, but got {type_label(value)}.",
            line,
            col,
        )
    handle_id = value[_HANDLE_KEY]
    with _registry_lock:
        handle = _handles.get(handle_id)
    if handle is None:
        raise BiboRuntimeError(
            f"'{name}' received a process handle that was already released or is not valid.",
            line,
            col,
        )
    return handle


def _start_error(operation: str, argv: Any, error: BaseException, line: int, col: int) -> BiboRuntimeError:
    program = argv if isinstance(argv, str) else argv[0]
    if isinstance(error, FileNotFoundError):
        return BiboRuntimeError(
            f"{operation} could not start '{program}': executable not found. "
            "Use process.which to check availability.",
            line,
            col,
        )
    return BiboRuntimeError(f"{operation} could not start '{program}': {error}", line, col)


def builtin_run(engine, args, line: int, col: int, name: str):
    _check_argc("process.run", args, line, col, 2)
    name = "process.run"
    options = _need_options(args[1], _RUN_OPTIONS, name, line, col)
    shell = _bool_option(options, "shell", False, name, line, col)
    text_mode = _bool_option(options, "text", True, name, line, col)
    argv = _argv(args[0], shell, name, line, col)
    cwd = _cwd_option(options, name, line, col)
    env = _env_option(options, name, line, col)
    timeout = _timeout_option(options, name, line, col)
    input_bytes = None
    if "input" in options and options["input"] is not None:
        input_text = options["input"]
        if not isinstance(input_text, str):
            raise BiboRuntimeError(
                f"'{name}' option 'input' must be text or null, but got {type_label(input_text)}.",
                line,
                col,
            )
        input_bytes = input_text.encode("utf-8")
    try:
        completed = subprocess.run(
            argv,
            shell=shell,
            cwd=cwd,
            env=env,
            input=input_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        return _result_map(None, error.stdout, error.stderr, True, text_mode)
    except (OSError, ValueError) as error:
        raise _start_error(name, argv, error, line, col) from None
    return _result_map(completed.returncode, completed.stdout, completed.stderr, False, text_mode)


def builtin_start(engine, args, line: int, col: int, name: str):
    _check_argc("process.start", args, line, col, 2)
    name = "process.start"
    options = _need_options(args[1], _START_OPTIONS, name, line, col)
    shell = _bool_option(options, "shell", False, name, line, col)
    argv = _argv(args[0], shell, name, line, col)
    cwd = _cwd_option(options, name, line, col)
    env = _env_option(options, name, line, col)
    try:
        process = subprocess.Popen(
            argv,
            shell=shell,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except (OSError, ValueError) as error:
        raise _start_error(name, argv, error, line, col) from None
    return _register(_ProcessHandle(process))


def builtin_wait(engine, args, line: int, col: int, name: str):
    _check_argc("process.wait", args, line, col, 2)
    name = "process.wait"
    handle = _require_handle(args[0], name, line, col)
    timeout = args[1]
    if timeout is not None:
        if not is_number(timeout) or timeout < 0:
            raise BiboRuntimeError(
                f"'{name}' needs timeout as a non-negative number of seconds or null.", line, col
            )
        timeout = float(timeout)
    with handle.lock:
        if handle.result is not None:
            return dict(handle.result)
        try:
            stdout, stderr = handle.process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            return _result_map(None, b"", b"", True, True)
        handle.result = _result_map(handle.process.returncode, stdout, stderr, False, True)
        return dict(handle.result)


def builtin_poll(engine, args, line: int, col: int, name: str):
    _check_argc("process.poll", args, line, col, 1)
    handle = _require_handle(args[0], "process.poll", line, col)
    return handle.process.poll()


def builtin_kill(engine, args, line: int, col: int, name: str):
    _check_argc("process.kill", args, line, col, 1)
    handle = _require_handle(args[0], "process.kill", line, col)
    try:
        if handle.process.poll() is None:
            handle.process.kill()
    except OSError as error:
        raise BiboRuntimeError(f"process.kill failed: {error}", line, col) from None
    return None


def builtin_pid(engine, args, line: int, col: int, name: str):
    _check_argc("process.pid", args, line, col, 1)
    handle = _require_handle(args[0], "process.pid", line, col)
    return handle.process.pid


def builtin_release(engine, args, line: int, col: int, name: str):
    _check_argc("process.release", args, line, col, 1)
    _require_handle(args[0], "process.release", line, col)
    handle_id = args[0][_HANDLE_KEY]
    with _registry_lock:
        _handles.pop(handle_id, None)
    return None


def builtin_which(engine, args, line: int, col: int, name: str):
    _check_argc("process.which", args, line, col, 1)
    program = _need_string(args[0], "a program name", line, col, "process.which").strip()
    if not program:
        raise BiboRuntimeError("process.which needs a non-empty program name.", line, col)
    return shutil.which(program)
