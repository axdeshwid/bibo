"""WAV audio helpers and FFmpeg probe parsing behind Bibo's ``media`` module.

The user-facing API lives in ``bibo/lib/media.bibo``. WAV read/write/tone
generation use Python's standard ``wave`` and ``struct`` modules; FFmpeg
process wrappers are written in Bibo on top of the ``process`` module.
"""

from __future__ import annotations

import math
import re
import struct
import wave
from typing import Any

from .errors import BiboRuntimeError
from .runtime import _check_argc, format_number, is_number, type_label

_MAX_SAMPLES = 5_000_000
_MAX_SECONDS = 120.0
_WRITE_OPTIONS = ("amplitude", "channels", "sample_rate")
_TONE_OPTIONS = ("amplitude", "channels", "sample_rate", "shape")
_DURATION = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_VIDEO = re.compile(r"Stream #\d+:\d+.*?:\s*Video:\s*([A-Za-z0-9_]+)")
_AUDIO = re.compile(r"Stream #\d+:\d+.*?:\s*Audio:\s*([A-Za-z0-9_]+)")
_DIMENSIONS = re.compile(r"\b(\d{2,5})x(\d{2,5})\b")


def _need_string(value: Any, what: str, line: int, col: int, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise BiboRuntimeError(
            f"'{name}' needs {what} as non-empty text, but got {type_label(value)}.", line, col
        )
    return value


def _need_options(value: Any, allowed: "tuple[str, ...]", name: str, line: int, col: int) -> dict:
    if not isinstance(value, dict):
        raise BiboRuntimeError(
            f"'{name}' needs options as a map, but got {type_label(value)}.", line, col
        )
    for key in value:
        if not isinstance(key, str) or key not in allowed:
            choices = ", ".join(allowed)
            raise BiboRuntimeError(
                f"{name} does not recognize option '{key}'. Supported options: {choices}.",
                line,
                col,
            )
    return value


def _number_option(options: dict, key: str, default: float, minimum: float, maximum: float, name: str, line: int, col: int) -> float:
    value = options.get(key, default)
    if not is_number(value) or not (minimum <= value <= maximum):
        raise BiboRuntimeError(
            f"'{name}' option '{key}' must be a number from {format_number(minimum)} to {format_number(maximum)}.",
            line,
            col,
        )
    return float(value)


def _int_option(options: dict, key: str, default: int, minimum: int, maximum: int, name: str, line: int, col: int) -> int:
    value = options.get(key, default)
    if type(value) is not int or not (minimum <= value <= maximum):
        raise BiboRuntimeError(
            f"'{name}' option '{key}' must be a whole number from {minimum} to {maximum}.",
            line,
            col,
        )
    return value


def _samples_list(value: Any, name: str, line: int, col: int) -> list:
    if not isinstance(value, list):
        raise BiboRuntimeError(
            f"'{name}' needs samples as a list of numbers from -1 to 1.", line, col
        )
    if not value:
        raise BiboRuntimeError(f"'{name}' needs at least one sample.", line, col)
    if len(value) > _MAX_SAMPLES:
        raise BiboRuntimeError(
            f"'{name}' supports at most {_MAX_SAMPLES} samples per call.", line, col
        )
    result = []
    for item in value:
        if not is_number(item):
            raise BiboRuntimeError(
                f"'{name}' samples must be numbers, but got {type_label(item)}.", line, col
            )
        number = float(item)
        if math.isnan(number) or math.isinf(number):
            raise BiboRuntimeError(f"'{name}' samples cannot be NaN or infinite.", line, col)
        if number > 1.0:
            number = 1.0
        elif number < -1.0:
            number = -1.0
        result.append(number)
    return result


def _pack_samples(samples: "list[float]", channels: int, name: str, line: int, col: int) -> bytes:
    if len(samples) % channels != 0:
        raise BiboRuntimeError(
            f"'{name}' needs a sample count divisible by {channels} channels, but got {len(samples)}.",
            line,
            col,
        )
    values = [int(round(sample * 32767.0)) for sample in samples]
    return struct.pack("<" + "h" * len(values), *values)


def _write_wav(path: str, samples: "list[float]", channels: int, sample_rate: int, name: str, line: int, col: int) -> dict:
    data = _pack_samples(samples, channels, name, line, col)
    frames = len(samples) // channels
    try:
        with wave.open(path, "wb") as handle:
            handle.setnchannels(channels)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            handle.writeframes(data)
    except (OSError, wave.Error, ValueError) as error:
        raise BiboRuntimeError(f"{name} could not write '{path}': {error}", line, col) from None
    return {
        "path": path,
        "sample_rate": sample_rate,
        "channels": channels,
        "sample_width": 2,
        "frames": frames,
        "samples": len(samples),
        "seconds": frames / sample_rate,
    }


def builtin_wav_write(engine, args, line: int, col: int, name: str):
    _check_argc("media.wav_write", args, line, col, 3)
    name = "media.wav_write"
    path = _need_string(args[0], "a file path", line, col, name)
    samples = _samples_list(args[1], name, line, col)
    options = _need_options(args[2], _WRITE_OPTIONS, name, line, col)
    channels = _int_option(options, "channels", 1, 1, 8, name, line, col)
    sample_rate = _int_option(options, "sample_rate", 44100, 1, 384000, name, line, col)
    return _write_wav(path, samples, channels, sample_rate, name, line, col)


def builtin_wav_tone(engine, args, line: int, col: int, name: str):
    _check_argc("media.wav_tone", args, line, col, 4)
    name = "media.wav_tone"
    path = _need_string(args[0], "a file path", line, col, name)
    frequency = args[1]
    seconds = args[2]
    if not is_number(frequency) or frequency <= 0 or frequency > 48000:
        raise BiboRuntimeError("'media.wav_tone' needs a frequency between 0 and 48000 Hz.", line, col)
    if not is_number(seconds) or seconds <= 0 or seconds > _MAX_SECONDS:
        raise BiboRuntimeError(
            f"'media.wav_tone' needs a duration from 0 to {format_number(_MAX_SECONDS)} seconds.",
            line,
            col,
        )
    options = _need_options(args[3], _TONE_OPTIONS, name, line, col)
    channels = _int_option(options, "channels", 1, 1, 8, name, line, col)
    sample_rate = _int_option(options, "sample_rate", 44100, 1, 384000, name, line, col)
    amplitude = _number_option(options, "amplitude", 0.5, 0.0, 1.0, name, line, col)
    shape = options.get("shape", "sine")
    if shape not in ("sine", "square"):
        raise BiboRuntimeError("'media.wav_tone' option 'shape' must be 'sine' or 'square'.", line, col)
    frames = int(round(float(seconds) * sample_rate))
    if frames < 1:
        raise BiboRuntimeError("'media.wav_tone' duration is too short for the sample rate.", line, col)
    if frames * channels > _MAX_SAMPLES:
        raise BiboRuntimeError(f"'media.wav_tone' supports at most {_MAX_SAMPLES} samples.", line, col)
    samples: "list[float]" = []
    two_pi = 2.0 * math.pi
    for index in range(frames):
        phase = two_pi * float(frequency) * index / sample_rate
        if shape == "sine":
            value = amplitude * math.sin(phase)
        else:
            value = amplitude if math.sin(phase) >= 0.0 else -amplitude
        for _channel in range(channels):
            samples.append(value)
    return _write_wav(path, samples, channels, sample_rate, name, line, col)


def builtin_wav_info(engine, args, line: int, col: int, name: str):
    _check_argc("media.wav_info", args, line, col, 1)
    path = _need_string(args[0], "a file path", line, col, "media.wav_info")
    try:
        with wave.open(path, "rb") as stream:
            rate, frames = stream.getframerate(), stream.getnframes()
            return {"path": path, "frames": frames, "sample_rate": rate,
                    "channels": stream.getnchannels(), "sample_width": stream.getsampwidth(),
                    "seconds": frames / rate if rate else 0.0}
    except (OSError, wave.Error, EOFError, ValueError, struct.error) as error:
        raise BiboRuntimeError(f"media.wav_info could not read '{path}': {error}", line, col) from None


def builtin_wav_read(engine, args, line: int, col: int, name: str):
    _check_argc("media.wav_read", args, line, col, 1)
    name = "media.wav_read"
    path = _need_string(args[0], "a file path", line, col, name)
    try:
        with wave.open(path, "rb") as handle:
            channels = handle.getnchannels()
            width = handle.getsampwidth()
            sample_rate = handle.getframerate()
            frames = handle.getnframes()
            if width not in (1, 2):
                raise BiboRuntimeError(
                    f"media.wav_read supports 8-bit and 16-bit PCM WAV, but '{path}' uses {width}-byte samples.",
                    line,
                    col,
                )
            if frames * channels > _MAX_SAMPLES:
                raise BiboRuntimeError(
                    f"media.wav_read supports at most {_MAX_SAMPLES} samples, but '{path}' has {frames * channels}.",
                    line,
                    col,
                )
            raw = handle.readframes(frames)
            if len(raw) != frames * channels * width:
                raise BiboRuntimeError("media.wav_read found truncated sample data.", line, col)
    except BiboRuntimeError:
        raise
    except (OSError, wave.Error, EOFError, ValueError) as error:
        raise BiboRuntimeError(f"media.wav_read could not read '{path}': {error}", line, col) from None
    if width == 1:
        samples = [(byte - 128) / 128.0 for byte in raw]
    else:
        samples = [value / 32768.0 for (value,) in struct.iter_unpack("<h", raw[:len(raw) // 2 * 2])]
    return {
        "path": path,
        "sample_rate": sample_rate,
        "channels": channels,
        "sample_width": width,
        "frames": frames,
        "samples": samples,
        "seconds": frames / sample_rate if sample_rate else 0.0,
    }


def builtin_parse_probe(engine, args, line: int, col: int, name: str):
    _check_argc("media.parse_probe", args, line, col, 1)
    text = args[0]
    if not isinstance(text, str):
        raise BiboRuntimeError(
            f"'media.parse_probe' needs FFmpeg output as text, but got {type_label(text)}.", line, col
        )
    duration = None
    match = _DURATION.search(text)
    if match:
        duration = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
    video_codec = None
    width = None
    height = None
    video_match = _VIDEO.search(text)
    if video_match:
        video_codec = video_match.group(1)
        line_end = text.find("\n", video_match.end())
        segment = text[video_match.start(): line_end if line_end != -1 else len(text)]
        dims = _DIMENSIONS.search(segment[video_match.end() - video_match.start():])
        if dims:
            width = int(dims.group(1))
            height = int(dims.group(2))
    audio_codec = None
    audio_match = _AUDIO.search(text)
    if audio_match:
        audio_codec = audio_match.group(1)
    return {
        "ok": duration is not None,
        "duration": duration,
        "width": width,
        "height": height,
        "video_codec": video_codec,
        "audio_codec": audio_codec,
    }
