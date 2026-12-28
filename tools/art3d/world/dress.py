"""Signs of life added to the town pieces: plants in pots, climbing ivy, cut corner stones, bunting and belongings.
Each entry adds to the piece's own mesh, so nothing new has to be placed in Unreal.
"""
import math
import numpy as np
import arena
from kit import rng, rot


def pot(M, P, x, y, s=1.0, z=0.0, bloom=True):
    P.tube("clay", (x, y, z), (x, y, z + .32 * s), .13 * s, .2 * s); P.tube("clay", (x, y, z + .32 * s), (x, y, z + .37 * s), .22 * s)
    iv = arena.Ivy(); iv.heap((x, y, z + .4 * s), .24 * s, int(130 * s), .085 * s, .9); iv.build("potleaves", M["ivy"])
    if bloom:
        for _ in range(int(14 * s)):
            a, r = rng.uniform(0, 6.3), .2 * s * math.sqrt(rng.random())
            P.ball("petal" if rng.random() < .6 else "straw", (x + r * math.cos(a), y + r * math.sin(a), z + (.56 + rng.uniform(-.05, .05)) * s), (.05, .05, .04), 5)


def sack(P, x, y, s=1.0, z=0.0):
    P.ball("cream", (x, y, z + .27 * s), (.46 * s, .42 * s, .56 * s), 10, .05); P.ball("cream", (x, y, z + .59 * s), (.19 * s, .19 * s, .15 * s), 8, .2)
    P.tube("straw", (x, y, z + .51 * s), (x, y, z + .55 * s), .085 * s)


def flag(P, m, x, y, z, w=.26, h=.34):
    v = np.array([[x - w / 2, y, z], [x + w / 2, y, z], [x, y, z - h], [x - w / 2, y + .012, z], [x + w / 2, y + .012, z], [x, y + .012, z - h]])
    P.s(m).add(v, [[0, 2, 1], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]])


def bunting(P, a, b, sag=.45, n=16):
    a, b = np.array(a, float), np.array(b, float)
    at = lambda t: a + (b - a) * t - [0, 0, sag * math.sin(math.pi * t)]
    for i in range(n):
        P.tube("straw", at(i / n), at((i + 1) / n), .012, k=5)
        x, y, z = at((i + .5) / n)
        flag(P, ("teal", "cream", "red")[i % 3], x, y, z - .01)


def shell(M, P, S):
    # Cut stones up the four corners, long and short in turn.
    for x, y in ((-4, -5), (4, -5), (-4, 5), (4, 5)):
        z, k = .02, 0
        while z < 3.35:
            L = .46 if k % 2 else .28
            P.box("trim", (x - math.copysign(L / 2 - .06, x), y + math.copysign(.02, y), z + .15), (L, .14, .28))
            P.box("trim", (x + math.copysign(.02, x), y - math.copysign((.74 - L) / 2 - .06, y), z + .15), (.14, .74 - L, .28))
            z += .3; k += 1
    for x, s in ((-1.3, 1.0), (1.3, .85), (-3.6, .7)): pot(M, P, x, -5.42, s)
    # A bench under the right-hand window, with a basket left on it.
    P.box("plank", (2.4, -5.45, .46), (1.3, .36, .07))
    for dx in (-.52, .52): P.box("timber", (2.4 + dx, -5.45, .22), (.1, .3, .44))
    P.tube("straw", (2.75, -5.45, .5), (2.75, -5.45, .66), .13, .17, 14)
    for i in range(6): P.ball("apple" if i % 2 else "green", (2.75 + rng.uniform(-.08, .08), -5.45 + rng.uniform(-.08, .08), .69), (.1, .1, .09), 7)
    S.col.append(np.array([[2.4 + x * .65, -5.45 + y * .18, .25 + z * .25] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]))
    # Ivy up the left corner and along the eaves.
    iv = arena.Ivy()
    for _ in range(26):
        z = rng.uniform(.3, 4.6); x = -3.95 + rng.uniform(-.12, .25) * (1.3 - z / 5)
        iv.heap((x, -5.14, z), .3 - z * .025, 46, .1, .9)
    iv.hang((-3.9, -5.15), (-2.4, -5.15), 4.75, (0, -1, 0), 1.0, 12, .09)
    iv.hang((-4.15, -4.9), (-4.15, -3.6), 3.3, (-1, 0, 0), 2.2, 14, .1)
    iv.build("houseivy", M["ivy"])
    bunting(P, (-3.9, -5.32, 3.42), (3.9, -5.32, 3.42), .24, 22)


def paving(M, P):
    iv = arena.Ivy()
    for _ in range(4):  # moss and weeds lying flat in the joints, low enough to stay under the house floor
        c = rng.uniform(-1.9, 1.9, 2)
        for _ in range(int(rng.integers(6, 18))):
            d = rng.normal(0, .12, 2); a = rng.uniform(0, 6.3); r = rng.uniform(.025, .055)
            p = np.r_[c + d, .006]
            P.s("ivy").add([p + [r * math.cos(a), r * math.sin(a), 0], p + [-r * .5 * math.sin(a), r * .5 * math.cos(a), .001],
                            p - [r * math.cos(a), r * math.sin(a), 0], p + [r * .5 * math.sin(a), -r * .5 * math.cos(a), .001]], [[0, 1, 2, 3]])


def gate(M, P):
    bunting(P, (-2.3, -.78, 4.5), (2.3, -.78, 4.5), .5, 18)
    pot(M, P, -2.55, -.85, 1.1); pot(M, P, 2.6, -.8, .9)
    sack(P, 3.5, -.75); sack(P, 3.95, -.65, .8)


def stall(M, P):
    sack(P, -1.55, -.35); sack(P, -1.62, .2, .8); pot(M, P, 1.6, -.55, .9)
    P.tube("straw", (1.55, .1, 0), (1.55, .1, .3), .2, .27, 16)
    for i in range(14): P.ball("apple" if i % 3 else "green", (1.55 + rng.uniform(-.15, .15), .1 + rng.uniform(-.15, .15), .32 + rng.uniform(0, .05)), (.11, .11, .1), 7)


def tree(M, P):
    for _ in range(26):
        a, r = rng.uniform(0, 6.3), rng.uniform(.4, 1.3); x, y = r * math.cos(a), r * math.sin(a)
        P.tube("straw", (x, y, 0), (x, y, .12), .008, k=4); P.ball("petal" if rng.random() < .5 else "straw", (x, y, .13), (.07, .07, .045), 5)
    iv = arena.Ivy()
    for i in range(12):
        a = i * .52; iv.heap((.6 * math.cos(a), .6 * math.sin(a), .02), .2, 40, .08, .5)
    iv.build("rootweeds", M["blade"])


def lamp(M, P):
    pot(M, P, -.3, 0, .7)


PIECES = {"Gate": gate, "Stall": stall, "Tree": tree, "Lamp": lamp, "Paving_4m": paving}
