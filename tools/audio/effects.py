"""Every Shardbound sound effect, in the heavy style the owner chose: a deep thump, a quick crack, and no ringing metal.

Each function takes k, the number of the take, and returns one mono sound. Often repeated sounds have several takes.
"""
from __future__ import annotations

import numpy as np

from foley import build, layer as L

# Share of energy per band, in dB: below 60, 60-150, 150-350, 350-900, 900-2500, 2500-6000, above 6000 Hz.
SOLID = (-9, -3.5, -7, -13, -11, -11, -17)
GROUND = (-7, -3.5, -7, -13, -12, -13, -19)
DULL = (-9, -3, -6, -11, -14, -17, -24)
AIR = (-18, -9, -7, -7, -6, -8, -12)
CRACK = (-10, -5, -8, -11, -9, -7, -11)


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


def rubble(k, gain, at, count, gap, speed=0.8, fall=1.3):
    """Pieces of stone breaking loose, each later and quieter."""
    r = np.random.default_rng(3 + k)
    return [L(take(["footstep_snow", "footstep_concrete"][i % 2], int(r.integers(0, 5))), gain - fall * i,
              at=at + i * gap + r.uniform(0, 0.03), speed=speed * r.uniform(0.75, 1.25), low=300, hold=0.1) for i in range(count)]


def swell(k, gain, seconds, speed=0.5):
    """Stone and earth played backwards: it grows until something happens."""
    return [L(take("impactSoft_heavy", k), gain, speed=speed * 0.7, high=500, hold=seconds - 0.05, fade=0.05, backwards=True),
            L(take("footstep_snow", k), gain - 5, speed=speed * 0.6, low=300, high=5000, hold=seconds - 0.05, fade=0.05, backwards=True)]


def whoosh(k, gain, speed, at=0.1, hold=0.3):
    """Air moved by a weapon: a cut and a cape, both slowed until they have weight."""
    return [L(["knifeSlice2", "knifeSlice"][k % 2], gain, at=at, peak=True, speed=speed, low=250, high=7000, hold=hold, fade=0.12),
            L(["cloth4", "cloth2", "cloth3"][k % 3], gain - 3, at=at, peak=True, speed=speed, low=90, high=2500, hold=hold, fade=0.12)]


def sword_hit(k):
    return build([*body(k, 0.9), snap(k, -1), grit(k, -8, at=0.018), edge(k, -12, 0.85)], -11, 2.0, target=SOLID)


def lance_hit(k):
    """The sword's smaller sister: a thrust, so less swing and a tighter crack."""
    return build([*body(k + 2, 1.1), snap(k + 2, 0, 1.2), grit(k + 2, -10, at=0.018, speed=1.0, hold=0.05), edge(k + 1, -11, 1.2, hold=0.08)],
                 -11, 1.9, target=(-12, -4, -7, -13, -10, -9.5, -15))


def slam(k):
    r = np.random.default_rng(3 + k)
    speed = 0.7
    layers = [*body(k, speed, 2), L(take("impactMining", k), -1, speed=speed * 0.9, high=260, hold=0.3, fade=0.25),
              snap(k, -1, 0.7), snap(k + 1, -5, 0.5, at=0.012), grit(k, -4, at=0.016, speed=speed * 0.8, low=350, hold=0.14)]
    # Pieces of the floor breaking loose, each later and quieter.
    for i in range(4):
        layers.append(L(take(["footstep_snow", "footstep_concrete"][i % 2], int(r.integers(0, 5))), -8 - 1.3 * i,
                        at=0.06 + i * 0.05 + r.uniform(0, 0.03), speed=r.uniform(0.6, 1.0), low=300, hold=0.1))
    return build(layers, -9, 2.4, target=GROUND)


def small_slam(k):
    return build([*body(k + 1, 1.0), snap(k + 1, -3, 1.0), grit(k + 1, -5, at=0.016, speed=0.9), *rubble(k, -12, 0.05, 2, 0.04, 1.1)],
                 -11, 1.8, target=SOLID)


def hero_hurt(k):
    """A blow taken on leather and cloth: duller than any hit you deal."""
    return build([*body(k + 3, 0.8, 2), L("dropLeather", -3, at=0.024, peak=True, speed=0.9, hold=0.16),
                  L(take("impactSoft_medium", k), -4, at=0.02, peak=True, speed=0.8, hold=0.12), snap(k + 3, -8, 0.7)], -11, 2.2, target=DULL)


def guard(k):
    """Bracing behind a shield: leather pulled tight, then something solid set down."""
    return build([L("beltHandle1", -6, speed=1.0, low=250, hold=0.12), L("dropLeather", -4, at=0.1, peak=True, speed=0.8, hold=0.15),
                  L(take("impactPlate_heavy", k), -5, at=0.12, speed=0.7, high=900, hold=0.05), L(take("impactPunch_heavy", k), 0, at=0.13, peak=True, speed=0.75, hold=0.16)],
                 -11, 1.8, target=DULL)


def block(k):
    """A blow stopped by the shield."""
    return build([*body(k + 1, 0.95), snap(k + 1, -2, 0.6), L(take("impactPlate_heavy", k), -8, at=0.01, speed=0.8, low=150, high=2200, hold=0.05, fade=0.04)],
                 -11, 2.2, target=(-9, -4, -6, -10, -12, -14, -21))


def lance_cast(k):
    return build([*whoosh(k, 0, 0.95, at=0.07, hold=0.2), snap(k, -12, 1.3), L(take("impactPunch_medium", k), -5, speed=0.8, high=400, hold=0.1)],
                 -12, 1.5, target=AIR)


def cleave_cast(k):
    return build([*whoosh(k, 0, 0.62, at=0.06, hold=0.28), *whoosh(k + 1, -6, 0.45, at=0.1, hold=0.34)], -12, 1.6, target=(-14, -6, -6, -7, -7, -10, -15))


def rush(k):
    """A push off the ground, then air."""
    return build([L(take("footstep_concrete", k), -2, speed=0.7, hold=0.08), L(take("impactPunch_heavy", k), -2, speed=0.8, high=400, hold=0.12),
                  *whoosh(k, 0, 0.75, at=0.11, hold=0.28)], -12, 1.6, target=(-13, -6, -6, -8, -7, -9, -13))


def dodge(k):
    return build([L(["cloth4", "cloth2", "cloth3"][k % 3], 0, at=0.05, peak=True, speed=1.0, low=120, hold=0.16),
                  L("handleSmallLeather", -10, speed=1.0, low=200, hold=0.18), L(take("footstep_concrete", k), -4, at=0.17, speed=0.8, hold=0.08)],
                 -12, 1.3, target=(-16, -8, -7, -8, -7, -9, -13))


def mark_cast(k):
    """The ground stirring under a marked circle, for as long as Shatterfield takes to burst."""
    return build(swell(k, 0, 0.34, 0.7), -12, 1.6, target=(-10, -4, -6, -9, -11, -14, -20))


def big_mark(k):
    """The same for the ultimates, slower and deeper."""
    return build(swell(k + 1, 0, 0.5, 0.5), -11, 1.8, target=(-8, -4, -6, -10, -12, -15, -21))


def blast(k):
    return build([*body(k + 1, 0.8, 1), snap(k + 1, 0, 0.9), L(take("impactGlass_heavy", k), -9, at=0.015, speed=0.8, low=900, hold=0.12),
                  grit(k + 1, -5, at=0.02, speed=0.7), *rubble(k, -10, 0.06, 4, 0.04, 1.1)], -10, 2.2, target=CRACK)


def big_blast(k):
    return build([*body(k, 0.55, 3), *body(k + 1, 0.8), L(take("impactMining", k), 0, speed=0.5, high=240, hold=0.5, fade=0.3),
                  snap(k, 0, 0.7), snap(k + 1, -4, 0.45, at=0.014), grit(k, -3, at=0.016, speed=0.45, low=300, hold=0.2),
                  *rubble(k + 5, -7, 0.08, 9, 0.055, 0.75, 1.0)], -8.5, 2.6, echo=0.04, target=GROUND)


def resonance(k):
    """Something brittle giving way all at once."""
    return build([*body(k, 0.7, 1), snap(k, 0, 1.0), snap(k + 1, -3, 0.7, at=0.03), L(take("impactGlass_heavy", k), -3, at=0.02, speed=0.7, low=700, hold=0.2),
                  L(take("impactGlass_medium", k), -8, at=0.07, speed=0.9, low=1200, hold=0.18), *rubble(k, -9, 0.08, 5, 0.045, 1.2)],
                 -9.5, 2.0, echo=0.03, target=CRACK)


def circle_warning(k):
    """Three quick rising knocks on something deep: get out."""
    knocks = []
    for i, speed in enumerate((0.75, 0.95, 1.25)):
        knocks += [L(take("impactPunch_medium", 1), -4 + 2 * i, at=0.02 + 0.13 * i, peak=True, speed=speed, hold=0.09, fade=0.06),
                   L(take("impactPlank_medium", 1), -7 + 2 * i, at=0.02 + 0.13 * i, peak=True, speed=speed, low=350, hold=0.05, fade=0.05)]
    return build(knocks, -11, 1.8, target=(-13, -6, -6, -7, -7, -10, -16))


def small_warning(k):
    """Two light knocks, so that a pack does not drown out the guardian's warning."""
    return build([L(take("impactPlank_medium", 3), -3 + 3 * i, at=0.02 + 0.11 * i, peak=True, speed=speed, low=250, hold=0.05, fade=0.05)
                  for i, speed in enumerate((1.1, 1.45))] + [L(take("impactPunch_medium", 3), -4, at=0.13, peak=True, speed=1.4, hold=0.07)],
                 -12, 1.5, target=(-16, -9, -6, -6, -6, -9, -15))


def ring_warning(k):
    """Two falling strokes of a real bell: come in to the safe place."""
    return build([L(take("impactBell_heavy", 0), 0, speed=1.12, low=120, hold=0.5, fade=0.3),
                  L(take("impactBell_heavy", 0), 1, at=0.22, speed=0.75, low=90, hold=0.6, fade=0.4),
                  snap(0, -7, 0.9), snap(1, -7, 0.7, at=0.22), L(take("impactPunch_medium", 0), -6, at=0.22, speed=0.8, hold=0.1)], -11, 1.3, echo=0.03, tonal=True)


def enemy_down(k):
    """A guardian coming apart and hitting the floor."""
    return build([*body(k, 0.7, 1), snap(k, -2, 0.7), *rubble(7, -5, 0.05, 11, 0.06, 0.7, 0.4),
                  L(take("impactSoft_heavy", 2), 1, at=0.42, speed=0.5, high=400, hold=0.3, fade=0.25), L(take("impactPunch_heavy", 2), 0, at=0.42, speed=0.6, hold=0.2),
                  grit(3, -4, at=0.44, speed=0.5, low=300, hold=0.2), *rubble(9, -10, 0.55, 5, 0.07, 0.9)], -10, 2.2, echo=0.03, target=GROUND)


def small_down(k):
    return build([*body(k + 2, 1.0), snap(k + 2, -3), *rubble(k + 11, -5, 0.04, 5, 0.045, 1.1, 1.0)], -11, 1.8, target=SOLID)


def boss_phase(k):
    """The Warden rises: earth swelling, a blow, and its bell far below."""
    return build([*swell(1, 0, 0.5, 0.4), L(take("impactPunch_heavy", 1), 2, at=0.5, speed=0.5, hold=0.3, fade=0.3),
                  L(take("impactMining", 1), 1, at=0.5, speed=0.45, high=240, hold=0.5, fade=0.3), grit(2, -3, at=0.5, speed=0.45, low=300, hold=0.25),
                  *rubble(13, -9, 0.56, 7, 0.07, 0.7, 1.0), L(take("impactBell_heavy", 1), -5, at=0.5, speed=0.45, hold=1.2, fade=0.5)],
                 -9.5, 2.0, echo=0.05, tonal=True, target=(-7, -4, -5, -8, -11, -15, -22))


def swap(k):
    return build([L("handleSmallLeather", -2, speed=1.2, low=150, hold=0.1), L(take("impactSoft_medium", 1), 0, at=0.06, speed=1.1, hold=0.07)],
                 -14, 1.2, target=(-15, -7, -5, -7, -9, -11, -16))


def gate(k):
    """The road giving way to somewhere else."""
    return build([*swell(2, 0, 0.25, 0.6), *whoosh(1, -2, 0.4, at=0.24, hold=0.5), L(take("impactSoft_heavy", 3), 1, at=0.27, speed=0.6, high=600, hold=0.3, fade=0.3)],
                 -12, 1.5, echo=0.05, target=(-10, -5, -6, -8, -10, -13, -18))


def boom(k=0):
    """The low blow under the musical phrases."""
    return build([*body(k, 0.6, 2), L(take("impactMining", k), 0, speed=0.6, high=240, hold=0.4, fade=0.3)], -14, 1.5, target=GROUND)


TAKES = {lance_hit: 3, sword_hit: 3, hero_hurt: 3, lance_cast: 3, cleave_cast: 3, rush: 3, dodge: 3, slam: 3, small_slam: 3, small_down: 3, blast: 3, block: 3}
EFFECTS = (lance_hit, sword_hit, hero_hurt, guard, block, lance_cast, cleave_cast, mark_cast, big_mark, rush, dodge, blast, big_blast, resonance, circle_warning,
           small_warning, ring_warning, slam, small_slam, enemy_down, small_down, boss_phase, swap, gate)
