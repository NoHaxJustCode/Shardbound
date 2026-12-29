"""The detailed look: realistic colours, drawn textures laid on in world space, ink lines.
    python rich.py <passes_dir> <out_dir>      (passes from: geo.py day, geo.py face)
Every texture here is drawn by code: a tile of shade and a tile of ink, applied by the facing of the surface.
"""
import sys, os
import numpy as np, cv2
from looks import W, H, ROLES, R, HERO, exr, edges, stroke, soft, paint, grad, hx, noise, cracks, danger_sky

_pc = np.percentile
np.percentile = lambda a, *k, **q: _pc(a, *k, **q) if np.size(a) else 1.6
N, M = 1024, 2.0   # tile size in pixels, and in metres
rng = np.random.default_rng(12)


def tnoise(cell, seed):  # noise that wraps at the tile edge
    k = N // cell
    g = np.random.default_rng(seed).random((k, k)).astype(np.float32)
    big = cv2.resize(np.tile(g, (3, 3)), (3 * N, 3 * N), interpolation=cv2.INTER_CUBIC)
    return big[N:2 * N, N:2 * N]


def wrapped(draw, pts, *a):  # draw a line on all nine copies, so it wraps
    for dx in (-N, 0, N):
        for dy in (-N, 0, N):
            cv2.polylines(draw, [np.int32(pts + np.array([dx, dy]))], False, *a, cv2.LINE_AA)


def wobble(p0, p1, amp, n=12):
    t = np.linspace(0, 1, n)[:, None]; p = p0 + (np.array(p1) - p0) * t
    p[1:-1] += rng.uniform(-amp, amp, (n - 2, 2))
    return p


def base():
    return 1 + (tnoise(128, 1) - .5) * .16 + (tnoise(32, 2) - .5) * .08 + (tnoise(4, 3) - .5) * .07


def speckle(ink, n, r=2, v=150):
    for _ in range(n):
        cv2.circle(ink, (int(rng.integers(N)), int(rng.integers(N))), int(rng.integers(1, r + 1)), v, -1, cv2.LINE_AA)


def crack(ink, shade, start, steps, th=3):
    p = [np.array(start, float)]; a = rng.uniform(0, 6.3)
    for _ in range(steps):
        a += rng.uniform(-.8, .8); p.append(p[-1] + 26 * np.array([np.cos(a), np.sin(a)]))
    wrapped(ink, np.array(p), 235, th); wrapped(shade, np.array(p) + [4, 4], 1.14, 2)


def blocks(rows, lengths, cracks_n=14, v=.11):
    """Cut stone or boards: rows of pieces with drawn joints, each its own tone, lit along the top."""
    shade = base(); ink = np.zeros((N, N), np.uint8)
    rh = N / rows
    for j in range(rows):
        x = rng.uniform(0, N); end = x + N
        while x < end - 30:
            w = min(rng.uniform(*lengths), end - x)
            if end - x - w < lengths[0] * .6: w = end - x
            tone = rng.uniform(1 - v, 1 + v)
            for dx in (0, -N, -2 * N):
                a, b = int(x + dx), int(x + dx + w)
                if b > 0 and a < N:
                    y0, y1 = int(j * rh), int((j + 1) * rh)
                    shade[y0:y1, max(a, 0):min(b, N)] *= tone
                    shade[y0 + 6:y0 + 16, max(a + 10, 0):max(min(b - 10, N), 0)] *= 1.13
                    shade[y1 - 18:y1 - 4, max(a + 6, 0):max(min(b - 6, N), 0)] *= .86
            wrapped(ink, wobble(np.array([x, j * rh + 4]), (x + rng.uniform(-6, 6), (j + 1) * rh - 4), 3), 235, 6)
            x += w
        wrapped(ink, wobble(np.array([0.0, j * rh]), (N, j * rh), 3.5, 40), 235, 6)
    for _ in range(cracks_n): crack(ink, shade, rng.uniform(0, N, 2), int(rng.integers(3, 8)))
    speckle(ink, 900, 3, 120)
    return shade, ink


def cobbles(n=130):
    pts = []
    side = int(n ** .5)
    for i in range(side):
        for j in range(side):
            pts.append(((i + .5 + rng.uniform(-.36, .36)) * N / side, (j + .5 + rng.uniform(-.36, .36)) * N / side))
    pts = np.array(pts, np.float32); tones = rng.uniform(.87, 1.12, len(pts)).astype(np.float32)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    xx += (tnoise(32, 7) - .5) * 26; yy += (tnoise(32, 8) - .5) * 26
    d1 = np.full((N, N), 1e9, np.float32); d2 = d1.copy(); who = np.zeros((N, N), np.int32)
    for k, (px, py) in enumerate(pts):
        dx = (xx - px + N / 2) % N - N / 2; dy = (yy - py + N / 2) % N - N / 2
        d = np.hypot(dx, dy); nearer = d < d1
        d2 = np.where(nearer, d1, np.minimum(d2, d)); who[nearer] = k; d1 = np.where(nearer, d, d1)
    gap = d2 - d1
    ink = (np.clip(11 - gap, 0, 1) * 215).astype(np.uint8)
    shade = base() * tones[who] * (1 - .16 * np.clip((30 - gap) / 30, 0, 1))
    hi = np.roll(np.roll(ink, 9, 0), 7, 1)
    shade *= 1 + .2 * (hi / 215.0) * (ink == 0)
    speckle(ink, 700, 3, 110)
    return shade.astype(np.float32), ink


def plaster():
    shade = 1 + (tnoise(256, 4) - .5) * .22 + (tnoise(64, 5) - .5) * .12 + (tnoise(4, 6) - .5) * .09
    ink = np.zeros((N, N), np.uint8)
    for _ in range(4):  # patches where the bricks show
        c = rng.uniform(0, N, 2); t = np.linspace(0, 6.3, 18)
        r = rng.uniform(60, 120); blob = c + np.c_[np.cos(t) * r * 1.4, np.sin(t) * r] * rng.uniform(.6, 1.2, (18, 1))
        blob[-1] = blob[0]
        m = np.zeros((N, N), np.uint8); cv2.fillPoly(m, [np.int32(blob)], 255)
        shade[m > 0] *= .84
        for row in range(int(c[1] - r * 1.2), int(c[1] + r * 1.2), 34):
            line = np.zeros((N, N), np.uint8); cv2.line(line, (0, row % N), (N, row % N), 255, 3)
            for x in range(int(c[0] - r * 2) + (row // 34 % 2) * 38, int(c[0] + r * 2), 76):
                cv2.line(line, (x, row % N), (x, row % N + 34), 255, 3)
            ink[(line > 0) & (m > 0)] = 190
        wrapped(ink, blob, 210, 4)
    for _ in range(12): crack(ink, shade, rng.uniform(0, N, 2), int(rng.integers(3, 9)), 2)
    for _ in range(260):  # short brush ticks
        p = rng.uniform(0, N, 2); wrapped(ink, np.array([p, p + [rng.uniform(8, 26), rng.uniform(-5, 5)]]), 90, 2)
    speckle(ink, 800, 2, 110)
    return shade.astype(np.float32), ink


def tiles(rows=9, per=11):
    shade = base(); ink = np.zeros((N, N), np.uint8)
    rh, tw = N / rows, N / per
    for j in range(rows):
        for i in range(per):
            x = (i + .5 * (j % 2)) * tw; y = j * rh
            tone = rng.uniform(.82, 1.14)
            t = np.linspace(0, np.pi, 12)
            curve = np.c_[x + tw / 2 - np.cos(t) * tw / 2, y + rh * .68 + np.sin(t) * rh * .3]
            poly = np.r_[[[x, y]], curve, [[x + tw, y]]]
            for dx in (-N, 0, N):
                m = np.zeros((N, N), np.uint8); cv2.fillPoly(m, [np.int32(poly + [dx, 0])], 255)
                shade[m > 0] *= tone
            shade[int(y):int(y + rh * .3)] *= 1.0
            wrapped(ink, curve, 235, 6); wrapped(ink, np.array([[x, y], [x, y + rh * .68]]), 200, 4)
        shade[int(j * rh):int(j * rh + rh * .26)] *= .8
    speckle(ink, 500, 3, 120)
    return shade, ink


def wood(planks=12):
    shade = base(); ink = np.zeros((N, N), np.uint8); pw = N / planks
    for i in range(planks):
        x = i * pw
        shade[:, int(x):int(x + pw)] *= rng.uniform(.84, 1.14)
        wrapped(ink, wobble(np.array([x, 0.0]), (x, N), 2, 30), 235, 5)
        for _ in range(5):
            gx = x + rng.uniform(10, pw - 10); y = rng.uniform(0, N)
            wrapped(ink, wobble(np.array([gx, y]), (gx + rng.uniform(-8, 8), y + rng.uniform(120, 420)), 4, 14), 150, 2)
        k = (int(x + pw / 2), int(rng.integers(30, N - 30)))
        cv2.ellipse(ink, k, (9, 20), 0, 0, 360, 210, 3, cv2.LINE_AA); cv2.ellipse(ink, k, (3, 7), 0, 0, 360, 210, -1, cv2.LINE_AA)
    return shade, ink


def weave():
    shade = 1 + (tnoise(64, 9) - .5) * .14 + (tnoise(4, 10) - .5) * .1
    ink = np.zeros((N, N), np.uint8)
    for _ in range(2600):
        p = rng.uniform(0, N, 2); a = .9 if rng.random() < .6 else -.6
        wrapped(ink, np.array([p, p + 22 * np.array([np.cos(a), np.sin(a)])]), 75, 2)
    return shade.astype(np.float32), ink


def rock():
    shade = 1 + (tnoise(128, 13) - .5) * .34 + (tnoise(16, 14) - .5) * .16
    ink = np.zeros((N, N), np.uint8)
    for _ in range(40): crack(ink, shade, rng.uniform(0, N, 2), int(rng.integers(3, 10)), 4)
    speckle(ink, 1400, 4, 140)
    return shade.astype(np.float32), ink


def sample(tex, u, v, metres):
    mx = (u * N / metres).astype(np.float32) % N; my = (v * N / metres).astype(np.float32) % N
    # shrink the tile before reading it far away, so fine ink does not turn to glitter
    return cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def load(src, kind):
    c = exr(f"{src}/{kind}_id.exr"); l = exr(f"{src}/{kind}_light.exr")
    role = np.rint(c["role.X"]).astype(np.uint8); role[role >= len(ROLES)] = R["hskin"]; role[c["Combined.A"] < .5] = 0
    alb = np.dstack([c["Combined." + x] for x in "RGB"]).clip(0, 1)
    alb = np.where(alb <= .0031308, alb * 12.92, 1.055 * alb ** (1 / 2.4) - .055)
    light = sum(l["Combined." + x] * w for x, w in zip("RGB", (.21, .72, .07))).astype(np.float32)
    return dict(role=role, hero=(alb * 255).astype(np.uint8), depth=np.where(role, c["Depth.Z"], 500).astype(np.float32),
                ident=c["ident.X"], nrm=np.dstack([c["nrm." + x] for x in "RGB"]),
                pos=np.dstack([c["pos." + x] for x in "RGB"]), z=c["pos.B"], light=cv2.resize(light, (W, H)))


# Natural colours. Red is kept for danger.
PAL = dict(ground="a89c8a", ground2="9d927f", path="b5a78f", wall="dccfb2", wall2="a9a295", wall3="c29a68", roof="a8603e",
           trim="bfb39c", hole="35302e", accent="4f6d7a", stair="b3a68e", leaf="66803f", trunk="5d4330", glow="efc56f",
           stone="83847a", crystal="7fd0c8", far="b9b6a6", wood="8a6440", frame="d8cdb4", shutter="5f7a62", flower="d9a441",
           linen="ded6c2", metal="55545a", pot="a9653f", sack="b69a6c")
SURF = dict(ground="cobble", ground2="cobble", path="cobble", wall="plaster", wall2="ashlar", wall3="plaster", roof="tiles",
            trim="ashlar_small", accent="weave", stair="ashlar_small", trunk="wood", stone="rock", far="plaster", wood="wood",
            shutter="wood", linen="weave", sack="weave", pot="rock", hole=None)
METRES = dict(cobble=2.4, plaster=2.6, ashlar=2.0, ashlar_small=1.2, tiles=1.8, wood=1.4, weave=.8, rock=1.6)
INK = hx("2b211c")


def textures():
    return dict(cobble=cobbles(), plaster=plaster(), ashlar=blocks(6, (190, 380)), ashlar_small=blocks(5, (260, 520), 6, .09),
                tiles=tiles(), wood=wood(), weave=weave(), rock=rock())


def clouds(sky, seed=3):
    g = np.random.default_rng(seed)
    for cx, cy, w in ((420, 420, 560), (1250, 170, 420), (2380, 300, 640), (3000, 620, 380), (1850, 520, 340)):
        m = np.zeros((H, W), np.uint8)
        for i in range(14):
            t = g.uniform(-.5, .5); r = int(w * g.uniform(.09, .17) * (1 - abs(t)))
            cv2.circle(m, (int(cx + t * w), int(cy - r * .5 - g.uniform(0, w * .07) * (1 - 2 * abs(t)))), max(r, 14), 255, -1, cv2.LINE_AA)
        m[int(cy):] = 0
        a = m / 255.0
        paint(sky, a, hx("f4f0e4"))
        under = a * (1 - np.roll(m, -34, 0) / 255.0)
        paint(sky, under, hx("c3ccd4"))
        paint(sky, stroke((cv2.Canny(m, 80, 160) > 0), 1.6, 1.0, .8, seed + 4), hx("6f7884"), .55)


def draw(src, kind, T, danger=False):
    p = load(src, kind); role = p["role"]; hero, sil, crease, inner = edges(p)
    nrm, pos, z, dep = p["nrm"], p["pos"], p["pos"][..., 2], p["depth"]
    pal = np.zeros((len(ROLES), 3), np.float32)
    for k, v in PAL.items(): pal[R[k]] = hx(v)
    if danger:
        pal[R["stone"]] = hx("3a3034"); pal[R["crystal"]] = hx("ff2a3c"); pal[R["glow"]] = hx("e8b45c")
    img = pal[role].copy()
    world = (role > 0) & ~hero
    top = nrm[..., 2] > .75; sidex = ~top & (np.abs(nrm[..., 0]) > np.abs(nrm[..., 1]))
    x, y = pos[..., 0], pos[..., 1]
    u = np.where(sidex, y, x); v = np.where(top, y, -z)
    far_fade = np.clip(1 - (dep - 9) / 22, .15, 1)
    for surf, tex in T.items():
        ids = [R[k] for k, s in SURF.items() if s == surf]
        m = np.isin(role, ids)
        if not m.any(): continue
        sh = sample(tex[0], u, v, METRES[surf]); ik = sample(tex[1], u, v, METRES[surf]).astype(np.float32) / 255
        sh = 1 + (sh - 1) * (.4 + .6 * far_fade)
        img[m] *= sh[m, None]
        paint(img, ik * m * far_fade * (.5 if surf in ("plaster", "weave") else .72), INK)
    # Greens: every leaf its own tone.
    ident = p["ident"].astype(np.float32)
    for name in ("leaf", "flower"):
        m = role == R[name]
        k = (ident[m] * 7.13) % 1
        img[m] *= (.72 + .55 * k)[:, None]
        if name == "leaf": img[m] += (k > .72)[:, None] * np.float32([18, 14, -8])
        else: img[m] = np.where((k < .33)[:, None], hx("e7ddd0"), np.where((k < .66)[:, None], hx("8d77a8"), img[m]))
    # Age: grime rising from the ground, rain streaks, mossy tops on stone.
    walls = world & ~top & (role != R["leaf"]) & (role != R["glow"])
    paint(img, np.clip((.9 - z) / .9, 0, 1) * walls * (.3 + .4 * noise(41, 40)), hx("4f4638"))
    streak = cv2.resize(np.random.default_rng(5).random((60, 700)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    paint(img, np.clip((streak - .66) * 3, 0, 1) * walls * np.isin(role, [R["wall"], R["wall2"], R["wall3"]]) * .2, hx("5a4d40"))
    mossy = np.isin(role, [R["stone"], R["stair"], R["trim"], R["ground"], R["ground2"]])
    paint(img, soft(np.clip((noise(42, 90) - .64) * 6, 0, 1) * mossy * (noise(43, 9) > .42), 1) * .55, hx("5f7436"))
    # Daylight: a warm sun, cool shadow, a soft fall-off under things.
    lit = cv2.resize(cv2.GaussianBlur(cv2.resize(p["light"], (W // 2, H // 2)), (0, 0), 1.5), (W, H))
    th = .5
    sh = soft((lit + (noise(11, 24) - .5) * .05 < th) & (role > 0) & (role != R["glow"]), 1.2)
    open_ = np.clip(.86 + .18 * np.clip(lit / .9, 0, 1), 0, 1.06)
    img[world] *= open_[world, None]
    img *= 1 + (sh * ~hero)[..., None] * (np.float32([.60, .63, .78]) - 1)
    img *= 1 + ((1 - sh) * world)[..., None] * (np.float32([1.07, 1.02, .93]) - 1)
    # Worn edges catch the light.
    wear = stroke(crease & (dep < 16), 2.6, .6, .5, 8) * (1 - stroke(crease & (dep < 16), .8, .6, .5, 8))
    wear = np.roll(wear, (3, 2), (0, 1))
    paint(img, wear * world * (noise(44, 30) > .35) * (1 - .6 * sh) * (role != R["leaf"]), hx("fff2d8"), .45)
    # Sky
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None].repeat(W, 1)
    if danger:
        sky = grad([(0, "2a1216"), (.3, "6e2128"), (.62, "a8584c")], yy)
        danger_sky(sky, np.ones((H, W), bool))
    else:
        sky = grad([(0, "6f9dc2"), (.45, "b7d0d8"), (.75, "e8e2cc")], yy); clouds(sky)
    haze = np.clip((dep - 13) / 38, 0, 1) * .6 * (role > 0)
    img += haze[..., None] * (hx("8a5650" if danger else "c3cfd0") - img)
    img = np.where(role[..., None] == 0, sky, img).astype(np.float32)
    # The Lancer: her own painted colours, plus drawn cloth, leather and hair strokes.
    flat = cv2.bilateralFilter(p["hero"], 9, 30, 9).astype(np.float32)
    g = flat @ np.float32([.3, .59, .11]); flat = np.clip((g[..., None] + (flat - g[..., None]) * 1.02) * 1.04 + 4, 0, 255)
    close = kind == "face"
    hu = np.where(sidex, y, x)
    for name, surf, m_, a in (("hcloth", "weave", .3, .42), ("hgear", "rock", .35, .3), ("hspear", "wood", .25, .4)):
        m = role == R[name]
        if not m.any(): continue
        s_ = sample(T[surf][0], hu, -z, m_); ik = sample(T[surf][1], hu, -z, m_).astype(np.float32) / 255
        flat[m] *= (1 + (s_[m] - 1) * .8)[:, None]
        paint(flat, ik * m * a, INK)
    hsh = soft((lit < (.42 if close else .47)) & hero, 4 if close else 1.5)
    skin = role == R["hskin"]
    flat *= 1 + (hsh * ~skin)[..., None] * (np.float32([.66, .64, .76]) - 1)
    flat *= 1 + (hsh * skin)[..., None] * (np.float32([.88, .74, .72]) - 1)
    deep = soft((lit < .34) & hero & ~skin, 2)
    paint(flat, deep * dots_hatch(), INK, .45)
    if close:  # drawn blush and catch-lights of a painted face
        blush = soft(skin & (z > p_head_z(p) - .06) & (z < p_head_z(p) - .03), 26) * skin
        paint(flat, blush * np.clip((hatch_fine() + .25), 0, 1), hx("d9776a"), .2)
    img = np.where(hero[..., None], flat, img).astype(np.float32)
    # Lamps and crystals glow.
    glow = (role == R["crystal"]) | ((role == R["glow"]) & (dep > 5))
    g_ = cv2.resize(glow.astype(np.float32), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g_ = cv2.resize(cv2.GaussianBlur(g_, (0, 0), 12), (W, H))
    img += (g_ * (.9 if danger else .25))[..., None] * hx("ff1f3c" if danger else "ffd48a")
    # Ink
    leafy = (role == R["leaf"]) | (role == R["flower"])
    near = dep < 14
    paint(img, stroke(sil & ~hero & ~leafy & near, 1.7, 1.0, .9), INK)
    paint(img, stroke(sil & ~hero & ~leafy & ~near, .9, .8, .5), INK, .7)
    paint(img, stroke(crease & ~leafy & near, .8, 1.0, .9, 5), INK, .85)
    paint(img, stroke(sil & leafy, .6, .6, .5, 6), INK, .55)
    halo = cv2.dilate(hero.astype(np.uint8), np.ones((5, 5), np.uint8))
    rim = cv2.morphologyEx(halo, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    paint(img, stroke(rim, 2.4 if close else 1.8, .4, .9, 9), INK)
    lum = cv2.cvtColor(p["hero"], cv2.COLOR_RGB2GRAY)
    lines = (cv2.Canny(cv2.GaussianBlur(lum, (0, 0), 2.6 if close else 2.0), 22, 60) > 0) & hero
    paint(img, stroke(lines & ~skin, 1.2 if close else .7, .3, .6, 14), INK, .7)
    paint(img, stroke(lines & skin, .8 if close else .5, 0, 0), hx("5a2c28"), .55)
    if danger:
        cracks(img, p)
        grey = img @ np.float32([.3, .59, .11])
        keep = np.isin(role, [R["crystal"], R["glow"]]) | hero | (role == 0)
        img += ((grey[..., None] - img) * .3) * (~keep)[..., None]
        img *= np.float32([1.0, .86, .84])
    img += ((noise(31, 3) - .5) * 14 + (noise(32, 260) - .5) * 12)[..., None]
    if close:  # the street behind her is soft
        back = cv2.GaussianBlur(img, (0, 0), 7)
        m = soft(cv2.dilate(hero.astype(np.uint8), np.ones((7, 7), np.uint8)), 3)
        img = img * m[..., None] + back * (1 - m[..., None])
    return cv2.resize(img.clip(0, 255).astype(np.uint8), (1600, 900), interpolation=cv2.INTER_AREA)


_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def dots_hatch():
    u = _xx * .7 + _yy * .71 + noise(51, 30) * 6
    return np.clip(1.7 - np.abs(u % 15 - 7.5), 0, 1)


def hatch_fine():
    u = _xx * .5 + _yy * .87 + noise(52, 20) * 5
    return np.clip(2.2 - np.abs(u % 13 - 6.5), 0, 1)


def p_head_z(p):  # height of the eyes: just under the middle of her face
    zz = p["pos"][..., 2][p["role"] == R["hskin"]]
    return float(np.percentile(zz[zz > 1.3], 62))


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    T = textures()
    for name, kind, danger in [q for q in (("day", "day", False), ("front", "front", False), ("face", "face", False)) if os.path.exists(f"{src}/{q[1]}_id.exr")]:
        cv2.imwrite(f"{out}/{name}.png", draw(src, kind, T, danger)[..., ::-1]); print(name, flush=True)
