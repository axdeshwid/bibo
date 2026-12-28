"""Tests for the v2.6.0 gui, media and game modules."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from bibo import BiboError, run

PYTHON = json.dumps(sys.executable)


def make_fake_ffmpeg(folder: Path) -> Path:
    """Create a tiny executable that mimics the FFmpeg CLI for wrapper tests."""
    if os.name == "nt":
        path = folder / "fake-ffmpeg.cmd"
        content = (
            "@echo off\r\n"
            "if \"%~1\"==\"--version\" (\r\n"
            "  echo fake ffmpeg 1.0\r\n"
            "  exit /b 0\r\n"
            ")\r\n"
            "echo %* | findstr /C:\"-i missing.mp4\" >nul\r\n"
            "if not errorlevel 1 (\r\n"
            "  echo Input #0, from 'missing.mp4': 1>&2\r\n"
            "  echo   Duration: 00:00:01.50, start: 0.0, bitrate: 10 kb/s 1>&2\r\n"
            "  echo   Stream #0:0: Video: h264, yuv420p, 320x240, 30 fps 1>&2\r\n"
            "  echo   Stream #0:1: Audio: aac, 44100 Hz 1>&2\r\n"
            "  exit /b 1\r\n"
            ")\r\n"
            "echo ARGS %*\r\n"
            "exit /b 0\r\n"
        )
    else:
        path = folder / "fake-ffmpeg"
        content = (
            "#!/bin/sh\n"
            "case \"$*\" in\n"
            "  *--version*) echo \"fake ffmpeg 1.0\"; exit 0;;\n"
            "  *\"-i missing.mp4\"*)\n"
            "    echo \"Input #0, from 'missing.mp4':\" >&2\n"
            "    echo \"  Duration: 00:00:01.50, start: 0.0, bitrate: 10 kb/s\" >&2\n"
            "    echo \"  Stream #0:0: Video: h264, yuv420p, 320x240, 30 fps\" >&2\n"
            "    echo \"  Stream #0:1: Audio: aac, 44100 Hz\" >&2\n"
            "    exit 1;;\n"
            "  *) printf 'ARGS %s\\n' \"$*\"; exit 0;;\n"
            "esac\n"
        )
    path.write_text(content, encoding="ascii", newline="")
    if os.name != "nt":
        path.chmod(0o755)
    return path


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


class GuiModuleTests(unittest.TestCase):
    def test_widgets_when_display_is_available(self):
        source = """
import gui

available = gui.available()
print(available)
if not available {
    print("gui unavailable")
} else {
    created = true
    root = null
    try {
        root = gui.window("Bibo gui", 320, 200)
    } catch err {
        created = false
        print("gui unavailable")
    }
    if created {
        gui.hide(root)
        clicks = {"n": 0}
        label_widget = gui.label(root, "hello")
        fn press() {
            clicks["n"] = clicks["n"] + 1
            gui.set_text(label_widget, "clicked " + str(clicks["n"]))
        }
        button_widget = gui.button(root, "Press", press)
        entry_widget = gui.entry(root, "start")
        text_widget = gui.text(root, "line1", 3, 20)
        list_widget = gui.listbox(root, ["a", "b"], 2)
        canvas_widget = gui.canvas(root, 50, 40)
        frame_widget = gui.frame(root)
        gui.pack(label_widget)
        gui.pack(button_widget)
        gui.pack(entry_widget)
        gui.pack(frame_widget)
        cell = gui.label(frame_widget, "cell")
        gui.grid(cell, 0, 0)
        gui.invoke(button_widget)
        gui.invoke(button_widget)
        print(gui.get_text(label_widget))
        gui.set_text(entry_widget, "changed")
        print(gui.get_text(entry_widget))
        gui.set_text(text_widget, "new content")
        print(gui.get_text(text_widget))
        gui.set_text(label_widget, "label text")
        print(gui.get_text(label_widget))
        gui.on_click(button_widget, press)
        gui.invoke(button_widget)
        print(gui.get_text(label_widget))
        gui.set_title(root, "Renamed")
        gui.set_size(root, 300, 150)
        gui.update(root)
        gui.destroy(root)
        print("gui ok")
    }
}
"""
        output = both_output(self, source)
        if "gui unavailable" in output:
            self.skipTest("Tk display is not available")
        self.assertEqual(
            output,
            "true\n"
            "clicked 2\n"
            "changed\n"
            "new content\n"
            "label text\n"
            "clicked 3\n"
            "gui ok\n",
        )

    def test_get_text_and_set_text_errors(self):
        source = """
import gui
if gui.available() {
    try {
        root = gui.window("x")
        gui.hide(root)
        frame = gui.frame(root)
        gui.get_text(frame)
    } catch err {
        print(err.message)
    }
} else {
    print("gui unavailable")
}
"""
        output = both_output(self, source)
        if "gui unavailable" in output:
            self.skipTest("Tkinter is not installed")
        if "TclError" in output:
            self.skipTest("Tk display is not available")
        self.assertIn("gui.get_text supports Entry, Text, Label and Button widgets", output)


class MediaModuleTests(unittest.TestCase):
    def test_wav_write_read_and_stereo(self):
        with tempfile.TemporaryDirectory() as folder:
            mono = json.dumps(str(Path(folder) / "mono.wav"))
            stereo = json.dumps(str(Path(folder) / "stereo.wav"))
            source = f"""
import media

r = media.wav_write({mono}, [0.0, 0.5, -0.5, 1.0], {{"sample_rate": 8000}})
print(r["frames"], r["samples"], r["sample_rate"], r["channels"], r["sample_width"], r["seconds"])
info = media.wav_read({mono})
print(info["frames"], info["sample_rate"], info["channels"], info["sample_width"])
print(info["samples"][0] == 0.0, info["samples"][1] == 0.5, info["samples"][2] == -0.5, info["samples"][3] > 0.999)
r = media.wav_write({stereo}, [0.25, -0.25, 0.5, -0.5], {{"sample_rate": 16000, "channels": 2}})
print(r["frames"], r["channels"])
info = media.wav_read({stereo})
print(info["frames"], info["channels"], info["samples"][0] == 0.25, info["samples"][1] == -0.25, info["samples"][2] == 0.5, info["samples"][3] == -0.5)
"""
            self.assertEqual(
                both_output(self, source),
                "4 4 8000 1 2 0.0005\n"
                "4 8000 1 2\n"
                "true true true true\n"
                "2 2\n"
                "2 2 true true true true\n",
            )

    def test_wav_tone_and_8bit_read(self):
        with tempfile.TemporaryDirectory() as folder:
            tone = json.dumps(str(Path(folder) / "tone.wav"))
            eight_bit = Path(folder) / "eight.wav"
            with wave.open(str(eight_bit), "wb") as handle:
                handle.setnchannels(1)
                handle.setsampwidth(1)
                handle.setframerate(8000)
                handle.writeframes(bytes([0, 128, 255]))
            literal8 = json.dumps(str(eight_bit))
            source = f"""
import media

r = media.wav_tone({tone}, 440, 0.05, {{"sample_rate": 8000, "shape": "square", "amplitude": 0.25}})
print(r["frames"], r["sample_rate"], r["channels"], r["sample_width"])
info = media.wav_read({tone})
print(info["frames"], info["samples"][0] == 0.25, info["samples"][0] > 0.24)
eight = media.wav_read({literal8})
print(eight["frames"], eight["sample_width"], eight["samples"][0] == -1.0, eight["samples"][1] == 0.0, eight["samples"][2] > 0.99)
"""
            self.assertEqual(
                both_output(self, source),
                "400 8000 1 2\n400 true true\n3 1 true true true\n",
            )

    def test_probe_parsing(self):
        with_audio_video = (
            "Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'clip.mp4':\n"
            "  Duration: 00:01:02.50, start: 0.000000, bitrate: 1200 kb/s\n"
            "  Stream #0:0(und): Video: h264 (High), yuv420p(progressive), 1280x720 [SAR 1:1 DAR 16:9], 29.97 fps\n"
            "  Stream #0:1(und): Audio: aac (LC), 48000 Hz, stereo, fltp, 128 kb/s\n"
        )
        audio_only = "  Duration: 00:00:05.00, bitrate: 128 kb/s\n  Stream #0:0: Audio: mp3, 44100 Hz, mono\n"
        source = f"""
import media

info = media.parse_probe({json.dumps(with_audio_video)})
print(info["ok"], info["duration"], info["width"], info["height"], info["video_codec"], info["audio_codec"])
info = media.parse_probe({json.dumps(audio_only)})
print(info["ok"], info["duration"], info["duration"] == 5.0, info["width"] == null, info["video_codec"] == null, info["audio_codec"])
info = media.parse_probe("no media here")
print(info["ok"], info["duration"] == null, info["width"] == null)
"""
        self.assertEqual(
            both_output(self, source),
            "true 62.5 1280 720 h264 aac\n"
            "true 5 true true true mp3\n"
            "false true true\n",
        )

    def test_ffmpeg_wrappers_with_fake_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = json.dumps(str(make_fake_ffmpeg(Path(folder))))
            source = f"""
import media

r = media.ffmpeg_run(["--version"], {{"ffmpeg": {fake}}})
print(r["ok"], r["status"], "fake ffmpeg" in r["stdout"])
info = media.probe("missing.mp4", {{"ffmpeg": {fake}}})
print(info["ok"], info["duration"], info["width"], info["height"], info["video_codec"], info["audio_codec"], info["status"] != 0)
r = media.transcode("in.mp4", "out.mp4", {{"ffmpeg": {fake}, "args": ["-c:v", "libx264"]}})
print(r["ok"], "-y" in r["stdout"], "-i in.mp4" in r["stdout"], "-c:v libx264" in r["stdout"], "out.mp4" in r["stdout"])
r = media.transcode("in.mp4", "out.mp4", {{"ffmpeg": {fake}, "overwrite": false}})
print(r["ok"], "-y" in r["stdout"])
r = media.thumbnail("in.mp4", "thumb.png", 1.5, {{"ffmpeg": {fake}}})
print(r["ok"], "-ss 1.5" in r["stdout"], "-frames:v 1" in r["stdout"], "thumb.png" in r["stdout"])
r = media.extract_audio("in.mp4", "out.wav", {{"ffmpeg": {fake}}})
print(r["ok"], "-vn" in r["stdout"], "out.wav" in r["stdout"])
print(media.ffmpeg_path() == null or type(media.ffmpeg_path()) == "string")
"""
            self.assertEqual(
                both_output(self, source),
                "true 0 true\n"
                "true 1.5 320 240 h264 aac true\n"
                "true true true true true\n"
                "true false\n"
                "true true true true\n"
                "true true true\n"
                "true\n",
            )

    def test_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            bad_width = Path(folder) / "wide.wav"
            with wave.open(str(bad_width), "wb") as handle:
                handle.setnchannels(1)
                handle.setsampwidth(3)
                handle.setframerate(8000)
                handle.writeframes(bytes(6))
            literal = json.dumps(str(bad_width))
            cases = [
                (f"import media\nmedia.wav_read({literal})\n", "supports 8-bit and 16-bit PCM WAV"),
                ('import media\nmedia.wav_read("no_such_file.wav")\n', "media.wav_read could not read"),
                ('import media\nmedia.wav_write("x.wav", [], {})\n', "needs at least one sample"),
                ('import media\nmedia.wav_write("x.wav", [0.1, 0.2, 0.3], {"channels": 2})\n', "needs a sample count divisible by 2 channels"),
                ('import media\nmedia.wav_write("x.wav", [0.1], {"bogus": 1})\n', "does not recognize option 'bogus'"),
                ('import media\nmedia.wav_write("x.wav", ["a"], {})\n', "samples must be numbers"),
                ('import media\nmedia.wav_tone("x.wav", 0, 0.1)\n', "needs a frequency"),
                ('import media\nmedia.wav_tone("x.wav", 440, 0, {})\n', "needs a duration"),
                ('import media\nmedia.wav_tone("x.wav", 440, 0.1, {"shape": "triangle"})\n', "option 'shape' must be 'sine' or 'square'"),
                ('import media\nmedia.wav_tone("x.wav", 440, 0.1, {"amplitude": 2})\n', "option 'amplitude' must be a number from 0 to 1"),
                ('import media\nmedia.ffmpeg_run(["--version"], {"ffmpeg": ""})\n', "option 'ffmpeg' must be the FFmpeg executable path"),
                ('import media\nmedia.ffmpeg_run("--version")\n', "needs args as a list"),
                ('import media\nmedia.probe(5, {"ffmpeg": "x"})\n', "media.probe needs an input path."),
                ('import media\nmedia.transcode("a", "b", {"ffmpeg": "definitely_missing_ffmpeg_xyz"})\n', "could not start 'definitely_missing_ffmpeg_xyz'"),
                ('import media\nmedia.transcode("a", "b", {"args": "bad"})\n', "option 'args' must be a list"),
                ('import media\nmedia.parse_probe(5)\n', "needs FFmpeg output as text"),
            ]
            for source, needle in cases:
                with self.subTest(source=source):
                    result = both_error(self, source)
                    self.assertIn(needle, result[3])


class GameModuleTests(unittest.TestCase):
    def test_vectors(self):
        source = """
import game
import math

print(game.vec2_add([1, 2], [3, 4]), game.vec2_dot([1, 2], [3, 4]), game.vec2_length([3, 4]))
print(game.vec2_sub([5, 5], [2, 1]), game.vec2_scale([2, -3], 2), game.vec2_distance([0, 0], [3, 4]))
v = game.vec2_normalize([3, 4])
print(math.abs(v[0] - 0.6) < 0.000001, math.abs(v[1] - 0.8) < 0.000001, game.vec2_normalize([0, 0]))
print(game.vec2_lerp([0, 0], [10, 20], 0.25))
print(game.vec3_add([1, 2, 3], [4, 5, 6]), game.vec3_dot([1, 2, 3], [4, -5, 6]))
print(game.vec3_cross([1, 0, 0], [0, 1, 0]), game.vec3_scale([1, -2, 3], 2), game.vec3_length([2, 3, 6]))
w = game.vec3_normalize([0, 3, 4])
print(math.abs(w[0]) < 0.000001, math.abs(w[1] - 0.6) < 0.000001, math.abs(w[2] - 0.8) < 0.000001, game.vec3_normalize([0, 0, 0]))
print(game.vec3_lerp([0, 0, 0], [2, 4, 6], 0.5), game.vec3_distance([0, 0, 0], [0, 3, 4]))
print(game.clamp(12, 0, 10), game.clamp(-3, 0, 10), game.lerp(10, 20, 0.25))
"""
        self.assertEqual(
            both_output(self, source),
            "[4, 6] 11 5\n"
            "[3, 4] [4, -6] 5\n"
            "true true [0, 0]\n"
            "[2.5, 5]\n"
            "[5, 7, 9] 12\n"
            "[0, 0, 1] [2, -4, 6] 7\n"
            "true true true [0, 0, 0]\n"
            "[1, 2, 3] 5\n"
            "10 0 12.5\n",
        )

    def test_matrices(self):
        source = """
import game
import math

print(game.mat4_identity())
m = game.mat4_multiply(game.mat4_translate(1, 2, 3), game.mat4_rotate_z(90))
p = game.mat4_transform_vec3(m, [1, 0, 0])
print(math.abs(p[0] - 1) < 0.000001, math.abs(p[1] - 3) < 0.000001, math.abs(p[2] - 3) < 0.000001)
m = game.mat4_multiply(game.mat4_translate(10, 0, 0), game.mat4_scale(2, 2, 2))
print(game.mat4_transform_vec3(m, [1, 2, 3]))
p = game.mat4_transform_vec3(game.mat4_rotate_y(90), [1, 0, 0])
print(math.abs(p[0]) < 0.000001, math.abs(p[1]) < 0.000001, math.abs(p[2] + 1) < 0.000001)
p = game.mat4_transform_vec3(game.mat4_rotate_x(90), [0, 1, 0])
print(math.abs(p[0]) < 0.000001, math.abs(p[1]) < 0.000001, math.abs(p[2] - 1) < 0.000001)
p = game.mat4_transform_vec3(game.mat4_perspective(90, 1, 1, 100), [0, 0, -1])
print(math.abs(p[0]) < 0.000001, math.abs(p[1]) < 0.000001, math.abs(p[2] + 1) < 0.000001)
p = game.mat4_transform_vec3(game.mat4_perspective(90, 2, 1, 100), [2, 1, -1])
print(math.abs(p[0] - 1) < 0.000001, math.abs(p[1] - 1) < 0.000001)
"""
        self.assertEqual(
            both_output(self, source),
            "[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]\n"
            "true true true\n"
            "[12, 4, 6]\n"
            "true true true\n"
            "true true true\n"
            "true true true\n"
            "true true\n",
        )

    def test_fixed_step_accumulator_and_loop(self):
        source = """
import game
import math

r = game.accumulate(0, 0.1, 0.03)
print(r["steps"], math.abs(r["accumulator"] - 0.01) < 0.000001)
r = game.accumulate(r["accumulator"], 0.5, 0.03, 0.25)
print(r["steps"])
r = game.accumulate(0.05, 0 - 1, 0.03)
print(r["steps"], math.abs(r["accumulator"] - 0.02) < 0.000001)
state = {"updates": 0, "renders": 0}
fn update(dt) {
    state["updates"] = state["updates"] + 1
}
fn render(alpha) {
    state["renders"] = state["renders"] + 1
}
frames = game.loop(update, render, {"max_frames": 3, "fps": 0})
print(frames, state["renders"], state["updates"] >= 0)
"""
        self.assertEqual(
            both_output(self, source),
            "3 true\n8\n1 true\n3 3 true\n",
        )

    def test_math_trigonometry(self):
        source = """
import math

print(math.sin(0), math.cos(0), math.sin(math.pi / 2) == 1.0)
print(math.degrees(math.pi), math.radians(180) == math.pi)
print(math.abs(math.atan2(1, 1) - math.pi / 4) < 0.000001)
print(math.abs(math.tan(math.pi / 4) - 1) < 0.000001)
try {
    math.asin(2)
} catch err {
    print("domain:", "math.asin" in err.message, err.kind)
}
"""
        self.assertEqual(
            both_output(self, source),
            "0 1 true\n"
            "180 true\n"
            "true\n"
            "true\n"
            "domain: true RuntimeError\n",
        )

    def test_errors(self):
        cases = [
            ('import game\ngame.accumulate(0, 0.1, 0)\n', "needs fixed_step to be greater than zero"),
            ('import game\ngame.accumulate(0, 0.1, 0.03, -1)\n', "needs max_delta to be zero or greater"),
            ('import game\ngame.mat4_transform_vec3([1, 2], [1, 2, 3])\n', "needs a 4x4 matrix and a vec3 value"),
            ('import game\ngame.mat4_perspective(0, 1, 1, 100)\n', "needs a field of view between 0 and 180 degrees"),
            ('import game\ngame.mat4_perspective(90, 0, 1, 100)\n', "needs a positive aspect ratio"),
            ('import game\ngame.mat4_perspective(90, 1, 5, 5)\n', "needs 0 < near < far"),
            ('import game\nfn u(dt) { return null }\nfn r(a) { return null }\ngame.loop(u, r, {"max_frames": 0})\n', "option 'max_frames' must be a positive whole number or null"),
            ('import game\nfn u(dt) { return null }\nfn r(a) { return null }\ngame.loop(u, r, {"fixed_step": 0})\n', "option 'fixed_step' must be a positive number of seconds"),
        ]
        for source, needle in cases:
            with self.subTest(source=source):
                result = both_error(self, source)
                self.assertIn(needle, result[3])


if __name__ == "__main__":
    unittest.main()
