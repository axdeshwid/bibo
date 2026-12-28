"""Tests for the v2.3.0 py interoperability module.

The same source runs on the fast Python backend and the reference VM. Tests
that need optional packages (Tk, NumPy, pygame, Pillow) skip when the package
is not installed; the core tests use only the Python standard library.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from bibo import BiboError, run


def result_of(source: str, backend: str, base_dir=None):
    out = io.StringIO()
    try:
        run(source, stdout=out, stdin=io.StringIO(""), backend=backend, base_dir=base_dir)
        return ("ok", out.getvalue())
    except BiboError as error:
        return ("error", out.getvalue(), error.kind, error.message, error.line, tuple(error.trace))


def both(test: unittest.TestCase, source: str, base_dir=None):
    fast = result_of(source, "python", base_dir)
    vm = result_of(source, "vm", base_dir)
    test.assertEqual(fast, vm, msg=source)
    return fast


def both_output(test: unittest.TestCase, source: str, base_dir=None) -> str:
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "ok", msg=f"{source}\n{result!r}")
    return result[1]


def both_error(test: unittest.TestCase, source: str, base_dir=None):
    result = both(test, source, base_dir)
    test.assertEqual(result[0], "error", msg=f"{source}\n{result!r}")
    return result


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


class PyBridgeCoreTests(unittest.TestCase):
    def test_load_call_attr_and_kwargs(self):
        source = """
import py

m = py.load("math")
print(py.call(m, "sqrt", [16]))
print(py.attr(m, "pi") > 3.14)
print(py.describe(m))
print(py.available("math"), py.available("definitely_not_a_module_xyz"))
j = py.load("json")
print(py.call(j, "dumps", [{"b": 1, "a": [1, 2]}], {"sort_keys": true}))
print(py.call(j, "dumps", [[1, 2]], {"separators": [",", ":"]}))
"""
        expected = (
            "4\n"
            "true\n"
            "module 'math'\n"
            "true false\n"
            '{"a": [1, 2], "b": 1}\n'
            "[1,2]\n"
        )
        self.assertEqual(both_output(self, source), expected)

    def test_value_conversions(self):
        source = """
import py

b = py.load("builtins")
print(py.call(b, "divmod", [7, 2]))
print(py.call(b, "list", [[1, 2, 3]]))
print(py.call(b, "dict", [], {"a": 1, "b": "two"}))
print(py.call(b, "isinstance", [[1, 2, 3], py.attr(b, "list")]))
s = py.call(b, "set", [[3, 1, 2, 1]])
print(len(s), 2 in s, 9 in s)
print(py.attr(b, "None") == null)
j = py.load("json")
parsed = py.call(j, "loads", ['{"name": "Bibo", "tags": ["tiny", "fast"], "ok": true, "score": 2.5, "missing": null}'])
print(parsed["name"], parsed["tags"], parsed["ok"], parsed["score"], parsed["missing"])
h = py.call(b, "dict", [[[1, "one"], [2, "two"]]])
print(py.describe(h))
print(py.item(h, 2), py.item(h, 1))
py.set_item(h, 3, "three")
print(py.item(h, 3))
print(py.describe(h))
"""
        expected = (
            "[3, 1]\n"
            "[1, 2, 3]\n"
            '{"a": 1, "b": "two"}\n'
            "true\n"
            "3 true false\n"
            "true\n"
            'Bibo ["tiny", "fast"] true 2.5 null\n'
            "'builtins.dict'\n"
            "two one\n"
            "three\n"
            "'builtins.dict'\n"
        )
        self.assertEqual(both_output(self, source), expected)

    def test_invoke_and_sequence_handles(self):
        source = """
import py

m = py.load("math")
print(py.invoke(py.attr(m, "sqrt"), [25]))
arr = py.load("array")
a = py.call(arr, "array", ["i", [1, 2, 3]])
print(py.call(a, "tolist", []))
py.call(a, "append", [4])
print(py.item(a, 3))
py.set_item(a, 0, 9)
print(py.call(a, "tolist", []))
print(py.invoke(py.attr(a, "tolist"), []))
"""
        expected = "5\n[1, 2, 3]\n4\n[9, 2, 3, 4]\n[9, 2, 3, 4]\n"
        self.assertEqual(both_output(self, source), expected)

    def test_bibo_functions_as_python_callbacks(self):
        source = """
import py

fn add(a, b) {
    return a + b
}

fn negative(n) {
    return 0 - n
}

f = py.load("functools")
print(py.call(f, "reduce", [add, [1, 2, 3, 4, 5]]))
b = py.load("builtins")
print(py.call(b, "sorted", [[3, 1, 4, 1, 5]], {"key": negative}))
wrapped = py.callback(add)
print(py.invoke(wrapped, [10, 32]))
print(py.call(b, "callable", [wrapped]))
"""
        expected = "15\n[5, 4, 3, 1, 1]\n42\ntrue\n"
        self.assertEqual(both_output(self, source), expected)

    def test_bytes_helper(self):
        source = """
import py

b64 = py.load("base64")
print(py.call(b64, "b64encode", [py.bytes([104, 101, 108, 108, 111])]))
print(py.call(b64, "b64decode", [py.bytes([83, 71, 86, 115, 98, 71, 56, 61])]))
builtins = py.load("builtins")
print(py.call(builtins, "len", [py.bytes([1, 2, 3, 4])]))
print(py.call(builtins, "list", [py.bytes([])]))
"""
        expected = "[97, 71, 86, 115, 98, 71, 56, 61]\n[72, 101, 108, 108, 111]\n4\n[]\n"
        self.assertEqual(both_output(self, source), expected)

    def test_release_and_stale_handles(self):
        source = """
import py

m = py.load("math")
print(py.call(m, "sqrt", [9]))
py.release(m)
try {
    py.call(m, "sqrt", [9])
} catch err {
    print("released:", err.message)
}
"""
        result = both_output(self, source)
        self.assertTrue(result.startswith("3\nreleased: 'py.call' received a Python handle"), result)

        error = both_error(self, 'import py\npy.release({"__py_handle__": 999999})\n')
        self.assertIn("already released or is not valid", error[3])

    def test_error_messages(self):
        cases = [
            ('import py\npy.load("no_such_module_xyz_v23")\n', "py.load could not import 'no_such_module_xyz_v23'"),
            ('import py\npy.load("")\n', "py.load needs a non-empty Python module name."),
            ('import py\npy.load(".relative")\n', "py.load needs an absolute module name"),
            ('import py\nm = py.load("math")\npy.call(m, "nope", [])\n', "module 'math' has no attribute 'nope'."),
            ('import py\nm = py.load("math")\npy.call(m, "pi", [])\n', "is not callable"),
            ('import py\npy.call(5, "x", [])\n', "needs a Python object handle"),
            ('import py\nm = py.load("math")\npy.call(m, "sqrt", "x")\n', "needs positional arguments as a list"),
            ('import py\nm = py.load("math")\npy.call(m, "sqrt", [4], [])\n', "needs keyword arguments as a map"),
            ('import py\nm = py.load("math")\npy.call(m, "sqrt", [-1])\n', "py.call('sqrt') failed: ValueError"),
            ('import py\npy.invoke(5, [])\n', "py.invoke needs a callable value"),
            ('import py\npy.bytes([256])\n', "py.bytes needs whole numbers from 0 to 255"),
            ('import py\npy.bytes(["a"])\n', "py.bytes needs whole numbers from 0 to 255"),
            ('import py\nfn f() { return 1 }\npy.callback(5)\n', "py.callback needs a Bibo function"),
            ('import py\na = []\nappend(a, a)\nb = py.load("builtins")\npy.call(b, "len", [a])\n', "cannot pass a list that contains itself"),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


class PyBridgeStdlibDemoTests(unittest.TestCase):
    def test_tkinter_window_when_display_is_available(self):
        if not has_module("tkinter"):
            self.skipTest("tkinter is not installed")
        source = """
import py

tk = py.load("tkinter")
available = true
root = null
try {
    root = py.call(tk, "Tk", [])
} catch err {
    available = false
    print("tk unavailable")
}
if available {
    py.call(root, "title", ["Bibo interop"])
    py.call(root, "withdraw", [])
    state = {"clicks": 0}

    fn on_click() {
        state["clicks"] = state["clicks"] + 1
        print("clicked", state["clicks"])
    }

    label = py.call(tk, "Label", [root], {"text": "Hello from Bibo"})
    button = py.call(tk, "Button", [root], {"text": "Click", "command": on_click})
    py.call(button, "invoke", [])
    py.call(button, "invoke", [])
    print(py.call(label, "cget", ["text"]))
    canvas = py.call(tk, "Canvas", [root], {"width": 40, "height": 40})
    line = py.call(canvas, "create_line", [[0, 0, 20, 20]])
    print(type(line))
    py.call(root, "destroy", [])
    print("gui ok")
}
"""
        output = both_output(self, source)
        if output == "tk unavailable\n":
            self.skipTest("no display available for Tk")
        self.assertEqual(output, "clicked 1\nclicked 2\nHello from Bibo\nnumber\ngui ok\n")

    def test_wave_audio_generation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tone.wav"
            literal = json.dumps(str(path))
            source = f"""
import py

wave = py.load("wave")
w = py.call(wave, "open", [{literal}, "wb"])
py.call(w, "setnchannels", [1])
py.call(w, "setsampwidth", [2])
py.call(w, "setframerate", [8000])
frames = []
i = 0
while i < 800 {{
    sample = 0
    if i % 40 < 20 {{
        sample = 10000
    }} else {{
        sample = -10000
    }}
    frames = frames + [sample & 255, (sample >> 8) & 255]
    i = i + 1
}}
py.call(w, "writeframes", [py.bytes(frames)])
py.call(w, "close", [])
r = py.call(wave, "open", [{literal}, "rb"])
print(py.call(r, "getnchannels", []), py.call(r, "getsampwidth", []), py.call(r, "getframerate", []), py.call(r, "getnframes", []))
print(py.call(r, "readframes", [4]))
py.call(r, "close", [])
"""
            output = both_output(self, source)
            self.assertEqual(output, "1 2 8000 800\n[16, 39, 16, 39, 16, 39, 16, 39]\n")
            with wave.open(str(path), "rb") as handle:
                self.assertEqual(handle.getnchannels(), 1)
                self.assertEqual(handle.getsampwidth(), 2)
                self.assertEqual(handle.getframerate(), 8000)
                self.assertEqual(handle.getnframes(), 800)
                self.assertEqual(handle.readframes(2), bytes([16, 39, 16, 39]))

    def test_ctypes_native_library_call(self):
        source = """
import py

ct = py.load("ctypes")
value = py.call(ct, "c_int", [41])
print(py.attr(value, "value"))
py.set_attr(value, "value", 99)
print(py.attr(value, "value"))
os = py.load("os")
name = py.attr(os, "name")
libname = ""
if name == "nt" {
    libname = "msvcrt"
} else {
    util = py.load("ctypes.util")
    libname = py.call(util, "find_library", ["c"])
    if libname == null {
        libname = "libc.so.6"
    }
}
lib = py.call(ct, "CDLL", [libname])
print(py.call(lib, "strlen", [py.bytes([104, 105, 0])]))
"""
        self.assertEqual(both_output(self, source), "41\n99\n2\n")


class PyBridgeOptionalBackendTests(unittest.TestCase):
    def test_numpy_matmul_when_installed(self):
        if not has_module("numpy"):
            self.skipTest("NumPy is not installed")
        source = """
import py

np = py.load("numpy")
print(py.available("numpy"))
a = py.call(np, "array", [[[[1, 2], [3, 4]], [[5, 6], [7, 8]]]])
print(py.attr(a, "shape"))
b = py.attr(a, "T")
c = py.call(np, "matmul", [a, b])
print(py.call(c, "tolist", []))
builtins = py.load("builtins")
print(py.call(builtins, "int", [py.call(c, "sum", [])]))
flat = py.call(a, "reshape", [[4, 2]])
print(py.attr(flat, "shape"), py.call(flat, "tolist", []))
print(py.call(builtins, "bool", [py.call(np, "allclose", [py.call(np, "matmul", [a, b]), c])]))
"""
        output = both_output(self, source)
        self.assertEqual(
            output,
            "true\n[2, 2, 2]\n"
            "[[[7, 19], [15, 43]], [[34, 78], [46, 106]]]\n"
            "348\n"
            "[4, 2] [[1, 2], [3, 4], [5, 6], [7, 8]]\n"
            "true\n",
        )

    def test_pillow_image_when_installed(self):
        if not has_module("PIL"):
            self.skipTest("Pillow is not installed")
        source = """
import py

image = py.load("PIL.Image")
img = py.call(image, "new", ["RGB", py.tuple([8, 8]), py.tuple([255, 0, 0])])
print(py.attr(img, "size"))
print(py.call(img, "getpixel", [py.tuple([2, 2])]))
py.call(img, "putpixel", [py.tuple([1, 1]), py.tuple([0, 255, 0])])
print(py.call(img, "getpixel", [py.tuple([1, 1])]))
py.call(img, "close", [])
"""
        self.assertEqual(both_output(self, source), "[8, 8]\n[255, 0, 0]\n[0, 255, 0]\n")

    def test_pygame_headless_when_installed(self):
        if not has_module("pygame"):
            self.skipTest("pygame is not installed")
        source = """
import py

os = py.load("os")
env = py.attr(os, "environ")
py.set_item(env, "SDL_VIDEODRIVER", "dummy")
py.set_item(env, "SDL_AUDIODRIVER", "dummy")
py.set_item(env, "PYGAME_HIDE_SUPPORT_PROMPT", "1")
pd = py.load("pygame")
py.call(pd, "init", [])
display = py.load("pygame.display")
surface = py.call(display, "set_mode", [[64, 64]])
py.call(surface, "fill", [[10, 20, 30]])
print(py.call(surface, "get_size", []))
color = py.call(surface, "get_at", [[0, 0]])
print(py.item(color, 0), py.item(color, 1), py.item(color, 2))
py.call(pd, "quit", [])
"""
        self.assertEqual(both_output(self, source), "[64, 64]\n10 20 30\n")


class PyBridgeLauncherTests(unittest.TestCase):
    def test_launcher_enables_site_packages_lazily(self):
        project_root = Path(__file__).resolve().parent.parent
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        code = (
            "import sys\n"
            "import bibo.pymodule as pm\n"
            "print('site' in sys.modules)\n"
            "print(pm.builtin_available(None, ['math'], 0, 0, 'py.available'))\n"
            "print('site' in sys.modules)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-S", "-c", code],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip().splitlines(), ["False", "True", "True"])


if __name__ == "__main__":
    unittest.main()
