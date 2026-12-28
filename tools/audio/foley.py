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


def dense(sound, above=220.0, allowed=5.0):
    """Presses down single tones that stand out of the sound. A lone ringing tone is what makes a hit sound hollow."""
    size, hop = 2048, 512
    window = np.hanning(size)
    padded = np.pad(sound, (size, size * 2))
    out, weight = np.zeros(len(padded)), np.full(len(padded), 1e-9)
    f = np.fft.rfftfreq(size, 1 / RATE)
    reach = np.arange(-20, 21)
    near = np.clip(np.arange(len(f))[:, None] + reach, 0, len(f) - 1)
    for start in range(0, len(padded) - size, hop):
        spectrum = np.fft.rfft(padded[start:start + size] * window)
        level = 20 * np.log10(np.abs(spectrum) + 1e-9)
        excess = np.maximum(0, level - np.median(level[near], axis=1) - allowed)
        spectrum *= np.where(f > above, 10 ** (-excess / 20), 1)
        out[start:start + size] += np.fft.irfft(spectrum, size) * window
        weight[start:start + size] += window ** 2
    clean = (out / weight)[size:size + len(sound)]
    # Working in blocks smears a little sound ahead of the hit, so the first moment keeps its own shape.
    onset = np.interp(np.arange(len(sound)), [0, 300], [0, 1])
    return sound * (1 - onset) + clean * onset


def scoop(sound, centre, amount, width=0.45):
    """Lowers (or raises) a region of the spectrum by amount in dB. width is in octaves either side."""
    f = np.maximum(np.fft.rfftfreq(len(sound), 1 / RATE), 1)
    gain = amount * np.exp(-0.5 * (np.log2(f / centre) / width) ** 2)
    return np.fft.irfft(np.fft.rfft(sound) * 10 ** (gain / 20), len(sound))


EDGES = (20, 60, 150, 350, 900, 2500, 6000, 16000)


def balance(sound, target, most=14.0):
    """Moves the share of energy in each band (split at EDGES) towards target, in dB of the whole.

    Bands blend into each other, so this acts like a smooth equaliser. It never moves a band by more than most dB.
    """
    f = np.maximum(np.fft.rfftfreq(len(sound), 1 / RATE), 1)
    spectrum = np.fft.rfft(sound)
    power = np.abs(spectrum) ** 2
    wanted = np.array(target) - 10 * np.log10(np.sum(10 ** (np.array(target) / 10)))
    middles = [np.log2(np.sqrt(a * b)) for a, b in zip(EDGES, EDGES[1:])]
    gain = np.zeros(len(middles))
    for _ in range(6):
        now = power * 10 ** (np.interp(np.log2(f), middles, gain) / 10)
        share = [10 * np.log10(now[(f >= a) & (f < b)].sum() / now.sum() + 1e-9) for a, b in zip(EDGES, EDGES[1:])]
        gain = np.clip(gain + 0.8 * (wanted - share), -most, most)
    return np.fft.irfft(spectrum * 10 ** (np.interp(np.log2(f), middles, gain) / 20), len(sound))


def build(layers, loud=-13.0, drive=1.0, echo=0.0, tail=0.1, boxy=0.0, target=None):
    """Sums layers, adds warmth and the shared echo, and sets the loudest 50 ms to the loud level in dB."""
    size = max(start + len(sound) for start, sound in layers) + int(tail * RATE)
    out = np.zeros(size)
    for start, sound in layers:
        # A layer that would cancel the low end already there goes in upside down, which sounds the same on its own.
        there = out[start:start + len(sound)]
        flip = -1 if np.dot(band(there, 20, 200), band(sound, 20, 200)) < 0 else 1
        out[start:start + len(sound)] += sound * flip
    out = dense(out)
    if target is not None:
        out = balance(out, target)
    if boxy:
        out = scoop(out, 560, -boxy)
    out = np.tanh(out / np.abs(out).max() * 1.2 * drive) / np.tanh(drive)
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
