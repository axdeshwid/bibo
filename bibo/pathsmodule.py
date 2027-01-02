"""Host path operations shared by Bibo's files and paths modules."""

import os
import stat
from pathlib import PurePath

from .errors import BiboRuntimeError
from .runtime import _check_argc, _path_arg


def _path(args, name, line, col):
    _check_argc(name, args, line, col, 1)
    value = _path_arg(args[0], name, line, col)
    if "\0" in value:
        raise BiboRuntimeError(f"{name} path contains a null character.", line, col)
    return value


def builtin_paths_join(engine, args, line, col, name):
    _check_argc("paths.join", args, line, col, 2)
    return os.path.join(*(_path([x], "paths.join", line, col) for x in args))


def builtin_paths_normalize(engine, args, line, col, name):
    return os.path.normpath(_path(args, "paths.normalize", line, col))


def builtin_paths_parent(engine, args, line, col, name):
    return str(PurePath(_path(args, "paths.parent", line, col)).parent)


def builtin_paths_name(engine, args, line, col, name):
    return PurePath(_path(args, "paths.name", line, col)).name


def builtin_paths_extension(engine, args, line, col, name):
    return os.path.splitext(PurePath(_path(args, "paths.extension", line, col)).name)[1]


def builtin_paths_stem(engine, args, line, col, name):
    return os.path.splitext(PurePath(_path(args, "paths.stem", line, col)).name)[0]


def builtin_paths_is_absolute(engine, args, line, col, name):
    return PurePath(_path(args, "paths.is_absolute", line, col)).is_absolute()


def builtin_file_size(engine, args, line, col, name):
    path = _path(args, "files.size", line, col)
    try:
        info = os.stat(path)
        if stat.S_ISREG(info.st_mode):
            return info.st_size
    except OSError as exc:
        raise BiboRuntimeError(f"files.size failed: {exc}.", line, col) from None
    raise BiboRuntimeError("files.size requires a regular file.", line, col)


def builtin_file_lines(engine, args, line, col, name):
    path = _path(args, "files.read_lines", line, col)
    try:
        with open(path, encoding="utf-8") as stream:
            return [row.removesuffix("\n") for row in stream]
    except (OSError, UnicodeError) as exc:
        raise BiboRuntimeError(f"files.read_lines failed: {exc}.", line, col) from None
