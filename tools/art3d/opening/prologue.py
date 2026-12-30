"""World-lore animatic: five original shots, rendered as transparent frames (the sky is added by finish.py).
    python prologue.py <out_dir> [shot ...] [--still]
Narration stays inside what every faction's people believe in public; no cause is shown as true."""
import sys, os, math, random
import bpy, bmesh
from mathutils import Vector
from kit import *

SECONDS = {"archive": 9, "break": 8, "five": 16, "gate": 10}
FIVE = ["#d9a43c", "#4f9a55", "#c4503a", "#7a5bb5", "#5f93ae"]   # placeholder colours, one per account
T = lambda n: f"{TOWN}/T_{n}_D.png"

def stone(c="#ffffff"): return mat(c, T("StoneTrim"), shade="#8b7fa8", box=.55)
def wall(): return mat("#f4ead6", T("Plaster"), shade="#8b7fa8", box=.5)
def roof(): return mat("#ffffff", T("Shingle"), box=1.2)
def rockm(c="#b7a6c4"): return mat(c, T("Stone"), shade="#645a7e", box=.4)
def wood(): return mat("#ffffff", T("Timber"), box=1.0)
def glow(c="#8ff3e4"): return mat(c, flat=True)

def turf(colour):
    return mat(colour, T("Grass"), box=.45) if colour != "stone" else mat("#ffffff", T("Cobble"), box=.45)

def leaves(at, rad, n, colour, seed, size=.14, parent=None):
    """A clump of separate little leaf cards."""
    r = random.Random(seed); v, f = [], []
    for _ in range(n):
        while True:
            p = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))
            if p.length <= 1: break
        p = Vector(at) + Vector((p.x * rad[0], p.y * rad[1], p.z * rad[2])); s = size * r.uniform(.6, 1.3)
        a = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.3, 1))).normalized(); b = a.orthogonal().normalized(); c = a.cross(b)
        k = len(v); v += [p + b * s, p + c * s * .55, p - b * s, p - c * s * .55]; f.append((k, k + 1, k + 2, k + 3))
    return mesh("leaves", v, f, mat(colour, shade="#8a86b0"), .006, parent)

def arch(at, a, r, w, h, parent):
    """A dark window with a stone surround, facing outwards at angle a."""
    g = empty(at, parent); g.rotation_euler.z = a
    pts = [(0, -w / 2, 0), (0, w / 2, 0)] + [(0, w / 2 * math.cos(k * math.pi / 8), h - w / 2 + w / 2 * math.sin(k * math.pi / 8)) for k in range(9)]
    mesh("win", [(.02, y, z) for _, y, z in pts], [tuple(range(len(pts)))], glow("#2c2748"), 0, g)
    for y in (-w / 2, w / 2): box(stone(), (.06, y, (h - w / 2) / 2), (.1, .09, h - w / 2), 0, .012, g)
    for k in range(9):
        q = k * math.pi / 8; o = box(stone("#f1e2c6"), (.07, w / 2 * math.cos(q), h - w / 2 + w / 2 * math.sin(q)), (.11, .13, .1), 0, .012, g); o.rotation_euler.x = q - math.pi / 2
    box(stone(), (.1, 0, -.04), (.22, w + .2, .08), 0, .012, g)
    box(wood(), (.035, 0, (h - w / 2) / 2), (.03, .035, h - w / 2), 0, 0, g)
    gem(glow(), (.14, 0, h * .42), .075, .19, .01, g)

def archive():
    """A stepped tower in five storeys; each storey is one group so that it can come apart."""
    groups = []; z = 0; rnd = random.Random(11)
    for i in range(5):
        g = empty((0, 0, z)); r = 4.2 - i * .6; h = 2.3; c = math.cos(math.pi / 8)
        prism(wall(), (0, 0, 0), r, r * .95, h, 8, math.pi / 8, .035, g)
        prism(stone("#d8c4a8"), (0, 0, 0), r * 1.03, r * 1.03, .2, 8, math.pi / 8, .025, g)
        prism(stone(), (0, 0, h), r * 1.08, r * 1.15, .14, 8, math.pi / 8, .025, g)
        prism(stone("#e2b98c"), (0, 0, h + .14), r * 1.15, r * 1.15, .14, 8, math.pi / 8, .025, g)
        for k in range(8):
            a = k * math.pi / 4; d = r * c * .975
            arch((d * math.cos(a), d * math.sin(a), .42), a, r, r * .2, 1.45, g)
            for t in range(-3, 4):   # dentils under the cornice
                u = t * r * .09; box(stone(), ((d + .06) * math.cos(a) - u * math.sin(a), (d + .06) * math.sin(a) + u * math.cos(a), h - .09), (.14, .1, .16), a, .01, g)
        for k in range(24):          # railing round each ledge
            a = k * math.pi / 12 + math.pi / 24; d = r * 1.08
            prism(stone(), (d * math.cos(a), d * math.sin(a), h + .28), .04, .04, .34, 6, 0, .01, g)
        for k in range(24):
            a, b_ = k * math.pi / 12 + math.pi / 24, (k + 1) * math.pi / 12 + math.pi / 24; d = r * 1.08
            p0, p1 = Vector((d * math.cos(a), d * math.sin(a), 0)), Vector((d * math.cos(b_), d * math.sin(b_), 0)); m_ = (p0 + p1) / 2
            box(wood(), (m_.x, m_.y, h + .64), ((p1 - p0).length, .07, .06), math.atan2((p1 - p0).y, (p1 - p0).x), .01, g)
        for k in range(8):   # turrets at the corners, with banners and hanging ivy
            a = k * math.pi / 4 + math.pi / 8; d = r * 1.0; at = (d * math.cos(a), d * math.sin(a), 0)
            prism(stone(), at, .2, .2, h * .86, 8, a, .018, g); prism(stone("#e2b98c"), (at[0], at[1], h * .86), .27, .27, .1, 8, a, .012, g)
            prism(roof(), (at[0], at[1], h * .86 + .1), .34, .01, .7, 8, a, .018, g); gem(mat("#e8b54a"), (at[0], at[1], h * .86 + .92), .05, .11, .008, g)
            if (k + i) % 2 == 0:
                o = empty(((d + .24) * math.cos(a), (d + .24) * math.sin(a), h * .72), g); o.rotation_euler.z = a
                mesh("banner", [(0, -.2, 0), (0, .2, 0), (0, .2, -.95), (0, 0, -.75), (0, -.2, -.95)], [(0, 1, 2, 3, 4)], mat("#3f7a86", T("ClothSheet"), box=1.0), .012, o)
                gem(mat("#e8b54a"), (.02, 0, -.35), .09, .17, .006, o)
            else:
                for q in range(5): leaves(((d + .2) * math.cos(a), (d + .2) * math.sin(a), h - q * .24), (.24, .24, .18), 46 - q * 7, "#5f8c45", i * 100 + k * 7 + q, .075, g)
        groups.append(g); z += h + .28
    g = groups[-1]; prism(roof(), (0, 0, 2.56), 1.7, .5, .9, 8, math.pi / 8, .025, g)
    gem(glow("#bafcef"), (0, 0, 4.7), .65, 1.25, .035, g)
    for k in range(6):
        a = k * math.pi / 3; gem(glow(), (1.35 * math.cos(a), 1.35 * math.sin(a), 4.3), .14, .34, .015, g)
    return groups

def motes(n, seed, spread=14):
    r = random.Random(seed); out = []
    for _ in range(n):
        a = r.uniform(0, 6.28); d = r.uniform(5, spread); z = r.uniform(0, 16)
        g = gem(glow(r.choice(["#8ff3e4", "#ffd98a", "#ffffff"])), (d * math.cos(a), d * math.sin(a), z), .045, .1, .006)
        out.append((g, a, d, z, r.uniform(.5, 1.5)))
    return out

def orbit(m, t):
    for g, a, d, z, s in m:
        b = a + t * s * .5; g.location = (d * math.cos(b), d * math.sin(b), z + .4 * math.sin(t * 3 + a * 5)); g.rotation_euler.z = t * 4 * s

def clouds(seed, n, box_, tint="#f3d9d2", parent=None):
    """Soft heaps of cloud: flat tone, a shaded underside, no ink."""
    r = random.Random(seed); m = mat(tint, shade="#c3a9c9")
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); me = bpy.data.meshes.new("cloud"); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    for _ in range(n):
        c = Vector([r.uniform(*box_[i]) for i in range(3)]); s = r.uniform(1.0, 2.2)
        for k in range(7):
            o = bpy.data.objects.new("c", me); bpy.context.scene.collection.objects.link(o)
            q = s * (1 - abs(k - 3) * .2) * r.uniform(.8, 1.15)
            o.location = c + Vector(((k - 3) * s * .72, r.uniform(-.5, .5), r.uniform(-.1, .35) * q)); o.scale = (q, q * .8, q * .55)
            if parent: o.parent = parent

def island(at, r, top, seed, parent=None):
    """A floating piece of land: turf, a stone rim, layered cliffs and hanging rock."""
    g = empty(at, parent); rnd = random.Random(seed); K = 14
    radii = [r * rnd.uniform(.9, 1.08) for _ in range(K)]
    def ring(scale, z, jit):
        return [(radii[i] * scale * rnd.uniform(1 - jit, 1 + jit) * math.cos(i * 2 * math.pi / K),
                 radii[i] * scale * rnd.uniform(1 - jit, 1 + jit) * math.sin(i * 2 * math.pi / K), z + rnd.uniform(-.08, .08) * r * jit * 4) for i in range(K)]
    rings = [ring(1.0, .25, 0), ring(1.0, 0, 0), ring(.93, -r * .22, .08), ring(.72, -r * .34, .1), ring(.62, -r * .62, .1), ring(.36, -r * .8, .15), ring(.07, -r * 1.25, .2)]
    for j, (a, b_) in enumerate(zip(rings, rings[1:])):
        faces = [(i, K + i, K + (i + 1) % K, (i + 1) % K) for i in range(K)]
        mesh("cliff", a + b_, faces, stone("#e6d3b4") if j == 0 else rockm(["#cbb6cf", "#b5a0c2", "#c5aec6", "#9d8bb2", "#ab97bd", "#8d7ca6"][j - 1]), .03, g)
    mesh("top", rings[0], [tuple(range(K))], turf(top), .02, g)
    for k in range(16):          # crags and roots
        a = rnd.uniform(0, 6.28); d = r * rnd.uniform(.2, .72); hh = r * rnd.uniform(.25, .6)
        prism(rockm(), (d * math.cos(a), d * math.sin(a), -r * .45 - (1 - d / r) * r * .5 - hh * .7), .02, r * .11, hh, 5, a, .02, g)
    for k in range(int(r * 26)):  # vines over the edge and tufts on top
        a = rnd.uniform(0, 6.28); d = radii[int(a / 6.2832 * K) % K] * .97
        leaves((d * math.cos(a), d * math.sin(a), .25 - rnd.uniform(0, .5)), (.16, .16, .22), 16, "#678f47", seed * 31 + k, .065, g)
    v, f = [], []
    for k in range(int(r * r * 45)):
        a = rnd.uniform(0, 6.28); d = r * .9 * math.sqrt(rnd.random()); x, y = d * math.cos(a), d * math.sin(a)
        for q in range(3):
            n0 = len(v); v += [(x - .025 + q * .03, y, .25), (x + .025 + q * .03, y, .25), (x + q * .05 - .04, y, .25 + rnd.uniform(.08, .18))]; f.append((n0, n0 + 1, n0 + 2))
    mesh("grass", v, f, mat("#9ab55a" if top != "stone" else "#7f9a52", shade="#8a86b0"), 0, g)
    for k in range(int(r * 7)):   # flowers and pebbles
        a = rnd.uniform(0, 6.28); d = r * .85 * math.sqrt(rnd.random())
        gem(mat(rnd.choice(["#fff1c9", "#f2a7a0", "#ffd45a"])), (d * math.cos(a), d * math.sin(a), .36), .045, .045, .008, g)
    return g

def village(p, i, r):
    """Homes, trees and lamps round the edge of an island, so each account has people living under it."""
    rnd = random.Random(40 + i)
    for k, a in enumerate((.25, .75, 2.45, 2.95, 3.6, 5.95)):
        d = r * .72; x, y = d * math.cos(a), d * math.sin(a)
        if k in (1, 3): stamp("SM_Tree", (x, y, .25), rnd.uniform(0, 6), rnd.uniform(.3, .4), p)
        else: stamp("SM_Backdrop_House_" + "AB"[k % 2], (x, y, .25), math.atan2(-y, -x) * .25, rnd.uniform(.16, .2), p, ink=.012)
    for a in (4.15, 5.3):
        stamp("SM_Lamp", (r * .7 * math.cos(a), r * .7 * math.sin(a), .25), a, .42, p)
    stamp("SM_Crate", (r * .55 * math.cos(3.9), r * .55 * math.sin(3.9), .25), .5, .5, p); stamp("SM_Barrel", (r * .55 * math.cos(5.6), r * .55 * math.sin(5.6), .25), 0, .5, p)

def shot_archive():
    FOG[:] = ["#a5688c", 34, 110, .75]
    archive(); m = motes(220, 1)
    island((0, 0, -.3), 6.4, "stone", 3)
    for k in range(10):
        a = k * .63 + .2; stamp("SM_Tree", (5.6 * math.cos(a), 5.6 * math.sin(a), -.05), a, .42 + (k % 3) * .06)
    for k, (x, y, z, r) in enumerate(((-17, 16, -1, 3), (19, 24, 3, 3.6), (-24, 34, 8, 2.6), (14, 46, 12, 2.4))):
        s = island((x, y, z), r, "#ffffff", 20 + k); village(s, k, r)
    clouds(4, 24, ((-45, 45), (6, 40), (-13, -8))); clouds(5, 10, ((-60, 60), (55, 70), (0, 22)))
    cam = camera(38)
    def at(t):
        orbit(m, t); k = ease(t)
        aim(cam, mix((7, -40, 4), (3, -26, 10), k), mix((0, 0, 5.8), (0, 0, 8.5), k))
    return at

def shot_break():
    FOG[:] = ["#a44a62", 36, 120, .7]
    g = archive(); m = motes(160, 2); base = [Vector(o.location) for o in g]
    way = [Vector(v) for v in ((-13, 3, -3), (10, -1, -1.5), (-8, 0, 4), (12, 4, 5), (0, 2, 9))]
    under = [island((0, 0, -.22), 3.9 - i * .5, FIVE[i], 60 + i, g[i]) for i in range(5)]
    r = random.Random(9); debris = []
    for k in range(110):
        q = prism(rockm() if k % 3 else wall(), (0, 0, -30), r.uniform(.08, .3), .02, r.uniform(.15, .5), 5, r.uniform(0, 6), .018)
        d = Vector((r.uniform(-1, 1), r.uniform(-1, .4), r.uniform(-.5, 1))).normalized()
        debris.append((q, d, r.uniform(5, 16), r.uniform(0, 14), r.uniform(-4, 4)))
    clouds(6, 22, ((-45, 45), (8, 40), (-15, -9)), "#e8b5ae")
    cam = camera(34)
    def at(t):
        orbit(m, t * 1.5); k = ease((t - .22) / .7)
        shake = .2 * math.sin(t * 90) * max(0, 1 - abs(t - .2) / .12)
        for i, o in enumerate(g):
            o.location = base[i] + way[i] * k; o.rotation_euler = (.14 * k * (i - 2), .1 * k * ((-1) ** i), .2 * k * (i - 2))
            under[i].scale = (max(.001, ease(k * 3)),) * 3
        e = max(0, t - .2)
        for q, d, v, z, spin in debris:
            q.location = d * (3 + v * (1 - math.exp(-e * 3))) + Vector((0, 0, z - e * e * 3)); q.rotation_euler = (spin * e, spin * e * .7, spin)
            q.hide_render = e <= 0
        aim(cam, (3 + shake, -33 - 14 * k, 9 + shake), (0, 0, 7.5))
    return at

def emblem(i, p):
    c = mat(FIVE[i])
    for k, a in enumerate((3.95, 4.45, 4.98, 5.47)):     # pennants along the near edge in the account's colour
        x, y = 3.25 * math.cos(a), 3.25 * math.sin(a)
        prism(wood(), (x, y, .25), .035, .03, 1.15, 6, 0, .012, p); gem(mat("#e8b54a"), (x, y, 1.46), .05, .09, .006, p)
        mesh("pennant", [(x, y, 1.38), (x + .62, y, 1.24), (x, y, .92)], [(0, 1, 2)], mat(FIVE[i], flat=True), .012, p)
    if i == 0:      # a colonnade under gold finials: saboteurs
        prism(stone(), (0, 0, .25), 1.9, 1.9, .18, 10, 0, .025, p)
        for x, h in ((-1.3, 2.4), (-.45, 3.2), (.45, 3.2), (1.3, 2.4)):
            prism(stone("#f1e2c6"), (x, 0, .43), .24, .2, h, 10, 0, .025, p); box(stone(), (x, 0, .55), (.6, .6, .2), 0, .02, p)
            box(stone("#e2b98c"), (x, 0, .43 + h), (.62, .62, .16), 0, .02, p); gem(c, (x, 0, h + .98), .24, .4, .02, p)
        box(stone(), (0, 0, 3.86), (1.4, .5, .22), 0, .02, p)
    elif i == 1:    # a great tree: dug too deep
        for x, y, h, rr in ((0, 0, 2.6, .42), (-.3, .1, 1.4, .2), (.32, -.1, 1.6, .18)):
            prism(wood(), (x, y, .25), rr, rr * .5, h, 9, 0, .025, p)
        for a in range(7):
            prism(wood(), (.5 * math.cos(a), .5 * math.sin(a), .2), .15, .02, .35, 6, a, .015, p)
        for k, (x, z, rr) in enumerate(((0, 3.5, 1.35), (-1.15, 2.8, .85), (1.2, 2.95, .9), (-.5, 4.2, .75), (.7, 4.15, .7))):
            leaves((x, 0, z), (rr, rr, rr * .7), int(330 * rr), ["#4f9a55", "#66ad58", "#3f8552"][k % 3], 70 + k, .13, p)
    elif i == 2:    # torn banners: betrayal
        prism(stone(), (0, 0, .25), 1.7, 1.55, .25, 9, 0, .025, p)
        for x, h in ((-1.1, 3.1), (.95, 3.7), (.05, 2.2)):
            prism(wood(), (x, 0, .45), .08, .07, h, 8, 0, .02, p); gem(mat("#e8b54a"), (x, 0, h + .6), .1, .18, .01, p)
            mesh("flag", [(x, 0, h + .4), (x + .45, -.06, h + .45), (x + .9, .05, h + .3), (x + 1.35, 0, h + .25), (x + .9, .02, h - .15), (x + 1.25, 0, h - .75), (x + .7, .04, h - .6), (x + .4, -.04, h - 1.05), (x, 0, h - .9)],
                 [tuple(range(9))], mat(FIVE[i], T("ClothSheet"), flat=True, box=1.0), .018, p)
        for k in range(9):
            o = box(mat("#b9bcc6"), (-1.3 + k * .33, -.5 - (k % 3) * .2, .75), (.05, .03, .9), 0, .012, p); o.rotation_euler.y = (k % 4 - 1.5) * .22
    elif i == 3:    # floating crystals and books of stone: forbidden knowledge
        for x, z, rr in ((0, 2.5, .7), (-1.3, 1.7, .36), (1.3, 3.1, .42), (-.8, 3.6, .22), (.9, 1.3, .24)):
            gem(c, (x, 0, z), rr, rr * 1.9, .025, p)
        for k in range(20):
            a = k * math.pi / 10; q = box(stone("#cdbbe6"), (1.75 * math.cos(a), 1.75 * math.sin(a), 2.3 + .25 * math.sin(a * 3)), (.34, .1, .24), a + math.pi / 2, .012, p)
            gem(glow("#d9c4ff"), (q.location.x * 1.04, q.location.y * 1.04, q.location.z), .035, .07, .005, p)
        prism(stone("#8d7bb0"), (0, 0, .25), .9, .6, .5, 8, 0, .025, p)
    else:           # an open arch with nothing behind it: cannot be known
        for x in (-1.3, 1.3):
            for k in range(7): box(stone("#f1e2c6" if k % 2 else "#ffffff"), (x, 0, .45 + k * .36), (.58, .58, .34), 0, .022, p)
        for k in range(13):
            a = math.pi * (k + .0) / 12; o = box(stone("#ffffff" if k % 2 else "#f1e2c6"), (1.3 * math.cos(a), 0, 2.93 + 1.15 * math.sin(a)), (.56, .58, .32), 0, .02, p); o.rotation_euler.y = math.pi / 2 - a
        gem(c, (0, 0, 4.9), .3, .5, .02, p)
        for k in range(3): box(stone(), (0, -.6 - k * .42, .5 - k * .1), (2.3, .42, .14), 0, .02, p)

def shot_five():
    FOG[:] = ["#776aa8", 24, 75, .75]
    isles = []
    for i in range(5):
        p = island((i * 14, 0, (i % 2) * 1.2), 3.6, FIVE[i], 80 + i); emblem(i, p); village(p, i, 3.6); isles.append(p)
    for k in range(9):
        s = island((-12 + k * 9, 30 + (k % 3) * 6, -3 + (k * 5) % 11), 1.8 + (k % 3) * .5, "#ffffff", 120 + k); village(s, k, 1.8 + (k % 3) * .5)
    clouds(8, 40, ((-20, 76), (4, 36), (-11, -7.5)), "#e6d6ea"); clouds(9, 14, ((-30, 90), (45, 60), (0, 14)), "#c9bfe2")
    r = random.Random(7)
    for _ in range(280):
        gem(glow(r.choice(["#8ff3e4", "#ffd98a", "#e9e4ff"])), (r.uniform(-12, 70), r.uniform(4, 20), r.uniform(-6, 12)), .04, .09, .006)
    cam = camera(42)
    def at(t):
        k = t * 5; i = min(int(k), 4); f = k - i   # hold on each island, then glide to the next
        x = i * 14 + (14 * ease((f - .72) / .28) if i < 4 else 0)
        for n, p in enumerate(isles): p.location.z = (n % 2) * 1.2 + .3 * math.sin(t * 16 + n)
        aim(cam, (x + 1.5 - 2.5 * f, -17.5, 4.4), (x, 0, 1.4))
    return at

def shot_gate():
    FOG[:] = ["#8f86b4", 24, 110, .6]
    stamp("SM_Gate")
    for x in range(-4, 5):
        for y in range(-4, 1): stamp("SM_Paving_4m", (x * 4, y * 4 + 2, 0), ink=.01)
    stamp("SM_Backdrop_Hills", (0, 4, -.05), ink=0)
    r = random.Random(5)
    for side in (-1, 1):
        for k in range(4):
            stamp("SM_Backdrop_House_" + "AB"[k % 2], (side * (10.5 + (k % 2)), 3 - k * 5.2, 0), side * math.pi / 2, .9)
        for k in range(5):
            stamp("SM_Tree", (side * (5.5 + k * 2.3), 4.5 + r.uniform(0, 3), 0), r.uniform(0, 6), r.uniform(.85, 1.2))
        stamp("SM_Lamp", (side * 4.2, -2.5, 0), 0 if side < 0 else math.pi)
    stamp("SM_Stall", (-7.2, -3.4, 0), .5); stamp("SM_Barrel", (6.3, -1.6, 0)); stamp("SM_Crate", (6.9, -2.3, 0), .4)
    for k in range(5): stamp("SM_Backdrop_House_" + "AB"[k % 2], (-22 + k * 11, 24, 0), math.pi / 2, 1.0)
    clouds(12, 12, ((-70, 70), (60, 80), (8, 26)), "#ffe3cf")
    seam = box(glow("#d8fff6"), (0, -.75, 1.6), (.05, .05, 3), 0, 0)
    r = random.Random(3); sparks = [(gem(glow(), (0, 0, 0), .028, .065, .005), r.uniform(-1.6, 1.6), r.random(), r.uniform(.6, 1.4)) for _ in range(150)]
    cam = camera(35)
    def at(t):
        k = ease(t); wake = ease((t - .25) / .6)
        seam.scale = (1 + wake * 7, 1, max(wake, .001)); seam.hide_render = wake <= 0
        for o, x, ph, s in sparks:
            z = (ph + t * s * 1.6) % 1; o.location = (x * (.3 + z), -1 - z * 1.5, .3 + z * 5); o.scale = (wake,) * 3; o.hide_render = wake <= 0
        aim(cam, mix((-7, -17, 2.0), (-.8, -9.5, 2.6), k), mix((0, 0, 2.8), (0, 0, 2.4), k))
    return at

if __name__ == "__main__":
    out = sys.argv[1]; still = "--still" in sys.argv
    for name in [a for a in sys.argv[2:] if a != "--still"] or list(SECONDS):
        reset(); at = globals()["shot_" + name](); n = SECONDS[name] * FPS
        for f in ([int(n * .3), int(n * .85)] if still else range(n)):
            at(f / (n - 1)); render(f"{out}/{name}_{f:04d}.png", *((960, 540) if still else (W, H)))
        print("DONE", name, flush=True)
