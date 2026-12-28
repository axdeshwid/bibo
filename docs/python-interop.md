# Python interoperability (`py`)

The `py` module connects Bibo programs to installed Python modules. Bibo runs
on Python 3.10+, so the standard library and any installed package can be used
from Bibo code: Tkinter or PySide6 for desktop windows, pygame or ModernGL for
games, `wave` and FFmpeg for audio and video, NumPy and PyTorch for numeric
work, `ctypes` for native libraries, Kivy or BeeWare for mobile apps, and
WSGI servers for production web deployment.

The module is opt-in. Programs that do not import `py` keep the zero-dependency
startup path; `bibo.cmd` and the launcher run Python with `-S`, so `py` enables
site-packages lazily on the first `py.load` or `py.available` call.

`py` code has the full permissions of the Python process. It is meant for
trusted programs, not for running untrusted code. Bibo has no sandbox.

See [`docs/platform-roadmap.md`](platform-roadmap.md) for the release plan that
builds on this module (processes and production web in v2.4.0, native FFI in
v2.5.0, GUI/media helpers in v2.6.0, numeric helpers in v2.7.0, templates and
mobile packaging in v2.8.0).

## Quick start

```bibo
import py

math = py.load("math")
print(py.call(math, "sqrt", [16]))          # 4
print(py.attr(math, "pi") > 3.14)           # true
print(py.available("numpy"))                # true or false
```

Tkinter window with a button and a Bibo callback:

```bibo
import py

tk = py.load("tkinter")
root = py.call(tk, "Tk", [])
py.call(root, "title", ["Hello from Bibo"])

fn greet() {
    print("Button clicked")
}

button = py.call(tk, "Button", [root], {"text": "Click me", "command": greet})
py.call(button, "pack", [], {"padx": 12, "pady": 12})
py.call(root, "mainloop", [])
```

Runnable examples live in [`examples/interop/`](../examples/interop/README.md):
`hello_gui.bibo`, `wav_tone.bibo`, `ctypes_call.bibo`, `numpy_matmul.bibo`,
`pygame_draw.bibo` and `pillow_image.bibo`.

## API

| Function | Meaning |
|---|---|
| `py.load(module_name)` | Import a Python module and return a handle. Accepts absolute names such as `"math"` or `"numpy.linalg"`. |
| `py.available(module_name)` | Return `true` when the module can be imported. Use it before optional features. |
| `py.attr(target, attribute)` | Read an attribute from a handle. Callables are returned as handles. |
| `py.set_attr(target, attribute, value)` | Set an attribute on a handle. |
| `py.call(target, method_name, args = [], kwargs = {})` | Call an attribute of a handle. `args` is a list of positional arguments and `kwargs` is a map of named arguments. |
| `py.invoke(callable_value, args = [], kwargs = {})` | Call a handle or a Bibo function directly. |
| `py.item(target, key)` | Read `target[key]` from a handle. |
| `py.set_item(target, key, value)` | Set `target[key] = value` on a handle. |
| `py.callback(function_value)` | Wrap a Bibo function as a Python callable handle. |
| `py.bytes(byte_list)` | Wrap a list of 0-255 values as a Python `bytes` handle for APIs such as `wave.writeframes` or C buffers. |
| `py.tuple(items)` | Wrap a list of values as a Python tuple handle for APIs that require tuples, such as Pillow colors or sizes. |
| `py.describe(handle)` | Return a short deterministic type description such as `module 'math'` or `class 'builtins.list'`. |
| `py.release(handle)` | Drop a handle and let Python release the object. |

Remember that `py.call` takes the argument list, not the arguments spread over
the call. `py.call(math, "sqrt", [16])` passes one argument, `16`.
`py.call(np, "array", [[[1, 2], [3, 4]]])` passes a 2 by 2 list as one
argument; `py.call(f, "reduce", [add, [1, 2, 3]])` passes two arguments.

## Value conversion

Bibo to Python:

| Bibo value | Python value |
|---|---|
| `null` | `None` |
| boolean | `bool` |
| number | `int` or `float` |
| text | `str` |
| list | `list`, converted recursively |
| map | `dict`, converted recursively; maps that are handles are unwrapped |
| set | `set` |
| function | a Python callable that calls the Bibo function |
| handle | the original Python object |

Python to Bibo:

| Python value | Bibo value |
|---|---|
| `None`, `bool`, `int`, `float`, `str` | `null`, boolean, number, number, text |
| `list`, `tuple` | list, converted recursively |
| `bytes`, `bytearray`, `memoryview` | list of byte values 0-255 |
| `set`, `frozenset` | Bibo set when its items can be set items, otherwise a handle |
| `dict` with text keys | map, converted recursively |
| `dict` with other key types, modules, classes, instances, callables, NumPy scalars | opaque handle |

Consequences worth knowing:

- NumPy scalars such as `numpy.int64` are handles. Convert them with
  `py.call(builtins, "int", [value])` or `py.call(value, "item", [])`.
- A Python API that insists on a tuple or bytes-like object needs
  `py.tuple([...])` or `py.bytes([...])`. Plain Bibo lists become Python lists.
- NumPy arrays, PyTorch tensors, Tk widgets, pygame surfaces and OpenGL
  objects stay as handles, so large data is not copied into Bibo lists on
  every call.
- Cycles in Bibo lists or maps are rejected with a clear runtime error.

## Handles and errors

A handle prints as a map such as `{"__py_handle__": 12}`. Treat it as opaque:
pass it to `py.call`, `py.attr`, `py.item` and friends, and release it with
`py.release` when it is no longer needed. Handles are stored in a process-wide,
thread-safe registry. Using a released handle raises a runtime error.

Python exceptions are converted into Bibo runtime errors that include the
operation, exception type and message:

```text
py.call('sqrt') failed: ValueError: math domain error
```

Missing modules give an install hint:

```text
py.load could not import 'numpy': No module named 'numpy'. Install the optional package or check the name.
```

## Callbacks

A Bibo function passed as an argument is wrapped as a Python callable. It can
be called by Python code with positional arguments only; keyword arguments
raise a `TypeError`.

```bibo
import py

fn add(a, b) {
    return a + b
}

fn negative(n) {
    return 0 - n
}

functools = py.load("functools")
print(py.call(functools, "reduce", [add, [1, 2, 3, 4, 5]]))   # 15

builtins = py.load("builtins")
print(py.call(builtins, "sorted", [[3, 1, 4, 1, 5]], {"key": negative}))
```

Callbacks run on the thread that Python uses to call them. Keep callbacks
short and do not share mutable Bibo globals across threads; the engine has no
thread-safe pool yet (tracked for v2.9.0 in the platform roadmap).

## Recipes

### Desktop GUI with Tkinter

```bibo
import py

tk = py.load("tkinter")
root = py.call(tk, "Tk", [])
py.call(root, "title", ["Bibo GUI"])
name = py.call(tk, "StringVar", [root])
py.call(name, "set", ["Bibo"])
entry = py.call(tk, "Entry", [root], {"textvariable": name})
output = py.call(tk, "Label", [root], {"text": ""})

fn greet() {
    py.call(output, "configure", [], {"text": "Merhaba, " + py.call(name, "get", []) + "!"})
}

button = py.call(tk, "Button", [root], {"text": "Selamla", "command": greet})
py.call(entry, "pack", [], {"padx": 8, "pady": 8})
py.call(button, "pack", [], {"padx": 8, "pady": 4})
py.call(output, "pack", [], {"padx": 8, "pady": 8})
py.call(root, "mainloop", [])
```

PySide6 and PyQt6 work the same way (`py.load("PySide6.QtWidgets")`); their
signal connections accept Bibo callbacks. Tkinter is bundled with the official
Python installers on Windows and macOS; on Debian and Ubuntu install
`python3-tk`.

### 2D and 3D games

For 2D games load `pygame` and keep the display, surfaces, clock and fonts as
handles:

```bibo
import py

pd = py.load("pygame")
py.call(pd, "init", [])
display = py.load("pygame.display")
surface = py.call(display, "set_mode", [[640, 360]])
clock = py.call(py.load("pygame.time"), "Clock", [])
surface.fill([16, 24, 32])
py.call(py.load("pygame.image"), "save", [surface, "screen.bmp"])
py.call(pd, "quit", [])
```

For 3D, load ModernGL (`py.load("moderngl")`), Panda3D (`py.load("panda3d")`)
or Ursina. Keep vertex buffers, textures, shaders and matrices as handles and
let the native library do per-vertex work. Set `SDL_VIDEODRIVER=dummy` for
headless tests; see `examples/interop/pygame_draw.bibo --headless`.

### Audio and video

`wave` writes and reads WAV files with the standard library. Use `py.bytes`
for the frame buffer:

```bibo
import py

wave = py.load("wave")
w = py.call(wave, "open", ["tone.wav", "wb"])
py.call(w, "setnchannels", [1])
py.call(w, "setsampwidth", [2])
py.call(w, "setframerate", [8000])
py.call(w, "writeframes", [py.bytes([16, 39, 16, 39])])
py.call(w, "close", [])
```

For other formats, call FFmpeg through the `process` module added for v2.4.0
(see [`docs/process-net.md`](process-net.md)):

```bibo
import process

ffmpeg = process.which("ffmpeg")
if ffmpeg != null {
    result = process.run([ffmpeg, "-version"])
    print(result["ok"])
    print(result["stdout"])
}
```

Microphones, speakers and camera frames use optional `sounddevice`, `pygame.mixer`
or OpenCV through the same bridge.

### Numeric and machine-learning work

Keep arrays and tensors as handles and convert only small results:

```bibo
import py

np = py.load("numpy")
builtins = py.load("builtins")
a = py.call(np, "array", [[[[1, 2], [3, 4]], [[5, 6], [7, 8]]]])
print(py.attr(a, "shape"))                         # [2, 2, 2]
product = py.call(np, "matmul", [a, py.attr(a, "T")])
print(py.call(product, "tolist", []))              # [[[7, 19], ...]]
print(py.call(builtins, "int", [py.call(product, "sum", [])]))   # 348
```

`py.available("numpy")` and `py.available("torch")` guard optional backends.
Install them in the same Python that runs Bibo (`python -m pip install numpy`,
`python -m pip install torch`). The `numeric` convenience module planned for
v2.7.0 will wrap common array and tensor operations, with the same handles
underneath.

### Native libraries and systems code

```bibo
import py

ct = py.load("ctypes")
os = py.load("os")
libname = "msvcrt"
if py.attr(os, "name") != "nt" {
    libname = py.call(py.load("ctypes.util"), "find_library", ["c"])
}
lib = py.call(ct, "CDLL", [libname])
print(py.call(lib, "strlen", [py.bytes([66, 105, 98, 111, 0])]))   # 4

value = py.call(ct, "c_int", [41])
print(py.attr(value, "value"))    # 41
py.set_attr(value, "value", 99)
print(py.attr(value, "value"))    # 99
```

Use `ctypes` structures, `argtypes`, `restype` and callbacks the usual way
through `py.attr` and `py.call`. The `native` module in v2.5.0 will make typed
libraries, structs, buffers and callbacks first-class. Kernel-mode drivers
still need C or Rust, kernel headers and signing; the documented workflow is a
small C driver plus a Bibo user-space control tool.

### Mobile applications

Kivy and BeeWare/Toga are Python packages, so `py.load("kivy.app")`,
`py.load("kivy.uix.button")` and properties work from Bibo today. Packaging
with Buildozer or Briefcase, project templates and `bibo doctor` checks are
scheduled for v2.8.0.

### Production web

The default `web.serve` remains a learning server. Passing an options map
selects the production mode added for v2.4.0: TLS, parallel request threads,
HTTP/1.1 keep-alive, request timeouts, proxy headers, access logs and graceful
shutdown. See [`docs/web.md`](web.md#production-mode). Multi-process worker
supervision and the WSGI adapter are the remaining v2.4.0 items in
[`docs/platform-roadmap.md`](platform-roadmap.md).

## Optional packages

| Domain | Package or tool | Check |
|---|---|---|
| GUI | Tkinter (often bundled), PySide6, PyQt6 | `py.available("tkinter")`, `py.available("PySide6")` |
| 2D games | pygame | `py.available("pygame")` |
| 3D games | ModernGL, Panda3D, Ursina | `py.available("moderngl")`, `py.available("panda3d")` |
| Audio | wave (stdlib), sounddevice | `py.available("wave")`, `py.available("sounddevice")` |
| Video | FFmpeg binary, OpenCV, PyAV | `py.available("cv2")`, `py.available("av")` plus `ffmpeg` on PATH |
| ML | NumPy, PyTorch | `py.available("numpy")`, `py.available("torch")` |
| Images | Pillow | `py.available("PIL")` |
| Native | ctypes (stdlib) | `py.available("ctypes")` |
| Mobile | Kivy, BeeWare/Toga | `py.available("kivy")`, `py.available("toga")` |

## Limits

- No sandbox: `py` can read and write files, start processes, open sockets and
  call native code with the user's permissions.
- Released handles cannot be used again; keep handles alive while Python
  objects reference them (for example Tk callbacks).
- Bibo functions used as callbacks accept positional arguments only.
- Optional packages must be installed in the same Python interpreter that runs
  Bibo. The installer checks Python 3.10+ but does not install packages.
- The `native` module, GUI/media/numeric helpers, project templates, mobile
  packaging and profiler described in the roadmap are not implemented yet;
  production web mode covers one process with parallel threads.
