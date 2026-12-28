"""Look sample: a corner of the opening town. The old gate and its guardian, a house, a market stall.

    python town.py <out.exr> [width_px] [samples] [evening]
"""
import sys, math
import numpy as np, bpy
from mathutils import Vector, Matrix
import kit as K, arena, guardian
from kit import rng, noise, rot, srgb


def mats():
    M = arena.mats()
    M.update(
        plaster=plaster(), timber=wood("timber", "#3f2a1e", "#6b4730", "#8a6240"), plank=wood("plank", "#6a4a30", "#9a7248", "#c09a68"),
        cobble=K.stone("cobble", ("#77707a", "#9c9491", "#bdb19f", "#dccfb2"), moss=0.25, floor=True),
        shingle=K.stone("shingle", ("#7a2f2c", "#a9493a", "#c8674a", "#e08d62"), moss=0.28, scan="seaside_rock", size=1.0),
        glass=K.plain("glass", "#35506e", 0.08, noise_amt=0.05), lit=K.plain("lit", "#ffc766", emit=2.2, noise_amt=0.1),
        iron=K.plain("iron", "#2c2b33", 0.4, 0.6), teal=cloth("teal", "#1f6f74", "#2f9a98"), cream=cloth("cream", "#cdb98d", "#f0e2bd"),
        red=cloth("red2", "#8c2f36", "#b84a44"), sheet=cloth("sheet", "#d9d5cc", "#f6f2e8"),
        bread=K.plain("bread", "#d08a3c"), apple=K.plain("apple", "#c43b2e", 0.35), green=K.plain("cab", "#8cae4a"),
        clay=K.plain("clay", "#b06a44"), straw=K.plain("straw", "#d9b463"), goat=K.plain("goat", "#e9e2d2", noise_amt=0.25),
        dark=M["dark"], horn=K.plain("horn", "#6b5a48"), water=K.plain("water", "#2f8f9a", 0.04, noise_amt=0.2),
        smoke=smoke(),
    )
    return M


def plaster():
    n = K.Nodes("plaster"); p = n("NewGeometry", _out="Position")
    big = n("TexNoise", Vector=p, Scale=0.9, Detail=6.0, Roughness=0.65)
    col = n.ramp(big, [(0.32, "#c4ab86"), (0.48, "#e3cfa6"), (0.68, "#f3e4c0")])
    low = n.ramp(n("SeparateXYZ", _out="Z", Vector=p), [(0.0, 1.0), (0.9, 0.0)])
    col = n.mix(n.math("MULTIPLY", low, 0.6), col, srgb("#8d8466"))
    ao = n("AmbientOcclusion", _out="AO", Distance=0.35)
    col = n.mix(n.ramp(ao, [(0.3, 0.7), (0.9, 0.0)]), col, srgb("#8a7590"))
    bump = n("Bump", Strength=0.5, Distance=0.02, Height=n("TexNoise", Vector=p, Scale=9.0, Detail=5.0))
    return n.done(n("BsdfDiffuse", Color=col, Normal=bump))


def wood(name, dark, mid, light):
    n = K.Nodes(name); p = n("NewGeometry", _out="Position"); isl = n.island()
    grain = n("TexNoise", Vector=n("VectorMath", _set={"operation": "MULTIPLY"}, i0=p, i1=(9, 9, 1.2)), Scale=2.2, Detail=6.0, Distortion=0.6)
    t = n.math("ADD", grain, n.math("MULTIPLY", n.math("SUBTRACT", isl, 0.5), 0.3))
    col = n.ramp(t, [(0.34, dark), (0.5, mid), (0.68, light)])
    soft = n("Bevel", Radius=0.02)
    edge = n.math("SUBTRACT", 1.0, n("VectorMath", _out="Value", _set={"operation": "DOT_PRODUCT"}, i0=soft, i1=n("NewGeometry", _out="Normal")))
    col = n.mix(n.math("MULTIPLY", edge, 2.0, True), col, srgb("#d9b98c"))
    bump = n("Bump", Strength=0.5, Distance=0.012, Height=grain)
    return n.done(n("BsdfDiffuse", Color=col, Normal=bump))


def cloth(name, a, b):
    n = K.Nodes(name); p = n("NewGeometry", _out="Position")
    w = n("TexNoise", Vector=p, Scale=14.0, Detail=5.0)
    big = n("TexNoise", Vector=p, Scale=2.0, Detail=2.0)
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", w, 0.4), n.math("MULTIPLY", big, 0.6)), [(0.36, a), (0.62, b)])
    return n.done(n("MixShader", Fac=0.3, i1=n("BsdfDiffuse", Color=col), i2=n("BsdfTranslucent", Color=col)))


def smoke():
    n = K.Nodes("smoke"); p = n("NewGeometry", _out="Position")
    v = n("VolumePrincipled", Color=(0.9, 0.88, 0.95, 1), Density=n.math("MULTIPLY", n.ramp(n("TexNoise", Vector=p, Scale=3.0, Detail=4.0), [(0.45, 0.0), (0.65, 1.0)]), 1.6))
    o = n.t.nodes.new("ShaderNodeOutputMaterial"); n.t.links.new(v, o.inputs["Volume"])
    return n.m


class Parts:
    """Boxes, tubes and balls gathered per material, then built in one go."""
    def __init__(self): self.soups = {}
    def s(self, m):
        return self.soups.setdefault(m, K.Soup())
    def box(self, m, c, size, r=None):
        h = np.array(size) / 2
        v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h
        if r is not None: v = v @ r.T
        self.s(m).add(v + c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    def tube(self, m, a, b, ra, rb=None, k=12):
        a, b = np.array(a, float), np.array(b, float); rb = ra if rb is None else rb
        d = b - a; d /= np.linalg.norm(d); u = np.cross(d, [0.3, 0.9, 0.2]); u /= np.linalg.norm(u); w = np.cross(d, u)
        t = np.arange(k) * 2 * math.pi / k; c = np.outer(np.cos(t), u) + np.outer(np.sin(t), w)
        self.s(m).add(np.r_[a + c * ra, b + c * rb], [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)] + [list(range(k - 1, -1, -1)), list(range(k, 2 * k))])
    def ball(self, m, c, size, k=10, lumpy=0.0):
        la = np.linspace(-math.pi / 2, math.pi / 2, k); lo = np.arange(k + 2) * 2 * math.pi / (k + 2)
        n = len(lo)
        v = np.array([[math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)] for a in la for o in lo])
        v = v * (1 + lumpy * rng.uniform(-1, 1, len(v)))[:, None] * np.array(size) / 2 + c
        self.s(m).add(v, [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)])
    def build(self, M, smooth=()):
        for m, s in self.soups.items():
            s.build(m, M[m], 0.012 if m in ("timber", "plank", "plaster") else 0.0, m in smooth)


def street(M, P):
    S = K.Soup()
    y = -9.0
    while y < 3.0:
        x = -10 + rng.uniform(0, .4)
        h = rng.uniform(.34, .46)
        while x < 11:
            w = rng.uniform(.34, .62)
            c = np.array([x + w / 2, y + h / 2]) + [(noise(x, y, 1.5, 2, 1) - .5) * .25, (noise(x, y, 1.5, 2, 2) - .5) * .25]
            a = np.linspace(0, 2 * math.pi, 9)[:-1] + .39
            ring = c + np.c_[np.cos(a) * w * .55, np.sin(a) * h * .55] * rng.uniform(.9, 1.06, (8, 1))
            from shapely.geometry import Polygon, box
            poly = Polygon(ring).intersection(box(x + .012, y + .012, x + w - .012, y + h - .012))
            arena.slab(S, poly, rng.normal(0, .008), .01, .02)
            x += w
        y += h
    S.build("cobbles", M["cobble"])
    P.box("moss", (0, -3, -.23), (26, 20, .2))
    pts = np.c_[rng.uniform(-9, 10, 50000), rng.uniform(-8, 3, 50000)]
    edge = noise(pts[:, 0], pts[:, 1], .9, 3, 31)
    keep = (rng.random(len(pts)) < K.smooth(.58, .74, edge) * .5) & ((pts[:, 1] > 1.6) | (np.abs(pts[:, 0] + 1) > 4) | (rng.random(len(pts)) < .12))
    pts = pts[keep]
    K.grass("tufts", np.c_[pts, np.full(len(pts), -.04)], rng.uniform(.04, .12, len(pts)), M["blade"])


def window(P, x, y, z, w=.8, h=.95, evening=False, flowers=True, M=None):
    P.box("lit" if evening else "glass", (x, y - .02, z), (w, .06, h))
    for dx in (-w / 2, 0, w / 2): P.box("timber", (x + dx, y - .07, z), (.07 if dx else .045, .09, h + .08))
    for dz in (-h / 2, .1, h / 2): P.box("timber", (x, y - .07, z + dz), (w + .1, .09, .07 if abs(dz) > .2 else .045))
    for sx in (-1, 1):
        for i in range(3):
            P.box("teal_wood", (x + sx * (w / 2 + .09 + i * .085), y - .05, z), (.078, .06, h))
        for dz in (-.3, .3): P.box("iron", (x + sx * (w / 2 + .17), y - .09, z + dz), (.24, .015, .04))
    P.box("trim", (x, y - .14, z - h / 2 - .08), (w + .25, .26, .1))
    if flowers:
        P.box("plank", (x, y - .24, z - h / 2 - .2), (w + .1, .2, .2))


def house(M, P, evening):
    """Two floors, stone below and timber above, with a tiled roof. Front face on y = 1.6."""
    x0, x1, yf, yb = -4.6, 0.6, 1.6, 4.6
    door_x = -1.0
    S = K.Soup()
    for a, b in ((x0, door_x - .72), (door_x + .72, x1)):
        arena.course_wall(S, (a, yf + .1), (b, yf + .1), 1.05, .36, 0, .26)
    S.build("plinth", M["wall"], .02)
    P.box("plaster", ((x0 + door_x - .7) / 2, yf + .3, 1.55), (door_x - .7 - x0, .2, 3.1))
    P.box("plaster", ((door_x + .7 + x1) / 2, yf + .3, 1.55), (x1 - door_x - .7, .2, 3.1))
    P.box("plaster", (door_x, yf + .3, 2.75), (1.4, .2, .7))
    for x in (x0, x1): P.box("plaster", (x, (yf + yb) / 2 + .15, 2.6), (.2, yb - yf - .2, 5.2))
    P.box("plaster", ((x0 + x1) / 2, yb, 2.6), (x1 - x0, .2, 5.2))
    # The door stands open on a warm room.
    P.box("plank", (door_x, yf + 1.9, 1.2), (1.6, .1, 2.6))
    P.box("plank", (door_x, yf + 1.0, 0.0), (1.4, 1.8, .08))
    for i in range(6): P.box("plank", (door_x + .45, yf + .75 + i * .19, .1 + i * .19), (.6, .22, .08))
    P.box("plank", (door_x - .4, yf + 1.3, .72), (.55, .7, .07)); P.tube("clay", (door_x - .4, yf + 1.3, .75), (door_x - .4, yf + 1.3, .95), .09, .06)
    for sx in (-1, 1): P.box("timber", (door_x + sx * .68, yf + .14, 1.2), (.17, .24, 2.45))
    P.box("timber", (door_x, yf + .14, 2.48), (1.68, .28, .2))
    leaf = rot(0, 0, math.radians(68))
    hinge = np.array([door_x - .6, yf + .12, 0])
    for i in range(6): P.box("plank", hinge + leaf @ [.1 + i * .19, 0, 0] * np.array([1, -1, 1]) + [0, 0, 1.15], (.182, .08, 2.28), rot(0, 0, math.radians(-68)))
    for z in (.45, 1.85): P.box("iron", hinge + leaf @ [.55, 0, 0] * np.array([1, -1, 1]) + [0, 0, z], (1.0, .12, .07), rot(0, 0, math.radians(-68)))
    for i in range(3): P.box("trim", (door_x, yf - .15 - i * .3, .05 - i * .03), (1.8 - i * .1, .32, .12))
    window(P, -3.3, yf + .18, 1.75, .85, .95, evening)
    # Upper floor juts out on beams.
    yu = yf - .15
    P.box("plaster", ((x0 + x1) / 2, yu + .25, 4.15), (x1 - x0 + .1, .2, 2.1))
    for z, t in ((3.08, .24), (5.2, .2)): P.box("timber", ((x0 + x1) / 2, yu + .1, z), (x1 - x0 + .35, .2, t))
    for x in np.linspace(x0, x1, 12): P.box("timber", (x, yu + .05, 2.93), (.13, .42, .13))
    posts = [x0, -3.95, -2.65, -1.95, -.95, -.05, x1]
    for x in posts: P.box("timber", (x, yu + .14, 4.14), (.15, .1, 2.12))
    for a, b, s in ((x0, -3.95, 1), (-2.65, -1.95, -1), (-.05, x1, -1)):
        P.box("timber", ((a + b) / 2, yu + .14, 4.14), (.12, .09, math.hypot(b - a, 2.0)), rot(0, s * math.atan2(b - a, 2.0), 0))
    window(P, -3.3, yu + .13, 4.2, .8, .95, evening)
    window(P, -1.45, yu + .13, 4.2, .62, .95, False, False)
    # Roof: rows of overlapping tiles on both slopes, ridge running along x.
    eave, ridge, mid = 5.2, 6.9, (yu + yb) / 2
    for side in (-1, 1):
        run = (yb - yu) / 2 + .45; rise = ridge - eave + .35
        slope = math.atan2(rise, run); L = math.hypot(run, rise); rows = int(L / .2)
        for r in range(rows):
            t = r / rows
            y = mid + side * run * (1 - t); z = eave - .3 + rise * t
            x = x0 - .4 + (r % 2) * .11
            while x < x1 + .4:
                P.box("shingle", (x + .11, y + rng.normal(0, .008), z + .05 + rng.normal(0, .006)), (.21, .3, .045), rot(-side * (slope - .09), 0, rng.normal(0, .015)))
                x += .22
        for x in (x0 - .42, x1 + .42):
            P.box("timber", (x, mid + side * run / 2, (eave - .3 + ridge) / 2 + .1), (.12, L, .16), rot(-side * slope, 0, 0))
    for x in np.arange(x0 - .4, x1 + .5, .3): P.tube("shingle", (x, mid, ridge + .12), (x + .33, mid, ridge + .12), .12)
    for x in (x0, x1):  # gable ends
        v = np.array([[x - .1, yu, 5.2], [x + .1, yu, 5.2], [x - .1, yb, 5.2], [x + .1, yb, 5.2], [x - .1, mid, ridge], [x + .1, mid, ridge]])
        P.s("plaster").add(v, [[0, 2, 4], [1, 5, 3], [0, 4, 5, 1], [2, 3, 5, 4], [0, 1, 3, 2]])
    C = K.Soup()
    for i in range(12): arena.course_wall(C, (x0 + .5, 3.6), (x0 + 1.3, 3.6), .0, .1, 0) if False else None
    z = 5.6
    while z < 7.7:
        for dx in (0, .32): K.block(C, (x0 + .75 + dx, 3.5, z), (.31, .55, .2), None, .12)
        z += .21
    C.build("chimney", M["wall"], .015)
    P.box("trim", (x0 + .91, 3.5, 7.82), (.84, .7, .14))
    for i in range(6):
        P.ball("smoke", (x0 + .9 + i * .28, 3.5 + i * .05, 8.1 + i * .34), (.45 + i * .14,) * 3, 8, .2)
    # Hanging shop sign.
    P.box("iron", (x1 + .02, yf - .55, 3.0), (.06, 1.0, .06)); P.box("plank", (x1 + .02, yf - .7, 2.62), (.07, .62, .5))
    for dy in (-.24, .24): P.tube("iron", (x1 + .02, yf - .7 + dy, 3.0), (x1 + .02, yf - .7 + dy, 2.86), .012)
    P.ball("bread", (x1 - .04, yf - .7, 2.62), (.08, .36, .2))


def stall(M, P, x, y):
    for sx in (-1.15, 1.15):
        P.tube("timber", (x + sx, y - .55, 0), (x + sx, y - .55, 2.05), .05); P.tube("timber", (x + sx, y + .5, 0), (x + sx, y + .5, 2.5), .05)
    for i in range(10):  # striped awning, sagging between its poles
        m = "red" if i % 2 else "cream"
        u = -1.35 + i * .27
        nx, ny = 6, 9
        v = []
        for t in np.linspace(0, 1, ny):
            for s in np.linspace(0, 1, nx):
                xx = u + s * .27
                sag = .11 * math.sin(math.pi * t) + .025 * math.sin(math.pi * s)
                v.append((x + xx, y - .9 + t * 1.6, 1.98 + t * .6 - sag))
        P.s(m).add(v, [[j * nx + k, j * nx + k + 1, (j + 1) * nx + k + 1, (j + 1) * nx + k] for j in range(ny - 1) for k in range(nx - 1)])
        sc = [(x + u + s * .27, y - .9, 1.98 - .2 * math.sin(math.pi * s) - d) for d in (0, 1) for s in np.linspace(0, 1, nx) for _ in [0]]
        sc = [(x + u + s * .27, y - .9, 1.98) for s in np.linspace(0, 1, nx)] + [(x + u + s * .27, y - .91, 1.86 - .14 * math.sin(math.pi * s)) for s in np.linspace(0, 1, nx)]
        P.s(m).add(sc, [[k, k + 1, nx + k + 1, nx + k] for k in range(nx - 1)])
    for i in range(8): P.box("plank", (x - 1.02 + i * .29, y - .3, .86), (.28, .7, .07))
    P.box("plank", (x, y - .66, .55), (2.3, .06, .55)); P.box("cream", (x - .55, y - .7, .66), (.8, .03, .42))
    for sx in (-1.05, 1.05): P.box("timber", (x + sx, y - .3, .42), (.1, .6, .84))
    for cx, m, r, n in ((-.75, "bread", .17, 14), (-.2, "apple", .11, 34), (.35, "green", .19, 10), (.88, "bread", .12, 18)):
        P.box("straw", (x + cx, y - .3, .94), (.48, .55, .09))
        for i in range(n):
            layer = i // max(1, int(n * .6))
            P.ball(m, (x + cx + rng.uniform(-.16, .16) / (1 + layer), y - .3 + rng.uniform(-.2, .2) / (1 + layer), 1.02 + layer * r * .6), (r * 1.15, r, r * .85), 7)
    for i in range(7):
        P.ball("straw" if i % 2 else "clay", (x - .9 + i * .3, y + .42, 1.6 - .08 * (i % 3)), (.14, .14, .3), 7); P.tube("straw", (x - .9 + i * .3, y + .42, 2.3), (x - .9 + i * .3, y + .42, 1.7), .006)


def barrel(P, x, y, s=1.0):
    k = 16
    prof = [(0, .27), (.16, .33), (.42, .36), (.68, .33), (.84, .27)]
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        for j in range(k):
            a0, a1 = j * 2 * math.pi / k + .01, (j + 1) * 2 * math.pi / k - .01
            v = [(x + r * s * math.cos(a), y + r * s * math.sin(a), z * s) for z, r, a in ((z0, r0, a0), (z0, r0, a1), (z1, r1, a1), (z1, r1, a0))]
            P.s("plank").add(v, [[0, 1, 2, 3]])
    P.tube("timber", (x, y, .78 * s), (x, y, .82 * s), .27 * s, k=16)
    for z, r in ((.14, .332), (.7, .332)): P.tube("iron", (x, y, z * s), (x, y, (z + .045) * s), r * s, k=20)


def crate(P, x, y, z=0.0, s=.6, a=0.0):
    R = rot(0, 0, a); c = np.array([x, y, z + s / 2])
    P.box("plank", c, (s * .92, s * .92, s * .92), R)
    for sx in (-1, 1):
        for sy in (-1, 1): P.box("timber", c + R @ [sx * s * .45, sy * s * .45, 0], (s * .12, s * .12, s), R)
    for sz in (-1, 1):
        for sy in (-1, 1):
            P.box("timber", c + R @ [0, sy * s * .46, sz * s * .44], (s, s * .09, s * .12), R)
            P.box("timber", c + R @ [sy * s * .46, 0, sz * s * .44], (s * .09, s, s * .12), R)


def tree(M, P, x, y):
    def limb(a, d, L, r, depth):
        a = np.array(a, float); d = np.array(d, float); d /= np.linalg.norm(d)
        for i in range(4):
            b = a + d * L / 4; P.tube("timber", a, b, r * (1 - i * .09), r * (1 - (i + 1) * .09), 10)
            a = b; d = d + rng.normal(0, .13, 3) + [0, 0, .05]; d /= np.linalg.norm(d)
        if depth:
            for j in range(3):
                nd = d + rng.normal(0, .75, 3); nd[2] = abs(nd[2]) * .7 + .25
                limb(a, nd, L * .72, r * .5, depth - 1)
        else:
            tips.append(a)
    tips = []
    limb((x, y, 0), (.05, -.05, 1), 2.2, .3, 2)
    for i in range(6):
        a = i * 1.05; P.tube("timber", (x, y, .35), (x + .75 * math.cos(a), y + .75 * math.sin(a), -.03), .14, .04, 8)
    iv, dk = arena.Ivy(), arena.Ivy()
    for i, t in enumerate(tips):
        (iv if i % 3 else dk).heap(t + rng.normal(0, .15, 3), rng.uniform(.6, .95), 420, .15, .75)
    iv.build("treeleaf", M["ivy"]); dk.build("treeleaf2", M["blade"])


def lamp(P, x, y, evening):
    P.tube("iron", (x, y, 0), (x, y, 2.55), .055, .035); P.tube("iron", (x, y, 0), (x, y, .35), .12, .07)
    P.box("iron", (x + .22, y, 2.5), (.5, .04, .04))
    c = np.array([x + .42, y, 2.2])
    P.box("lit", c, (.18, .18, .26))
    for sx in (-1, 1):
        for sy in (-1, 1): P.box("iron", c + [sx * .1, sy * .1, 0], (.025, .025, .3))
    P.tube("iron", c + [0, 0, .15], c + [0, 0, .28], .17, .02, 4); P.tube("iron", c + [0, 0, .28], c + [0, 0, .32], .008)
    L = bpy.data.lights.new("lamp", "POINT"); L.energy, L.color, L.shadow_soft_size = (90 if evening else 8), (1, .62, .25), .12
    o = bpy.data.objects.new("lamp", L); o.location = tuple(c + [0, -.22, 0]); bpy.context.scene.collection.objects.link(o)


def laundry(P, a, b):
    a, b = np.array(a, float), np.array(b, float)
    rope = lambda t: a + (b - a) * t + [0, 0, -.28 * math.sin(math.pi * t)]
    for i in range(16): P.tube("straw", rope(i / 16), rope((i + 1) / 16), .012, k=5)
    for t0, t1, m, h in ((.1, .24, "sheet", .85), (.3, .4, "teal", .55), (.47, .66, "sheet", .7), (.73, .8, "red", .45), (.84, .93, "cream", .65)):
        nx, nz = 10, 10
        v = []
        for k in range(nz):
            f = k / (nz - 1)
            for j in range(nx):
                s = j / (nx - 1); p = rope(t0 + (t1 - t0) * s)
                v.append(p + [0, .06 * math.sin(s * 11 + f * 2) * f - .14 * f * f, -h * f])
        P.s(m).add(v, [[k * nx + j, k * nx + j + 1, (k + 1) * nx + j + 1, (k + 1) * nx + j] for k in range(nz - 1) for j in range(nx - 1)])


def goat(P, x, y, a):
    R = rot(0, 0, a); at = lambda p: np.array([x, y, 0]) + R @ p
    P.ball("goat", at([0, 0, .5]), (.66, .34, .36), 10, .03)
    for sx in (-.22, .2):
        for sy in (-.11, .11):
            P.tube("goat", at([sx, sy, .46]), at([sx + .02, sy, .2]), .055, .032, 8); P.tube("goat", at([sx + .02, sy, .2]), at([sx, sy, .04]), .03, .028, 8)
            P.tube("horn", at([sx, sy, 0]), at([sx + .01, sy, .06]), .045, .034, 8)
    P.tube("goat", at([.24, 0, .56]), at([.4, 0, .8]), .1, .075, 10)
    P.ball("goat", at([.47, 0, .84]), (.25, .17, .19), 10); P.ball("goat", at([.57, 0, .79]), (.17, .12, .11), 8)
    P.ball("dark_eye", at([.53, -.085, .87]), (.04, .025, .045), 7); P.ball("dark_eye", at([.53, .085, .87]), (.04, .025, .045), 7)
    P.ball("apple", at([.66, 0, .8]), (.04, .07, .04), 6)
    for s in (-1, 1):
        P.tube("horn", at([.44, s * .05, .92]), at([.36, s * .09, 1.04]), .03, .018, 8); P.tube("horn", at([.36, s * .09, 1.04]), at([.26, s * .11, 1.05]), .018, .004, 8)
        P.tube("goat", at([.43, s * .08, .88]), at([.36, s * .22, .82]), .045, .012, 6)
    P.tube("goat", at([.55, 0, .73]), at([.55, 0, .62]), .03, .004, 6)
    P.tube("goat", at([-.3, 0, .6]), at([-.4, 0, .72]), .05, .008, 8)
    P.tube("red", at([.29, 0, .63]), at([.33, 0, .69]), .108, .103, 12); P.ball("straw", at([.4, 0, .6]), (.07, .07, .09), 7)


def gate(M, P, x, y):
    S, T, iv = K.Soup(), K.Soup(), arena.Ivy()
    for dx in (-1.75, 1.75):
        arena.column(S, T, x + dx, y, 3.0, 1.15, False)
    arena.arch(S, T, (x - 1.6, y), (x + 1.6, y), 3.75, .85)
    arena.course_wall(S, (x + 2.35, y), (x + 6.5, y), 2.1, .65, .35)
    arena.course_wall(S, (x - 3.2, y), (x - 2.4, y), 1.6, .65, .3)
    # Walled up long ago.
    arena.course_wall(S, (x - 1.2, y + .2), (x + 1.2, y + .2), 3.4, .4, .12, .36)
    iv.hang((x - 1.9, y - .48), (x + 1.9, y - .48), 5.3, (0, -1, 0), 2.1, 42)
    iv.hang((x + 2.4, y - .36), (x + 6.4, y - .36), 1.9, (0, -1, 0), 1.5, 30)
    for dx in (-1.9, 1.9, 3.4, 5.6): iv.heap((x + dx, y - .2, 1.9 if dx > 2 else 3.6), .55, 200)
    arena.crystals(M, x, y - .15, 5.6, .9, 4)
    arena.banner(M, x - 1.75, y - .72, 3.0, .8, 1.9)
    S.build("gateblocks", M["wall"], .018); T.build("gatetrim", M["trim"], .02); iv.build("gateivy", M["ivy"])


def build(evening):
    K.reset(); M = mats(); P = Parts()
    M["teal_wood"] = wood("tealwood", "#1d4a50", "#2f7377", "#57a29b"); M["dark_eye"] = K.plain("eyeink", "#1a1410", 0.2)
    street(M, P); house(M, P, evening)
    gate(M, P, 4.6, 2.6)
    # The guardian kneels beside the gate, with buns left at its feet.
    g = guardian.Golem(); guardian.YAW = math.radians(-22); g.pose(bob=-.22, lean=.12, handL=(-.1, .1, 0), handR=(.1, .1, 0))
    for o in g.p.values():
        o.matrix_world = Matrix.Translation((4.75, .75, 0)) @ Matrix.Scale(.82, 4) @ o.matrix_world
    for dx, dy in ((-.55, -.95), (-.34, -1.03), (-.45, -.99), (-.14, -.98), (.1, -1.06)):
        P.ball("bread", (4.5 + dx, .75 + dy, .075 if dx != -.45 else .17), (.19, .19, .13), 9, .03)
    P.box("sheet", (4.18, -.24, .012), (.62, .34, .015), rot(0, 0, .2))
    stall(M, P, -4.35, -.15)
    barrel(P, .95, 1.15); barrel(P, 1.55, 1.35, .82); barrel(P, -5.95, .7)
    crate(P, -2.45, 1.0, 0, .55, .2); crate(P, -2.42, 1.02, .55, .42, -.25); crate(P, -5.9, -.15, 0, .65, -.3)
    for x, y, s in ((.05, 1.15, 1), (-2.0, 1.25, .8), (.35, .85, .7)):
        P.tube("clay", (x, y, 0), (x, y, .34 * s), .14 * s, .2 * s); P.tube("clay", (x, y, .34 * s), (x, y, .39 * s), .22 * s)
    tree(M, P, -6.9, 1.5)
    lamp(P, 1.75, -.35, evening); lamp(P, -2.75, -.2, evening)
    laundry(P, (.65, 1.4, 4.3), (3.05, 2.2, 4.0))
    goat(P, -1.75, -1.55, math.radians(-158))
    P.build(M, smooth=("bread", "apple", "green", "goat", "horn", "smoke", "clay", "dark_eye"))
    iv = arena.Ivy()
    for x in (-3.3,): iv.heap((x, 1.32, 1.12), .2, 80, .08); iv.heap((x + .3, 1.3, 1.1), .18, 60, .08); iv.heap((x - .3, 1.18, 3.56), .18, 60, .08); iv.heap((x + .2, 1.18, 3.58), .2, 80, .08)
    iv.hang((-4.7, 1.38), (-4.0, 1.38), 3.0, (0, -1, 0), 2.6, 18); iv.heap((-4.55, 1.35, 3.0), .35, 130)
    for x, y, r in ((.7, 1.4, .3), (2.3, 2.0, .4), (6.2, 1.9, .55), (7.2, 1.0, .5), (-5.6, 1.5, .5), (3.2, 2.1, .35), (-7.6, -.2, .6)):
        iv.heap((x, y, .05), r, int(600 * r), .11)
    iv.build("yardivy", M["ivy"])
    arena.flowers(M, [(-3.3, 1.22, 14, .28), (-3.3, 1.1, 8, .2), (.5, 1.0, 14, .3), (2.55, 1.8, 30, .5), (6.6, .3, 40, .7), (-5.3, 1.0, 20, .4)])
    # Further streets, soft behind.
    for i, (x, y, w, h) in enumerate(((-9.5, 7.5, 3.4, 4.2), (-5.8, 9.0, 3.0, 5.0), (1.8, 9.0, 3.2, 4.4), (9.5, 8.0, 3.6, 4.0), (6.0, 11.5, 3.0, 5.2))):
        Q = Parts()
        Q.box("plaster", (x, y, h / 2), (w, 2.4, h))
        for s in (-1, 1): Q.box("shingle", (x, y + s * .7, h + .65), (w + .5, 2.0, .15), rot(-s * .76, 0, 0))
        for dx in (-.8, .8):
            Q.box("timber", (x + dx, y - 1.24, h * .66), (.65, .08, .85)); Q.box("lit" if evening else "glass", (x + dx, y - 1.29, h * .66), (.5, .05, .7))
        for z in (h * .42, h - .08): Q.box("timber", (x, y - 1.22, z), (w + .05, .08, .15))
        Q.build(M)
    far = arena.Ivy()
    for i in range(46):
        x = -13 + i * .6 + rng.uniform(-.5, .5)
        far.heap((x, rng.uniform(5.2, 6.8), rng.uniform(.3, 1.4)), rng.uniform(.6, 1.2), 420, .17)
    far.build("farleaves", M["dark"], "round")


def light(evening):
    s = bpy.context.scene
    sun = s.objects["sun"]
    d = Vector((-.55, -.62, .62 if not evening else .2)).normalized()
    sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bg = s.world.node_tree.nodes["Background"]
    if evening:
        sun.data.color, sun.data.energy = srgb("#ff9a5a")[:3], 1.6
        bg.inputs[0].default_value, bg.inputs[1].default_value = srgb("#4a55a0"), .65
    else:
        sun.data.color, sun.data.energy = srgb("#ffe6b4")[:3], 4.6
        bg.inputs[0].default_value, bg.inputs[1].default_value = srgb("#a9c4f4"), .8


def shoot(path, width, samples, look=(0, .6, 1.55), dist=19.0, elev=25, yaw=-4, lens=62):
    s = bpy.context.scene
    cam = bpy.data.cameras.new("cam"); cam.lens = lens; cam.sensor_width = 36
    ob = bpy.data.objects.new("cam", cam); s.collection.objects.link(ob); s.camera = ob
    e, a = math.radians(elev), math.radians(yaw)
    ob.location = Vector(look) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    ob.rotation_euler = (Vector(look) - ob.location).to_track_quat("-Z", "Y").to_euler()
    cam.dof.use_dof = True; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = 1.1
    r = s.render; r.resolution_x, r.resolution_y = width, width * 9 // 16
    c = s.cycles; c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .035
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"; c.max_bounces, c.diffuse_bounces = 5, 2; c.sample_clamp_indirect = 3; c.volume_bounces = 0
    r.film_transparent = True
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    r.image_settings.color_depth = "16"; r.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    out = sys.argv[1]; width = int(sys.argv[2]) if len(sys.argv) > 2 else 1920; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    evening = len(sys.argv) > 4
    build(evening); light(evening); shoot(out, width, spp)
