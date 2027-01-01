# Desktop GUI, media and games (`gui`, `media`, `game`)

v2.6.0 adds three standard library modules on top of the `py`, `process` and
`math` foundations:

- `gui`: a thin Tkinter wrapper for windows, widgets, layout, dialogs and
  timers. No extra packages are needed when Tkinter is installed.
- `media`: WAV read/write and tone generation with the Python standard library,
  plus FFmpeg process wrappers for probing, transcoding, thumbnails and audio
  extraction.
- `game`: `vec2`, `vec3`, 4x4 matrices and a fixed-timestep loop for 2D/3D
  logic. Draw with pygame, ModernGL, Panda3D or another toolkit loaded through
  `py`.

All three work on both engines and use only the Python standard library.
`gui` and FFmpeg need optional software (Tkinter or FFmpeg) as described below.

## Interactive canvas in 2.12.0

Run `bibo run examples/libraries/court.bibo` on a desktop with Tk. Pause and resume the ball with the button. Pass `smoke` after the filename for an automatic exit.

- Draw with `gui.rectangle(c, x, y, width, height)`, `gui.circle(c, x, y, radius)` or `gui.line(c, x1, y1, x2, y2)`. Each accepts an optional Tk options map and returns an item ID. Pass the canvas and ID to `move`, `style`, `coords` or `clear`. Omitting the ID in `clear` removes all shapes.
- Use `gui.grid_weights` for resizing, `gui.configure` for options and `gui.enabled` to switch input on or off. `dropdown`, `progress`, `append_items` and `selected_items` support forms and lists.
- Keep the ID from `gui.bind(widget, event, callback)` for `gui.unbind(widget, event, id)`. Read the event only during its callback. Cancel an `after` timer with `gui.cancel_after(widget, id)`.
- `game.rect` uses left, top, width and height. `overlaps` needs positive area. `contains_point` excludes bottom and right edges. `circles_touch` includes contact. `move_towards` limits travel and `reflect` needs a nonzero normal.
- In `game.loop` set `max_steps` to limit catch-up work per frame. Extra whole steps are dropped. A callback returning `false` stops the loop. The result counts rendered frames.
- `media.wav_info(path)` reads the WAV header without decoding samples.

## `gui`

`gui` wraps the Tkinter widgets most small tools need. Every function returns
or accepts a py handle. Bibo calls are positional; optional parameters have
defaults.

```bibo
import gui

if not gui.available() {
    print("Tkinter is not installed")
    exit(0)
}

root = gui.window("Counter", 260, 140)
count = {"value": 0}
label = gui.label(root, "Clicks: 0")

fn add_click() {
    count["value"] = count["value"] + 1
    gui.set_text(label, "Clicks: " + str(count["value"]))
}

button = gui.button(root, "Click me", add_click)
gui.pack(label, 12, 8)
gui.pack(button, 12, 4)
gui.run(root)
```

| Function | Meaning |
|---|---|
| `gui.available()` | `true` when Tkinter can be imported. |
| `gui.window(title = "Bibo", width = null, height = null)` | Create a Tk window; optional size in pixels. |
| `gui.hide(window)`, `gui.show(window)` | Withdraw or show a window. |
| `gui.set_title(window, title)`, `gui.set_size(window, width, height)` | Change title or size. |
| `gui.label(parent, text = "")` | Text label. |
| `gui.button(parent, text, command)` | Button; `command` is a Bibo function with no parameters. |
| `gui.entry(parent, value = "", on_change = null)` | Single-line entry; `on_change` is bound to `KeyRelease` and receives the event. |
| `gui.text(parent, content = "", height = 5, width = 40)` | Multi-line text box. |
| `gui.listbox(parent, items = [], height = null)` | List box filled with items. |
| `gui.canvas(parent, width, height)` | Drawing canvas. |
| `gui.frame(parent)` | Container frame. |
| `gui.pack(widget, padx = 0, pady = 0, side = "top", fill = "none", expand = false)` | Pack layout; the common form is `gui.pack(widget, 12, 8)`. |
| `gui.grid(widget, row, column, padx = 0, pady = 0, sticky = "")` | Grid layout. |
| `gui.get_text(widget)`, `gui.set_text(widget, value)` | Read or replace text of an Entry, Text, Label or Button. |
| `gui.on_click(widget, command)` | Set or replace a button command. |
| `gui.invoke(widget)` | Press a button programmatically (keyboard shortcuts and smoke tests). |
| `gui.after(widget, milliseconds, callback)` | Run a Bibo function later on the Tk event loop. |
| `gui.update(widget)` | Process pending Tk events without entering the main loop. |
| `gui.destroy(widget)`, `gui.run(window)` | Destroy a widget or start the Tk main loop. |
| `gui.info(title, message)`, `gui.alert(title, message)`, `gui.error_box(title, message)`, `gui.confirm(title, message)` | Message dialogs; `confirm` returns a boolean. |

Notes:

- Do not mix `pack` and `grid` inside the same parent widget; Tkinter rejects
  the combination. Use a child frame when mixing layouts.
- A Bibo button callback takes no parameters; an `entry` `on_change` callback
  takes the event value if it needs it.
- Tkinter is bundled with the official Python installers on Windows and macOS;
  on Debian and Ubuntu install `python3-tk`. A display is required for a real
  window. On a headless server `gui.window` raises a runtime error that includes
  the Tcl message (`no display name and no $DISPLAY environment variable`).
- PySide6 and PyQt6 remain available through `py` when native widgets are
  needed; `gui` focuses on the common Tkinter subset.

## `media`

### WAV audio

WAV helpers use Python's `wave` and `struct` modules and work without FFmpeg.

| Function | Meaning |
|---|---|
| `media.wav_write(path, samples, options = {})` | Write samples in -1..1 as 16-bit PCM WAV. Options: `sample_rate` (44100), `channels` (1). |
| `media.wav_read(path)` | Read an 8-bit or 16-bit PCM WAV into normalized samples. Returns `path`, `sample_rate`, `channels`, `sample_width`, `frames`, `samples`, `seconds`. |
| `media.wav_tone(path, frequency = 440, seconds = 0.5, options = {})` | Generate and write a tone. Options: `sample_rate`, `channels`, `amplitude` (0..1, default 0.5), `shape` (`"sine"` or `"square"`). |
| `media.parse_probe(text)` | Parse FFmpeg `-i` output into `ok`, `duration`, `width`, `height`, `video_codec`, `audio_codec`. |

```bibo
import media

written = media.wav_tone("tone.wav", 440, 0.25, {"sample_rate": 22050, "shape": "sine", "amplitude": 0.4})
info = media.wav_read("tone.wav")
print(written["frames"], info["sample_rate"], info["channels"], info["seconds"])
```

Rules and limits:

- Samples are numbers from -1 to 1; out-of-range values are clamped, NaN and
  infinity are rejected. Channel count is 1 to 8 and the sample count must be
  divisible by the channel count. At most 5,000,000 samples per call.
- `wav_read` supports 8-bit unsigned and 16-bit signed PCM WAV. Wider or
  compressed WAV files raise an error; convert them with FFmpeg first.
- Stereo and multi-channel data is interleaved: left, right, left, right.
- `wav_tone` generates at most 120 seconds of audio.

### FFmpeg wrappers

FFmpeg wrappers build argument lists (no shell) and run the executable through
`process.run`. Install FFmpeg on `PATH` or pass `options["ffmpeg"]` with its
path. Options: `ffmpeg`, `timeout` (seconds), `overwrite` (default `true`),
`args` (extra FFmpeg arguments as a list).

| Function | Meaning |
|---|---|
| `media.ffmpeg_path()`, `media.available()` | Locate FFmpeg on `PATH`. |
| `media.ffmpeg_run(args, options = {})` | Run FFmpeg with a raw argument list; returns the `process.run` result map. |
| `media.probe(input_path, options = {})` | Run `ffmpeg -hide_banner -i input`, parse `parse_probe` fields and add `status`. |
| `media.transcode(input_path, output_path, options = {})` | Transcode or remux a file; extra codec flags go in `options["args"]`. |
| `media.thumbnail(input_path, output_path, at_seconds = 0, options = {})` | Write one frame at `at_seconds` as an image. |
| `media.extract_audio(input_path, output_path, options = {})` | Drop video and write the audio stream. |

```bibo
import media

if media.available() {
    info = media.probe("clip.mp4")
    if info["ok"] {
        print(info["duration"], info["width"], info["height"], info["video_codec"], info["audio_codec"])
    }
    result = media.transcode("clip.mp4", "small.mp4", {"args": ["-c:v", "libx264", "-crf", "28"]})
    if result["ok"] {
        print("done:", result["status"])
    }
    media.thumbnail("clip.mp4", "thumb.jpg", 1.5)
    media.extract_audio("clip.mp4", "audio.m4a")
} else {
    print("FFmpeg is not installed")
}
```

Notes:

- `probe` returns `ok: false` with null fields when FFmpeg cannot read the
  file; check `ok` before using the values.
- Video codecs, filters and containers are FFmpeg's; Bibo does not bundle
  codecs. `media` does not start a shell, so pass arguments as list items.
- For camera capture or frame-by-frame image processing, load OpenCV, PyAV or
  Pillow through `py`; `media` covers file-level audio/video operations.

## `game`

`game` provides pure Bibo vector and matrix helpers plus a fixed-timestep loop.
Vectors are plain lists (`[x, y]`, `[x, y, z]`); matrices are row-major lists of
16 numbers. Angles are in degrees for matrix helpers.

### Vectors

```bibo
import game

position = game.vec3(1, 2, 3)
velocity = game.vec3(2, 0, -1)
print(game.vec3_add(position, velocity))
print(game.vec3_dot(position, velocity))
print(game.vec3_cross(game.vec3(1, 0, 0), game.vec3(0, 1, 0)))
```

- Create: `vec2(x, y)`, `vec3(x, y, z)`.
- vec2: `vec2_add`, `vec2_sub`, `vec2_scale`, `vec2_dot`, `vec2_length`,
  `vec2_normalize`, `vec2_lerp`, `vec2_distance`.
- vec3: `vec3_add`, `vec3_sub`, `vec3_scale`, `vec3_dot`, `vec3_cross`,
  `vec3_length`, `vec3_normalize`, `vec3_lerp`, `vec3_distance`.
- Scalars: `clamp(value, low, high)`, `lerp(a, b, t)`.
- Normalizing the zero vector returns the zero vector.

### Matrices

- `mat4_identity()`, `mat4_multiply(a, b)` (apply `b` first, then `a`).
- `mat4_translate(x, y, z)`, `mat4_scale(x, y, z)`.
- `mat4_rotate_x(degrees)`, `mat4_rotate_y(degrees)`, `mat4_rotate_z(degrees)`.
- `mat4_perspective(fov_degrees, aspect, near, far)` (OpenGL-style projection).
- `mat4_transform_vec3(matrix, vector)` treats the vector as a column with
  `w = 1` and divides by `w` when it is neither 0 nor 1. Translation sits in
  matrix elements 3, 7 and 11 (row-major).

```bibo
import game

model = game.mat4_multiply(game.mat4_translate(0, 5, 0), game.mat4_rotate_z(90))
point = game.mat4_transform_vec3(model, game.vec3(1, 0, 0))
print(point)   # [0, 6, 0] up to floating point rounding
projection = game.mat4_perspective(60, 16.0 / 9.0, 0.1, 100.0)
```

### Fixed-timestep loop

`game.accumulate(accumulator, frame_delta, fixed_step, max_delta = 0.25)` is a
pure function that adds one frame delta to the accumulator and returns a map
with the remaining `accumulator` and the number of whole `steps`. Long frames
are clamped to `max_delta` so a pause does not trigger a spiral of updates.

`game.loop(update, render, options = {})` runs a real-time fixed-timestep loop:

| Option | Default | Meaning |
|---|---|---|
| `fixed_step` | `1 / 60` | Seconds per update step. |
| `max_delta` | `0.25` | Largest frame delta fed to the accumulator. |
| `fps` | `60` | Target frame rate; `0` disables sleeping. |
| `max_frames` | `null` | Stop after this many frames; `null` runs until a callback calls `exit()` or raises. |

`update(dt)` runs once per fixed step; `render(alpha)` runs once per frame with
`alpha = accumulator / fixed_step` (0 to 1) for interpolation. The loop uses
`time.clock` and `time.sleep`; for deterministic replays call `accumulate`
directly.

Rendering and input still come from a toolkit loaded through `py`: use pygame
for 2D, ModernGL/Panda3D/Ursina for 3D, and `gui`/Tkinter for desktop tools.
`examples/interop/pygame_draw.bibo` shows a headless pygame frame;
`examples/game/vector_demo.bibo` shows vectors, matrices and the loop.

## Trigonometry in `math`

The game module relies on new `math` functions added in the same release:
`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `degrees` and `radians`
(radians in and out for the trigonometric functions). They use Python's
`math` module through a lazy helper and work on both engines.

## Limits

- `gui` requires Tkinter and a graphical display. It wraps Tkinter widgets;
  custom-drawn games need pygame, ModernGL or a similar toolkit.
- `media` bundles no codecs. FFmpeg must be installed; WAV helpers cover 8-bit
  and 16-bit PCM.
- `game` is math and loop logic only; it does not open a window or GPU context.
  Matrix helpers use row-major lists; convert column-major data from external
  libraries before mixing them.
- None of these modules adds a mandatory dependency: importing Bibo or any of
  them does not require Tkinter, FFmpeg or third-party packages unless you call
  the functions that need them.
