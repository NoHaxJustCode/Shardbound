"""The trial ground: worn flagstones, ruined walls and arcade, banners, crystals and growth.

Coordinates are game pixels (x right, y down, the 1920x1200 arena) turned into a world where the floor is seen from an
angle but still lands exactly on those pixels, so no collider has to move.
"""
import argparse
import math
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import lib
from lib import SIN, Heap, block, boulder, bush, chisel, crystal, grass, leaf, place, rgb, tint

FLOOR = [rgb(c) for c in ("#7f7e7c", "#76777a", "#8a867f", "#6f7176", "#837c76", "#787c7c")]
WALL = [rgb(c) for c in ("#a19f98", "#94938f", "#aeaaa0", "#898a8b")]
RING = Vector((960, 600))
RADIUS = 250.0


def world(x, y, z=0.0):
    return Vector((x - 960, (600 - y) / SIN, z))


def rects(r, x0, y0, x1, y1, out):
    w, h = x1 - x0, y1 - y0
    limit = r.uniform(62, 150)
    if max(w, h) < limit and w < 165 and h < 135 or (w < 75 and h < 75):
        out.append((x0, y0, x1, y1))
        return
    if w * r.uniform(.75, 1.25) > h * 1.15:
        c = x0 + w * r.uniform(.36, .64)
        rects(r, x0, y0, c, y1, out), rects(r, c, y0, x1, y1, out)
    else:
        c = y0 + h * r.uniform(.36, .64)
        rects(r, x0, y0, x1, c, out), rects(r, x0, c, x1, y1, out)


def slab(heap, r, poly, tone, z=0.0, thick=9.0, bevel=2.2):
    """poly in world x/y."""
    c = sum((Vector(p) for p in poly), Vector((0, 0))) / len(poly)
    lift = [r.uniform(-1.2, 1.2) for _ in poly]
    pts = []
    for p, up in zip(poly, lift):
        v = Vector(p)
        pts += [(v.x, v.y, z + thick + up), (*(v + (v - c) * .015), z - 8)]
    heap.add_bmesh(chisel(r, pts, bevel, .12), tone)


def floor(seed=7):
    r = random.Random(seed)
    stones, under, plants, bloom = Heap(1), Heap(2), Heap(3), Heap(4)
    mask = np.zeros((1240, 1960), np.uint8)
    import cv2
    pieces = []
    # Laid at a slant, so the paving never reads as a grid.
    rects(r, -1250, -1050, 1250, 1050, pieces)
    slant = math.radians(-21)
    for x0, y0, x1, y1 in pieces:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        mx, my = 960 + cx * math.cos(slant) - cy * math.sin(slant), 600 + cx * math.sin(slant) + cy * math.cos(slant)
        if not (-60 < mx < 1980 and -60 < my < 1260):
            continue
        g = r.uniform(2.2, 4.2)
        j = 5
        poly = [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)]
        # A cut corner here and there keeps the slabs from looking tiled.
        if r.random() < .5:
            k = r.randrange(4)
            a, b, c = Vector(poly[k - 1]), Vector(poly[k]), Vector(poly[(k + 1) % 4])
            poly[k:k + 1] = [tuple(b + (a - b) * r.uniform(.15, .4)), tuple(b + (c - b) * r.uniform(.15, .4))]
        poly = [Vector((x + r.uniform(-j, j), y + r.uniform(-j, j))) for x, y in poly]
        poly = [Vector((960 + p.x * math.cos(slant) - p.y * math.sin(slant), 600 + p.x * math.sin(slant) + p.y * math.cos(slant))) for p in poly]
        ring = [Vector((p.x - RING.x, (p.y - RING.y) / SIN)) for p in poly]
        inside = [q.length < RADIUS + 6 for q in ring]
        if all(inside):
            continue
        if any(inside):
            poly = [RING + Vector((q.x, q.y * SIN)) * ((RADIUS + 6) / q.length) if i else p for p, q, i in zip(poly, ring, inside)]
        edge = min(mx, my, 1920 - mx, 1200 - my)
        if r.random() < (.10 if edge < 130 else .025):
            continue
        cv2.fillPoly(mask, [np.array([(p.x + 20, p.y + 20) for p in poly], np.int32)], 255)
        slab(stones, r, [tuple(world(p.x, p.y).xy) for p in poly], tint(r, r.choice(FLOOR), .13), z=r.uniform(-1.5, 1.5))
    # The worn round seal: rings of wedges, seen at the same angle as everything else.
    middle = world(*RING)
    for inner, outer, count in ((52, 108, 9), (112, 178, 16), (182, RADIUS, 24)):
        turn = r.random()
        for k in range(count):
            if r.random() < .05:
                continue
            a0, a1 = [math.tau * (k + turn + d) / count for d in (.02, .98)]
            arc = [a0 + (a1 - a0) * t / 3 for t in range(4)]
            poly = [(math.cos(a) * outer + middle.x, math.sin(a) * outer + middle.y) for a in arc]
            poly += [(math.cos(a) * inner + middle.x, math.sin(a) * inner + middle.y) for a in reversed(arc)]
            slab(stones, r, poly, tint(r, rgb("#87827c"), .09), z=r.uniform(-1, 1))
            cv2.fillPoly(mask, [np.array([(x + 980, 620 - y * SIN) for x, y in poly], np.int32)], 255)
    disc = [(math.cos(math.tau * k / 24) * 49 + middle.x, math.sin(math.tau * k / 24) * 49 + middle.y) for k in range(24)]
    slab(stones, r, disc, rgb("#918b82"))
    cv2.ellipse(mask, (980, 620), (49, int(49 * SIN)), 0, 0, 360, 255, -1)
    carving = Heap(9)
    for path in ([(0, 44), (26, 0), (0, -44), (-26, 0), (0, 44)], [(-15, 14), (0, -12), (15, 14)], [(-15, 0), (0, -26), (15, 0)]):
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            a, b = Vector((ax, ay, 10.4)) + middle, Vector((bx, by, 10.4)) + middle
            side = Vector((-(b - a).y, (b - a).x, 0)).normalized() * 1.7
            carving.add([a - side, b - side, b + side, a + side], [(0, 1, 2, 3)], rgb("#565049"), .6)
    # Earth between and beneath.
    w = [world(-900, -700), world(2820, -700), world(2820, 1900), world(-900, 1900)]
    under.add([(*p.xy, 1.0) for p in w], [(3, 2, 1, 0)], (1, 1, 1), .31)

    # Growth follows the gaps, gathering in patches and toward the walls.
    phase = [(r.uniform(.004, .013), r.uniform(.004, .013), r.uniform(0, 6)) for _ in range(5)]

    def lush(x, y):
        wave = sum(math.sin(x * a + y * b + c) for a, b, c in phase) / 5
        edge = min(x, y, 1920 - x, 1200 - y)
        return wave + max(0, 1 - edge / 170) * .8

    for _ in range(60000):
        x, y = r.uniform(0, 1920), r.uniform(0, 1200)
        if mask[int(y) + 20, int(x) + 20]:
            continue
        k = lush(x, y)
        if k > -.05 or r.random() < .06:
            grass(plants, *world(x, y).xy, r.uniform(7, 13) * (1.15 if k > .4 else .9), 4, 3)
    for _ in range(1500):
        # Creepers and moss lapping over the stone edges.
        x, y = r.uniform(0, 1920), r.uniform(0, 1200)
        if lush(x, y) > .62:
            for _ in range(9):
                leaf(plants, world(x + r.gauss(0, 13), y + r.gauss(0, 9), r.uniform(9, 13)), (0, 0, 1), r.uniform(4, 8),
                     tint(r, r.choice(lib.GREENS[:5]), .15), .3 + r.random() * .03)
    for _ in range(330):
        x, y = r.uniform(10, 1910), r.uniform(10, 1190)
        if lush(x, y) > .35:
            flowers(bloom, x, y, r)
    pebbles(stones, r, 130, (0, 0, 1920, 1200))
    mat = lib.stone_material(.30, .8, .012)
    return [stones.build("flags", mat), carving.build("carving", lib.flat_material("carve", .2)), under.build("earth", earth()),
            plants.build("grass", lib.flat_material("grass", .15)), bloom.build("flowers", lib.flat_material("petal", .05))]


def earth():
    def build(n, l, col):
        c = lib.ramp(n, lib.noise(n, .012, 6, .7), [(.35, rgb("#4d4a38")), (.5, rgb("#4c5d31")), (.68, rgb("#66803c"))])
        g = lib.ramp(n, lib.noise(n, .15, 6, .8), [(.3, (.6, .62, .62)), (.5, (1, 1, 1)), (.7, (1.3, 1.25, 1.05))])
        return lib.mix(n, 1, c, g, "MULTIPLY"), None
    return lib.material("earth", build)


def flowers(heap, x, y, r, z=9):
    for _ in range(r.randint(3, 8)):
        c = world(x + r.gauss(0, 10), y + r.gauss(0, 8), z + r.uniform(1, 6))
        tone = rgb(r.choice(("#fffdf2", "#fff6d8", "#f3f1ff")))
        for k in range(5):
            a = math.tau * k / 5 + r.random()
            d, s = Vector((math.cos(a), math.sin(a), .25)), Vector((-math.sin(a), math.cos(a), 0))
            heap.add([c, c + d * 2 + s * 1.3, c + d * 3.6, c + d * 2 - s * 1.3], [(0, 1, 2, 3)], tone, .54)
        heap.add([c + Vector((dx, dy, .8)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], rgb("#f2c33c"), .54)


def pebbles(heap, r, count, box):
    for _ in range(count):
        s = r.uniform(3, 9)
        at = world(r.uniform(box[0], box[2]), r.uniform(box[1], box[3]), 10)
        heap.add_bmesh(place(boulder(r, (s, s * r.uniform(.7, 1.2), s * .7), 10, .4), at), tint(r, r.choice(WALL), .1))


class Ruins:
    def __init__(self, seed=21):
        self.r = random.Random(seed)
        self.stone, self.gems, self.cloth, self.plants, self.petals = Heap(seed), Heap(seed + 1), Heap(seed + 2), Heap(seed + 3), Heap(seed + 4)

    def ashlar(self, at, size, rot=(0, 0, 0), tone=None):
        self.stone.add_bmesh(place(block(self.r, size, .075, min(size) * .045), at, rot), tint(self.r, tone or self.r.choice(WALL), .12))

    def row(self, x0, x1, y, depth, height, broken=.25, courses=2, over=20):
        """A low wall running left to right; y and depth in game pixels. Stones may pass the ends by "over"."""
        r, h = self.r, height / courses
        for c in range(courses):
            x = x0 - (min(over, r.uniform(10, 40)) if c else 0)
            while x < x1:
                w = min(r.uniform(44, 84), x1 - x + over)
                if x1 + over - x - w < 24:
                    w = x1 + over - x
                if c < courses - 1 or r.random() > broken:
                    p = world(x + w / 2, y + r.uniform(-1.5, 1.5), h * (c + .5))
                    self.ashlar(p, (w - 1.5, depth / SIN * r.uniform(.93, 1.04), h * r.uniform(.94, 1.04)), (0, 0, r.uniform(-.03, .03)))
                x += w

    def column_wall(self, x, y0, y1, depth, height, broken=.25, courses=2):
        r, h = self.r, height / courses
        for c in range(courses):
            y = y0 - (r.uniform(10, 30) if c else 0)
            while y < y1:
                w = min(r.uniform(36, 66), y1 - y + 20)
                if c < courses - 1 or r.random() > broken:
                    self.ashlar(world(x + r.uniform(-1.5, 1.5), y + w / 2, h * (c + .5)),
                                (depth * r.uniform(.93, 1.04), w / SIN - 1.5, h * r.uniform(.94, 1.04)), (0, 0, r.uniform(-.03, .03)))
                y += w

    def pier(self, x, y, height, width=62, cap=True):
        r, z = self.r, 0
        base = world(x, y)
        self.ashlar(base + Vector((0, 0, 9)), (width * 1.35, width * 1.35, 18))
        z = 18
        while z < height:
            h = min(r.uniform(26, 40), height - z + 8)
            if r.random() < .45:
                self.ashlar(base + Vector((-width * .25, 0, z + h / 2)), (width * .49, width, h - 1))
                self.ashlar(base + Vector((width * .25, 0, z + h / 2)), (width * .49, width, h - 1))
            else:
                self.ashlar(base + Vector((r.uniform(-1.5, 1.5), 0, z + h / 2)), (width, width, h - 1), (0, 0, r.uniform(-.03, .03)))
            z += h
        if cap:
            self.ashlar(base + Vector((0, 0, z + 7)), (width * 1.3, width * 1.3, 15))
            z += 15
        return z

    def arch(self, xa, xb, y, spring, thick=30, depth=50, keep=1.0):
        r = self.r
        c, radius = (xa + xb) / 2, (xb - xa) / 2
        n = 13
        base = world(c, y)
        for k in range(n):
            t = (k + .5) / n
            if t > keep:
                break
            a = math.pi * (1 - t)
            for ring, (rad, th) in enumerate(((radius + thick / 2, thick), (radius + thick * 1.35, thick * .6))):
                at = base + Vector((math.cos(a) * rad, 0, spring + math.sin(a) * rad))
                self.ashlar(at, (th, depth * (1 if ring else .92), math.pi * rad / n - 1), (0, -a, 0), None)

    def banner(self, x, y, top, length, width=62):
        base = world(x, y)
        r, cols, rows = self.r, 24, 52
        red, dark, gold = rgb("#a93340"), rgb("#7c2434"), rgb("#e2b25a")
        verts, faces, colours = [], [], []
        for j in range(rows + 1):
            t = j / rows
            for i in range(cols + 1):
                s = i / cols * 2 - 1
                drop = length * t
                if j == rows:
                    drop -= (1 - abs(s)) * 26
                fold = math.sin(s * 5 + t * 2.5) * 3.2 * t + math.sin(t * 6) * 3
                verts.append(base + Vector((s * width / 2, -fold, top - drop)))
        for j in range(rows):
            for i in range(cols):
                a = j * (cols + 1) + i
                s, t = abs((i + .5) / cols * 2 - 1), (j + .5) / rows
                d = s * 1.15 + abs(t - .42) * 2.9
                sign = .56 < d < .78 or d < .2
                tone = gold if s > .82 or t > .95 or sign else red if s > .1 else tuple((p + q) / 2 for p, q in zip(red, dark))
                faces.append(((a, a + 1, a + cols + 2, a + cols + 1), tone))
        for face, tone in faces:
            self.cloth.add([verts[i] for i in face], [(0, 1, 2, 3)], tone, .7)
        self.ashlar(base + Vector((0, -2, top + 3)), (width * 1.35, 7, 7), tone=rgb("#b98b3e"))

    def shard(self, x, y, height, z=0, lean=0.0):
        r = self.r
        for h, rad, dx, dy, t in ((height, height * .17, 0, 0, lean), (height * .6, height * .11, 13, 3, .35), (height * .5, height * .1, -12, -4, -.4)):
            v, f = crystal(r, h, rad)
            q = Vector((t, r.uniform(-.1, .1), 1)).to_track_quat("Z", "Y")
            at = world(x, y, z) + Vector((dx, dy, 0))
            self.gems.add([q @ Vector(p) + at for p in v], f, tint(r, rgb(r.choice(("#4fd6cc", "#63e4d8", "#3cc1bd"))), .08))

    def pedestal(self, x, y, size=54, height=40):
        self.ashlar(world(x, y, 8), (size * 1.3, size * 1.3, 16))
        self.ashlar(world(x, y, 16 + height / 2), (size, size, height))
        return 16 + height

    def rubble(self, x, y, count, spread=40):
        r = self.r
        for _ in range(count):
            s = r.uniform(10, 34)
            at = world(x + r.gauss(0, spread), y + r.gauss(0, spread * .6), s * .3)
            self.stone.add_bmesh(place(block(r, (s, s * r.uniform(.6, 1), s * r.uniform(.5, .8)), .12, 1), at,
                                       (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 3))), tint(r, r.choice(WALL), .12))

    def ivy(self, count, box, reach=26):
        """Creepers: starts at random high points facing the viewer and spills downward."""
        r = self.r
        tree = BVHTree.FromPolygons([Vector(v) for v in self.stone.v], self.stone.f)
        view = Vector((0, lib.COS, -lib.SIN))
        for _ in range(count):
            x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
            for step in range(r.randint(12, 34)):
                for _ in range(4):
                    o = world(x + r.gauss(0, 9), y + r.gauss(0, 6)) - view * 3000
                    hit = tree.ray_cast(o, view)
                    if hit[0] is not None and hit[0].z > 3:
                        leaf(self.plants, hit[0] - view * 2, hit[1] - view * .6, r.uniform(5, 9.5), tint(r, r.choice(lib.GREENS[:5]), .17), .3 + r.random() * .03)
                x += r.gauss(0, 4)
                y += r.uniform(1, 7)

    def objects(self, moss=.5):
        out = [self.stone.build("ruins", lib.stone_material(moss, .8, .012))]
        for heap, name, mat, smooth in ((self.gems, "gems", lib.crystal_material("teal", .3), False), (self.cloth, "cloth", lib.flat_material("cloth", .2, .15), True),
                                (self.plants, "plants", lib.flat_material("leaf", .15), False), (self.petals, "petals", lib.flat_material("petal2", .05), False)):
            if heap.v:
                out.append(heap.build(name, mat, smooth))
        return out


def frame_ground():
    """Ground outside the arena only, so the walls picture stays clear in the middle."""
    h = Heap(2)
    for x0, y0, x1, y1 in ((-900, -700, 2820, 6), (-900, 1194, 2820, 1900), (-900, 6, 6, 1194), (1914, 6, 2820, 1194)):
        h.add([(*world(x, y).xy, 1.0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(3, 2, 1, 0)], (1, 1, 1), .31)
    return [h.build("outside", earth())]


def surround():
    s = Ruins()
    r = s.r
    # Low walls exactly over the 40 px colliders.
    s.row(0, 1920, 20, 40, 40, .3)
    s.column_wall(20, 20, 1180, 40, 40, .3)
    s.column_wall(1900, 20, 1180, 40, 40, .3)
    s.row(0, 1920, 1181, 38, 30, .3, 1)
    # The arcade behind the north wall.
    xs = list(range(-520, 2500, 210))
    tops = {}
    for i, x in enumerate(xs):
        tops[x] = s.pier(x, -52, r.choice((190, 230, 260, 215)) if i % 4 else r.choice((120, 150)), 64)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        kind = i % 5
        if kind in (0, 3):
            s.arch(a + 34, b - 34, -52, min(tops[a], tops[b]) - 40, keep=1 if r.random() < .6 else .55)
        if kind in (1, 4):
            s.banner((a + b) / 2, -20, 190, 150)
        if kind == 2:
            top = s.pedestal((a + b) / 2, -34)
            s.shard((a + b) / 2, -34, 74, top)
        s.rubble((a + b) / 2, -30, 4)
    for x in range(-560, 2500, 170):
        s.pier(x + r.uniform(-40, 40), -215 + r.uniform(-30, 30), r.uniform(60, 230), r.uniform(50, 80), r.random() < .5)
    # West and east: broken piers, crystals and banners outside the wall.
    for x, flag in ((-62, -1), (1982, 1)):
        for y in range(120, 1200, 190):
            s.pier(x + flag * r.uniform(0, 14), y, r.uniform(50, 170), 58, r.random() < .6)
            s.rubble(x, y + 80, 5, 26)
        for y in (215, 595, 975):
            top = s.pedestal(x + flag * 14, y, 46, 26)
            s.shard(x + flag * 14, y, 66, top)
        for _ in range(12):
            s.pier(x + flag * r.uniform(110, 480), r.uniform(-100, 1300), r.uniform(30, 170), r.uniform(46, 76), r.random() < .5)
    # South: low growth and fallen stone only, so nothing hides the arena's edge.
    for x in range(-560, 2500, 120):
        s.rubble(x, 1290, 4, 40)
        if r.random() < .3:
            s.pier(x, 1400 + r.uniform(0, 60), r.uniform(20, 90), 60, False)
    s.ivy(150, (-560, -330, 2480, 60))
    s.ivy(70, (-560, 0, 60, 1240))
    s.ivy(70, (1860, 0, 2480, 1240))
    s.ivy(40, (0, 1150, 1920, 1250))
    # Bushes, ferns and flowers round everything.
    for _ in range(640):
        x, y = r.uniform(-600, 2520), r.uniform(-330, 1530)
        if -30 < x < 1950 and -14 < y < 1222:
            continue
        near = max(-x, x - 1920, -y, y - 1200)
        size = r.uniform(22, 44) if near < 90 else r.uniform(36, 74)
        if y > 1200 and near < 60:
            size = r.uniform(16, 24)
        bush(s.plants, world(x, y, size * .3), size, int(size * 4.2), r.uniform(7, 11))
        if r.random() < .3:
            flowers(s.petals, x, y + 14, r, size * .8)
    for _ in range(5200):
        x, y = r.uniform(-600, 2520), r.uniform(-330, 1530)
        if -10 < x < 1930 and -10 < y < 1210:
            continue
        grass(s.plants, *world(x, y).xy, r.uniform(12, 24), 6, 9)
    return s.objects(.55)


def pillar():
    """Fills its 120x120 footprint: a broken shrine block with a crystal."""
    s = Ruins(33)
    r = s.r
    s.ashlar(world(960, 600, 9), (120, 120 / SIN, 18))
    for gx in (-1, 0, 1):
        for gy in (-1, 0, 1):
            if gx or gy:
                h = r.uniform(34, 52)
                s.ashlar(world(960 + gx * 38, 600 + gy * 38, 18 + h / 2), (37, 37 / SIN, h), (0, 0, r.uniform(-.04, .04)))
    s.ashlar(world(960, 600, 18 + 30), (40, 50, 60))
    s.shard(960, 600, 92, 76, .05)
    s.ivy(4, (905, 520, 1015, 600))
    for _ in range(14):
        a = r.uniform(0, math.tau)
        x, y = 960 + math.cos(a) * 62, 600 + math.sin(a) * 60
        grass(s.plants, *world(x, y).xy, 14, 7, 6, 8)
    return s.objects(.5)


def ledge():
    s = Ruins(35)
    s.row(800, 1120, 600, 40, 44, .35, over=0)
    s.ivy(6, (810, 565, 1110, 595))
    r = s.r
    for _ in range(22):
        x, y = r.uniform(800, 1120), 600 + r.choice((-20, 21))
        grass(s.plants, *world(x, y).xy, 14, 6, 5, 8)
    return s.objects(.5)


def rock():
    """A mossy outcrop filling one 120x120 cell."""
    s = Ruins(41)
    r = s.r
    for x, y, w, d, h in ((-18, -14, 86, 96, 84), (30, 8, 62, 88, 60), (-28, 32, 66, 60, 46), (14, 38, 64, 50, 34), (34, -34, 54, 58, 50), (-38, -34, 48, 60, 56)):
        s.stone.add_bmesh(place(boulder(r, (w, d, h * 1.5), 26, 2.4, .5), world(960 + x, 600 + y, h * .32), (0, 0, r.uniform(0, .5))), tint(r, r.choice(WALL), .12))
    s.shard(984, 588, 46, 40, .2)
    s.ivy(4, (905, 520, 1015, 600))
    for _ in range(26):
        a = r.uniform(0, math.tau)
        grass(s.plants, *world(960 + math.cos(a) * 60, 600 + math.sin(a) * 58).xy, 15, 7, 6)
    flowers(s.petals, 930, 655, r)
    return s.objects(.45)


def cottage(w, d, seed):
    """A walled house under a slate roof; its footprint is w by d game pixels."""
    s = Ruins(seed)
    r = s.r
    deep = d / SIN
    high = 62
    for c in range(3):
        x = -w / 2
        while x < w / 2 - 4:
            size = min(r.uniform(26, 50), w / 2 - x)
            for y in (-deep / 2 + 8, deep / 2 - 8):
                s.ashlar(Vector((x + size / 2, y, high / 3 * (c + .5))), (size - 1, 16, high / 3 - 1), tone=rgb("#b3a994"))
            x += size
        for x in (-w / 2 + 8, w / 2 - 8):
            s.ashlar(Vector((x, 0, high / 3 * (c + .5))), (16, deep, high / 3 - 1), tone=rgb("#b3a994"))
    wood = rgb("#6b4630")
    front = -deep / 2 - 1

    def beam(x, z, bw, bh, tone=wood, out=2.0, ident=None):
        s.cloth.add_bmesh(place(block(r, (bw, 5, bh), .05, .6), Vector((x, front - out, z))), tint(r, tone, .08), ident)
    beam(0, 25, 34, 50), beam(0, 24, 27, 46, rgb("#8a5b38"), 3.4), beam(9, 24, 3, 3, rgb("#e2b25a"), 6)
    for x in (-w * .31, w * .31):
        beam(x, 34, 34, 30), beam(x, 34, 27, 23, rgb("#ffd98a"), 3.4, .95), beam(x, 34, 2.4, 24, wood, 4.6), beam(x, 34, 28, 2.4, wood, 4.6)
        beam(x, 15, 38, 7, rgb("#7a5236"), 5)
        for _ in range(26):
            leaf(s.plants, Vector((x + r.uniform(-18, 18), front - 8 + r.uniform(-3, 3), 21 + r.uniform(-2, 5))), (0, -1, .8), r.uniform(4, 6), tint(r, r.choice(lib.GREENS[1:5]), .15), .3)
        for _ in range(5):
            at = Vector((x + r.uniform(-16, 16), front - 12, 25 + r.uniform(-2, 4)))
            s.petals.add_bmesh(place(boulder(r, (4, 4, 4), 8, 0), at), rgb(r.choice(("#e86a5a", "#ffd35c", "#fff3e0"))), .54)
    # Two slopes of slates, ridge running left to right.
    rise, over = 58, 12
    half = deep / 2 + over
    rows = max(6, int(half / 11))
    slate = [rgb(c) for c in ("#a34d42", "#8f4139", "#b45c4b", "#7f3a38")]
    pitch = math.atan2(rise, half)
    for side in (-1, 1):
        for k in range(rows):
            t = (k + .5) / rows
            x = -w / 2 - over - r.uniform(0, 14)
            while x < w / 2 + over:
                size = r.uniform(13, 20)
                at = Vector((x + size / 2, side * half * (1 - t), high - 6 + rise * t + r.uniform(-.8, .8)))
                s.cloth.add_bmesh(place(block(r, (size - .8, half / rows * 1.5, 4), .1, .5), at, (-side * pitch + side * .06, 0, r.uniform(-.03, .03))), tint(r, r.choice(slate), .12))
                x += size
    x = -w / 2 - over
    while x < w / 2 + over:
        s.ashlar(Vector((x + 10, 0, high - 4 + rise)), (20, 13, 9), tone=rgb("#8d8a86"))
        x += 20
    s.pier(960 + w * .3, 600 - d * .22, high + rise + 34, 26)
    s.ivy(10, (960 - w / 2, 600 - d * .7, 960 + w / 2, 600 + d * .3))
    for _ in range(30):
        x, y = 960 + r.uniform(-w / 2, w / 2), 600 + d / 2 + r.uniform(0, 5)
        if abs(x - 960) > 22:
            grass(s.plants, *world(x, y).xy, 13, 7, 6)
    return s.objects(.35)


def house():
    return cottage(240, 160, 51)


def hall():
    return cottage(360, 120, 52)


def canopy():
    """Unseen branches high above that let the sun through in patches."""
    r = random.Random(3)
    h = Heap(5)
    for _ in range(60):
        x, y = r.uniform(-600, 2500), r.uniform(-400, 1600)
        edge = min(x, y, 1920 - x, 1200 - y)
        if edge > 260 and r.random() < .72:
            continue
        for _ in range(70):
            leaf(h, world(x + r.gauss(0, 90), y + r.gauss(0, 60), 520 + r.uniform(-40, 40)) + Vector((-520 * .55, 520 * .5, 0)), (0, 0, 1), r.uniform(24, 50), (0, 0, 0))
    ob = h.build("canopy", lib.flat_material("canopy"))
    ob.visible_camera = False
    return [ob]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("parts")
    p.add_argument("out")
    p.add_argument("--box", type=float, nargs=4, default=(0, 0, 1920, 1200), help="x y width height in game pixels")
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--paint", help="also write the painted picture here")
    p.add_argument("--clear", action="store_true", help="clear background, with shadows cast on an unseen floor")
    a = p.parse_args()
    lib.reset()
    lib.sun()
    for part in a.parts.split(","):
        globals()[part]()
    x, y, w, h = a.box
    lib.camera(x + w / 2 - 960, 600 - y - h / 2, w, h, a.scale)
    if a.clear:
        lib.catcher(*((1908, 1188 / SIN, 9) if "surround" in a.parts else (4000, 4000, 0)))
    lib.render(a.out, a.samples)
    if a.paint:
        import paint
        passes = paint.load(a.out)
        if a.clear:
            paint.save(a.paint, *paint.sprite(passes, line=2, brush=3, bloom=5))
        else:
            # Quieter than the fighters on purpose: softer lines, lower contrast, a little darker.
            colour = paint.paint(passes, line=2, brush=3, ink_power=.62, plant_ink=.05)[0]
            grey = colour.mean(2, keepdims=True)
            paint.save(a.paint, ((grey + (colour - grey) * .95) * .80 + .035))
