"""The open land's own meshes, made from simple solids in plain Python: trees and bushes as soft leaf clumps, the
town's dressing, the bridge and the tower. wild_land.py writes them out as FBX files and imports them.

Units are centimetres, Z is up. Colours are given as the sRGB hex the painted surface should show."""
import math
import os
import random


def colour(text):
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(c, f):
    return tuple(min(1.0, v * f) for v in c)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, f):
    return (a[0] * f, a[1] * f, a[2] * f)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    length = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) or 1.0
    return mul(a, 1.0 / length)


def turn(p, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


class Shape:
    def __init__(self):
        self.tris = []  # [(position, normal, colour)] * 3, anticlockwise seen from outside

    def tri(self, a, b, c, col, normals=None):
        """col: one colour, or one for each corner."""
        flat = unit(cross(sub(b, a), sub(c, a)))
        normals = normals or (flat, flat, flat)
        cols = col if isinstance(col[0], tuple) else (col, col, col)
        self.tris.append(((a, normals[0], cols[0]), (b, normals[1], cols[1]), (c, normals[2], cols[2])))

    def quad(self, a, b, c, d, col, normals=None):
        self.tri(a, b, c, col, None if normals is None else (normals[0], normals[1], normals[2]))
        self.tri(a, c, d, col, None if normals is None else (normals[0], normals[2], normals[3]))

    def box(self, at, size, col, yaw=0.0, roll=0.0):
        """A box of the given size round `at`, leaning by roll about its own X and then turned by yaw."""
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))

        def p(x, y, z):
            return add(at, turn((x, y * c - z * s, y * s + z * c), yaw))

        v = [p(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)):
            self.quad(*(v[i] for i in f), col)

    def tube(self, base, top, r0, r1, col, sides=8, cap=True):
        """A tapered round bar from base to top."""
        axis = unit(sub(top, base))
        side = unit(cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0)))
        other = cross(axis, side)
        ring = [add(mul(side, math.cos(2 * math.pi * i / sides)), mul(other, math.sin(2 * math.pi * i / sides))) for i in range(sides)]
        for i in range(sides):
            a, b = ring[i], ring[(i + 1) % sides]
            self.quad(add(base, mul(a, r0)), add(base, mul(b, r0)), add(top, mul(b, r1)), add(top, mul(a, r1)), col, (a, b, b, a))
            if cap and r1 > 0:
                self.tri(top, add(top, mul(a, r1)), add(top, mul(b, r1)), col)

    def clump(self, at, radii, col, rng, lumps=0.22, tips=0, within=None, detail=1):
        """A soft leaf mass: a lumpy ball lit as one rounded thing, with little leaves breaking its edge.
        within: the middle of the whole crown, so that neighbouring clumps shade together."""
        verts, faces = ball(detail)
        points, normals = [], []
        for v in verts:
            k = 1.0 + rng.uniform(-lumps, lumps)
            p = add(at, (v[0] * radii[0] * k, v[1] * radii[1] * k, v[2] * radii[2] * k))
            points.append(p)
            own = unit((v[0] / radii[0], v[1] / radii[1], v[2] / radii[2]))
            normals.append(unit(add(mul(own, 0.65), mul(unit(sub(p, within or at)), 0.35))))
        for a, b, c in faces:
            self.tri(points[a], points[b], points[c], tuple(shade(col, 1.0 + 0.16 * verts[i][2]) for i in (a, b, c)),
                     (normals[a], normals[b], normals[c]))
        for _ in range(tips):
            out = unit((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.25, 0.8)))
            root = add(at, (out[0] * radii[0] * 0.96, out[1] * radii[1] * 0.96, out[2] * radii[2] * 0.96))
            across = unit(cross(out, (rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))))
            size = min(radii) * rng.uniform(0.18, 0.34)
            tip = add(root, mul(unit(add(out, (0, 0, -0.35))), size * 1.5))
            normal = unit(add(out, (0, 0, 0.2)))
            self.tri(add(root, mul(across, size * 0.6)), tip, add(root, mul(across, -size * 0.6)),
                     shade(col, 1.04 + 0.14 * out[2]), (normal, normal, normal))


def ball(detail):
    """An icosahedron, its faces split in four `detail` times, on the unit sphere."""
    t = (1 + 5 ** 0.5) / 2
    verts = [unit(v) for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                               (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(detail):
        middles, split = {}, []

        def middle(a, b):
            key = (min(a, b), max(a, b))
            if key not in middles:
                middles[key] = len(verts)
                verts.append(unit(add(verts[a], verts[b])))
            return middles[key]

        for a, b, c in faces:
            ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
            split += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = split
    return verts, faces


BARK, WOOD, PALE, DARK = colour("8d6446"), colour("9a6b42"), colour("c29a66"), colour("4a3426")
STONE, STONE2, IRON = colour("b9b1a0"), colour("9d978c"), colour("4c5058")
CREAM, RED, TEAL, GREEN, BLUE = colour("efe3c4"), colour("c2533f"), colour("3f8a8c"), colour("5d8a46"), colour("4f79b0")
LEAF = [colour(h) for h in ("8cbf48", "7aae44", "9fc94c")]
BLOOMS = [colour(h) for h in ("f2d24e", "f4f0e4", "e98aa5", "a98be0", "e8664e")]


def tree(seed, leaf, height=620.0):
    r = random.Random(seed)
    s = Shape()
    fork = (r.uniform(-20, 20), r.uniform(-20, 20), height * 0.42)
    s.tube((0, 0, -10), fork, 30, 19, BARK, 7, False)
    crown = (fork[0], fork[1], height * 0.70)
    s.tube(fork, crown, 19, 9, BARK, 6, False)
    for i in range(3):
        a = 2 * math.pi * (i / 3 + r.random() * 0.2)
        end = (math.cos(a) * 140, math.sin(a) * 140, height * r.uniform(0.55, 0.68))
        s.tube(fork, end, 12, 5, BARK, 5, False)
        s.clump(end, (115, 115, 90), shade(leaf, r.uniform(0.92, 1.02)), r, tips=60, within=crown)
    for i in range(4):
        a = 2 * math.pi * (i / 4) + r.random()
        at = (math.cos(a) * 85 + fork[0], math.sin(a) * 85 + fork[1], height * r.uniform(0.68, 0.80))
        s.clump(at, (130, 130, 100), shade(leaf, r.uniform(0.97, 1.08)), r, tips=60, within=crown)
    s.clump((fork[0], fork[1], height * 0.88), (135, 135, 105), shade(leaf, 1.1), r, tips=70, within=crown)
    return s


def pine(seed, leaf, height=780.0):
    r = random.Random(seed)
    s = Shape()
    s.tube((0, 0, -10), (0, 0, height * 0.35), 24, 15, BARK, 6, False)
    tiers, sides = 6, 14
    for t in range(tiers):
        base = height * (0.18 + 0.12 * t)
        wide = height * (0.25 - 0.032 * t)
        peak = (0, 0, base + height * 0.22)
        hem = []
        for i in range(sides):
            a = 2 * math.pi * (i + 0.5 * (t % 2)) / sides
            k = wide * (1.0 if i % 2 == 0 else 0.66) * r.uniform(0.9, 1.1)
            hem.append((math.cos(a) * k, math.sin(a) * k, base - (16 if i % 2 == 0 else -6)))
        col = shade(leaf, 0.9 + 0.05 * t)
        for i in range(sides):
            p, q = hem[i], hem[(i + 1) % sides]
            np_, nq = unit((p[0], p[1], wide * 0.8)), unit((q[0], q[1], wide * 0.8))
            s.tri(p, q, peak, shade(col, r.uniform(0.95, 1.05)), (np_, nq, (0, 0, 1)))
            s.tri(q, p, (0, 0, base + 30), shade(col, 0.75))
    return s


def bush(seed, leaf, blooms=None):
    r = random.Random(seed)
    s = Shape()
    crown = (0, 0, 20)
    for i in range(5):
        a = 2 * math.pi * i / 5 + r.random()
        out = 0 if i == 0 else 48
        s.clump((math.cos(a) * out, math.sin(a) * out, 48 if i == 0 else 30), (52, 52, 44), shade(leaf, r.uniform(0.92, 1.1)), r,
                lumps=0.14, tips=44, within=crown, detail=2)
    if blooms:
        for _ in range(26):
            a, out = r.uniform(0, 6.28), r.uniform(0, 80)
            flower(s, (math.cos(a) * out, math.sin(a) * out, 95 - out * 0.5), blooms, 7)
    return s


def flower(s, at, col, size):
    up = add(at, (0, 0, size * 0.5))
    ring = [add(at, (math.cos(i * 1.2566) * size, math.sin(i * 1.2566) * size, 0)) for i in range(5)]
    for i in range(5):
        s.tri(ring[i], ring[(i + 1) % 5], up, col, ((0, 0, 1),) * 3)


def meadow_flower(seed, petal):
    r = random.Random(seed)
    s = Shape()
    for _ in range(9):
        x, y, h = r.uniform(-45, 45), r.uniform(-45, 45), r.uniform(18, 40)
        s.tri((x - 1.2, y, 0), (x + 1.2, y, 0), (x, y, h), LEAF[1], ((0, 0, 1),) * 3)
        size = r.uniform(4.5, 7.0)
        for i in range(6):
            a, b = i * math.pi / 3, (i + 0.5) * math.pi / 3
            tip = (x + math.cos(b) * size, y + math.sin(b) * size, h + 1.5)
            s.tri((x, y, h), (x + math.cos(a) * size * 0.5, y + math.sin(a) * size * 0.5, h + 1), tip, petal, ((0, 0, 1),) * 3)
            a2 = (i + 1) * math.pi / 3
            s.tri((x, y, h), tip, (x + math.cos(a2) * size * 0.5, y + math.sin(a2) * size * 0.5, h + 1), petal, ((0, 0, 1),) * 3)
        s.tri((x - 1.8, y - 1, h + 2), (x + 1.8, y - 1, h + 2), (x, y + 2, h + 2), colour("e8a93c"), ((0, 0, 1),) * 3)
    for _ in range(14):
        x, y = r.uniform(-48, 48), r.uniform(-48, 48)
        lean = (r.uniform(-10, 10), r.uniform(-10, 10))
        s.tri((x - 3, y, 0), (x + 3, y, 0), (x + lean[0], y + lean[1], r.uniform(14, 28)), LEAF[0], ((0, 0, 1),) * 3)
    return s


def far_tree(seed, leaf):
    r = random.Random(seed)
    s = Shape()
    s.tube((0, 0, -20), (0, 0, 220), 28, 16, BARK, 5, False)
    for at, size in (((0, 0, 360), 210), ((110, 30, 270), 140), ((-90, -60, 300), 150)):
        s.clump(at, (size, size, size * 0.85), shade(leaf, r.uniform(0.9, 1.08)), r, 0.3, within=(0, 0, 300), detail=0 if size < 200 else 1)
    return s


def far_pine(leaf):
    s = Shape()
    for base, wide, tall in ((90, 190, 330), (270, 140, 300), (440, 95, 280)):
        ring = [(math.cos(i * 0.8976) * wide, math.sin(i * 0.8976) * wide, base) for i in range(7)]
        for i in range(7):
            a, b = ring[i], ring[(i + 1) % 7]
            s.tri(a, b, (0, 0, base + tall), leaf, (unit((a[0], a[1], wide)), unit((b[0], b[1], wide)), (0, 0, 1)))
    return s


def ivy(s, r, x, y, along, out, height, wide, count):
    """Leaves flat against a wall from (x, y) up; along and out are the wall's directions."""
    for _ in range(count):
        z = height * r.random() ** 1.4
        side = r.gauss(0, wide * (1.0 - 0.6 * z / height))
        root = add((x, y, z + 4), add(mul(along, side), mul(out, r.uniform(3, 14))))
        size = r.uniform(9, 16)
        lean = r.uniform(-1.0, 1.0)
        down = (along[0] * lean, along[1] * lean, -1.0)
        across = unit(cross(down, out))
        normal = unit(add(out, (0, 0, 0.5)))
        col = shade(LEAF[r.randrange(3)], r.uniform(0.78, 1.08))
        a, b, c = add(root, mul(across, size * 0.6)), add(root, mul(unit(down), size)), add(root, mul(across, -size * 0.6))
        top = add(root, (0, 0, size * 0.5))
        for tri in ((a, b, c), (c, top, a)):
            s.tri(*tri, col, (normal,) * 3)
            s.tri(tri[0], tri[2], tri[1], col, (normal,) * 3)


def well():
    s = Shape()
    r = random.Random(3)
    for row, z in enumerate((14, 42, 70)):
        for i in range(12):
            a = 30 * i + 15 * (row % 2)
            s.box(turn((92, 0, z), a), (34, 50, 26), shade(STONE, r.uniform(0.85, 1.08)), a)
    s.tube((0, 0, 0), (0, 0, 46), 78, 78, colour("35606e"), 12)
    for y in (-92, 92):
        s.box((0, y, 140), (18, 18, 180), WOOD)
    s.box((0, 0, 200), (10, 190, 10), DARK)
    s.box((0, 8, 150), (4, 4, 92), PALE)
    s.tube((0, 8, 92), (0, 8, 122), 17, 21, WOOD, 8)
    roof(s, 250, 190, 232, 78, RED)
    return s


def roof(s, length, width, z, rise, col):
    """Two slopes of overlapping boards along Y."""
    for side in (-1, 1):
        for i in range(4):
            x0, x1 = side * (width / 2) * (1 - i / 4), side * (width / 2) * (1 - (i + 1) / 4)
            z0, z1 = z + rise * i / 4, z + rise * (i + 1) / 4 + 4
            a, b, c, d = (x0, -length / 2, z0), (x0, length / 2, z0), (x1, length / 2, z1), (x1, -length / 2, z1)
            s.quad(a, b, c, d, shade(col, 0.88 + 0.07 * i))
            s.quad(d, c, b, a, shade(col, 0.6))


def fountain():
    s = Shape()
    r = random.Random(5)
    for i in range(16):
        a = 22.5 * i
        s.box(turn((195, 0, 26), a), (42, 80, 52), shade(STONE, r.uniform(0.9, 1.06)), a)
        s.box(turn((197, 0, 58), a), (54, 84, 12), shade(STONE2, r.uniform(0.95, 1.1)), a)
    s.tube((0, 0, 0), (0, 0, 38), 180, 180, colour("5fb4c4"), 24)
    s.tube((0, 0, 20), (0, 0, 130), 34, 24, STONE2, 10)
    s.tube((0, 0, 130), (0, 0, 156), 40, 82, STONE, 16, False)
    s.tube((0, 0, 148), (0, 0, 154), 74, 74, colour("7fc9d4"), 16)
    s.tube((0, 0, 150), (0, 0, 220), 18, 12, STONE2, 8)
    s.clump((0, 0, 236), (22, 22, 28), STONE, r, 0.0)
    for i in range(8):
        a = 45 * i
        s.tube(turn((76, 0, 150), a), turn((98, 0, 40), a), 2, 3, colour("e4f7fa"), 4, False)
    return s


def stall(awning, stripe, seed):
    s = Shape()
    r = random.Random(seed)
    for x in (-140, 140):
        for y, h in ((-70, 250), (70, 215)):
            s.box((x, y, h / 2), (14, 14, h), WOOD)
    for i in range(8):
        x = -140 + 40 * i
        col = awning if i % 2 == 0 else stripe
        a, b = (x - 2, -95, 258), (x + 42, -95, 258)
        c, d = (x + 42, 100, 208), (x - 2, 100, 208)
        s.quad(a, b, c, d, col)
        s.quad(d, c, b, a, shade(col, 0.7))
        s.tri(d, (x + 20, 102, 176), c, col)
    s.box((0, 30, 82), (290, 90, 16), PALE)
    s.box((0, 72, 40), (280, 8, 72), WOOD)
    goods = [colour(h) for h in ("c2452f", "e2a23a", "6f9a3c", "8b5a9e", "d8c08a")]
    for k, x in enumerate((-100, -34, 34, 100)):
        s.box((x, 30, 100), (58, 66, 22), DARK)
        col = goods[(k + seed) % len(goods)]
        for _ in range(14):
            s.clump((x + r.uniform(-20, 20), 30 + r.uniform(-24, 24), 114 + r.uniform(0, 8)), (10, 10, 10), col, r, 0.1, detail=0)
    return s


def cart():
    s = Shape()
    r = random.Random(7)
    s.box((0, 0, 68), (190, 110, 12), WOOD)
    for y in (-56, 56):
        for z in (88, 108):
            s.box((0, y, z), (190, 8, 14), PALE)
        for x in (-90, 0, 90):
            s.box((x, y, 94), (10, 10, 50), DARK)
    for y in (-70, 70):
        for i in range(12):
            a, b = i * math.pi / 6, (i + 1) * math.pi / 6
            p, q = (math.cos(a) * 55 - 20, y, math.sin(a) * 55 + 58), (math.cos(b) * 55 - 20, y, math.sin(b) * 55 + 58)
            s.tube(p, q, 7, 7, DARK, 5, False)
            if i % 2 == 0:
                s.tube((-20, y, 58), p, 4, 4, PALE, 4, False)
        s.tube((-20, y - 8, 58), (-20, y + 8, 58), 13, 13, IRON, 8)
    for y in (-40, 40):
        s.tube((90, y, 66), (220, y, 30), 6, 5, WOOD, 6)
    for _ in range(9):
        s.clump((r.uniform(-60, 60), r.uniform(-25, 25), 98), (42, 36, 30), colour("d9b85a"), r, 0.3, tips=6, detail=0)
    return s


def fence():
    s = Shape()
    for x in (-95, 0, 95):
        s.box((x, 0, 50), (13, 13, 100), WOOD)
        s.tube((x, 0, 100), (x, 0, 112), 9, 0, WOOD, 4)
    for z in (45, 80):
        s.box((0, 0, z), (200, 7, 12), PALE)
    return s


def flower_bed(seed):
    s = Shape()
    r = random.Random(seed)
    for y in (-32, 32):
        s.box((0, y, 20), (200, 9, 40), WOOD)
    for x in (-100, 100):
        s.box((x, 0, 22), (11, 74, 46), DARK)
    s.box((0, 0, 18), (196, 58, 30), colour("5a4030"))
    for i in range(14):
        s.clump((-90 + i * 13.8, r.uniform(-12, 12), 40), (19, 19, 15), shade(LEAF[i % 3], r.uniform(0.9, 1.1)), r, tips=8, detail=0)
    main = BLOOMS[seed % len(BLOOMS)]
    for _ in range(46):
        flower(s, (r.uniform(-92, 92), r.uniform(-26, 26), r.uniform(50, 66)), main if r.random() < 0.7 else BLOOMS[1], r.uniform(5, 9))
    return s


def hay():
    s = Shape()
    r = random.Random(9)
    for x, z, yaw in ((-52, 30, 4), (56, 30, -8), (0, 88, 14)):
        s.box((x, 0, z), (100, 62, 56), shade(colour("d6b357"), r.uniform(0.95, 1.05)), yaw)
        for k in (-28, 28):
            s.box((x + k, 0, z), (7, 65, 59), colour("8d6b34"), yaw)
    return s


def sacks():
    s = Shape()
    r = random.Random(11)
    for x, y, z, size in ((0, 0, 26, 30), (46, 14, 22, 26), (18, 36, 20, 24), (18, 8, 62, 22)):
        col = shade(colour("cdb58a"), r.uniform(0.9, 1.08))
        s.clump((x, y, z), (size, size * 0.85, size), col, r, 0.1)
        s.tube((x, y, z + size * 0.8), (x, y, z + size * 1.3), 8, 12, shade(col, 0.85), 6)
    return s


def bench():
    s = Shape()
    for x in (-70, 70):
        s.box((x, 0, 23), (14, 40, 46), DARK)
        s.box((x, -20, 66), (10, 8, 44), DARK)
    s.box((0, 0, 50), (180, 46, 10), PALE)
    s.box((0, -24, 80), (180, 8, 22), PALE)
    return s


def signpost():
    s = Shape()
    s.box((0, 0, 110), (16, 16, 220), WOOD)
    for z, yaw, col in ((190, 15, PALE), (152, 190, shade(PALE, 0.9))):
        s.box(turn((48, 0, z), yaw), (96, 8, 30), col, yaw)
        s.tri(turn((96, 0, z + 15), yaw), turn((96, 0, z - 15), yaw), turn((122, 0, z), yaw), col)
    return s


def lantern():
    s = Shape()
    s.tube((0, 0, 0), (0, 0, 24), 20, 15, STONE2, 8)
    s.tube((0, 0, 20), (0, 0, 260), 7, 5, IRON, 6)
    s.box((26, 0, 258), (56, 6, 6), IRON)
    s.box((48, 0, 228), (24, 24, 34), colour("ffd98a"))
    s.tube((48, 0, 245), (48, 0, 262), 22, 0, IRON, 4)
    return s


def bunting():
    """A string of flags 1000 long along X, sagging 90."""
    s = Shape()
    cols = [RED, CREAM, TEAL, colour("e2a23a"), BLUE]
    drop = lambda x: -90 * (1 - (x / 500.0) ** 2)
    for i in range(20):
        x0, x1 = -500 + 50 * i, -450 + 50 * i
        s.tube((x0, 0, drop(x0)), (x1, 0, drop(x1)), 1.6, 1.6, DARK, 3, False)
        a, b, c = (x0 + 7, 0, drop(x0 + 7)), (x1 - 7, 0, drop(x1 - 7)), ((x0 + x1) / 2, 0, drop((x0 + x1) / 2) - 46)
        s.tri(a, c, b, cols[i % len(cols)])
    return s


def front(width, height, paint, seed, awning=None):
    """What a house face was missing, built on its +Y face round the windows far_house() puts there:
    a door, shutters, flower boxes, ivy and stones at the foot."""
    s = Shape()
    r = random.Random(seed)
    face = (500 if width == 600 else 440) / 2
    door_half = 52
    s.box((0, face + 6, 112), (door_half * 2, 10, 216), shade(paint, 0.85))
    for x in range(-36, 40, 24):
        s.box((x, face + 12, 110), (4, 3, 206), shade(paint, 0.6))
    for x in (-door_half - 8, door_half + 8):
        s.box((x, face + 10, 116), (16, 20, 232), STONE)
    s.box((0, face + 12, 234), (door_half * 2 + 44, 26, 22), STONE2)
    s.clump((28, face + 16, 112), (6, 6, 6), IRON, r, 0.0, detail=0)
    s.box((0, face + 30, 7), (160, 60, 14), STONE2)
    if awning:
        for i in range(6):
            x = -90 + 30 * i
            col = awning if i % 2 == 0 else CREAM
            a, b, c, d = (x, face, 290), (x + 30, face, 290), (x + 30, face + 85, 252), (x, face + 85, 252)
            s.quad(d, c, b, a, col)
            s.quad(a, b, c, d, shade(col, 0.7))
    for x in (-width / 4, width / 4):
        for k, z in enumerate((height * 0.28, height * 0.73)):
            for side in (-1, 1):
                sx = x + side * 50
                s.box((sx, face + 13, z), (23, 7, 96), paint)
                for dz in (-30, 0, 30):
                    s.box((sx, face + 18, z + dz), (23, 4, 6), shade(paint, 0.7))
            if k == 0 or r.random() < 0.75:
                s.box((x, face + 24, z - 58), (88, 30, 20), WOOD)
                for i in range(5):
                    s.clump((x - 34 + 17 * i, face + 26, z - 44), (13, 13, 11), LEAF[i % 3], r, tips=5, detail=0)
                bloom = BLOOMS[r.randrange(len(BLOOMS))]
                for _ in range(14):
                    flower(s, (x + r.uniform(-40, 40), face + r.uniform(18, 40), z - r.uniform(30, 40)), bloom, 6)
    corner = (width / 2 - 12) * (1 if seed % 2 else -1)
    ivy(s, r, corner, face, (1, 0, 0), (0, 1, 0), height * 0.8, 24, 190)
    for _ in range(9):
        x = r.choice((-1, 1)) * r.uniform(door_half + 30, width / 2)
        s.clump((x, face + r.uniform(14, 34), 6), (r.uniform(14, 30), 16, r.uniform(10, 18)), shade(STONE2, r.uniform(0.85, 1.1)), r, 0.3, detail=0)
    return s


def gable(width, depth, paint, seed):
    """For a house end, built on its +X face: a window with shutters and a box, a lean-to stack of logs and ivy."""
    s = Shape()
    r = random.Random(seed)
    face, z = width / 2, 160
    s.box((face + 5, 0, z), (8, 80, 100), WOOD)
    s.box((face + 10, 0, z), (4, 62, 82), colour("8fc4cc"))
    s.box((face + 13, 0, z), (3, 6, 82), WOOD)
    for side in (-1, 1):
        s.box((face + 12, side * 55, z), (7, 26, 100), paint)
    s.box((face + 24, 0, z - 62), (30, 96, 20), WOOD)
    for i in range(5):
        s.clump((face + 26, -34 + 17 * i, z - 46), (13, 13, 11), LEAF[i % 3], r, tips=5, detail=0)
    bloom = BLOOMS[seed % len(BLOOMS)]
    for _ in range(16):
        flower(s, (face + r.uniform(18, 40), r.uniform(-40, 40), z - r.uniform(32, 42)), bloom, 6)
    side = 1 if seed % 2 else -1
    for row in range(3):
        for i in range(5 - row):
            y = side * (depth / 2 - 30 - i * 30 - row * 15)
            s.tube((face + 4, y, 16 + row * 27), (face + 58, y, 16 + row * 27), 15, 15, shade(WOOD, r.uniform(0.85, 1.1)), 7)
    ivy(s, r, face, -side * (depth / 2 - 40), (0, 1, 0), (1, 0, 0), 420, 30, 210)
    return s


def bridge():
    """A stone bridge along X: a level deck, parapets and an arch down into the river bed."""
    s = Shape()
    r = random.Random(13)
    span, half = 900, 180
    STONE, STONE2 = colour("e0d6c0"), colour("cbc2ae")
    for i in range(15):
        x = -span / 2 + 30 + i * 60
        for j in range(5):
            y = -half + 36 + j * 72
            s.box((x, y, -8), (57, 69, 22), shade(STONE, r.uniform(0.82, 1.06)))
    for y in (-half - 4, half + 4):
        for i in range(13):
            x = -span / 2 + 35 + i * 69
            s.box((x, y, 34), (64, 34, 64), shade(STONE, r.uniform(0.88, 1.06)))
            s.box((x, y, 72), (71, 44, 14), shade(STONE2, r.uniform(0.95, 1.1)))
        for x in (-span / 2 - 10, span / 2 + 10):
            s.box((x, y, 58), (56, 56, 120), STONE2)
            s.tube((x, y, 118), (x, y, 150), 30, 0, STONE, 4)
        for i in range(17):
            a = math.pi * i / 16
            x, z = -math.cos(a) * 270, -150 + math.sin(a) * 115
            s.box((x, y, z), (54, 30, 36), shade(STONE2, r.uniform(0.9, 1.1)))
        for x in (-360, 360):
            s.box((x, y, -75), (170, 28, 120), shade(STONE, 0.95))
        s.box((0, y, -16), (560, 26, 36), shade(STONE, 0.95))
    return s


def tower():
    """An old watch tower for the skyline, 2600 tall, broken at the top."""
    s = Shape()
    r = random.Random(17)
    stone = colour("cdbf9d")
    for k in range(10):
        z0, z1 = 220 * k, 220 * (k + 1)
        r0, r1 = 330 - 14 * k, 330 - 14 * (k + 1)
        s.tube((0, 0, z0), (0, 0, z1), r0, r1, shade(stone, r.uniform(0.9, 1.06)), 12, False)
        if k % 3 == 2:
            s.tube((0, 0, z1 - 30), (0, 0, z1 + 14), r1 + 34, r1 + 34, shade(stone, 0.82), 12)
        elif k % 2 == 0:
            for a in (0, 90, 180, 270):
                s.box(turn((r0 - 12, 0, z0 + 110), a), (20, 62, 100), colour("3b3a44"), a)
    s.tube((0, 0, 2200), (0, 0, 2270), 240, 290, shade(stone, 0.85), 12)
    for i in range(12):
        a = 30 * i
        tall = r.choice((80, 120, 170, 260, 0))
        if tall:
            s.box(turn((262, 0, 2270 + tall / 2), a), (52, 96, tall), shade(stone, r.uniform(0.9, 1.05)), a)
    return s


def shard():
    """A floating crystal, 100 tall, drawn with a glowing material."""
    s = Shape()
    ring = [(22, 0, 55), (0, 22, 55), (-22, 0, 55), (0, -22, 55)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        s.tri(a, b, (0, 0, 100), colour("9ff6ff"))
        s.tri(b, a, (0, 0, 0), colour("63d8f0"))
    return s


def all_shapes():
    autumn, blossom = colour("e0912f"), colour("e7a2c6")
    shapes = {
        **{f"flower{i}": meadow_flower(60 + i, BLOOMS[i]) for i in range(5)},
        "tree0": tree(1, LEAF[0]), "tree1": tree(2, LEAF[1], 700), "tree2": tree(3, LEAF[2], 560),
        "tree3": tree(4, autumn), "tree4": tree(5, blossom, 540),
        "pine0": pine(6, colour("579a52")), "pine1": pine(7, colour("4b8a60"), 940),
        "bush0": bush(8, LEAF[1]), "bush1": bush(9, LEAF[0], BLOOMS[2]),
        "fartree0": far_tree(21, LEAF[1]), "fartree1": far_tree(22, LEAF[0]), "farpine": far_pine(colour("528f55")),
        "well": well(), "fountain": fountain(),
        "stall0": stall(TEAL, CREAM, 1), "stall1": stall(RED, CREAM, 3), "cart": cart(), "fence": fence(),
        "bed0": flower_bed(0), "bed1": flower_bed(2), "bed2": flower_bed(3), "hay": hay(), "sacks": sacks(), "bench": bench(),
        "signpost": signpost(), "lantern": lantern(), "bunting": bunting(),
        "front_a0": front(600, 560, TEAL, 31, RED), "front_a1": front(600, 560, GREEN, 32),
        "front_b0": front(460, 720, BLUE, 33), "front_b1": front(460, 720, RED, 34, TEAL),
        "gable_a0": gable(600, 500, TEAL, 41), "gable_a1": gable(600, 500, RED, 42),
        "gable_b0": gable(460, 440, GREEN, 43), "gable_b1": gable(460, 440, BLUE, 44),
        "bridge": bridge(), "tower": tower(), "shard": shard(),
    }
    return shapes


FBX = """; FBX 7.4.0 project file
FBXHeaderExtension:  {{
    FBXHeaderVersion: 1003
    FBXVersion: 7400
}}
GlobalSettings:  {{
    Version: 1000
    Properties70:  {{
        P: "UpAxis", "int", "Integer", "",2
        P: "UpAxisSign", "int", "Integer", "",1
        P: "FrontAxis", "int", "Integer", "",1
        P: "FrontAxisSign", "int", "Integer", "",-1
        P: "CoordAxis", "int", "Integer", "",0
        P: "CoordAxisSign", "int", "Integer", "",1
        P: "UnitScaleFactor", "double", "Number", "",1
    }}
}}
Definitions:  {{
    Version: 100
    Count: 3
    ObjectType: "Geometry" {{
        Count: 1
    }}
    ObjectType: "Model" {{
        Count: 1
    }}
    ObjectType: "Material" {{
        Count: 1
    }}
}}
Objects:  {{
    Geometry: 1000, "Geometry::{name}", "Mesh" {{
        Vertices: *{nv} {{
            a: {vertices}
        }}
        PolygonVertexIndex: *{ni} {{
            a: {indices}
        }}
        GeometryVersion: 124
        LayerElementNormal: 0 {{
            Version: 101
            Name: ""
            MappingInformationType: "ByPolygonVertex"
            ReferenceInformationType: "Direct"
            Normals: *{nn} {{
                a: {normals}
            }}
        }}
        LayerElementColor: 0 {{
            Version: 101
            Name: "Col"
            MappingInformationType: "ByPolygonVertex"
            ReferenceInformationType: "Direct"
            Colors: *{nc} {{
                a: {colours}
            }}
        }}
        LayerElementMaterial: 0 {{
            Version: 101
            Name: ""
            MappingInformationType: "AllSame"
            ReferenceInformationType: "IndexToDirect"
            Materials: *1 {{
                a: 0
            }}
        }}
        Layer: 0 {{
            Version: 100
            LayerElement:  {{
                Type: "LayerElementNormal"
                TypedIndex: 0
            }}
            LayerElement:  {{
                Type: "LayerElementColor"
                TypedIndex: 0
            }}
            LayerElement:  {{
                Type: "LayerElementMaterial"
                TypedIndex: 0
            }}
        }}
    }}
    Model: 2000, "Model::{name}", "Mesh" {{
        Version: 232
    }}
    Material: 3000, "Material::M_Paint", "" {{
        Version: 102
        ShadingModel: "lambert"
    }}
}}
Connections:  {{
    C: "OO",2000,0
    C: "OO",1000,2000
    C: "OO",3000,2000
}}
"""


def write(folder):
    """One FBX a shape, returned as {name: path}. FBX is right-handed, so Y is mirrored and the winding with it; the
    importer turns both back. Colours go in linear, which the importer encodes back to the values given here."""
    os.makedirs(folder, exist_ok=True)
    paths = {}
    for name, shape in all_shapes().items():
        vertices, indices, normals, colours = [], [], [], []
        for index, triangle in enumerate(shape.tris):
            for position, normal, col in (triangle[0], triangle[2], triangle[1]):
                vertices += [position[0], -position[1], position[2]]
                normals += [normal[0], -normal[1], normal[2]]
                colours += [col[0] ** 2.2, col[1] ** 2.2, col[2] ** 2.2, 1.0]
            indices += [3 * index, 3 * index + 1, -(3 * index + 2) - 1]
        def rows(values, form="%.5g"):
            # Short lines: the FBX reader has a limit on their length.
            return ",\n".join(",".join(form % v for v in values[i:i + 12]) for i in range(0, len(values), 12))

        paths[name] = os.path.join(folder, f"SM_Wild_{name}.fbx")
        with open(paths[name], "w", newline="\n") as file:
            file.write(FBX.format(name=name, nv=len(vertices), vertices=rows(vertices), ni=len(indices),
                                  indices=rows(indices, "%d"), nn=len(normals), normals=rows(normals),
                                  nc=len(colours), colours=rows(colours)))
    return paths
