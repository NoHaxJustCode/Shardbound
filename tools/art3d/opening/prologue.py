"""World-lore animatic: five original shots, rendered as transparent frames (the sky is added by finish.py).
    python prologue.py <out_dir> [shot ...] [--still]
Narration stays inside what every faction's people believe in public; no cause is shown as true."""
import sys, os, math, random
import bpy
from kit import *

from quality import ORDER, sample_frames
SECONDS = dict(ORDER[:-1])
FIVE = ["#d9a43c", "#4f9a55", "#c4503a", "#7a5bb5", "#5f93ae"]   # placeholder colours, one per account

def stone(c="#e8dcc4"): return mat(c, shade="#8b7fa8")

def archive(parts):
    """A stepped tower in five stacked storeys; each storey is one group so that it can come apart."""
    groups = []; z = 0
    for i in range(5):
        g = empty((0, 0, z)); r = 4.2 - i * .6; h = 2.3
        prism(stone(), (0, 0, 0), r, r * .93, h, 8, math.pi / 8, .05, g)
        prism(stone("#c9a27e"), (0, 0, h), r * 1.12, r * 1.12, .28, 8, math.pi / 8, .05, g)
        for k in range(8):
            a = k * math.pi / 4; d = r * .9 - .02
            box(mat("#2c2748", flat=True), (d * math.cos(a), d * math.sin(a), h * .42), (.12, r * .26, h * .6), a, .02, g)
            gem(mat("#8ff3e4", flat=True), ((d + .1) * math.cos(a), (d + .1) * math.sin(a), h * .42), .13, .3, .02, g)
        groups.append(g); z += h + .28
        for k in range(6):   # little buttress turrets and hanging ivy-green caps round each storey
            a = k * math.pi / 3 + i * .5; d = r * 1.08; at = (d * math.cos(a), d * math.sin(a), h * .15)
            prism(stone("#d9c9b0"), at, .28, .28, h * .75, 4, a, .025, g)
            prism(mat("#b9643f"), (at[0], at[1], at[2] + h * .75), .42, .02, .55, 4, a, .025, g)
    top = gem(mat("#bafcef", flat=True), (0, 0, 1.6), .8, 1.5, .05, groups[-1]); top.location.z = 3.9
    return groups

def motes(n, seed, spread=14):
    r = random.Random(seed); out = []
    for _ in range(n):
        a = r.uniform(0, 6.28); d = r.uniform(5, spread); z = r.uniform(0, 16)
        g = gem(mat(r.choice(["#8ff3e4", "#ffd98a", "#ffffff"]), flat=True), (d * math.cos(a), d * math.sin(a), z), .09, .2, .012)
        out.append((g, a, d, z, r.uniform(.5, 1.5)))
    return out

def orbit(m, t):
    for g, a, d, z, s in m:
        b = a + t * s * .5; g.location = (d * math.cos(b), d * math.sin(b), z + .4 * math.sin(t * 3 + a * 5)); g.rotation_euler.z = t * 4 * s

def rock(at, r, colour, parent=None):
    g = empty(at, parent); rnd = random.Random(int(r * 100) + len(colour) + int(colour[1:3], 16))
    for k in range(6):   # crags under the island
        a = rnd.uniform(0, 6.28); d = r * rnd.uniform(.35, .75); hh = r * rnd.uniform(.3, .7)
        prism(mat("#7d6c86", shade="#645a7e"), (d * math.cos(a), d * math.sin(a), -r * 1.1 * (d / r) - hh * .5), .04, r * .16, hh, 5, a, .03, g)
    prism(mat("#8d7b8f", shade="#645a7e"), (0, 0, -r * 1.1), r * .12, r, r * 1.1, 7, .3, .05, g)
    prism(mat(colour), (0, 0, 0), r, r, .25, 7, .3, .05, g)
    return g

def village(p, i, r=3.2):
    """A few homes and trees round the edge of an island, so each account has people living under it."""
    rnd = random.Random(40 + i)
    for a in (.15, .55, 2.6, 3.0, 3.5, 5.9):
        d = r * .74; x, y = d * math.cos(a), d * math.sin(a); s = rnd.uniform(.75, 1.15)
        if a in (.55, 3.0):
            prism(mat("#7a5238"), (x, y, .25), .07, .06, .4 * s, 5, 0, .02, p); gem(mat("#5f9e55"), (x, y, .95 * s), .3 * s, .42 * s, .02, p)
        else:
            box(mat("#efe3c8"), (x, y, .25 + .3 * s), (.6 * s, .5 * s, .6 * s), a, .022, p)
            prism(mat("#b9643f"), (x, y, .25 + .6 * s), .52 * s, .02, .42 * s, 4, a + math.pi / 4, .022, p)
            box(mat("#ffc86e", flat=True), (x, y - .33 * s, .25 + .33 * s), (.13, .03, .18), 0, 0, p)

def shot_archive():
    g = archive(None); m = motes(90, 1); prism(mat("#6f6a9c"), (0, 0, -7), 2, 8, 7, 9, .2, .06); cam = camera(38)
    def at(t):
        orbit(m, t); k = ease(t)
        aim(cam, mix((6, -40, 3), (3, -27, 9), k), mix((0, 0, 6.5), (0, 0, 8.5), k))
    return at

def shot_break():
    g = archive(None); m = motes(60, 2); base = [Vector(o.location) for o in g]
    way = [Vector(v) for v in ((-13, 3, -3), (10, -1, -1.5), (-8, 0, 4), (12, 4, 5), (0, 2, 9))]
    under = [rock((0, 0, 0), 2.6 - i * .3, FIVE[i], g[i]) for i in range(5)]
    cam = camera(34)
    def at(t):
        orbit(m, t * 1.5); k = ease((t - .22) / .7)
        shake = .25 * math.sin(t * 90) * (1 if .08 < t < .3 else 0)
        for i, o in enumerate(g):
            o.location = base[i] + way[i] * k; o.rotation_euler = (.14 * k * (i - 2), .1 * k * ((-1) ** i), .5 * k * (i - 2) * .4)
            under[i].scale = (ease(k * 3),) * 3
        aim(cam, (3 + shake, -34 - 14 * k, 9 + shake), (0, 0, 7.5))
    return at

def emblem(i, p):
    c = mat(FIVE[i]); white = mat("#f4ecd8")
    if i == 0:      # pillars under a crown ring: saboteurs
        for x in (-1.2, 0, 1.2): prism(white, (x, 0, .2), .3, .3, 2.4 if x else 3.2, 6, 0, .04, p); gem(c, (x, 0, 3 if x else 3.8), .3, .45, .03, p)
    elif i == 1:    # a great tree: dug too deep
        prism(mat("#7a5238"), (0, 0, .2), .5, .25, 2.2, 6, 0, .04, p)
        for x, z, r in ((0, 3.2, 1.4), (-1, 2.5, .9), (1.1, 2.7, 1)): gem(c, (x, 0, z), r, r, .04, p)
    elif i == 2:    # torn banners: betrayal
        for x, h in ((-1.1, 3), (1, 3.6)):
            prism(mat("#4a3b36"), (x, 0, .2), .1, .1, h, 6, 0, .03, p)
            mesh("flag", [(x, 0, h), (x + 1.3, 0, h - .2), (x + .8, 0, h - .7), (x + 1.2, 0, h - 1.3), (x, 0, h - 1.5)], [(0, 1, 2, 3, 4)], mat(FIVE[i], flat=True), 0, p)
    elif i == 3:    # floating crystals: forbidden knowledge
        for x, z, r in ((0, 2.4, .8), (-1.3, 1.6, .4), (1.3, 3.1, .45)): gem(c, (x, 0, z), r, r * 1.8, .04, p)
    else:           # an open arch with nothing behind it: cannot be known
        for x in (-1.3, 1.3): box(white, (x, 0, 1.5), (.55, .55, 2.6), 0, .04, p)
        for k in range(1, 8):
            a = math.pi * k / 8; o = box(white, (1.3 * math.cos(a), 0, 2.8 + 1.1 * math.sin(a)), (.5, .55, .5), 0, .03, p); o.rotation_euler.y = -a
        gem(c, (0, 0, 5), .35, .5, .03, p)

def shot_five():
    isles = []
    for i in range(5):
        p = rock((i * 14, 0, (i % 2) * 1.2), 3.2, FIVE[i]); emblem(i, p); village(p, i); isles.append(p)
    m = []
    r = random.Random(7)
    for _ in range(120):
        gem(mat(r.choice(["#8ff3e4", "#ffd98a", "#e9e4ff"]), flat=True), (r.uniform(-12, 70), r.uniform(4, 20), r.uniform(-6, 12)), .08, .18, .012)
    cam = camera(42)
    def at(t):
        k = t * 5; i = min(int(k), 4); f = k - i   # hold on each island, then glide to the next
        x = i * 14 + (14 * ease((f - .72) / .28) if i < 4 else 0)
        for n, p in enumerate(isles): p.location.z = (n % 2) * 1.2 + .3 * math.sin(t * 16 + n)
        aim(cam, (x + 1.5 - 2.5 * f, -17, 4), (x, 0, 1.6))
    return at

def shot_gate():
    town("SM_Gate", (0, 0, 0))
    for x in range(-4, 5):
        for y in range(-4, 1): town("SM_Paving_4m", (x * 4, y * 4 + 2, 0), ink=.01)
    town("SM_Backdrop_Hills", (0, 4, -.05), ink=0)
    lamps = [town("SM_Lamp", (-4.2, -2.5, 0)), town("SM_Lamp", (4.2, -2.5, 0), math.pi)]
    seam = box(mat("#d8fff6", flat=True), (0, -.75, 1.6), (.05, .05, 3), 0, 0)
    r = random.Random(3); sparks = [(gem(mat("#8ff3e4", flat=True), (0, 0, 0), .05, .11, .01), r.uniform(-1.6, 1.6), r.random(), r.uniform(.6, 1.4)) for _ in range(60)]
    cam = camera(35)
    def at(t):
        k = ease(t); wake = ease((t - .25) / .6)
        seam.scale = (1 + wake * 7, 1, max(wake, .001)); seam.hide_render = wake <= 0
        for o, x, ph, s in sparks:
            z = (ph + t * s * 1.6) % 1; o.location = (x * (.3 + z), -1 - z * 1.5, .3 + z * 5); o.scale = (wake,) * 3; o.hide_render = wake <= 0
        aim(cam, mix((-7, -17, 2.0), (-.8, -9.5, 2.6), k), mix((0, 0, 2.8), (0, 0, 2.4), k))
    return at

if __name__ == "__main__":
    out = sys.argv[1]; still = "--still" in sys.argv; sample = "--sample" in sys.argv
    if still and sample: raise ValueError("Choose --still or --sample")
    if still: out = os.path.join(out, "preview")
    if sample: out = os.path.join(out, "quality-check")
    os.makedirs(out, exist_ok=True)
    for name in [a for a in sys.argv[2:] if a not in ("--still", "--sample")] or list(SECONDS):
        reset(); at = globals()["shot_" + name](); n = SECONDS[name] * FPS
        for f in ([int(n * .3), int(n * .85)] if still else sample_frames(name) if sample else range(n)):
            at(f / (n - 1)); render(f"{out}/{name}_{f:04d}.png", *((640, 360) if still else (W, H)), samples=6 if still else SAMPLES)
        print("DONE", name, flush=True)
