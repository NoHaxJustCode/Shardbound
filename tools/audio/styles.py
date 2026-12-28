"""Candidate sword hits and guardian slams, for the owner to choose between."""
import sys
from pathlib import Path

import numpy as np

import make_audio
from foley import build, layer as L
from synth import RATE


def take(base, k):
    return f"{base}_{k % 5:03d}"


def body(k, speed, low=0.0):
    """The weight of a hit: a fist into a heavy bag and a padded thud, starting together."""
    return [L(take("impactPunch_heavy", k), 0, at=0.022, peak=True, speed=speed, hold=0.13, fade=0.1),
            L(take("impactSoft_heavy", k), -2 + low, speed=speed * 0.95, high=400, hold=0.12, fade=0.1)]


def grit(k, gain, at=0.0, speed=0.8, low=700, hold=0.09):
    """Crushed grains: a boot in packed snow, slowed until it reads as breaking stone."""
    return L(take("footstep_snow", k), gain, at=at, speed=speed, low=low, hold=hold, fade=0.09)


def edge(k, gain, speed, at=0.02, hold=0.16):
    """The blade itself, as a cut through air and cloth, never as ringing metal."""
    return L(["knifeSlice", "knifeSlice2"][k % 2], gain, at=at, peak=True, speed=speed, low=1500, high=9000, hold=hold)


def snap(k, gain, speed=1.0, at=0.0, hold=0.012):
    """The first instant of contact: only the bright front of a hard, dry knock, gone before it can ring."""
    return L(take("impactPlank_medium", k), gain, at=at + 0.022, peak=True, speed=speed, low=1800, hold=0.02 + hold, fade=0.02)


# Share of energy per band: below 60, 60-150, 150-350, 350-900, 900-2500, 2500-6000, above 6000 Hz.
SOLID = (-9, -3.5, -7, -13, -11, -11, -17)
CRUNCHY = (-9, -4.5, -8, -12, -8.5, -8.5, -14)
CUTTING = (-14, -5, -8, -14, -9.5, -6.5, -11)


def sword(style, k):
    if style == 1:
        return build([*body(k, 0.9), snap(k, -1), grit(k, -8, at=0.018), edge(k, -12, 0.85)], -11, 2.0, target=SOLID)
    if style == 2:
        return build([*body(k, 0.85, 1), snap(k, -3, 0.8), grit(k, -3, at=0.016, speed=0.65), grit(k + 1, -7, at=0.05, speed=0.9),
                      edge(k, -14, 0.7)], -11, 2.0, target=CRUNCHY)
    return build([*body(k, 1.15, -2), snap(k, -1, 1.3), grit(k, -12, at=0.018, speed=1.1, hold=0.04), edge(k, -4, 0.95, hold=0.12),
                  edge(k + 1, -10, 0.6, at=0.04)], -11.5, 1.8, target=CUTTING)


def slam(style, k):
    r = np.random.default_rng(3 + k)
    speed, stones, gap, loud, drive, target = {
        1: (0.7, 4, 0.05, -9, 2.4, (-7, -3.5, -7, -13, -12, -13, -19)),
        2: (0.6, 10, 0.05, -9, 2.2, (-8, -4.5, -8, -11, -8.5, -10, -16)),
        3: (0.85, 2, 0.04, -9, 2.6, (-9, -4, -7, -12, -9, -8.5, -14))}[style]
    layers = [*body(k, speed, 2), L(take("impactMining", k), -1, speed=speed * 0.9, high=260, hold=0.3, fade=0.25),
              snap(k, -1, 0.7), snap(k + 1, -5, 0.5, at=0.012), grit(k, -4, at=0.016, speed=speed * 0.8, low=350, hold=0.14)]
    # Pieces of the floor breaking loose, each later and quieter.
    for i in range(stones):
        layers.append(L(take(["footstep_snow", "footstep_concrete"][i % 2], int(r.integers(0, 5))), -8 - 1.3 * i,
                        at=0.06 + i * gap + r.uniform(0, 0.03), speed=r.uniform(0.6, 1.0), low=300, hold=0.1))
    return build(layers, loud, drive, target=target)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for style in (1, 2, 3):
        (out / str(style)).mkdir(parents=True, exist_ok=True)
        for name, make in (("sword_hit", sword), ("slam", slam)):
            for k in range(3):
                make_audio.write_wav(out / str(style) / f"{name}_{k}.wav", make(style, k))
