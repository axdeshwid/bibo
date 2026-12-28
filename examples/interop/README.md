# Python interoperability examples (v2.3.0)

These examples use the `py` module to reach the Python ecosystem. Every
example checks optional packages with `py.available` and prints an install hint
instead of crashing when a package is missing.

| File | What it shows | Requirements |
|---|---|---|
| `hello_gui.bibo` | Tkinter window with an entry, a button and a Bibo callback (`--smoke` clicks the button and exits) | Tk (bundled with most Python installs) |
| `wav_tone.bibo` | Writes and reads a square-wave WAV file with the standard library | None |
| `ctypes_call.bibo` | Calls `strlen` from the system C library with `ctypes` | None |
| `numpy_matmul.bibo` | NumPy array handle, transpose attribute, matrix multiply and scalar conversion | NumPy |
| `pygame_draw.bibo` | Draws shapes with pygame and saves a BMP (`--headless` uses SDL's dummy driver) | pygame |
| `pillow_image.bibo` | Creates and saves a PNG with Pillow | Pillow |

Run any example from the repository root with `bibo run examples/interop/<file>`
or `bibo.cmd run examples\interop\<file>` from a source checkout. See
[`docs/python-interop.md`](../../docs/python-interop.md) and
[`docs/tr/python-koprusu.md`](../../docs/tr/python-koprusu.md) for the full API.
