"""Ten drawn looks from the same render passes (geo.py). Every step is a screen-space or material rule that a live
engine can run.    python looks.py <passes_dir> <out_dir> [numbers...]
"""
import sys, os
import numpy as np, cv2, OpenEXR
from concurrent.futures import ProcessPoolExecutor

cv2.setNumThreads(0)  # worker processes are forked; a thread pool here would hang them
W, H = 3200, 1800
ROLES = ["sky", "ground", "ground2", "wall", "wall2", "wall3", "roof", "trim", "hole", "accent", "stair", "leaf", "trunk",
         "glow", "stone", "crystal", "far", "hskin", "hhair", "hcloth", "hgear", "hspear", "path", "wood", "frame", "shutter", "flower", "linen", "metal", "pot", "sack"]
R = {n: i for i, n in enumerate(ROLES)}
HERO = [R[n] for n in ROLES if n.startswith("h") and n != "hole"]


def exr(path):
    f = OpenEXR.File(path, separate_channels=True)
    return {k.split(".", 1)[1]: v.pixels for p in f.parts for k, v in p.channels.items()}


def load(src, kind):
    cache = f"{src}/{kind}.npz"
    if os.path.exists(cache): return dict(np.load(cache))
    c = exr(f"{src}/{kind}_id.exr"); l = exr(f"{src}/{kind}_light.exr")
    role = np.rint(c["role.X"]).astype(np.uint8); role[role >= len(ROLES)] = R["hskin"]  # see-through layers add up
    role[c["Combined.A"] < .5] = 0
    alb = np.dstack([c["Combined." + x] for x in "RGB"]).clip(0, 1)
    alb = np.where(alb <= .0031308, alb * 12.92, 1.055 * alb ** (1 / 2.4) - .055)
    light = sum(l["Combined." + x] * w for x, w in zip("RGB", (.21, .72, .07))).astype(np.float32)
    d = dict(role=role, hero=(alb * 255).astype(np.uint8), depth=np.where(role, c["Depth.Z"], 500).astype(np.float32),
             ident=c["ident.X"].astype(np.float16), nrm=np.dstack([c["nrm." + x] for x in "RGB"]).astype(np.float16),
             z=c["pos.B"].astype(np.float32), light=cv2.resize(light, (W, H)))
    np.savez(cache, **d)
    return d


def hx(s): return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def noise(seed, cell):
    g = np.random.default_rng(seed).random((H // cell + 3, W // cell + 3)).astype(np.float32)
    return cv2.resize(g, ((W // cell + 3) * cell, (H // cell + 3) * cell), interpolation=cv2.INTER_CUBIC)[:H, :W]


def paint(img, mask, colour, a=1.0):
    m = (mask.astype(np.float32) * a)[..., None]
    img += m * (colour - img)


def soft(mask, s=1.2): return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), s)


def grad(stops, t):
    xs = [s[0] for s in stops]; cs = np.array([hx(s[1]) for s in stops])
    return np.dstack([np.interp(t, xs, cs[:, i]) for i in range(3)]).astype(np.float32)


def diff(a, thr):
    m = np.zeros(a.shape[:2], bool)
    for ax in (0, 1):
        d = np.abs(np.diff(a, axis=ax)); d = d.max(2) if d.ndim == 3 else d
        if ax: m[:, :-1] |= d > thr
        else: m[:-1] |= d > thr
    return m


def edges(p):
    role, dep = p["role"], p["depth"]
    hero = np.isin(role, HERO)
    lap = np.abs(cv2.Laplacian(1.0 / dep, cv2.CV_32F))
    sil = diff(role.astype(np.float32), .5) & ~cv2.erode(hero.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    jump = lap > .006
    crease = diff(p["nrm"].astype(np.float32), .5) & ~hero & (dep < 40)
    lum = cv2.cvtColor(p["hero"], cv2.COLOR_RGB2GRAY)
    inner = (cv2.Canny(cv2.GaussianBlur(lum, (0, 0), 2.2), 30, 80) > 0) & hero
    return hero, sil | jump, crease, inner


def stroke(mask, width, wob=0.0, vary=0.0, seed=3):
    """A drawn line along the mask: width in output pixels, nudged by wob, thick and thin by vary."""
    m = mask.astype(np.uint8) * 255
    k = lambda w: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(1, int(w * 2)),) * 2)
    out = cv2.dilate(m, k(width))
    if vary:
        fat = cv2.dilate(m, k(width * (1 + vary)))
        t = np.clip((noise(seed + 7, 90) - .35) * 3, 0, 1)
        out = (out + t * (fat.astype(np.float32) - out)).astype(np.uint8)
    if wob:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        xx += (noise(seed, 46) - .5) * wob * 4; yy += (noise(seed + 1, 46) - .5) * wob * 4
        out = cv2.remap(out, xx, yy, cv2.INTER_LINEAR)
    return out.astype(np.float32) / 255


def dots(cell, size, angle=.5):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx * np.cos(angle) + yy * np.sin(angle); v = -xx * np.sin(angle) + yy * np.cos(angle)
    r = np.hypot(u % cell - cell / 2, v % cell - cell / 2)
    return np.clip(cell * size - r + .5, 0, 1)


def hatch(cell, thick, angle=.8, seed=2):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx * np.cos(angle) + yy * np.sin(angle) + noise(seed, 30) * 7
    return np.clip(thick - np.abs(u % cell - cell / 2) + .5, 0, 1) * np.clip((noise(seed + 1, 70) - .2) * 4, 0, 1)


def star_shape(img, cx, cy, r0, r1, n, colour, a=1.0, seed=1):
    g = np.random.default_rng(seed); m = np.zeros((H, W), np.uint8); pts = []
    for i in range(n * 2):
        t = i * np.pi / n; r = (r1 * g.uniform(.6, 1.15)) if i % 2 == 0 else r0 * g.uniform(.8, 1.1)
        pts.append((cx + r * np.cos(t), cy + r * np.sin(t)))
    cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA)
    paint(img, m / 255.0, colour, a)


def disc(img, cx, cy, r, colour, a=1.0):
    m = np.zeros((H, W), np.uint8); cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    paint(img, m / 255.0, colour, a)


def sky_extras(S, img):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if "burst" in S:
        col, a, (cx, cy), n = S["burst"]
        ang = np.arctan2(yy - cy, xx - cx)
        paint(img, soft((ang * n / (2 * np.pi)) % 1 < .42, 1), hx(col), a)
    if "disc" in S:
        col, (cx, cy), r = S["disc"]; disc(img, cx, cy, r, hx(col))
    if "rings" in S:
        col, (cx, cy) = S["rings"]
        for r in (330, 450, 600):
            m = np.zeros((H, W), np.uint8); cv2.circle(m, (cx, cy), r, 255, 4, cv2.LINE_AA); paint(img, m / 255.0, hx(col), .55)
    if "stars" in S:
        g = np.random.default_rng(9)
        for _ in range(170):
            x, y, r = int(g.uniform(0, W)), int(g.uniform(0, H * .62)), g.uniform(2, 5)
            disc_small = np.int32([(x, y - r * 2.4), (x + r * .6, y - r * .6), (x + r * 2.4, y), (x + r * .6, y + r * .6),
                                   (x, y + r * 2.4), (x - r * .6, y + r * .6), (x - r * 2.4, y), (x - r * .6, y - r * .6)])
            cv2.fillPoly(img, [disc_small], [float(v) for v in hx(S["stars"])], cv2.LINE_AA)
    if "clouds" in S:
        for cx, cy, w in ((520, 300, 360), (2500, 190, 300), (2900, 520, 230), (980, 130, 200)):
            m = np.zeros((H, W), np.uint8)
            cv2.rectangle(m, (cx - w // 2, cy), (cx + w // 2, cy + 56), 255, -1)
            for dx in (-w // 2, w // 2): cv2.circle(m, (cx + dx, cy + 28), 28, 255, -1, cv2.LINE_AA)
            cv2.rectangle(m, (cx - w // 4, cy - 46), (cx + w // 3, cy), 255, -1)
            for dx in (-w // 4, w // 3): cv2.circle(m, (cx + dx, cy - 23), 23, 255, -1, cv2.LINE_AA)
            paint(img, m / 255.0, hx(S["clouds"]), .92)


def render(S, src):
    p = load(src, S["kind"])
    role = p["role"]; hero, sil, crease, inner = edges(p)
    nrm = p["nrm"].astype(np.float32); z = p["z"]; dep = p["depth"]; light = p["light"]
    pal = np.zeros((len(ROLES), 3), np.float32)
    for k, v in S["pal"].items(): pal[R[k]] = hx(v)
    img = pal[role].copy()
    # Each facing gets its own flat tone, as on a painted block.
    top = nrm[..., 2] > .6; side = (~top) & (np.abs(nrm[..., 0]) > np.abs(nrm[..., 1]))
    front = ~top & ~side
    world = (role > 0) & ~hero & (role != R["glow"]) & (role != R["hole"])
    for face, key in ((top, "top"), (side, "side"), (front, "front")):
        mult, tint, a = S["faces"][key]
        m = face & world
        img[m] = img[m] * mult * (1 - a) + hx(tint) * a
    if "height" in S:                                  # colour washes up or down the walls
        col, lo, hi, a = S["height"]
        t = np.clip((hi - z) / (hi - lo), 0, 1) * a
        paint(img, t * (world & ~top), hx(col))
    # Shadows: one hard step, drawn edge slightly loose.
    shade = cv2.resize(cv2.GaussianBlur(cv2.resize(light, (W // 2, H // 2)), (0, 0), 1.5), (W, H))
    shade = shade + (noise(11, 24) - .5) * .05
    sh = soft((shade < S.get("th", .52)) & (role > 0) & (role != R["glow"]), 1.0)
    col, a = S["shadow"]
    paint(img, sh * ~hero, hx(col), a)
    if "dots" in S:
        col, cell, size, a = S["dots"]
        mid = soft((shade < S.get("th", .52) + .16) & world, 2)
        paint(img, mid * dots(cell, size), hx(col), a)
    if "hatch" in S:
        col, cell, thick, a = S["hatch"]
        paint(img, sh * ~hero * hatch(cell, thick), hx(col), a)
    if "brush" in S:                                   # uneven, hand-laid fill
        n = (noise(21, 140) - .5) * .7 + (noise(22, 36) - .5) * .3
        img += (n * S["brush"] * 255 * ((role > 0) & ~hero))[..., None]
    # Sky
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None].repeat(W, 1)
    sky = grad(S["sky"], yy); sky_extras(S, sky)
    if "fog" in S:
        col, near, far, a = S["fog"]
        f = np.clip((dep - near) / (far - near), 0, 1) * a * (role > 0)
        img += f[..., None] * (hx(col) - img)
    if "void" in S:                                    # things far below fade into mist
        col = hx(S["void"]); paint(img, np.clip(-z / 9, 0, 1) * (role > 0) * ~hero, col)
    img = np.where(role[..., None] == 0, sky, img)
    # The Lancer: her own colours, flattened to a few tones, then restyled.
    h = p["hero"]
    flat = cv2.resize(cv2.bilateralFilter(cv2.resize(h, (W // 2, H // 2), interpolation=cv2.INTER_AREA), 9, 40, 7), (W, H)).astype(np.float32)
    g = flat @ np.array([.3, .59, .11], np.float32)
    H_ = S["hero"]
    flat = np.clip((g[..., None] + (flat - g[..., None]) * H_.get("sat", 1.25)) * H_.get("gain", 1.08) + H_.get("lift", 8), 0, 255)
    if "duo" in H_: flat = grad([(0, H_["duo"][0]), (.5, H_["duo"][1]), (1, H_["duo"][2])], np.clip(g / 210, 0, 1))
    if "tint" in H_: flat = flat * (1 - H_["tint"][1]) + flat * hx(H_["tint"][0]) / 255 * H_["tint"][1]
    paint(flat, soft((shade < .47) & hero, 1.5), hx(H_["shadow"][0]), H_["shadow"][1])
    img = np.where(hero[..., None], flat, img).astype(np.float32)
    # Lit windows and crystals bloom.
    if "glow" in S:
        col, a, rad = S["glow"]
        m = cv2.resize(((role == R["glow"]) | (role == R["crystal"])).astype(np.float32), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), rad), (W, H))
        img += (m * a)[..., None] * hx(col)
    # Lines
    wob, vary = S.get("wob", 1.0), S.get("vary", .6)
    if S.get("line"):
        col, w, a = S["line"]; paint(img, stroke(sil & ~hero, w, wob, vary), hx(col), a)
    if S.get("fine"):
        col, w, a = S["fine"]; paint(img, stroke(crease & (role != R["sky"]), w, wob, vary, 5), hx(col), a)
    halo = cv2.dilate(hero.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    if "sticker" in H_:                                # a cut-out border and offset block behind her
        for col, grow, dx, dy in H_["sticker"]:
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow * 2 + 1,) * 2)
            m = cv2.warpAffine(cv2.dilate(halo, k), np.float32([[1, 0, dx], [0, 1, dy]]), (W, H))
            paint(img, soft(m * ~hero, 1), hx(col))
    col, w = H_["line"]
    rim = (cv2.morphologyEx(halo, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0)
    paint(img, stroke(rim, w, .5, vary, 9), hx(col))
    paint(img, stroke(inner, w * .4, 0, 0), hx(col), .7)
    for f in S.get("after", []): f(img, p)
    if "misprint" in S:
        d = S["misprint"]; img[..., 0] = np.roll(img[..., 0], d, 1); img[..., 2] = np.roll(img[..., 2], -d, 0)
    img += ((noise(31, 3) - .5) * S.get("grain", 10) + (noise(32, 260) - .5) * S.get("grain", 10))[..., None]
    if "vignette" in S:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = np.clip((np.hypot((xx - W / 2) / W, (yy - H / 2) / H) - .33) * 2.6, 0, 1)
        paint(img, v, hx(S["vignette"][0]), S["vignette"][1])
    return cv2.resize(img.clip(0, 255).astype(np.uint8), (1600, 900), interpolation=cv2.INTER_AREA)


def pal(ground, ground2, path, wall, wall2, wall3, roof, trim, hole, accent, stair, leaf, trunk, glow, stone, crystal, far):
    return dict(locals())


def faces(top, side, front): return dict(top=top, side=side, front=front)


def cracks(img, p):
    """Danger breaking into a calm street: red splits running from under the gate."""
    role = p["role"]; g = np.random.default_rng(4); m = np.zeros((H, W), np.uint8)
    for x0, dx in ((1880, -1.6), (1930, -.7), (1980, -.1), (2040, .5), (2080, 1.3)):
        pt = np.array([x0, 1148.0])
        for i in range(11):
            nxt = pt + [dx * 85 + g.uniform(-75, 75), g.uniform(35, 85)]
            cv2.line(m, pt.astype(int), nxt.astype(int), 255, max(3, 17 - i * 2), cv2.LINE_AA); pt = nxt
    ground = np.isin(role, [R["ground"], R["ground2"], R["path"]])
    paint(img, (m / 255.0) * ground, hx("d3143c"))
    paint(img, stroke((cv2.Canny(m, 50, 150) > 0) & ground, 2.5, .6, .8), hx("1a1014"))


LOOKS = [
    ("Sugar Blocks", dict(kind="town", th=.5,
        pal=pal("f1cdb4", "ebc2aa", "fbe6c8", "f2a7a0", "8fc9c4", "f6c28a", "7b6aa8", "fff1dc", "5b4a78", "e4637c", "f7dcc0", "6fb59a", "8a5a6a", "ffe9a6", "a9a3c4", "7ff0e0", "c9b6d8"),
        faces=faces((1.08, "fff8ea", .12), (.84, "6a5a9a", .14), (1.0, "ffffff", 0)), height=("e98ca8", -.5, 5.5, .28),
        sky=[(0, "8fd0d6"), (.45, "f7dcc8"), (1, "f4b8a8")], disc=("fff6dc", (2260, 330), 170), clouds="fff3ea",
        fog=("f6d8cc", 14, 48, .65), shadow=("6e4f8c", .34), grain=7, wob=.3, vary=.2,
        hero=dict(shadow=("5c3a78", .34), line=("4a2c55", 1.3)))),
    ("Lilac Dream", dict(kind="dream", th=.5,
        pal=pal("b9a6dc", "ac98d2", "e6d3ee", "d7b4e2", "8f86d0", "e9b0cf", "4f4a92", "fdeefa", "2f2862", "ff8fae", "f3d8ea", "66b8b4", "5c4a7c", "fff0b8", "8d86b8", "9ffff0", "9d8fd0"),
        faces=faces((1.12, "fff0fa", .18), (.8, "3c2f7a", .2), (1.0, "ffffff", 0)), height=("ff9fc0", -3, 6, .4),
        sky=[(0, "231d58"), (.4, "7a5fb0"), (.72, "f0a6c8"), (1, "ffd9c0")], stars="fff4ff", rings=("ffe9f6", (1600, 520)),
        disc=("fde9f2", (1600, 520), 215), void="c7a6dc", fog=("b79ad8", 16, 55, .7), shadow=("3a2a72", .36),
        glow=("ffd9a8", .55, 9), fine=("fdf0ff", .6, .55), grain=8, wob=.6,
        hero=dict(shadow=("43307a", .38), line=("fff4ff", 1.6), sat=1.15))),
    ("Red Alert", dict(kind="slant", th=.46,
        pal=pal("e9e2da", "ddd3ca", "d31e3a", "f4efe6", "d31e3a", "e9e2da", "17131a", "ffffff", "0d0a10", "e0102c", "f4efe6", "26202a", "17131a", "fff04a", "3a333f", "ff2a48", "8c0f26"),
        faces=faces((1.0, "ffffff", .05), (.72, "d31e3a", .2), (.96, "ffffff", 0)),
        sky=[(0, "7d0a1e"), (1, "e8203c")], burst=("150a10", .85, (1600, 780), 17), shadow=("0c070c", .92),
        dots=("0c070c", 18, .24, .45), line=("0c070c", 3.6, 1.0), fine=("0c070c", 1.6, 1.0), vary=1.1, wob=1.2, grain=12,
        hero=dict(shadow=("2a0410", .7), line=("0c070c", 3.0), sat=1.45, gain=1.14,
                  sticker=[("e0102c", 30, -34, 14), ("ffffff", 14, 0, 0)]))),
    ("Midnight Gold", dict(kind="dream", th=.52,
        pal=pal("161c3a", "131834", "2a2e55", "232a58", "1b3452", "33244e", "0d1028", "c9a24e", "05060f", "a8233c", "3a3c68", "12413f", "2b1f2c", "ffd36a", "2c3050", "66f4ff", "171d42"),
        faces=faces((1.35, "4a5288", .12), (.66, "05061a", .1), (1.0, "ffffff", 0)),
        sky=[(0, "04050f"), (.55, "121a46"), (1, "33285c")], stars="ffe7a8", rings=("d8b25a", (1600, 480)),
        disc=("f3d98e", (1600, 480), 190), void="241e52", fog=("1c2050", 16, 55, .6), shadow=("02030c", .62),
        glow=("ffb845", .85, 10), line=("e9c46a", 1.7, 1.0), fine=("c9a24e", .8, .8), grain=9, wob=.5,
        hero=dict(shadow=("10123a", .5), line=("ffd98a", 1.9), gain=1.1, sat=1.2))),
    ("Four-Ink Poster", dict(kind="town", th=.52,
        pal=pal("f0e3c6", "e6d5b2", "e8503a", "e8503a", "1f7f86", "f2b23c", "232a4d", "f7efdc", "232a4d", "e8503a", "f0e3c6", "1f7f86", "232a4d", "f2b23c", "232a4d", "f2b23c", "7fb0ae"),
        faces=faces((1.0, "f7efdc", .1), (.86, "232a4d", .18), (1.0, "ffffff", 0)),
        sky=[(0, "f2b23c"), (1, "f7e3b0")], burst=("f7efdc", .5, (1600, 700), 26), disc=("e8503a", (1600, 420), 260),
        shadow=("232a4d", .72), dots=("232a4d", 15, .3, .75), line=("232a4d", 2.4, 1.0), fine=("232a4d", 1.0, .9),
        misprint=5, grain=30, wob=1.0,
        hero=dict(shadow=("232a4d", .66), line=("232a4d", 2.4), sat=1.3))),
    ("Ink and One Red", dict(kind="slant", th=.55,
        pal=pal("ece6da", "e2dbce", "d9d0c0", "f1ece1", "cfc8ba", "e6e0d3", "3c383c", "f8f4ea", "18151a", "d0142f", "e8e2d6", "8f8a84", "4a4448", "f8f4ea", "8a8588", "d0142f", "bdb6aa"),
        faces=faces((1.04, "ffffff", .1), (.84, "55505a", .12), (1.0, "ffffff", 0)),
        sky=[(0, "cfc7b8"), (1, "f4efe4")], disc=("d0142f", (2180, 360), 250), shadow=("141116", .8),
        hatch=("f1ece1", 17, 2.0, .65), line=("141116", 2.8, 1.0), fine=("141116", 1.3, .95), vary=1.3, wob=1.8, grain=26,
        hero=dict(shadow=("141116", .72), line=("141116", 2.6), duo=("141116", "8d868a", "f4efe4"),
                  sticker=[("d0142f", 16, -18, 8)]))),
    ("Long Evening", dict(kind="town", th=.56,
        pal=pal("d9885a", "cf7c52", "efa766", "f0a05a", "b05a6a", "e8784e", "5c2e52", "ffd9a0", "3a1c3c", "c22e48", "f3b272", "6d7a3e", "5a2c34", "fff1a8", "8a5e70", "8cf5e0", "a35a74"),
        faces=faces((1.1, "ffe2a8", .16), (.74, "57265c", .22), (1.02, "ffd090", .08)), height=("8a3560", -.5, 5, .35),
        sky=[(0, "4c3470"), (.4, "c2587a"), (.68, "ffa05c"), (1, "ffd488")], disc=("fff0b0", (1600, 640), 190), clouds="ffb07c",
        fog=("e8906c", 14, 50, .6), shadow=("4a1c52", .56), brush=.11, glow=("ffcf70", .5, 7),
        line=("4a1c34", 1.7, .9), fine=("6a2c40", .8, .55), grain=16, wob=1.5, vary=1.0, vignette=("3a1440", .5),
        hero=dict(shadow=("4a1c52", .52), line=("3a1228", 2.0), tint=("ffc890", .45), gain=1.12))),
    ("Moonlit Watercolour", dict(kind="dream", th=.5,
        pal=pal("7ea6b4", "739ba9", "b4ccc8", "9dc0c6", "5f86a8", "8fa8c4", "2f4a6e", "e4eee6", "1c2c48", "e79a86", "c8dad2", "4f8a80", "4a4a5a", "ffe2a0", "6f8494", "a8fff0", "6c8cac"),
        faces=faces((1.12, "eefff6", .14), (.82, "1f3a60", .18), (1.0, "ffffff", 0)), height=("3c5c8c", -3, 5, .4),
        sky=[(0, "14243f"), (.55, "3f6a8c"), (1, "a8cfc8")], stars="eefcff", disc=("f4fbe8", (1600, 500), 165), clouds="7fa8bc",
        void="8cb6bc", fog=("86aabc", 14, 50, .7), shadow=("1c3058", .4), brush=.11, glow=("ffd48a", .8, 12),
        line=("203450", 1.2, .6), grain=20, wob=2.6, vary=1.4,
        hero=dict(shadow=("22345c", .4), line=("182540", 1.6), tint=("c4dcff", .5), lift=14))),
    ("Sticker Pop", dict(kind="slant", th=.52,
        pal=pal("ffd23f", "ffc423", "ff5d8f", "ff6b4a", "18b7be", "8d5bd6", "2b2350", "fff6e0", "1d1740", "ff2e63", "ffe9a8", "3ccf6e", "7a3b52", "fff86b", "7d8cc4", "54fff0", "5a8dee"),
        faces=faces((1.1, "ffffff", .14), (.76, "3a1f80", .12), (1.0, "ffffff", 0)),
        sky=[(0, "1fa8e8"), (1, "a8f0f0")], burst=("ffffff", .22, (1600, 760), 22), clouds="ffffff",
        shadow=("33146a", .55), dots=("33146a", 22, .3, .55), line=("1d1233", 4.2, 1.0), fine=("1d1233", 1.8, 1.0), grain=6, wob=.8,
        hero=dict(shadow=("43187a", .46), line=("1d1233", 3.2), sat=1.5, gain=1.15, sticker=[("ffffff", 16, 0, 0)]))),
    ("Cracked Calm", dict(kind="town", th=.5,
        pal=pal("d8d2bc", "cfc8b1", "e6dfc6", "e4dcc4", "a9bfae", "d9c9a8", "5f7470", "f4eedc", "34403f", "c94a52", "e9e2ca", "8aa684", "75645a", "f8eeb8", "2a2028", "ff1f4b", "b4c2b4"),
        faces=faces((1.06, "fffbe8", .12), (.86, "50706c", .16), (1.0, "ffffff", 0)),
        sky=[(0, "9fc4bc"), (1, "f0ead2")], clouds="f8f4e2", fog=("dfe4cc", 14, 48, .65), shadow=("3f5662", .34),
        line=("39433f", 1.1, .7), grain=12, wob=.9, glow=("ff1f4b", .9, 14),
        hero=dict(shadow=("2c3a50", .42), line=("1c2228", 2.2), sat=1.35), after=[cracks])),
]


def danger_sky(img, sky):
    """Torn red and black shapes rising behind the gate."""
    for r0, r1, col, seed in ((620, 1900, "d3143c", 2), (520, 1500, "1a0c14", 3), (400, 1050, "d3143c", 8)):
        m = np.zeros((H, W, 3), np.float32) + img
        star_shape(m, 1600, 640, r0, r1, 13, hx(col), 1.0, seed)
        img[sky] = m[sky]


LOOKS[9][1]["after"].insert(0, lambda img, p: danger_sky(img, p["role"] == 0))


def one(job):
    i, src, out = job
    name, S = LOOKS[i]
    img = render(S, src)
    cv2.imwrite(f"{out}/{i + 1:02d}-{name.lower().replace(' ', '-')}.png", img[..., ::-1])
    return f"{i + 1} {name}"


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    which = [int(a) - 1 for a in sys.argv[3:]] or range(len(LOOKS))
    for k in ("town", "dream", "slant"): load(src, k)
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one, [(i, src, out) for i in which]): print(r, flush=True)
