"""Builds sound effects by layering real recordings: metal, stone, cloth, leather and air. Needs numpy and ffmpeg.

Every layer is a recording from recordings/, moved in pitch, filtered, shortened and placed in time. One shared
stone-courtyard echo goes over everything, so that all effects sit in the same place.
"""
from __future__ import annotations

import functools
import os
import subprocess
from pathlib import Path

import numpy as np

import synth
from synth import RATE, band

RECORDINGS = Path(os.environ.get("RECORDINGS", Path(__file__).parent / "recordings"))


@functools.lru_cache(maxsize=None)
def recording(name: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(RECORDINGS / f"{name}.mp3"), "-f", "f32le", "-ac", "1",
                          "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    sound = np.frombuffer(raw, "<f4").astype(float)
    return sound / np.abs(sound).max()


def layer(name, gain, at=0.0, speed=1.0, low=20, high=20000, hold=None, fade=0.08, peak=False):
    """One recording. at is where it starts in seconds, or where its loudest moment falls if peak is set.

    speed below 1 makes it deeper and longer. hold cuts it after that many seconds, fading over fade.
    """
    source = recording(name)
    sound = np.interp(np.arange(0, len(source) - 1, speed), np.arange(len(source)), source)
    sound = band(np.pad(sound, (0, 2000)), low, high)
    if hold is not None:
        end = min(len(sound), int((hold + fade) * RATE))
        sound = sound[:end] * np.interp(np.arange(end), [0, int(hold * RATE), end], [1, 1, 0]) ** 2
    if peak:
        window = np.convolve(np.abs(sound), np.ones(220) / 220, "same")
        start = int(at * RATE) - int(window.argmax())
        if start < 0:
            sound, start = sound[-start:], 0
            ramp = min(len(sound), 330)
            sound[:ramp] *= np.linspace(0, 1, ramp)
    else:
        start = int(at * RATE)
    # Brought back to full level after filtering, so gain means the same for every layer.
    return start, sound * 10 ** (gain / 20) / max(np.abs(sound).max(), 1e-9)


def build(layers, loud=-13.0, drive=1.0, echo=0.12, tail=0.35):
    """Sums layers, adds warmth and the shared echo, and sets the loudest 50 ms to the loud level in dB."""
    size = max(start + len(sound) for start, sound in layers) + int(tail * RATE)
    out = np.zeros(size)
    for start, sound in layers:
        out[start:start + len(sound)] += sound
    out = np.tanh(out * drive) / np.tanh(drive)
    hall = synth.room(0.45, 90, 4200)[:, 0]
    out = out + np.fft.irfft(np.fft.rfft(out, size) * np.fft.rfft(hall, size), size) * echo * 2
    window = int(0.05 * RATE)
    level = np.sqrt(np.convolve(out ** 2, np.ones(window) / window, "valid").max())
    out *= 10 ** (loud / 20) / level
    # Rounds off only what would go past full scale.
    peak = 0.92
    out = np.where(np.abs(out) > 0.6, np.sign(out) * (0.6 + (peak - 0.6) * np.tanh((np.abs(out) - 0.6) / (peak - 0.6))), out)
    # Trim silence at the end.
    alive = np.nonzero(np.abs(out) > 0.002)[0][-1] + 1
    out = out[:alive]
    fade = min(len(out), int(0.03 * RATE))
    out[-fade:] *= np.linspace(1, 0, fade)
    return out
