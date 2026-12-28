"""The trial arena. Layers: `ground` (floor, back and side ruins), `front` (what stands nearer than the fighters),
and one picture per removable obstacle, whose footprints match the colliders in Boot.tscn.

    python arena.py <layer> <out.exr> [px_per_m] [samples] [cx cy width height]
"""
import sys, math
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate
from shapely.ops import split, unary_union
import kit as K
from kit import rng, noise, smooth, rot

RING = (12.0, -7.5)
RING_R = 3.55


def mats():
    return dict(
        floor=K.stone("floor", ("#78737a", "#99928f", "#b6ada0", "#d8cdb6"), moss=0.42, floor=True),
        ring=K.stone("ring", ("#807a7e", "#a39b95", "#c0b4a2", "#ddceb0"), moss=0.30, floor=True),
        wall=K.stone("wall", ("#747180", "#9d979c", "#c3bbb0", "#e6dbc4"), moss=0.60),
        trim=K.stone("trim", ("#7a7780", "#a39d9c", "#c7beb0", "#e8decb"), moss=0.50),
        moss=moss_ground(),
        blade=K.foliage("blade", ("#4c7030", "#6f9438", "#9db646", "#c8d66a"), 0.45),
        ivy=K.foliage("ivy", ("#2f5a35", "#4d8236", "#84ac3e", "#c0d45c"), 0.35),
        dark=K.foliage("dark", ("#1f4038", "#2f5c3c", "#4f8040", "#86a648"), 0.25),
        petal=K.plain("petal", "#fffbe8", emit=0.12, noise_amt=0.02), heart=K.plain("heart", "#f0c040"),
        cloth=cloth(), gold=K.plain("gold", "#d9a441", 0.4, 0.3), wood=K.plain("wood", "#6b4630"),
        crystal=K.crystal("crystal"),
    )


def moss_ground():
    n = K.Nodes("mossground"); pos = n("NewGeometry", _out="Position")
    a = n("TexNoise", Vector=pos, Scale=1.3, Detail=5.0, Roughness=0.65)
    b = n("TexNoise", Vector=pos, Scale=11.0, Detail=3.0)
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", a, 0.65), n.math("MULTIPLY", b, 0.35)),
                 [(0.32, "#5b5638"), (0.42, "#5f7434"), (0.52, "#83993d"), (0.66, "#aebb55")])
    bump = n("Bump", Strength=0.8, Distance=0.04, Height=n("TexNoise", Vector=pos, Scale=26.0, Detail=4.0))
    return n.done(n("BsdfDiffuse", Color=col, Normal=bump), n("Value"))


def cloth():
    n = K.Nodes("cloth"); uv = n("NewGeometry", _out="Position")
    weave = n("TexNoise", Vector=n("VectorMath", _set={"operation": "MULTIPLY"}, i0=uv, i1=(9, 9, 1.5)), Scale=2.0, Detail=5.0)
    col = n.ramp(weave, [(0.3, "#6e2433"), (0.5, "#94313c"), (0.7, "#b34a48")])
    s = n("MixShader", Fac=0.25, i1=n("BsdfDiffuse", Color=col), i2=n("BsdfTranslucent", Color=col))
    return n.done(s)


# ---------------------------------------------------------------- floor
def slab(soup, poly, top, rough=0.012, tilt=0.010):
    """One flagstone: a worn outline, a soft edge and a slightly uneven seat."""
    poly = poly.buffer(-0.03, join_style=2).buffer(0.03, quad_segs=2)
    if poly.is_empty or poly.geom_type != "Polygon" or poly.area < 0.012:
        return
    ring = poly.exterior.segmentize(0.10)
    xy = np.array(ring.coords)[:-1]
    if poly.exterior.is_ccw is False:
        xy = xy[::-1]
    c = xy.mean(0); d = xy - c
    wear = (noise(xy[:, 0], xy[:, 1], 0.16, 2, 3) - 0.5) * 2 * rough
    xy = c + d * (1 + wear / np.maximum(np.linalg.norm(d, axis=1), .1))[:, None]
    soft = 0.022
    inner = np.array(Polygon(xy).buffer(-soft, join_style=2).exterior.coords)[:-1] if Polygon(xy).is_valid else None
    tx, ty = rng.normal(0, tilt, 2)
    z = lambda p, h: top + h + (p[:, 0] - c[0]) * tx + (p[:, 1] - c[1]) * ty
    k = len(xy); shrink = c + (xy - c) * (1 - soft / np.maximum(np.linalg.norm(xy - c, axis=1), .1))[:, None]
    v = np.r_[np.c_[xy, np.full(k, -0.2)], np.c_[xy, z(xy, -0.018)], np.c_[shrink, z(shrink, 0)]]
    f = [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)] + \
        [[k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i] for i in range(k)] + [[2 * k + i for i in range(k)]]
    soup.add(v, f)


def crack(poly):
    """Splits a flagstone along a wandering line."""
    c = poly.centroid; a = rng.uniform(0, math.pi); L = 3.0
    t = np.linspace(-1, 1, 15); off = np.cumsum(rng.normal(0, .035, 15)); off -= off[7]
    pts = np.c_[c.x + t * L * math.cos(a) - off * math.sin(a), c.y + t * L * math.sin(a) + off * math.cos(a)]
    try:
        return [g.buffer(-0.007) for g in split(poly, LineString(pts)).geoms]
    except Exception:
        return [poly]


def sector(r0, r1, a0, a1, gap=0.018):
    k = max(3, int((a1 - a0) * r1 / 0.10))
    a = np.linspace(a0, a1, k)
    p = np.r_[np.c_[r1 * np.cos(a), r1 * np.sin(a)], np.c_[r0 * np.cos(a[::-1]), r0 * np.sin(a[::-1])]] if r0 > 0 else \
        np.r_[np.c_[r1 * np.cos(a), r1 * np.sin(a)], [[0, 0]]]
    return translate(Polygon(p + RING), 0, 0).buffer(-gap)


def floor(M):
    flags, ring = K.Soup(), K.Soup()
    hole = Point(*RING).buffer(RING_R + 0.02, quad_segs=48)
    ang = math.radians(-17); ca, sa = math.cos(ang), math.sin(ang)
    def bend(u, v):
        x, y = 12 + u * ca - v * sa, -7.5 + u * sa + v * ca
        return x + (noise(x, y, 2.6, 2, 1) - .5) * 0.75, y + (noise(x, y, 2.6, 2, 2) - .5) * 0.75
    v = -21.0
    while v < 21:
        dv = rng.choice([.72, .95, 1.2, 1.42], p=[.2, .3, .3, .2])
        u = -25 + rng.uniform(0, 1.5)
        while u < 25:
            du = dv * rng.uniform(.8, 1.75)
            cells = [(u, v, du, dv)]
            r = rng.random()
            if r < .13: cells = [(u, v, du, dv * .45), (u, v + dv * .45, du, dv * .55)]
            elif r < .24: cells = [(u, v, du * .4, dv), (u + du * .4, v, du * .6, dv)]
            for (a, b, w, h) in cells:
                q = [(a, b), (a + w, b), (a + w, b + h), (a, b + h)]
                p = Polygon([bend(*c) for c in q])
                if not p.is_valid or not (-9.5 < p.centroid.x < 33.5 and -23 < p.centroid.y < 9): continue
                p = p.buffer(-rng.uniform(.012, .034)).difference(hole)
                if p.is_empty: continue
                if rng.random() < .3 and p.geom_type == "Polygon":
                    c = np.array(p.exterior.coords)[rng.integers(len(p.exterior.coords) - 1)]
                    p = p.difference(Point(*c).buffer(rng.uniform(.10, .28), quad_segs=2))
                bits = [p] if p.geom_type == "Polygon" else list(getattr(p, "geoms", []))
                top = rng.normal(0, .012)
                for g in bits:
                    for h_ in (crack(g) if rng.random() < .20 and g.area > .5 else [g]):
                        slab(flags, h_, top + rng.normal(0, .003))
            u += du
        v += dv
    for r0, r1, k, up in ((.0, 1.02, 0, .0), (1.02, 1.17, 8, .012), (1.17, 1.85, 11, .0), (1.85, 2.62, 17, .006), (2.62, 2.76, 20, .018), (2.76, RING_R, 23, .0)):
        cuts = np.linspace(0, 2 * math.pi, k + 1) + .2
        if k: cuts[1:-1] += rng.normal(0, .035, k - 1)
        for a0, a1 in zip(cuts, cuts[1:]):
            s = sector(r0, r1, a0, a1)
            for g in (crack(s) if rng.random() < .16 else [s]):
                if g.geom_type == "Polygon": slab(ring, g, up + rng.normal(0, .005), .008, .003)
    # The mark in the middle: a shard split in two, let into a round stone.
    shard = [translate(rotate(Polygon(p), 18, origin=(0, 0)), *RING) for p in
             ([(-.05, .84), (-.05, -.84), (-.42, .12)], [(.05, .84), (.42, .12), (.05, -.84)], [(-.60, .16), (-.50, .40), (-.76, .22)], [(.60, .16), (.76, .22), (.50, .40)])]
    disc = Point(*RING).buffer(.99, quad_segs=32)
    for i, s in enumerate(shard): slab(ring, s, .012, .002, .002)
    left = disc.difference(unary_union([s.buffer(.035, join_style=2) for s in shard]))
    cutline = translate(rotate(box(-.018, -1.2, .018, 1.2), 18, origin=(0, 0)), *RING)
    # A ring-shaped face can't have a hole here, so it is cut where the shard is.
    for g in getattr(left.difference(cutline), "geoms", [left]): slab(ring, g, .0, .002, .002)
    flags.build("flags", M["floor"]); ring.build("ring", M["ring"])

    x, y = np.meshgrid(np.arange(-10, 34, .05), np.arange(-23.5, 9.5, .05))
    h = green(x, y); z = -.075 + .15 * h + .02 * (noise(x, y, .12, 2, 8) - .5)
    w, k = x.shape[1], x.shape[0]
    i = np.arange((k - 1) * (w - 1)); i = i + i // (w - 1)
    K.tris("mossbed", np.c_[x.ravel(), y.ravel(), z.ravel()], np.c_[i, i + 1, i + w + 1, i + w], M["moss"], True)
    p = np.c_[rng.uniform(-9, 33, 300000), rng.uniform(-23, 9, 300000)]
    g = green(p[:, 0], p[:, 1]); keep = rng.random(len(p)) < smooth(.42, .85, g) * .55 + .012 * (g > .2); p, g = p[keep], g[keep]
    K.grass("tufts", np.c_[p, -.075 + .15 * g - .01], .05 + .13 * g * rng.uniform(.5, 1.3, len(g)), M["blade"])


def green(x, y):
    """0..1: where moss and grass have taken the floor. Thick at the walls, thin in the middle of the fight."""
    edge = np.minimum(np.minimum(x - .5, 23.5 - x), np.minimum(-.5 - y, y + 14.5))
    n = noise(x, y, 2.3, 4, 5)
    fine = noise(x, y, .45, 2, 6)
    level = .600 - .20 * smooth(1.9, -.4, edge) - .10 * smooth(-1, -4, edge)
    g = smooth(level, level + .13, n * .82 + fine * .18)
    r = np.hypot(x - RING[0], y - RING[1])
    return g * smooth(2.6, 4.2, r) + .0


# ---------------------------------------------------------------- ruins
def course_wall(S, a, b, height, depth=.5, broken=.35, course=.34):
    """A dry wall of dressed stones from a to b whose top has fallen unevenly."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L
    R = rot(0, 0, math.atan2(d[1], d[0])); z = 0; row = 0
    while z < height + .2:
        h = course * rng.uniform(.85, 1.15); s = -rng.uniform(0, .4)
        while s < L:
            w = rng.uniform(.42, .85); e = min(s + w, L); s0 = max(s, 0); m = (s0 + e) / 2
            p = a + d * m
            top = height * (1 - broken + 2 * broken * noise(p[0] * 1.0, p[1] * 1.0 + 40, 1.1, 2, 11)) if broken else height
            if z + h * .6 < top and e - s0 > .12:
                block(S, (p[0], p[1], z + h / 2), (e - s0 - .02, depth * rng.uniform(.93, 1.05), h - .015), R @ rot(*rng.normal(0, .012, 3)))
            s += w
        z += h; row += 1


block = K.block


def column(S, T, x, y, h, w=.95, broken=True, r=0.0):
    R = rot(0, 0, r)
    block(T, (x, y, .17), (w * 1.38, w * 1.38, .34), R, .07); block(T, (x, y, .43), (w * 1.18, w * 1.18, .18), R, .07)
    z = .52
    while z < h:
        c = rng.uniform(.38, .52); last = z + c >= h
        if last and broken:
            for i in range(3):
                block(S, np.array([x, y, z + .16]) + R @ [rng.uniform(-.28, .28) * w, rng.uniform(-.28, .28) * w, 0], (w * .5, w * .5, rng.uniform(.25, .5)), R @ rot(*rng.normal(0, .12, 3)), .3)
        else:
            f = rng.uniform(.35, .65); g = rng.uniform(.4, .6)
            for sx in (0, 1):
                ww = w * (f if sx == 0 else 1 - f); cx = -w / 2 + ww / 2 if sx == 0 else w / 2 - ww / 2
                for sy in (0, 1):
                    dd = w * (g if sy == 0 else 1 - g); cy = -w / 2 + dd / 2 if sy == 0 else w / 2 - dd / 2
                    block(S, np.array([x, y, z + c / 2]) + R @ [cx, cy, 0], (ww - .012, dd - .012, c - .012), R @ rot(*rng.normal(0, .008, 3)), .11)
        z += c
    if not broken:
        block(T, (x, y, z + .08), (w * 1.16, w * 1.16, .16), R, .07); block(T, (x, y, z + .29), (w * 1.36, w * 1.36, .26), R, .08)
        z += .42
    return z


def arch(S, T, a, b, spring, depth=.72):
    """Two columns' worth of span joined by wedge stones, with a course of wall on top."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; mid = (a + b) / 2
    R = rot(0, 0, math.atan2(d[1], d[0])); r = L / 2; k = 11
    for i in range(k):
        t = math.pi * (i + .5) / k; rr = r + .24
        w = (r + .24) * math.pi / k - .02
        c = np.array([mid[0] + d[0] * rr * math.cos(t), mid[1] + d[1] * rr * math.cos(t), spring + rr * math.sin(t)])
        block(T, c, (.48, depth, w), R @ rot(0, -t, 0), .10)
    for i in range(24):  # rubble fill above the shoulders
        u = rng.uniform(-1, 1) * (r + .3); hh = math.sqrt(max(0, (r + .5) ** 2 - u * u))
        z = spring + rng.uniform(hh, r + .75)
        if z < spring + hh + .05 or z > spring + r + .7: continue
        block(S, (mid[0] + d[0] * u, mid[1] + d[1] * u, z), (.5, depth * .92, .34), R, .12)


def rubble(S, x, y, n, spread, size=(.2, .55)):
    for _ in range(n):
        s = rng.uniform(*size); a = rng.uniform(0, 6.3); d = spread * abs(rng.normal(0, .6))
        block(S, (x + d * math.cos(a), y + d * math.sin(a) * .7, s * .28), (s * rng.uniform(.8, 1.5), s, s * rng.uniform(.6, .9)), rot(rng.normal(0, .18), rng.normal(0, .18), rng.uniform(0, 3)), .25)


class Ivy:
    def __init__(self): self.p, self.n, self.s, self.d = [], [], [], []
    def strand(self, start, normal, drop, size=.10, sway=.5):
        normal = np.array(normal, float); side = np.cross([0, 0, 1], normal); p = np.array(start, float); t = 0
        phase = rng.uniform(0, 6)
        while t < drop and p[2] > .03:
            for _ in range(2):
                q = p + side * rng.normal(0, .055) + normal * rng.uniform(.01, .10)
                self.p.append(q); self.n.append(normal + [0, 0, .55]); self.s.append(size * rng.uniform(.65, 1.35) * (1 - .35 * t / drop)); self.d.append([0, 0, -1])
            p = p + [0, 0, -.052] + side * .03 * sway * math.sin(phase + t * 3.1); t += .052
    def hang(self, a, b, z, normal, drop, count, size=.10):
        for u in rng.uniform(0, 1, count):
            q = np.array(a, float) * (1 - u) + np.array(b, float) * u
            self.strand((q[0], q[1], z), normal, drop * rng.uniform(.25, 1.0) * (.5 + noise(u * 5 + a[0], a[1], 1, 1)), size)
    def heap(self, c, r, count, size=.11, flat=.6):
        d = rng.normal(0, 1, (count, 3)); d[:, 2] = np.abs(d[:, 2]); d /= np.linalg.norm(d, axis=1, keepdims=True)
        rad = r * (.72 + .42 * noise(d[:, 0] * 3 + c[0], d[:, 1] * 3 + c[1], .8, 2, 4)) * rng.uniform(.8, 1.03, count)
        self.p.extend(np.array(c) + d * rad[:, None] * [1, 1, flat]); self.n.extend(d + [0, 0, .45]); self.s.extend(size * rng.uniform(.7, 1.3, count))
        t = np.c_[d[:, :2] * .6, np.full(count, -.8)]; self.d.extend(t)
    def build(self, name, mat, shape="ivy"):
        if self.p: K.leaves(name, self.p, self.n, np.array(self.s), mat, shape, self.d)


def banner(M, x, y, top, w=.95, h=2.3, facing=0.0):
    """Hanging cloth with real folds, a gold hem and a stitched shard."""
    nx, nz = 40, 90; R = rot(0, 0, facing)
    u, t = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(0, 1, nz))
    def lie(u, t):
        length = h * (1 - .20 * np.abs(u) * 2)
        yy = -.03 - .06 * np.sin(u * 15 + 1.2 * np.sin(t * 3)) * (.25 + t) - .05 * np.sin(t * 4 + u * 3) - .10 * t * t
        return np.stack([u * w * (1 - .05 * np.sin(t * 3)), yy, -t * length], -1)
    place = lambda p: p @ R.T + [x, y, top]
    i = np.arange((nz - 1) * (nx - 1)); i = i + i // (nx - 1)
    f = np.c_[i, i + 1, i + nx + 1, i + nx]
    K.tris("banner", place(lie(u, t).reshape(-1, 3)), f, M["cloth"], True)
    def strip(pts, width, lift=.012):
        pts = np.array(pts, float); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d * [w, h], axis=1, keepdims=True)
        s = np.c_[-d[:, 1] * h / w, d[:, 0] * w / h] * width / 2
        A, B = pts - s, pts + s; v = np.r_[lie(A[:, 0], A[:, 1]), lie(B[:, 0], B[:, 1])] - [0, lift, 0]; k = len(pts)
        K.tris("hem", place(v), np.array([[j, j + 1, k + j + 1, k + j] for j in range(k - 1)]), M["gold"], True)
    line = lambda a, b: np.linspace(a, b, 24)
    strip(line((-.46, 0), (-.46, .99)), .055); strip(line((.46, 0), (.46, .99)), .055)
    strip(line((-.48, .975), (0, .985)), .055); strip(line((0, .985), (.48, .975)), .055)
    for a, b in (((0, .20), (-.24, .40)), ((-.24, .40), (0, .68)), ((0, .68), (.24, .40)), ((.24, .40), (0, .20)), ((0, .27), (0, .60)), ((-.36, .36), (-.22, .60)), ((.36, .36), (.22, .60))):
        strip(line(a, b), .042, .016)
    rod = K.Soup(); a = np.linspace(0, 2 * math.pi, 13)[:-1]
    for x0, x1, r in ((-w * .62, w * .62, .035), (-w * .70, -w * .60, .065), (w * .60, w * .70, .065)):
        c = np.c_[np.zeros(12), r * np.cos(a), r * np.sin(a)]
        v = np.r_[c + [x0, -.05, .02], c + [x1, -.05, .02]] @ R.T + [x, y, top]
        rod.add(v, [[j, (j + 1) % 12, 12 + (j + 1) % 12, 12 + j] for j in range(12)] + [list(range(11, -1, -1)), list(range(12, 24))])
    rod.build("rod", M["gold"])


def crystals(M, x, y, z, h=1.25, count=5):
    S = K.Soup()
    for i in range(count):
        hh = h * (1 if i == 0 else rng.uniform(.3, .62)); r = hh * (.17 if i == 0 else .19); k = 6
        a = 2 * math.pi * i / max(1, count - 1) + .5; lean = 0 if i == 0 else rng.uniform(.25, .5); off = 0 if i == 0 else h * .17
        R = rot(0, 0, a) @ rot(0, lean, 0) @ rot(0, 0, rng.uniform(0, 1)); t = np.arange(k) * 2 * math.pi / k
        w = rng.uniform(.8, 1.15, k)
        ringv = lambda rr, zz: np.c_[rr * w * np.cos(t), rr * w * np.sin(t), np.full(k, zz)]
        v = np.r_[ringv(r * .72, -.1), ringv(r, hh * .55) + np.c_[np.zeros((k, 2)), rng.uniform(-.06, .06, k) * hh], [[r * .15, 0, hh]]]
        f = [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)] + [[k + j, k + (j + 1) % k, 2 * k] for j in range(k)]
        S.add(v @ R.T + [x + off * math.cos(a), y + off * math.sin(a), z], f)
    S.build("crystal", M["crystal"])
    import bpy
    L = bpy.data.lights.new("glow", "POINT"); L.energy, L.color, L.shadow_soft_size = 26 * h, (.25, .95, 1.0), .35
    o = bpy.data.objects.new("glow", L); o.location = (x, y - .45, z + h * .6); bpy.context.scene.collection.objects.link(o)


def flowers(M, spots):
    P, N, D, H = [], [], [], []
    for x, y, n, r in spots:
        for _ in range(n):
            a, d = rng.uniform(0, 6.3), r * math.sqrt(rng.random()); c = np.array([x + d * math.cos(a), y + d * math.sin(a) * .7, rng.uniform(.13, .27)])
            H.append(c + [0, -.004, .012])
            for j in range(5):
                t = j * 2 * math.pi / 5 + a; o = np.array([math.cos(t), math.sin(t) * .8, .15]); P.append(c + o * .036); D.append(o); N.append([0, -.6, 1.0])
    K.leaves("petals", P, np.array(N) * 6, .058, M["petal"], "round", np.array(D) * 5)
    K.leaves("hearts", H, np.tile([0, -3.6, 6.0], (len(H), 1)), .036, M["heart"], "round")


def bush(iv, x, y, r, z=0.0, leaf=.13, lumps=6):
    for _ in range(lumps):
        a = rng.uniform(0, 6.3); d = r * .6 * math.sqrt(rng.random()); s = r * rng.uniform(.45, .75)
        iv.heap((x + d * math.cos(a), y + d * math.sin(a) * .8, z + rng.uniform(0, .4) * r), s, int(420 * s * s / (leaf / .13) ** 2 * 2.4), leaf, .85)


def back_and_sides(M):
    S, T, iv, dk = K.Soup(), K.Soup(), Ivy(), Ivy()
    # Back wall, along the collider's inner edge (y = -0.5).
    for a, b, h in ((0, 2.3, .95), (3.7, 7.0, .8), (8.4, 11.2, 1.05), (12.8, 15.7, .85), (17.0, 20.2, 1.0), (21.6, 24.2, .8)):
        course_wall(S, (a, -.22), (b, -.22), h, .56, .42)
    cols = [(3.0, 0, 3.6, False), (7.7, .1, 2.5, True), (12.0, .15, 3.9, False), (16.4, .1, 3.9, False), (20.9, 0, 2.7, True)]
    for x, y, h, whole in cols:
        z = column(S, T, x, y, h, 1.02, not whole)
        iv.hang((x - .5, y - .53), (x + .5, y - .53), z - .1, (0, -1, 0), h * .75, 9); iv.heap((x + rng.uniform(-.2, .2), y - .1, z - .08), .55, 170)
        iv.hang((x - .53, y - .5), (x - .53, y + .4), z - .1, (-1, 0, 0), h * .55, 4)
    arch(S, T, (12.5, .15), (15.9, .1), 4.2)
    iv.hang((12.4, -.28), (16.0, -.28), 5.95, (0, -1, 0), 1.6, 26)
    # The gallery behind: taller, further away, half lost in leaves.
    for x, h, br in ((-1.6, 4.2, 0), (1.4, 4.6, 0), (5.4, 3.2, 1), (9.9, 5.0, 0), (14.2, 2.6, 1), (18.7, 5.2, 0), (22.6, 4.4, 0), (26, 3.8, 1)):
        z = column(S, T, x, 3.6 + rng.uniform(-.3, .3), h, 1.05, bool(br)); iv.hang((x - .5, 3.0), (x + .5, 3.0), z, (0, -1, 0), 2.4, 10); iv.heap((x, 3.5, z), .7, 230)
    arch(S, T, (-1.1, 3.6), (.9, 3.6), 4.9); arch(S, T, (19.2, 3.6), (22.1, 3.6), 5.1)
    course_wall(S, (-6, 3.2), (30, 3.2), 1.5, .6, .5)
    for i in range(3): course_wall(S, (4.0 + i * .25, 1.0 + i * .45), (11.2 - i * .25, 1.0 + i * .45), .28 + .24 * i, .5, .12, .26)
    # Sides.
    for x, sgn in ((.18, -1), (23.82, 1)):
        for a, b, h in ((-1.2, -3.4, .9), (-5.0, -8.1, .75), (-9.6, -12.4, .95)):
            course_wall(S, (x, a), (x, b), h, .56, .42)
        for y, h, whole in ((-4.2, 3.0, True), (-8.8, 2.5, sgn < 0), (-13.3, 1.9, False)):
            z = column(S, T, x + sgn * .25, y, h, 1.0, not whole); xx = x + sgn * .25
            iv.hang((xx - .5, y - .53), (xx + .5, y - .53), z - .1, (0, -1, 0), h * .8, 9); iv.heap((xx, y, z - .06), .55, 170)
            iv.hang((xx - sgn * .53, y - .5), (xx - sgn * .53, y + .5), z - .1, (-sgn, 0, 0), h * .7, 8)
        for y in (-1.5, -6.4, -11.0): iv.hang((x - .28 * -sgn, y - .8), (x - .28 * -sgn, y + .8), .95, (-sgn, 0, 0), .9, 12)
        for k in range(9):
            y = 1.5 - k * 2.1; bush(dk if k % 2 else iv, x + sgn * rng.uniform(1.4, 2.4), y, rng.uniform(.7, 1.2))
            bush(dk, x + sgn * rng.uniform(3.6, 5.6), y + .7, rng.uniform(1.2, 1.8), .4, .17)
    arch(S, T, (-.07, -8.4), (-.07, -4.7), 3.35)
    iv.hang((.32, -8.6), (.32, -4.4), 5.2, (1, 0, 0), 1.9, 26); iv.heap((-.05, -6.5, 5.5), .8, 260)
    # Pedestals with crystals stand outside the walls.
    for x, y in ((-1.3, -10.6), (25.3, -7.0), (9.9, 1.0), (22.6, .9)):
        block(T, (x, y, .25), (1.25, 1.25, .5), None, .07); block(S, (x, y, .72), (.98, .98, .46), rot(0, 0, .05), .12); crystals(M, x, y, .92, 1.3)
    banner(M, 3.0, -.62, 3.35, .95, 2.35); banner(M, 16.4, -.62, 3.6, .95, 2.45); banner(M, 24.05, -4.75, 2.9, .85, 2.0)
    for i in range(60):
        x = rng.uniform(-7, 31); bush(dk if i % 3 else iv, x, rng.uniform(1.5, 2.6) if i < 24 else rng.uniform(4.6, 7.5), rng.uniform(.5, .9) if i < 24 else rng.uniform(1.1, 1.9), 0 if i < 24 else .8, .13 if i < 24 else .18)
    for x in np.arange(.6, 24, 1.3):  # leaves spilling over the foot of the wall
        if rng.random() < .7: iv.heap((x + rng.uniform(-.4, .4), -.42, .02), rng.uniform(.25, .5), 90, .095)
        if rng.random() < .55: iv.hang((x - .5, -.52), (x + .5, -.52), .85, (0, -1, 0), .8, 9)
    for i in range(16): rubble(S, *((rng.uniform(-.5, 24), .9) if i < 8 else (rng.choice([-1., 25.]), rng.uniform(-14, 0))), 4, .7)
    flowers(M, [(rng.uniform(.8, 23), -.75 - rng.uniform(0, .25), 16, .45) for _ in range(9)] + [(x, rng.uniform(-13, -1.5), 14, .38) for x in (.85, .85, .9, 23.1, 23.15, 23.1)])
    S.build("blocks", M["wall"], .018); T.build("trim", M["trim"], .02)
    iv.build("ivy", M["ivy"]); dk.build("darkleaves", M["dark"], "round")


def front(M):
    """Everything nearer than the fighters: kept low, so nobody is hidden."""
    S, T, iv, dk = K.Soup(), K.Soup(), Ivy(), Ivy()
    for a, b, h in ((-.2, 3.2, .62), (4.6, 8.8, .42), (10.4, 13.2, .5), (15.0, 18.6, .42), (20.4, 24.2, .62)):
        course_wall(S, (a, -14.78), (b, -14.78), h, .56, .45, .3)
    for x, h in ((.0, 1.5), (24.0, 1.5), (9.6, .75), (14.2, .7)): column(S, T, x, -14.95, h, 1.0)
    for x, y in ((3.9, -15.4), (19.5, -15.4)):
        block(T, (x, y, .22), (1.2, 1.2, .44), None, .07); block(S, (x, y, .6), (.92, .92, .34), rot(0, 0, .06), .12); crystals(M, x, y, .74, 1.1)
    for x in np.arange(-6, 31, .95):
        if min(abs(x - 3.9), abs(x - 19.5)) > 1.0: bush(iv if rng.random() < .5 else dk, x, -15.9 - rng.uniform(0, .5), rng.uniform(.45, .75))
        bush(dk, x + .4, -17.6 - rng.uniform(0, .8), rng.uniform(.9, 1.4), 0, .16); bush(dk, x, -20.2, 1.7, 0, .2)
    for x in np.arange(0, 24, 1.1):
        if rng.random() < .6: iv.hang((x - .4, -15.08), (x + .4, -15.08), .55, (0, -1, 0), .5, 7); iv.heap((x, -14.8, .42), .3, 60, .09)
    flowers(M, [(rng.uniform(1, 23), -15.35, 16, .4) for _ in range(8)])
    S.build("blocks", M["wall"], .018); T.build("trim", M["trim"], .02)
    iv.build("ivy", M["ivy"]); dk.build("darkleaves", M["dark"], "round")


def canopy(M):
    """Trees out of view, which throw broken shade over the edges of the floor."""
    p = np.c_[rng.uniform(-14, 34, 16000), rng.uniform(-28, 8, 16000), rng.uniform(5.5, 8, 16000)]
    # Shade lands down-sun of the leaves; keep the middle of the arena sunny.
    lx, ly = p[:, 0] + p[:, 2] * .525, p[:, 1] + p[:, 2] * .525
    d = np.hypot((lx - 11.5) / 1.5, ly + 7.8)
    dens = smooth(.50, .60, noise(p[:, 0], p[:, 1], 2.6, 3, 21)) * smooth(4.2, 7.0, d)
    p = p[rng.random(len(p)) < dens * .8]
    ob = K.leaves("canopy", p, np.tile([0, 0, 6.0], (len(p), 1)), .42, M["dark"], "round", rng.normal(0, 1, (len(p), 3)))
    ob.visible_camera = ob.visible_diffuse = False


def obstacle(M, name):
    S, T, iv = K.Soup(), K.Soup(), Ivy()
    if name.startswith("pillar"):  # 1.5 x 1.5 m footprint at the origin
        block(T, (0, 0, .2), (1.5, 1.5, .4), None, .05); block(T, (0, 0, .5), (1.28, 1.28, .2), None, .06); z = .6
        for h in (.46, .42):
            for sx in (-1, 1):
                for sy in (-1, 1): block(S, (sx * .28, sy * .28, z + h / 2), (.55, .55, h - .012), rot(*rng.normal(0, .01, 3)), .13)
            z += h
        for i in range(4): block(S, (rng.uniform(-.38, .38), .25 + rng.uniform(-.1, .2), z + .1), (.4, .4, .32), rot(*rng.normal(0, .15, 3)), .3)
        crystals(M, 0, -.12, z - .05, 1.05); rubble(S, .45, -.62, 3, .3, (.14, .26))
        iv.hang((-.6, -.6), (.3, -.6), z, (0, -1, 0), 1.3, 11); iv.hang((-.6, -.5), (-.6, .4), z, (-1, 0, 0), 1.1, 7); iv.heap((-.42, -.3, z), .32, 90); iv.heap((-.6, -.66, .05), .3, 70)
    else:  # ledge, 4 x 0.5 m
        course_wall(S, (-2, 0), (2, 0), .95, .5, .38, .32); rubble(S, 1.7, -.1, 3, .15, (.14, .24))
        iv.hang((-1.9, -.27), (.4, -.27), .85, (0, -1, 0), .8, 18); iv.heap((-1.2, -.05, .8), .35, 110); iv.heap((-1.7, -.2, .05), .28, 70)
    S.build("blocks", M["wall"], .018); T.build("trim", M["trim"], .02); iv.build("ivy", M["ivy"])


if __name__ == "__main__":
    layer, out = sys.argv[1:3]; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 160; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 32
    view = [float(v) for v in sys.argv[5:9]] or [12, -7.5, 37.5, 17.6]
    K.reset(); M = mats(); s = K.bpy.context.scene
    if layer in ("ground", "all"):
        floor(M); back_and_sides(M)
        if layer == "ground": canopy(M)
    if layer in ("front", "all"):
        K.rng = rng; front(M)
        if layer == "all": canopy(M)
    if layer in ("pillar", "ledge"):
        obstacle(M, layer); view = [0, 0] + ([5.0, 4.0] if layer == "pillar" else [6.6, 3.4])
    K.shoot(out, view[:2], view[2], view[3], ppm, spp, layer != "ground" and layer != "all")
