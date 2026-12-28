#!/usr/bin/env python3
"""Compose and render all Shardbound sound. Needs numpy, plus ffmpeg for the music.

    python tools/audio/make_audio.py            write game/assets/audio
    python tools/audio/make_audio.py sfx        only the sound effects
    python tools/audio/make_audio.py --out DIR  write somewhere else

Every note and sound below is written for Shardbound and computed from the formulas in synth.py.
"""
from __future__ import annotations

import argparse
import subprocess
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import synth as s
from synth import RATE, Mix, band, envelope, hz, noise, parse, times

OUT = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"

CHORDS = {
    "D": "D3 F#3 A3 D4", "G": "G2 B3 D4 F#4", "A": "A2 C#4 E4 A4", "Bm": "B2 D4 F#4 B4", "F#m": "F#2 C#4 F#4 A4",
    "F#": "F#2 C#4 F#4 A#4", "Em": "E3 B3 E4 G4", "Gm": "G2 Bb3 D4 G4", "Dm": "D3 A3 D4 F4", "Bb": "Bb2 D4 F4 Bb4",
    "C": "C3 C4 E4 G4", "Eb": "Eb3 Bb3 Eb4 G4", "Am": "A2 C4 E4 A4", "Asus": "A2 D4 E4 A4",
}


class Song:
    """Places notes on a bar grid, with slight human variation in timing and strength."""

    def __init__(self, bpm: float, bars: int, seed: int):
        self.beat = 60 / bpm
        self.mix = Mix(bars * 4 * self.beat, wrap=True)
        self.random = np.random.default_rng(seed)

    def note(self, instrument, name, bar, beat, length, gain, pan=0.0, wet=0.35, loose=0.006):
        at = (bar * 4 + beat) * self.beat + self.random.normal(0, loose)
        gain *= 1 + self.random.normal(0, 0.06)
        self.mix.add(instrument(hz(name), round(length * self.beat, 4)), max(at, 0), gain, pan, wet)

    def hit(self, kind, bar, beat, gain, pan=0.0, wet=0.2):
        at = (bar * 4 + beat) * self.beat + self.random.normal(0, 0.003)
        self.mix.add(s.drum(kind), max(at, 0), gain * (1 + self.random.normal(0, 0.08)), pan, wet)

    def melody(self, instrument, bar, lines, gain, pan=0.0, wet=0.4):
        for offset, line in enumerate(lines):
            beat = 0.0
            for name, length in parse(line):
                if name != "r":
                    self.note(instrument, name, bar + offset, beat, length * 0.96, gain, pan, wet)
                beat += length
            assert abs(beat - 4) < 1e-6, f"bar {bar + offset} has {beat} beats: {line}"

    def pad(self, instrument, bar, chord, gain, wet=0.45, skip_root=True):
        for name in CHORDS[chord].split()[1 if skip_root else 0:]:
            self.note(instrument, name, bar, 0, 4, gain, wet=wet, loose=0.01)


def town():
    """Safe Harbour, 84 bpm, D major. The G minor chords are the weight under the bright surface."""
    song = Song(84, 24, 11)
    chords = "G A F#m Bm G A D D  G A F#m Bm Em Gm D A  Bm F#m G D Em F#m Gm A".split()
    opening = ["D5:1 E5:.5 F#5:1.5 D5:1", "E5:1.5 C#5:.5 A4:2", "C#5:1 E5:.5 A5:1.5 F#5:1", "F#5:3 r:1"]
    song.melody(s.flute, 0, opening + ["G5:1 F#5:.5 D5:1.5 B4:1", "C#5:1 D5:1 E5:2", "D5:3 A4:1", "r:4"], 0.30, 0.1)
    song.melody(s.flute, 8, opening + ["G5:1 F#5:1 E5:1 B4:1", "Bb4:1.5 D5:.5 G5:2", "F#5:2 A5:2", "E5:3 r:1"], 0.32, 0.1)
    song.melody(s.violin, 16, ["B4:1.5 A4:.5 F#4:2", "A4:1.5 F#4:.5 C#4:2", "D4:1 G4:1 B4:1 A4:1", "F#4:3 r:1",
                               "E4:1 G4:1 B4:2", "A4:1 F#4:1 C#5:2", "D5:1 Bb4:1 G4:2", "E4:2 C#5:2"], 0.17, -0.15, 0.5)
    for bar, chord in enumerate(chords):
        notes = CHORDS[chord].split()
        song.pad(s.strings, bar, chord, 0.13)
        song.note(s.bass, notes[0], bar, 0, 2.6, 0.30, wet=0.1)
        song.note(s.bass, notes[0], bar, 3, 0.9, 0.18, wet=0.1)
        pattern = [notes[0], notes[1], notes[2], notes[3], notes[2], notes[3], notes[2], notes[1]]
        for step, name in enumerate(pattern):
            song.note(s.harp, name, bar, step / 2, 1, 0.30 if step % 4 else 0.38, -0.3 + step * 0.08)
        if bar >= 8:
            for step in range(8):
                song.hit("shaker", bar, step / 2, 0.055 if step % 2 else 0.03, 0.4)
    for bar, name in ((7, "A5"), (13, "Bb4"), (15, "A5"), (22, "D5")):
        song.note(s.bell, name, bar, 2 if bar in (7, 15) else 0, 4, 0.13, 0.3, 0.7)
    return s.master(song.mix.finish(2.4), -21)


def wilds():
    """Where the Road Thins, 72 bpm, B minor. Sparse, so footsteps of danger are easy to hear."""
    song = Song(72, 16, 12)
    chords = "Bm G D A Bm G Em F#m  G D Em Bm G Gm D Asus".split()
    song.melody(s.flute, 2, ["r:1 A4:1 D5:.5 E5:1.5", "C#5:3 r:1"], 0.24, 0.2, 0.6)
    song.melody(s.flute, 6, ["r:1 B4:1 E5:.5 G5:1.5", "F#5:2 C#5:2"], 0.24, 0.2, 0.6)
    song.melody(s.violin, 8, ["B4:2 D5:1 F#5:1", "E5:1 D5:1 A4:2", "B4:1.5 A4:.5 G4:2", "F#4:4"], 0.13, -0.25, 0.65)
    song.melody(s.flute, 12, ["D5:1 G5:1.5 F#5:.5 D5:1", "Bb4:2 G4:2", "A4:4", "r:4"], 0.24, 0.2, 0.6)
    for bar, chord in enumerate(chords):
        notes = CHORDS[chord].split()
        song.pad(s.strings, bar, chord, 0.15, 0.6)
        song.note(s.bass, notes[0], bar, 0, 3.8, 0.27, wet=0.15)
        for step, index in ((0.5, 1), (1.5, 2), (2, 3), (3.5, 2)):
            song.note(s.harp, notes[index], bar, step, 1, 0.24, -0.35 + index * 0.2, 0.6)
        if bar % 4 == 0:
            song.hit("taiko", bar, 0, 0.16, 0, 0.7)
            song.hit("taiko", bar, 3.5, 0.08, 0, 0.7)
    for bar, name in ((0, "F#5"), (4, "D5"), (9, "A5"), (13, "Bb4")):
        song.note(s.bell, name, bar, 0, 4, 0.15, 0.35, 0.8)
    return s.master(song.mix.finish(3.0), -22)


def groove(song, bar, heavy, fill=False):
    for beat in (0, 1.5, 2.5) if not heavy else (0, 0.75, 1.5, 2.5, 3.25):
        song.hit("kick", bar, beat, 0.40, 0, 0.05)
    for beat in (1, 3):
        song.hit("snare", bar, beat, 0.25, 0.05, 0.25)
    for step in range(8):
        song.hit("hat", bar, step / 2, 0.10 if step % 2 == 0 else 0.16, 0.35, 0.1)
    song.hit("taiko", bar, 0, 0.34, -0.2, 0.35)
    if heavy:
        song.hit("taiko", bar, 2.5, 0.26, 0.25, 0.35)
    if fill:
        for step in range(4):
            song.hit("taiko", bar, 3 + step / 4, 0.22 + step * 0.05, -0.3 + step * 0.2, 0.35)


def ostinato(song, bar, chord, gain, pattern=(0, 0, 2, 0, 3, 0, 2, 1)):
    """Driving eighth notes on the chord, doubled in sixteenths where the accents fall."""
    root, *upper = CHORDS[chord].split()
    raised = root[:-1] + str(int(root[-1]) + 1)
    tones = [raised, *upper]
    for step, index in enumerate(pattern):
        accent = step in (0, 3, 6)
        song.note(s.spiccato, tones[index], bar, step / 2, 0.5, gain * (1.3 if accent else 0.85), -0.35, 0.25, 0.003)
        if accent:
            song.note(s.spiccato, tones[index], bar, step / 2 + 0.25, 0.25, gain * 0.7, -0.35, 0.25, 0.003)


def combat():
    """Steel and Birdsong, 138 bpm, B minor: the town motif again, up on its toes."""
    song = Song(138, 32, 13)
    chords = ("Bm Bm G G Bm Bm G A  Bm G A F#m Bm G A D  G A Bm F# G A Bm Bm  Em Em Bm Bm G Gm F# F#").split()
    song.melody(s.violin, 8, ["F#4:.5 B4:.5 C#5:.5 D5:1.5 C#5:.5 B4:.5", "B4:1 D5:1 G5:1.5 F#5:.5", "E5:1.5 C#5:.5 E5:1 A5:1", "F#5:3 r:1",
                              "F#5:.5 B5:1.5 A5:.5 F#5:1.5", "G5:1 F#5:.5 D5:1.5 B4:1", "C#5:1 D5:.5 E5:1.5 C#5:1", "D5:3 A4:1",
                              "B4:1 D5:.5 G5:1.5 B5:1", "A5:1.5 G5:.5 E5:2", "D5:.5 C#5:.5 D5:.5 F#5:1.5 B5:1", "A#5:2 F#5:2",
                              "B5:1 A5:.5 G5:1.5 D5:1", "E5:1 A5:.5 C#6:1.5 A5:1", "B5:4", "r:4"], 0.17, 0.12, 0.4)
    song.melody(s.flute, 24, ["r:1 G5:1 F#5:.5 E5:1.5", "B4:4", "r:1 F#5:1 E5:.5 D5:1.5", "B4:4",
                              "D5:1 G5:1 B5:2", "Bb5:2 G5:2", "F#5:2 A#5:2", "C#6:4"], 0.24, 0.15, 0.5)
    for bar, chord in enumerate(chords):
        calm = 24 <= bar < 28
        ostinato(song, bar, chord, 0.20 if calm else 0.27)
        song.pad(s.strings, bar, chord, 0.10 if bar < 8 else 0.12, 0.35)
        root = CHORDS[chord].split()[0]
        for beat in (0, 2) if calm else (0, 1, 1.5, 2.5, 3):
            song.note(s.bass, root, bar, beat, 0.9 if calm else 0.45, 0.33, wet=0.05, loose=0.002)
        if calm:
            song.hit("taiko", bar, 0, 0.30, -0.2, 0.4)
            song.hit("taiko", bar, 2.5, 0.22, 0.2, 0.4)
        else:
            groove(song, bar, False, fill=bar % 8 == 7)
    for bar in (0, 8, 16, 28):
        song.hit("crash", bar, 0, 0.15, 0.2, 0.3)
    song.note(s.bell, "B4", 0, 0, 4, 0.12, 0.3, 0.5)
    song.note(s.bell, "Bb4", 29, 0, 4, 0.13, 0.3, 0.5)
    return s.master(song.mix.finish(1.6), -19.5)


def boss():
    """The Warden's Toll, 150 bpm, D minor: the motif falls instead of rising, under a tolling bell."""
    song = Song(150, 32, 14)
    chords = ("Dm Dm Eb Dm Dm Dm Bb A  Dm Bb C Am Dm Bb Eb A  Bb C Dm Dm Gm Dm Eb A  Dm Dm Dm Dm Bb C Dm A").split()
    theme = ["A4:1 F4:.5 E4:.5 D4:2", "F4:1 Bb4:1.5 A4:.5 F4:1", "G4:1 C5:1.5 E5:1.5", "E5:1.5 C5:.5 A4:2",
             "A5:1 F5:.5 E5:.5 D5:2", "D5:1 F5:1 Bb5:2", "G5:1 Bb5:1 Eb5:2", "E5:2 C#5:2",
             "F5:1.5 D5:.5 Bb4:1 D5:1", "E5:1 G5:1 C6:2", "A5:1.5 F5:.5 D5:2", "D5:.5 E5:.5 F5:1 A5:2",
             "Bb5:1.5 A5:.5 G5:2", "F5:1 E5:.5 D5:1.5 A4:1", "G5:1 Eb5:1 Bb4:2", "C#5:2 E5:2"]
    song.melody(s.violin, 8, theme, 0.18, 0.12, 0.4)
    for bar, chord in enumerate(chords):
        hush = 24 <= bar < 28
        root = CHORDS[chord].split()[0]
        ostinato(song, bar, chord, 0.21 if hush else 0.29, (0, 0, 1, 0, 2, 0, 1, 3))
        song.pad(s.choir, bar, chord, 0.14 if hush or bar >= 28 or bar < 8 else 0.09, 0.5)
        if not hush:
            song.pad(s.strings, bar, chord, 0.10, 0.35)
        for step in range(2 if hush else 8):
            song.note(s.bass, root, bar, step * 2 if hush else step / 2, 1.5 if hush else 0.4, 0.33 if step % 2 == 0 else 0.24,
                      wet=0.05, loose=0.002)
        if hush:
            for beat in (0, 0.75, 1.5, 3):
                song.hit("taiko", bar, beat, 0.34, -0.2 + beat * 0.15, 0.45)
        else:
            groove(song, bar, True, fill=bar % 4 == 3)
    for bar in (0, 8, 16, 28):
        song.hit("crash", bar, 0, 0.17, -0.2, 0.3)
    for bar in (0, 4, 16, 24, 26, 28):
        song.note(s.bell, "D4", bar, 0, 4, 0.22, 0.0, 0.6)
    return s.master(song.mix.finish(1.9), -19)


def sting(seconds, notes, chord_at=None, reverb=2.0, rms=-19):
    mix = Mix(seconds, wrap=False)
    for instrument, name, at, length, gain, pan in notes:
        mix.add(instrument(hz(name), length), at, gain, pan, 0.4)
    if chord_at:
        mix.add(s.drum(chord_at[0]), chord_at[1], chord_at[2], 0, 0.4)
    out = mix.finish(reverb)
    return s.master(out * envelope(len(out), 0, 0.8)[:, None], rms)


def victory():
    notes = [(s.harp, n, i * 0.09, 1, 0.5, -0.3 + i * 0.12) for i, n in enumerate(("A3", "D4", "F#4", "A4", "D5", "F#5"))]
    notes += [(s.violin, "A4", 0.0, 0.25, 0.2, 0.1), (s.violin, "D5", 0.27, 0.25, 0.2, 0.1),
              (s.violin, "E5", 0.54, 0.18, 0.2, 0.1), (s.violin, "F#5", 0.72, 1.5, 0.24, 0.1)]
    notes += [(s.strings, n, 0.6, 1.5, 0.22, 0) for n in ("D3", "A3", "D4", "F#4")] + [(s.bell, "D5", 0.72, 1, 0.3, 0.3)]
    return sting(3.6, notes, ("taiko", 0.72, 0.5))


def defeat():
    notes = [(s.flute, n, at, length, 0.3, 0.1) for n, at, length in
             (("F#5", 0, 0.45), ("E5", 0.5, 0.45), ("D5", 1.0, 0.45), ("Bb4", 1.5, 1.4))]
    notes += [(s.strings, n, 0.1, 1.3, 0.2, 0) for n in ("B2", "F#3", "D4")]
    notes += [(s.strings, n, 1.4, 1.6, 0.22, 0) for n in ("G2", "D3", "Bb3", "G4")] + [(s.bell, "G3", 1.5, 1, 0.4, 0)]
    return sting(4.6, notes, ("taiko", 1.5, 0.4), 2.6, -20)


def level_up():
    names = ("D5", "E5", "F#5", "A5", "D6")
    notes = [(s.harp, n, i * 0.075, 1, 0.5, 0.05 * i) for i, n in enumerate(names)]
    return sting(1.9, notes + [(s.bell, "D6", 0.32, 1, 0.3, 0.2)], None, 1.4)


# --- Sound effects: mono, dry enough to read in a busy fight. ---

def sweep(start: float, end: float, t: np.ndarray, curve: float = 1.0) -> np.ndarray:
    x = (t / t[-1]) ** curve
    return np.sin(2 * np.pi * np.cumsum(start * (end / start) ** x) / RATE)


def moving_noise(t: np.ndarray, low: float, high: float, seed: int, points=(0.0, 0.5, 1.0), centres=(1, 2, 1)) -> np.ndarray:
    """Noise whose colour moves, as air does past a blade."""
    out, x = np.zeros_like(t), t / t[-1]
    raw = noise(len(t), seed)
    layers = np.geomspace(low, high, 7)
    centre = np.interp(x, points, np.log(np.array(centres) * low))
    for f in layers:
        out += band(raw, f * 0.8, f * 1.25) * np.exp(-((np.log(f) - centre) / 0.35) ** 2)
    return out


def impact():
    t = times(0.24)
    stone = band(noise(len(t), 20), 250, 2600) * np.exp(-t * 48)
    thump = np.sin(2 * np.pi * np.cumsum(85 + 170 * np.exp(-t * 50)) / RATE) * np.exp(-t * 22)
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1870, .22, 30), (2790, .16, 38), (4130, .1, 50)))
    return stone * 1.3 + thump + ring


def hero_hurt():
    t = times(0.34)
    thump = np.sin(2 * np.pi * np.cumsum(60 + 120 * np.exp(-t * 26)) / RATE) * np.exp(-t * 12)
    dull = band(noise(len(t), 21), 120, 900) * np.exp(-t * 25)
    sour = (np.sin(2 * np.pi * 311 * t) + np.sin(2 * np.pi * 330 * t)) * np.exp(-t * 14) * 0.22
    return thump * 0.9 + dull * 1.6 + sour * 1.9


def lance_cast():
    t = times(0.36)
    air = moving_noise(t, 1200, 7000, 22, (0, 0.35, 1), (1.2, 5, 3)) * np.exp(-t * 9)
    shard = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((1760, 14), (2637, 17), (3520, 22), (4699, 28)))
    return air * 1.5 * envelope(len(t), 0.012, 0.1) + shard * 0.16 + sweep(700, 2100, t, 0.5) * np.exp(-t * 18) * 0.3


def cleave_cast():
    t = times(0.40)
    air = moving_noise(t, 260, 2600, 23, (0, 0.4, 1), (1, 6, 1.4)) * np.sin(np.pi * np.clip(t / 0.36, 0, 1)) ** 1.4
    steel = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 11) for f in (587, 893, 1421, 2210)) * 0.10
    return air * 1.9 + steel + sweep(240, 90, t) * np.exp(-t * 9) * 0.45


def dodge():
    t = times(0.24)
    return moving_noise(t, 500, 3600, 24, (0, 0.45, 1), (1.2, 4.5, 1.5)) * np.abs(np.sin(np.pi * t / t[-1])) ** 1.6


def circle_warning():
    """Three quick rising steps: get out."""
    t = times(0.56)
    out = np.zeros_like(t)
    for i, f in enumerate((370, 466, 622)):
        start = int(i * 0.13 * RATE)
        u = t[: len(t) - start]
        tone = sum(np.sin(2 * np.pi * f * n * u) / n for n in (1, 2, 3, 5))
        out[start:] += tone * np.exp(-u * (15 if i < 2 else 8)) * envelope(len(u), 0.004, 0.05) * (0.7 + 0.2 * i)
    return out + sweep(90, 170, t) * envelope(len(t), 0.1, 0.2) * 0.4


def ring_warning():
    """Two falling bell strokes: come in to the safe place."""
    out = np.zeros(int(0.8 * RATE))
    for i, name in enumerate(("A5", "D5")):
        stroke = s.bell(hz(name), 1)[: len(out) - int(i * 0.2 * RATE)]
        out[int(i * 0.2 * RATE):] += stroke * 1.6
    return out * envelope(len(out), 0, 0.35)


def slam():
    t = times(0.62)
    boom = np.sin(2 * np.pi * np.cumsum(42 + 95 * np.exp(-t * 18)) / RATE) * np.exp(-t * 7)
    rubble = band(noise(len(t), 25) * (noise(len(t), 26) > 0.75), 300, 3200) * np.exp(-t * 9)
    return boom * 0.9 + rubble * 3.2 + band(noise(len(t), 27), 80, 700) * np.exp(-t * 16)


def resonance():
    t = times(0.75)
    crack = band(noise(len(t), 28), 2500, 11000) * np.exp(-t * 75) * 1.5
    glass = sum(np.sin(2 * np.pi * hz(n) * t + i) * np.exp(-t * (5 + i)) for i, n in enumerate(("D5", "F#5", "A5", "D6", "E6", "A6")))
    return crack + glass * 0.3 * envelope(len(t), 0.004, 0.3) + sweep(120, 55, t) * np.exp(-t * 10) * 0.7


def enemy_down():
    t = times(1.0)
    crumble = band(noise(len(t), 29) * (noise(len(t), 30) > 0.6 + 0.35 * t / t[-1]), 180, 2400) * np.exp(-t * 3.6)
    fall = np.sin(2 * np.pi * np.cumsum(130 * np.exp(-t * 2.2) + 32) / RATE) * np.exp(-t * 4)
    return crumble * 3.4 + fall * 0.8


def boss_phase():
    t = times(1.6)
    growl = sum(np.sin(2 * np.pi * f * t + 2.5 * np.sin(2 * np.pi * 23 * t)) / (i + 1) for i, f in enumerate((55, 82.5, 110, 165)))
    return growl * 0.5 * envelope(len(t), 0.12, 0.8) + s.bell(hz("D3"), 1)[: len(t)] * 2.0 * envelope(len(t), 0, 0.6)


def swap():
    t = times(0.22)
    out = np.sin(2 * np.pi * hz("A5") * t) * np.exp(-t * 24)
    late = int(0.06 * RATE)
    out[late:] += (np.sin(2 * np.pi * hz("D6") * t) * np.exp(-t * 20))[:-late]
    return out


def gate():
    t = times(1.1)
    air = moving_noise(t, 300, 4000, 31, (0, 0.6, 1), (1, 7, 9)) * np.sin(np.pi * t / t[-1]) ** 2
    shimmer = sum(np.sin(2 * np.pi * hz(n) * t) * envelope(len(t), 0.2 + 0.08 * i, 0.5) for i, n in enumerate(("D5", "A5", "E6")))
    return air * 1.2 + shimmer * 0.13


SFX = {f.__name__: f for f in (impact, hero_hurt, lance_cast, cleave_cast, dodge, circle_warning, ring_warning, slam,
                               resonance, enemy_down, boss_phase, swap, gate)}
STINGS = {f.__name__: f for f in (victory, defeat, level_up)}
MUSIC = {f.__name__: f for f in (town, wilds, combat, boss)}


def write_wav(path: Path, signal: np.ndarray) -> None:
    if not np.isfinite(signal).all():
        raise ValueError(f"{path.name} contains invalid samples")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1 if signal.ndim == 1 else signal.shape[1])
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.clip(signal, -1, 1) * 32767).round().astype("<i2").tobytes())


def render_track(name: str, folder: Path) -> str:
    signal = MUSIC[name]()
    raw = np.clip(signal, -1, 1).astype("<f4").tobytes()
    # The fixed serial and bitexact flags keep the file identical from run to run.
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-serial_offset", "1",
                    "-c:a", "libvorbis", "-q:a", "5", str(folder / f"{name}.ogg")], input=raw, check=True)
    return f"wrote {name}.ogg, {len(signal) / RATE:.1f} s"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", nargs="?", choices=("all", "sfx", "music"), default="all")
    parser.add_argument("--out", type=Path, default=OUT)
    options = parser.parse_args()

    if options.what != "music":
        folder = options.out / "sfx"
        folder.mkdir(parents=True, exist_ok=True)
        for name, make in SFX.items():
            sound = make()
            sound = sound * envelope(len(sound), 0.001, 0.02)
            write_wav(folder / f"{name}.wav", sound * 0.8 / np.abs(sound).max())
        for name, make in STINGS.items():
            write_wav(folder / f"{name}.wav", make())
        print(f"wrote {len(SFX) + len(STINGS)} effects to {folder}")

    if options.what != "sfx":
        folder = options.out / "music"
        folder.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(max_workers=2) as pool:
            for line in pool.map(render_track, MUSIC, [folder] * len(MUSIC)):
                print(line)


if __name__ == "__main__":
    main()
