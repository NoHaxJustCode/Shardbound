"""Small additive synthesiser used by make_audio.py. Numpy only: no samples, no downloads, no models."""
from __future__ import annotations

import functools
import re

import numpy as np

RATE = 44100
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name: str) -> float:
    letter, sign, octave = re.fullmatch(r"([A-G])([#b]?)(\d)", name).groups()
    midi = 12 * (int(octave) + 1) + STEPS[letter] + {"#": 1, "b": -1, "": 0}[sign]
    return 440.0 * 2 ** ((midi - 69) / 12)


def times(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def noise(count: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-1, 1, count)


def band(signal: np.ndarray, low: float, high: float) -> np.ndarray:
    """Zero-phase band filter with soft edges."""
    spectrum = np.fft.rfft(signal)
    f = np.fft.rfftfreq(len(signal), 1 / RATE)
    spectrum *= 1 / (1 + (low / np.maximum(f, 1e-3)) ** 4) / (1 + (f / high) ** 4)
    return np.fft.irfft(spectrum, len(signal))


def envelope(count: int, attack: float, release: float) -> np.ndarray:
    env = np.ones(count)
    a, r = min(int(attack * RATE), count // 2), min(int(release * RATE), count // 2)
    if a:
        env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if r:
        env[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return env


def additive(freq, t, amps, decay=0.0, vibrato=0.0, detune=0.0) -> np.ndarray:
    """Harmonics of freq; higher ones die faster when decay is set. Vibrato fades in."""
    depth = vibrato * np.clip((t - 0.15) / 0.35, 0, 1)
    sway = np.cumsum(depth * np.sin(2 * np.pi * 5.4 * t)) / RATE
    out = np.zeros_like(t)
    for n, amp in enumerate(amps, start=1):
        if freq * n > 15000:
            break
        phase = 2 * np.pi * freq * (1 + detune) * n * (t + sway) + n * 1.7
        out += amp * np.sin(phase) * (np.exp(-t * decay * (1 + 0.45 * n)) if decay else 1.0)
    return out


@functools.lru_cache(maxsize=None)
def harp(freq: float, _length: float) -> np.ndarray:
    t = times(2.4)
    body = additive(freq, t, [1 / n ** 1.5 for n in range(1, 11)], decay=1.5 + freq / 700)
    body += 0.35 * additive(freq, t, [1, 0.3], decay=1.2, detune=0.0015)
    pick = band(noise(len(t), 1), 1500, 6000) * np.exp(-t * 160) * 0.35
    return (body + pick) * envelope(len(t), 0.002, 0.3) * 0.5


@functools.lru_cache(maxsize=None)
def strings(freq: float, length: float) -> np.ndarray:
    """Stereo ensemble pad."""
    t = times(length + 0.7)
    amps = [1 / n ** 1.45 for n in range(1, 15)]
    sides = [sum(additive(freq, t, amps, vibrato=0.0022, detune=d) for d in spread)
             for spread in ((-0.0031, 0.0009, 0.0024), (-0.0022, -0.0007, 0.0033))]
    return np.stack(sides, 1) * envelope(len(t), 0.35, 0.7)[:, None] * 0.2


@functools.lru_cache(maxsize=None)
def spiccato(freq: float, _length: float) -> np.ndarray:
    """Short bowed string note for ostinatos."""
    t = times(0.26)
    body = additive(freq, t, [1 / n ** 1.05 for n in range(1, 19)], decay=2.0)
    body += additive(freq, t, [1 / n ** 1.2 for n in range(1, 10)], decay=2.0, detune=0.003)
    body += band(noise(len(t), 2), 900, 5000) * np.exp(-t * 60) * 0.5
    return body * envelope(len(t), 0.008, 0.14) * 0.36


@functools.lru_cache(maxsize=None)
def flute(freq: float, length: float) -> np.ndarray:
    t = times(length + 0.12)
    body = additive(freq, t, [1, 0.32, 0.12, 0.05, 0.02], vibrato=0.0045)
    breath = band(noise(len(t), 3), freq * 0.9, freq * 3.2) * 0.13
    return (body + breath) * envelope(len(t), 0.06, 0.14) * 0.5


@functools.lru_cache(maxsize=None)
def violin(freq: float, length: float) -> np.ndarray:
    t = times(length + 0.1)
    # Two body resonances keep it from sounding like a plain saw wave.
    amps = []
    for n in range(1, 21):
        f = freq * n
        amps.append((1 / n) * (0.45 + np.exp(-((f - 950) / 600) ** 2) + 0.7 * np.exp(-((f - 2700) / 900) ** 2)))
    body = additive(freq, t, amps, vibrato=0.006) + 0.6 * additive(freq, t, amps, vibrato=0.005, detune=0.0025)
    return body * envelope(len(t), 0.045, 0.11) * 0.42


@functools.lru_cache(maxsize=None)
def choir(freq: float, length: float) -> np.ndarray:
    """Wordless 'ah' pad, stereo."""
    t = times(length + 0.6)
    amps = []
    for n in range(1, 23):
        f = freq * n
        formants = sum(g * np.exp(-((f - c) / w) ** 2) for c, w, g in ((750, 220, 1), (1150, 260, 0.6), (2700, 450, 0.25)))
        amps.append((0.12 / n) + formants / n ** 0.45)
    sides = [sum(additive(freq, t, amps, vibrato=0.004, detune=d) for d in spread)
             for spread in ((-0.004, 0.002), (0.0045, -0.0015))]
    return np.stack(sides, 1) * envelope(len(t), 0.22, 0.6)[:, None] * 0.3


@functools.lru_cache(maxsize=None)
def bass(freq: float, length: float) -> np.ndarray:
    t = times(length + 0.12)
    return additive(freq, t, [1, 0.55, 0.3, 0.16, 0.08, 0.04], decay=0.7) * envelope(len(t), 0.008, 0.12) * 0.75


@functools.lru_cache(maxsize=None)
def bell(freq: float, _length: float) -> np.ndarray:
    """The Shardbound bell: inharmonic partials with a minor third, so even a bright chord has a shadow."""
    t = times(5.0)
    out = np.zeros_like(t)
    for ratio, amp, decay in ((0.5, 0.5, 0.6), (1, 1, 0.9), (1.19, 0.45, 1.2), (1.5, 0.3, 1.5), (2, 0.6, 1.7),
                              (2.51, 0.25, 2.6), (2.99, 0.2, 3.2), (4.08, 0.18, 4.6), (5.4, 0.1, 7)):
        if freq * ratio < 15000:
            out += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * decay)
            out += 0.5 * amp * np.sin(2 * np.pi * freq * ratio * 1.0013 * t) * np.exp(-t * decay)
    return out * envelope(len(t), 0.002, 0.8) * 0.28


@functools.lru_cache(maxsize=None)
def drum(kind: str) -> np.ndarray:
    if kind == "taiko":
        t = times(0.9)
        phase = 2 * np.pi * np.cumsum(62 + 75 * np.exp(-t * 28)) / RATE
        return np.sin(phase) * np.exp(-t * 5.5) + band(noise(len(t), 4), 120, 1400) * np.exp(-t * 38) * 0.8
    if kind == "kick":
        t = times(0.4)
        phase = 2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 45)) / RATE
        return np.sin(phase) * np.exp(-t * 10) + band(noise(len(t), 5), 1500, 5000) * np.exp(-t * 200) * 0.4
    if kind == "snare":
        t = times(0.35)
        return band(noise(len(t), 6), 900, 7500) * np.exp(-t * 17) * 0.9 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26) * 0.6
    if kind == "hat":
        t = times(0.09)
        return band(noise(len(t), 7), 6500, 14000) * np.exp(-t * 55)
    if kind == "shaker":
        t = times(0.13)
        return band(noise(len(t), 8), 4000, 9500) * np.sin(np.linspace(0, np.pi, len(t))) ** 2
    if kind == "crash":
        t = times(2.6)
        return band(noise(len(t), 9), 3000, 13000) * np.exp(-t * 2.0) * envelope(len(t), 0.003, 0.6)
    raise ValueError(kind)


def room(seconds: float, seed: int, bright: float) -> np.ndarray:
    """Decorrelated stereo reverb tail."""
    t = times(seconds * 1.4)
    sides = []
    for side in range(2):
        tail = noise(len(t), seed + side) * np.exp(-t * 6.9 / seconds)
        tail[: int(0.012 * RATE)] = 0
        sides.append(band(tail, 180, bright))
    out = np.stack(sides, 1)
    return out / np.sqrt((out ** 2).sum(0))


class Mix:
    """A stereo buffer. With wrap, anything past the end continues at the start, so the loop has no seam."""

    def __init__(self, seconds: float, wrap: bool):
        self.count = int(round(seconds * RATE))
        self.wrap = wrap
        self.dry = np.zeros((self.count, 2))
        self.send = np.zeros((self.count, 2))

    def add(self, sound: np.ndarray, at: float, gain: float, pan: float = 0.0, wet: float = 0.3) -> None:
        if sound.ndim == 1:
            angle = (pan + 1) * np.pi / 4
            sound = np.stack([sound * np.cos(angle), sound * np.sin(angle)], 1) * 1.2
        start = int(at * RATE)
        if self.wrap:
            start %= self.count
        while len(sound):
            part = sound[: self.count - start]
            self.dry[start:start + len(part)] += part * gain
            self.send[start:start + len(part)] += part * gain * wet
            sound = sound[len(part):] if self.wrap else sound[:0]
            start = 0

    def finish(self, reverb: float = 2.2, bright: float = 6000, seed: int = 50) -> np.ndarray:
        tail = room(reverb, seed, bright)
        # A transform of exactly the loop length is a circular convolution: the reverb wraps as well.
        size = self.count if self.wrap else self.count + len(tail)
        if self.wrap and len(tail) > size:
            raise ValueError("loop shorter than its reverb")
        wet = np.fft.irfft(np.fft.rfft(self.send, size, axis=0) * np.fft.rfft(tail, size, axis=0), size, axis=0)
        return self.dry + wet[: self.count]


def master(signal: np.ndarray, rms_db: float, peak: float = 0.89) -> np.ndarray:
    """Brings loudness to a target, then rounds off peaks smoothly."""
    signal = signal - signal.mean(0)
    # A gentle tilt: less weight at the bottom, more air on top, so the mix stays clear on laptop speakers.
    f = np.fft.rfftfreq(len(signal), 1 / RATE)[:, None]
    tilt = (1 - 0.3 / (1 + (f / 170) ** 2)) * (1 + 1.2 / (1 + (1800 / np.maximum(f, 1)) ** 2))
    signal = np.fft.irfft(np.fft.rfft(signal, axis=0) * tilt, len(signal), axis=0)
    signal = signal * 10 ** (rms_db / 20) / np.sqrt((signal ** 2).mean())
    return np.tanh(signal / peak) * peak


def parse(line: str) -> list[tuple[str, float]]:
    """'D5:1 r:.5' -> [('D5', 1.0), ('r', 0.5)]"""
    return [(name, float(beats)) for name, beats in (word.split(":") for word in line.split())]
