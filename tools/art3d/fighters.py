"""The two prototype kits as posable anime figures. They face +X; one unit is one game pixel."""
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector

import lib
from lib import Heap, rgb, tint

V = Vector


def catmull(points, per=5):
    out = []
    p = [points[0]] + list(points) + [points[-1]]
    for i in range(1, len(p) - 2):
        for k in range(per):
            t = k / per
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t +
                                   (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(len(b))))
    return out + [tuple(points[-1])]


def tube(heap, stations, colour, ident, sides=14, flat=1.0, up=V((0, 0, 1)), per=5, shade=None):
    """stations: (x, y, z, radius). flat squeezes the section along the side axis."""
    pts = catmull(stations, per)
    verts, faces, n = [], [], len(pts)
    for i, (x, y, z, rad) in enumerate(pts):
        a, b = V(pts[max(0, i - 1)][:3]), V(pts[min(n - 1, i + 1)][:3])
        d = (b - a).normalized() if (b - a).length > 1e-6 else V((1, 0, 0))
        ref = up if abs(d.dot(up)) < .95 else V((1, 0, 0))
        side = d.cross(ref).normalized()
        top = side.cross(d)
        for k in range(sides):
            t = math.tau * k / sides
            verts.append(V((x, y, z)) + side * math.cos(t) * max(rad, .02) * flat + top * math.sin(t) * max(rad, .02))
    for i in range(n - 1):
        for k in range(sides):
            faces.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    faces += [tuple(reversed(range(sides))), tuple(range((n - 1) * sides, n * sides))]
    heap.add(verts, faces, colour, ident)


def ball(heap, at, radii, colour, ident, rot=None, warp=None, rings=14, sides=20):
    verts, faces = [], []
    for i in range(rings + 1):
        p = math.pi * i / rings
        for k in range(sides):
            t = math.tau * k / sides
            v = V((math.sin(p) * math.cos(t), math.sin(p) * math.sin(t), math.cos(p)))
            if warp:
                v = warp(v)
            v = V((v.x * radii[0], v.y * radii[1], v.z * radii[2]))
            verts.append((rot @ v if rot else v) + V(at))
    for i in range(rings):
        for k in range(sides):
            faces.append((i * sides + k, (i + 1) * sides + k, (i + 1) * sides + (k + 1) % sides, i * sides + (k + 1) % sides))
    heap.add(verts, faces, colour, ident)


def sheet(heap, fn, nu, nv, colour, ident):
    """A cloth surface; fn(u, v) gives a point, colour(u, v) its dye."""
    for i in range(nv):
        for j in range(nu):
            c = [(j / nu, i / nv), ((j + 1) / nu, i / nv), ((j + 1) / nu, (i + 1) / nv), (j / nu, (i + 1) / nv)]
            heap.add([fn(*p) for p in c], [(0, 1, 2, 3)], colour(c[0][0] + .5 / nu, c[0][1] + .5 / nv), ident)


def bend(root, tip, upper, lower, toward):
    """Two-bone reach: where the knee or elbow goes."""
    root, tip = V(root), V(tip)
    d = tip - root
    length = min(d.length, (upper + lower) * .999)
    d.normalize()
    along = (upper ** 2 - lower ** 2 + length ** 2) / (2 * length)
    out = math.sqrt(max(0, upper ** 2 - along ** 2))
    side = V(toward) - d * V(toward).dot(d)
    return root + d * along + side.normalized() * out, root + d * length


GUARD_LANCE = dict(hip=(0, 0, 43), chest=(9, 0, 65), head=(17, -1, 86), near_foot=(27, -10, 5), far_foot=(-35, 4, 5),
                   near_hand=(33, -9, 57), far_hand=(-3, -8, 49), wind=1.0, sway=0.0)
GUARD_SWORD = dict(hip=(0, 0, 41), chest=(10, 0, 62), head=(19, -1, 82), near_foot=(28, -11, 5), far_foot=(-35, 5, 5),
                   near_hand=(27, -20, 48), far_hand=(25, -8, 47), wind=1.0, sway=0.0)


class Figure:
    def __init__(self, pose, look):
        self.p, self.c = pose, look
        self.skin, self.cloth, self.metal, self.hair, self.face = Heap(1), Heap(2), Heap(3), Heap(4), Heap(5)
        self.hip, self.chest, self.head = V(pose["hip"]), V(pose["chest"]), V(pose["head"])
        self.r = random.Random(look["seed"])

    def legs(self):
        c = self.c
        for name, y, k in (("far", 6, .06), ("near", -6, .12)):
            root = self.hip + V((0, y, 1))
            foot = V(self.p[name + "_foot"])
            pitch = self.p.get(name + "_pitch", 0.0)
            ankle = foot + V((-3 * math.cos(pitch), 0, 6))
            knee, ankle = bend(root, ankle, 23, 22, (1, y * -.02, .3))
            tube(self.cloth, [(*root, 8.2), (*root.lerp(knee, .5), 7.4), (*knee, 5.2)], c["trouser"], .60 + k)
            tube(self.cloth, [(*knee, 5.3), (*knee.lerp(ankle, .35), 5.2), (*ankle, 3.6)], c["trouser"], .60 + k)
            # Boot: shaft, cuff, foot and a brass trim.
            top = knee.lerp(ankle, .30)
            tube(self.cloth, [(*top, 6.0), (*knee.lerp(ankle, .6), 5.4), (*ankle, 4.6)], c["boot"], .75 + k)
            tube(self.metal, [(*knee.lerp(ankle, .26), 6.4), (*knee.lerp(ankle, .36), 6.4)], c["trim"], .80 + k, per=1)
            toe = ankle + V((12 * math.cos(pitch), 0, -5 - 12 * math.sin(pitch)))
            heel = ankle + V((-3.5, 0, -4))
            tube(self.cloth, [(*heel, 3.2), (*ankle.lerp(toe, .35), 4.6), (*toe, 3.0), (*(toe + V((2.5, 0, .3))), 1.4)], c["boot"], .75 + k)
            # Knee guard.
            ball(self.metal, knee + V((2.2, 0, 0)), (3.6, 4.6, 5.2), c["plate"], .84 + k)
            strap = knee.lerp(ankle, .68)
            tube(self.cloth, [(*strap, 5.7), (*(strap + (ankle - knee).normalized() * 1.8), 5.7)], c["leather"], .9 + k, per=1)

    def torso(self):
        c, hip, chest = self.c, self.hip, self.chest
        mid = hip.lerp(chest, .5)
        tube(self.cloth, [(*(hip + V((0, 0, -3))), 8.6), (*hip.lerp(chest, .3), 7.8), (*mid, 8.0), (*chest, 10.2), (*(chest + V((1.5, 0, 6))), 8.0),
                          (*(chest + V((3, 0, 10))), 4)], c["coat"], .20, sides=20, flat=1.22)
        neck = chest + V((4, 0, 9))
        tube(self.skin, [(*neck, 3.4), (*(self.head + V((-2, 0, -6))), 3.2)], c["skin"], .02)
        # Belt, buckle, pouch and a chest strap.
        d = (chest - hip).normalized()
        belt = hip + d * 5
        tube(self.cloth, [(*belt, 8.9), (*(belt + d * 4), 8.7)], c["leather"], .33 + .25, sides=20, flat=1.22, per=1)
        ball(self.metal, belt + V((8.6, -3, 2)), (2, 3, 3), c["trim"], .99)
        ball(self.cloth, belt + V((-2, -11, -1)), (4.4, 3, 4.6), c["leather"], .70)
        for t in range(9):
            a = t / 8
            p = chest + V((4 - 2 * a, -7, 7)).lerp(V((7, 9, -11)), a)
            q = V((9.2 * math.cos((a - .5) * 2.4), 0, 0))
            ball(self.cloth, V((chest.x + q.x + (hip.x - chest.x) * a * .5, p.y, p.z)), (1.6, 2.2, 2.0), c["leather"], .57, rings=6, sides=8)

    def skirt(self, length, split, colour, inner):
        """Coat tails that swing away from the wind."""
        hip, wind, sway = self.hip + V((0, 0, 4)), self.p["wind"], self.p["sway"]
        for start, end, k in split:
            def at(u, v, start=start, end=end):
                a = start + (end - start) * u
                flare = 9.2 + 7 * v
                back = -wind * 16 * v * v * (.6 + .4 * math.cos(a + math.pi))
                fold = math.sin(u * 13 + k) * 1.5 * v
                drop = length * v * (1 - .22 * math.sin(u * math.pi) * (-1 if k % 2 else 1))
                return hip + V((math.cos(a) * (flare + fold) + back, math.sin(a) * (flare + fold) * 1.1 + sway * v * 4, -drop))
            sheet(self.cloth, at, 14, 10, lambda u, v: self.c["trim"] if v > .9 else inner if u < .08 or u > .92 else tint(self.r, colour, .03), .24 + k * .012 - .2)

    def arm(self, side, root, hand, elbow_to, sleeve, idk):
        c = self.c
        elbow, hand = bend(root, hand, 17, 17, elbow_to)
        tube(self.cloth, [(*root, 5.6), (*root.lerp(elbow, .5), 5.0), (*elbow, 4.0)], sleeve, .40 + idk - .3)
        tube(self.skin, [(*elbow, 3.7), (*elbow.lerp(hand, .5), 3.6), (*hand, 2.5)], c["skin"], .03)
        a, b = elbow.lerp(hand, .28), elbow.lerp(hand, .88)
        tube(self.cloth, [(*a, 4.7), (*a.lerp(b, .5), 4.3), (*b, 3.5)], c["leather"], .66 + idk)
        for t in (.0, .92):
            p = a.lerp(b, t)
            tube(self.metal, [(*p, 5.0 - t), (*(p + (b - a).normalized() * 1.7), 5.0 - t)], c["trim"], .93, per=1)
        ball(self.skin, hand, (3.4, 3.2, 3.3), c["glove"], .05 + idk)
        return hand

    def pauldron(self, at, side, colour, trim):
        for i, (z, s) in enumerate(((3.5, 1.0), (.2, .9), (-3.4, .78))):
            tilt = Matrix.Rotation(side * (-.5 - i * .25), 3, "X")
            ball(self.metal, V(at) + V((0, side * (1.2 + i * 1.4), z)), (8.2 * s, 7.0 * s, 4.6 * s), colour, .80 + i * .055, tilt)
            ball(self.metal, V(at) + V((0, side * (1.8 + i * 1.5), z - 1.5)), (8.7 * s, 7.4 * s, 2.0 * s), trim, .83 + i * .055, tilt)

    def face_parts(self, iris, brow):
        h, c = self.head, self.c
        turn = Matrix.Rotation(self.p.get("look", -.62), 3, "Z") @ Matrix.Rotation(self.p.get("nod", -.20), 3, "Y")

        def jaw(v):
            # Narrower and further forward toward the chin.
            low = max(0, -v.z)
            return V((v.x * (1 - .28 * low) + .10 * low, v.y * (1 - .48 * low), v.z * (1.0 + .10 * low)))
        ball(self.skin, h, (9.0, 8.4, 9.8), c["skin"], .02, turn, jaw, 22, 30)
        ball(self.skin, h + turn @ V((8.8, 0, -1.8)), (1.0, .8, 1.1), c["skin"], .02)

        def decal(points, colour, out, ident):
            """Painted on: points in head degrees (left/right, up/down), pushed just off the skin."""
            verts = []
            for az, el in points:
                a, e = math.radians(az), math.radians(el)
                v = jaw(V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))))
                verts.append(h + turn @ V((v.x * (9.0 + out), v.y * (8.4 + out), v.z * (9.8 + out))))
            self.face.add(verts, [tuple(range(len(verts)))], colour, ident)

        def disc(az, el, w, t, n=16, cut=1.0):
            return [(az + math.cos(math.tau * i / n) * w, el + max(-cut * t, min(cut * t, math.sin(math.tau * i / n) * t))) for i in range(n)]
        self.turn = turn
        dark = rgb("#2a1f2b")
        for s in (-1, 1):
            az = s * 27
            decal(disc(az, -7, 14, 15.5), dark, .18, .97)
            decal(disc(az, -8, 11.8, 13.2), (1, 1, 1), .24, .97)
            decal(disc(az + 1.5, -8, 8.6, 12.4), tuple(k * .45 for k in iris), .30, .97)
            decal(disc(az + 1.5, -10.5, 7.2, 8.8), iris, .36, .97)
            decal(disc(az + 1.5, -7, 3.6, 5.4), dark, .42, .97)
            decal(disc(az - 2.5, -2.5, 3.0, 3.4), (1, 1, 1), .5, .97)
            decal([(az - 15, 6), (az + 13, 6 + s * 0), (az + 14, 10), (az, 12.5), (az - 15, 9)], dark, .46, .97)
            tilt = 4 * s
            decal([(az - 13, 20 + tilt), (az + 12, 20 - tilt), (az + 12, 23 - tilt), (az - 13, 23.5 + tilt)], brow, .4, .97)
        decal([(-9, -36), (9, -36), (6, -39), (-6, -39)], rgb("#a2504a"), .3, .97)
        return turn

    def fringe(self, locks, hair, width):
        """Front locks sit on the turned head and stop above the eyes."""
        for i, (y, drop) in enumerate(locks):
            path = [(1, y * .45, 10.4), (7.4, y * .9, 9.6), (10.3, y * 1.05, 5.4), (10.4, y * 1.2, drop)]
            path = [self.turn @ V(p) for p in path]
            self.lock(tuple(path[0]), [tuple(p) for p in path[1:]], width, hair[i % len(hair)], (.66, .71, .76)[i % 3], .42)

    def lock(self, start, path, width, colour, ident, flat=.5):
        """One tapering lock of hair. path: offsets from the head centre."""
        pts = [start] + path
        n = len(pts)
        w = [width * k for k in ([.75, 1.0, .72, .04] if n == 4 else [.7, 1.0, .9, .6, .03] if n == 5 else [.8, .9, .03])]
        tube(self.hair, [(*(self.head + V(p)), q) for p, q in zip(pts, w)], colour, ident, sides=10, flat=flat)

    def finish(self):
        smooth = [(self.skin, "skin", .05), (self.cloth, "cloth", .28), (self.metal, "metal", .22), (self.hair, "hair", .08)]
        out = [h.build(n, lib.flat_material(n, g, .5, .55, .14 if n == "skin" else 0), True) for h, n, g in smooth if h.v]
        out.append(self.face.build("face", lib.flat_material("face", 0, .5, 1.0, .12)))
        return out


def cape(fig, root_a, root_b, length, spread, colour, lining, trim, emblem=None, lift=.5, waves=3.0, ident=.12):
    """Hangs between two shoulder points and streams behind."""
    a, b, wind, sway = V(root_a), V(root_b), fig.p["wind"], fig.p["sway"]
    r = random.Random(3)

    def at(u, v):
        top = a.lerp(b, u) + V((-5 * math.sin(u * math.pi), 0, 2.5 * math.sin(u * math.pi)))
        s = u * 2 - 1
        ripple = math.sin(u * math.pi * waves + v * 2.2 + sway) * (1.2 + 5 * v) + math.sin(v * 7 + u * 3 + sway * 1.7) * 2.6 * v
        back = length * (v * (.55 + .45 * wind) - .1 * v * v)
        ragged = (math.sin(u * 23) * 2.5 + math.sin(u * 41) * 1.5) * (v > .96)
        return top + V((-back + ragged, s * spread * v ** .8 + ripple * .35, -length * (1 - lift * wind) * v * (1 - .25 * v) + ripple))

    def dye(u, v):
        if v > .93 or u < .035 or u > .965:
            return trim
        if emblem and emblem(u, v):
            return trim
        return tint(r, colour, .025)
    sheet(fig.cloth, at, 60, 48, dye, ident)


def pole(heap, a, b, radius, colour, ident):
    a, b = V(a), V(b)
    tube(heap, [(*a, radius), (*a.lerp(b, .5), radius), (*b, radius)], colour, ident, sides=8, per=2)


def lancer(pose=None):
    c = dict(skin=rgb("#f6cda8"), coat=rgb("#efe6d0"), trouser=rgb("#8f8a86"), boot=rgb("#8a5b3a"), leather=rgb("#6d4630"), trim=rgb("#e0ad4a"),
             plate=rgb("#e9e4d6"), glove=rgb("#5d4334"), seed=5)
    f = Figure({**GUARD_LANCE, **(pose or {})}, c)
    teal, deep, ivory = rgb("#35a79c"), rgb("#1c6d70"), rgb("#efe6d0")
    f.legs()
    f.torso()
    f.skirt(15, [(.5, 2.2, 1), (2.3, 3.9, 2), (4.0, 5.7, 3)], ivory, deep)
    # Teal tabard at the front.
    f.skirt(20, [(-.42, .42, 4)], teal, c["trim"])
    ch = f.chest
    near, far = ch + V((2, -11.5, 6)), ch + V((2, 11.5, 6))
    fh = f.arm(1, far, f.p["far_hand"], (-.6, .8, -.5), ivory, .02)
    nh = f.arm(-1, near, f.p["near_hand"], (-.2, -.8, -.7), ivory, .04)
    f.pauldron(near + V((0, -1, 1)), -1, c["plate"], teal)
    f.pauldron(far + V((0, 1, 1)), 1, c["plate"], teal)
    cape(f, ch + V((-2, -11, 9)), ch + V((-2, 11, 9)), 56, 17, teal, deep, ivory,
         lambda u, v: .10 < abs(u - .5) + abs(v - .72) * .9 < .15 or abs(v - .86) < .012, lift=.52)
    # A soft hood gathered round the neck.
    for t in range(16):
        a = math.tau * t / 16
        ball(f.cloth, ch + V((1 + math.cos(a) * 7.2, math.sin(a) * 8.6, 11.5 + math.cos(a) * -1.5)), (3.8, 3.8, 3.0), teal, .13, rings=8, sides=10)
    ball(f.metal, ch + V((9.5, -1, 9)), (1.8, 2.2, 2.2), c["trim"], .99)
    f.face_parts(rgb("#1fb3a6"), rgb("#3f8f8b"))
    hair = [rgb(x) for x in ("#7ddcd0", "#62c9bf", "#94e8dc", "#4fb3ac")]
    r = random.Random(8)
    ball(f.hair, f.head + V((-1.6, 0, 2.0)), (10.0, 9.8, 10.0), hair[1], .70, None, lambda v: V((v.x if v.x < .2 else v.x * .82, v.y, v.z if v.z > -.3 else v.z * .8)))
    # Fringe, side locks, crown.
    f.fringe(((-7.6, 0), (-5, 2.6), (-2.2, 1.2), (.6, 3.4), (3.6, 1.6), (6.8, 0)), hair, 2.7)
    for s in (-1, 1):
        q = [f.turn @ V(p) for p in ((3, s * 8.0, 6), (5.4, s * 9.6, 0), (4.6, s * 9.8, -8), (6.0, s * 9.0, -15))]
        f.lock(tuple(q[0]), [tuple(p) for p in q[1:]], 2.0, hair[0], .80, .5)
        f.lock((0, s * 9, 7), [(0, s * 10.6, -1), (-2, s * 10, -9), (-1, s * 9, -14)], 2.8, hair[3], .86, .5)
    for i in range(9):
        a = -1.3 + 2.6 * i / 8
        f.lock((4, math.sin(a) * 6, 10.5), [(-3, math.sin(a) * 9, 12), (-10, math.sin(a) * 7, 8), (-13, math.sin(a) * 2, 6)], 2.7, r.choice(hair), .64 + (i % 4) * .036, .5)
    # The long tail, streaming with the wind.
    w, s = f.p["wind"], f.p["sway"]
    tie = V((-13, 0, 7))
    ball(f.metal, f.head + tie, (3.2, 3.6, 3.6), c["trim"], .99)
    for i in range(13):
        dy, dz, ln = r.uniform(-4, 4), r.uniform(-4, 5), r.uniform(.72, 1.08)
        path = [(-20, dy * .6, 12 + dz * .5), (-30 * ln - 2 * w, dy * 1.4 + math.sin(s + i) * 2, 9 + dz), (-42 * ln * (.6 + .4 * w), dy * 2 + math.sin(s + i) * 3, 1 + dz * 1.6 - 10 * (1 - w)),
                (-52 * ln * (.55 + .45 * w), dy * 2.6, -5 + dz * 2.6 + math.sin(s * 1.3 + i) * 3 - 16 * (1 - w))]
        f.lock(tuple(tie), path, r.uniform(3.0, 4.4), r.choice(hair), .64 + (i % 5) * .036, .55)
    # The lance, through both hands.
    d = (nh - fh).normalized()
    butt, neck = fh - d * 34, nh + d * 30
    pole(f.cloth, butt, neck, 1.5, rgb("#4b3a33"), .65)
    pole(f.metal, butt, butt + d * 6, 2.2, c["trim"], .95)
    pole(f.metal, neck - d * 3, neck + d * 4, 2.8, c["trim"], .95)
    side = d.cross(V((0, 1, 0))).normalized()
    flat = V((0, 1, 0))
    steel, edge, glowing = rgb("#cfeef0"), rgb("#f4ffff"), rgb("#54d6c8")

    def blade(points, base, colour, ident, thick=1.6):
        verts = [base + d * x + side * y for x, y in points]
        mid = sum(verts, V((0, 0, 0))) / len(verts)
        n = len(verts)
        f.metal.add(verts + [mid + flat * thick, mid - flat * thick], [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)], colour, ident)
    blade([(2, 0), (8, 6.2), (15, 4.6), (44, 0), (15, -4.6), (8, -6.2)], neck, steel, .90)
    blade([(12, 0), (17, 1.5), (34, 0), (17, -1.5)], neck, glowing, .5 + .1, 2.3)
    for s2 in (-1, 1):
        blade([(0, s2 * 1.5), (3, s2 * 9), (13, s2 * 11.5), (7, s2 * 5), (6, s2 * 2)], neck, c["trim"], .97)
    return f


def swordsman(pose=None):
    c = dict(skin=rgb("#eebb90"), coat=rgb("#3d3a45"), trouser=rgb("#4a4552"), boot=rgb("#6b4029"), leather=rgb("#7a4b2c"), trim=rgb("#e89a35"),
             plate=rgb("#5a5866"), glove=rgb("#4a352c"), seed=6)
    f = Figure({**GUARD_SWORD, **(pose or {})}, c)
    amber, ivory, steel = rgb("#e0842a"), rgb("#efe5d0"), rgb("#55545f")
    f.legs()
    f.torso()
    f.skirt(13, [(.45, 2.1, 1), (2.2, 4.0, 2), (4.1, 5.8, 3)], rgb("#45414d"), amber)
    ch = f.chest
    near, far = ch + V((2, -12, 6)), ch + V((2, 12, 6))
    # Breastplate.
    ball(f.metal, ch + V((3.0, 0, 0)), (9.8, 11.6, 10.5), steel, .88)
    ball(f.metal, ch + V((3.4, 0, -4)), (9.8, 11.4, 2.2), amber, .92)
    fh = f.arm(1, far, f.p["far_hand"], (-.3, .9, -.5), c["coat"], .02)
    nh = f.arm(-1, near, f.p["near_hand"], (-.5, -.8, -.4), c["coat"], .04)
    f.pauldron(near + V((0, -1, 1)), -1, steel, amber)
    f.pauldron(far + V((0, 1, 1)), 1, steel, amber)
    cape(f, ch + V((-2, -11, 9)), ch + V((-2, 11, 9)), 50, 18, ivory, rgb("#c9b48e"), amber,
         lambda u, v: abs(abs(u - .5) * 1.1 + (v - .62)) < .05 and abs(u - .5) < .3 or abs(v - .85) < .014, lift=.55, waves=3.5)
    for t in range(16):
        a = math.tau * t / 16
        ball(f.cloth, ch + V((1 + math.cos(a) * 7.4, math.sin(a) * 9, 11 + math.cos(a) * -1.8)), (4.2, 4.2, 3.2), ivory, .13, rings=8, sides=10)
    f.p.setdefault("look", -.95)
    f.p.setdefault("nod", -.34)
    f.face_parts(rgb("#e08a2a"), rgb("#8f3f1c"))
    hair = [rgb(x) for x in ("#f08a35", "#df7427", "#fba050", "#c95f1f")]
    r = random.Random(11)
    ball(f.hair, f.head + V((-1.6, 0, 2.2)), (9.8, 9.6, 9.6), hair[1], .70, None, lambda v: V((v.x if v.x < .2 else v.x * .82, v.y, v.z if v.z > -.3 else v.z * .8)))
    f.fringe(((-8.0, 1), (-5.2, 4.2), (-2.4, 2.4), (.8, 4.6), (4, 2.6), (6.6, 2)), hair, 3.0)
    for i in range(26):
        a, e = r.uniform(1.2, 5.1), r.uniform(-.25, 1.35)
        v = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        out = v + V((-.55 * f.p["wind"], 0, .25))
        ln = r.uniform(9, 15)
        f.lock(tuple(v * 7.5), [tuple(v * 10.5 + V((0, 0, 1))), tuple(v * 11 + out * ln * .5 + V((0, 0, 1.5))), tuple(v * 11 + out * ln + V((0, 0, -1)))],
               r.uniform(3.2, 4.4), r.choice(hair), .64 + (i % 5) * .036, .6)
    # The broad sword.
    aim = V(f.p.get("aim", (1, -.05, -.16))).normalized()
    side = aim.cross(V((0, 1, 0))).normalized()
    flat = V((0, 1, 0))
    pole(f.cloth, nh - aim * 11, nh + aim * 5, 1.7, rgb("#4a2f26"), .65)
    ball(f.metal, nh - aim * 12, (2.6, 2.6, 2.6), c["trim"], .95)
    g = nh + aim * 6
    pole(f.metal, g - side * 9, g + side * 9, 2.0, c["trim"], .95)
    ball(f.metal, g, (3, 3, 3), rgb("#ffcf6a"), .99)

    def blade(points, colour, ident, thick):
        verts = [g + aim * x + side * y for x, y in points]
        mid = sum(verts, V((0, 0, 0))) / len(verts)
        n = len(verts)
        f.metal.add(verts + [mid + flat * thick, mid - flat * thick], [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)], colour, ident)
    blade([(1, 4.2), (46, 5.4), (60, 0), (46, -5.4), (1, -4.2)], rgb("#f3dcb0"), .90, 1.5)
    blade([(3, 1.8), (44, 2.2), (52, 0), (44, -2.2), (3, -1.8)], rgb("#f0953a"), .60, 2.2)
    return f


def idle(t):
    s = math.sin(math.tau * t)
    return dict(hip=(0, 0, 44 + s * .5), chest=(8, 0, 66 + s), head=(15, -1, 87 + s * 1.3), wind=.55 + .06 * s, sway=math.tau * t,
                near_foot=(23, -10, 5), far_foot=(-26, 5, 5), dz=s)


def run(t):
    a = math.tau * t

    def foot(phase, y):
        return (27 * math.cos(phase) + 1, y, 6 + 17 * max(0, -math.sin(phase))), .75 * max(0, -math.sin(phase + .5))
    (nf, np_), (ff, fp) = foot(a, -7), foot(a + math.pi, 6)
    bob = abs(math.sin(a)) * 3.2
    return dict(hip=(2, 0, 44 + bob), chest=(17, 0, 64 + bob), head=(28, -1, 83 + bob), near_foot=nf, far_foot=ff, near_pitch=np_, far_pitch=fp,
                wind=1.12, sway=a, dz=bob - 1, dx=7)


def merge(base, move, hands):
    """Hands ride with the chest, plus whatever the action adds."""
    pose = {**base, **move}
    dx, dz = move.get("dx", 0), move.get("dz", 0)
    for name in ("near_hand", "far_hand"):
        x, y, z = base[name]
        ax, ay, az = hands.get(name, (0, 0, 0))
        pose[name] = (x + dx + ax, y + ay, z + dz + az)
    if "aim" in hands:
        pose["aim"] = hands["aim"]
    return pose


def frames(kind):
    """Sixteen poses: four of rest, eight of running, four of striking."""
    lance = kind == "lancer"
    base = GUARD_LANCE if lance else GUARD_SWORD
    out = [merge(base, idle(k / 4), {}) for k in range(4)]
    for k in range(8):
        s = math.sin(math.tau * k / 8)
        hands = dict(near_hand=(-4 + 2 * s, 0, 3), far_hand=(-4 + 2 * s, 0, 3))
        if not lance:
            hands["aim"] = (.8, -.35, .1 + .08 * s)
        out.append(merge(base, run(k / 8), hands))
    lunge = dict(hip=(8, 0, 38), chest=(24, 0, 57), head=(35, -1, 75), near_foot=(38, -10, 5), far_foot=(-38, 5, 5), wind=1.2, dx=8, dz=-6)
    back = dict(hip=(-7, 0, 42), chest=(-4, 0, 65), head=(5, -1, 86), near_foot=(22, -10, 5), far_foot=(-32, 5, 5), wind=.7)
    if lance:
        out += [merge(base, back, dict(near_hand=(-20, 0, 4), far_hand=(-22, 0, 4))), merge(base, lunge, dict(near_hand=(18, 0, 4), far_hand=(20, 0, 4))),
                merge(base, {**lunge, "sway": 1.5}, dict(near_hand=(14, 0, 3), far_hand=(15, 0, 3))), merge(base, {**idle(0), "wind": .9}, {})]
    else:
        out += [merge(base, back, dict(near_hand=(-26, 2, 42), far_hand=(-22, 6, 40), aim=(-.55, -.1, .8))),
                merge(base, lunge, dict(near_hand=(4, 0, 14), far_hand=(4, 0, 13), aim=(.8, -.45, .3))),
                merge(base, {**lunge, "sway": 1.5}, dict(near_hand=(2, 0, -2), far_hand=(1, 0, -2), aim=(.86, -.3, -.42))), merge(base, {**idle(0), "wind": .9}, {})]
    return out


FIGURES = {"lancer": lancer, "blade": swordsman}

if __name__ == "__main__":
    from guardian import ground
    lib.reset()
    lib.sun()
    for i, make in enumerate((lancer, swordsman)):
        for ob in make().finish():
            ob.rotation_euler.z = math.radians(-22)
            ob.location.x = -75 + i * 150
    ground()
    lib.camera(0, 36, 330, 150, 4, math.radians(33))
    lib.render(sys.argv[1], 24)
