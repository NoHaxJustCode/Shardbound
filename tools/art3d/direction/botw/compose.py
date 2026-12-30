"""Turns the passes from scene.py into the twenty finished pictures.   python compose.py [numbers]"""
import OpenEXR, numpy as np, cv2, json, sys
T = "/tmp/tw"; W, H = 3200, 1800
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def load(p):
    f = OpenEXR.File(p, separate_channels=True); ch = {}
    for part in f.parts:
        for k, v in part.channels.items(): ch[".".join(k.split(".")[-2:])] = v.pixels
    return ch


def c(h): return np.float32([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def norm(v): v = np.float32(v); return v / np.linalg.norm(v)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * np.asarray(t, np.float32)[..., None]
def full(col): return np.broadcast_to(np.float32(col), (H, W, 3))


def blur(a, s):
    if s <= 0: return a
    if s > 6:
        k = max(2, int(s / 3)); small = cv2.resize(a, (W // k, H // k), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(small, (0, 0), s / k), (W, H))
    return cv2.GaussianBlur(a, (0, 0), s)


def noise(seed, s, sx=None):
    r = np.random.RandomState(seed).rand(int(H / s) + 2, int(W / (sx or s)) + 2).astype(np.float32)
    return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)


def diff(a, t):
    d = np.maximum(np.abs(a - np.roll(a, 1, 0)), np.abs(a - np.roll(a, 1, 1))); return d.reshape(H, W, -1).max(2) > t


def grad(stops):
    y = np.linspace(0, 1, H, dtype=np.float32)
    col = np.stack([np.interp(y, [s[0] for s in stops], [c(s[1])[i] for s in stops]) for i in range(3)], 1)
    return np.repeat(col[:, None], W, 1).astype(np.float32)


def star(layer, x, y, r, col):
    p = (int(x), int(y)); cv2.circle(layer, p, max(1, int(r)), [float(v) for v in col], -1, cv2.LINE_AA)
    L = int(r * 4)
    cv2.line(layer, (p[0] - L, p[1]), (p[0] + L, p[1]), [float(v) for v in col * .8], 2, cv2.LINE_AA)
    cv2.line(layer, (p[0], p[1] - L), (p[0], p[1] + L), [float(v) for v in col * .8], 2, cv2.LINE_AA)


def cumulus(sky, seed, groups):
    """heaped clouds: many overlapping puffs, white on top and blue-grey underneath"""
    rng = np.random.RandomState(seed); m = np.zeros((H, W), np.float32); shade = np.zeros((H, W), np.float32)
    for cx, cy, wid, hei in groups:
        base = cy * 2
        for _ in range(70):
            u = rng.uniform(-1, 1); r = hei * (1 - u * u * .7) * rng.uniform(.4, .85)
            p = (int(cx * 2 + u * wid * 2), int(base - r * rng.uniform(.7, 1.5)))
            cv2.circle(m, p, int(r * 2 * .6) + 8, 1.0, -1, cv2.LINE_AA)
        m[base:base + int(hei * 3), max(0, int((cx - wid * 1.4) * 2)):int((cx + wid * 1.4) * 2)] = 0
    mx = xx + (noise(51, 60) - .5) * 70 + (noise(52, 18) - .5) * 18; my = yy + (noise(53, 60) - .5) * 60 + (noise(54, 18) - .5) * 14
    m = cv2.remap(m, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR)
    m = blur(m, 2.5)
    under = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, -18], [0, 1, -46]]), (W, H)), 0, 1)
    top = blur(np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, 10], [0, 1, 40]]), (W, H)), 0, 1), 9)
    body = mix(full(c("e9f1f8")), full(c("fffdf4")), top)
    body = mix(body, full(c("a9c3df")), blur(under, 14) * .9 * (1 - top))
    return mix(sky, body, m * .97)


def draw(n, o):
    ch = load(f"{T}/out/{n}_id.exr"); sh = load(f"{T}/out/{n}_sh.exr"); info = json.load(open(f"{T}/out/{n}.json"))
    def vec(nm, k): return np.dstack([ch[f"{nm}.{x}"] for x in k]).astype(np.float32)
    alb = vec("Combined", "RGB").clip(0, 1); alb = np.where(alb <= .0031308, alb * 12.92, 1.055 * alb ** (1 / 2.4) - .055).astype(np.float32)
    A = ch["Combined.A"] > .5; mat = np.rint(ch["mat.X"]).astype(np.uint8); who = np.rint(ch["who.X"]).astype(np.uint8)
    pos = vec("pos", "RGB"); N = vec("nrm", "RGB"); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-6
    cam = np.float32(info["cam"]); V = cam - pos; V /= np.linalg.norm(V, axis=2, keepdims=True) + 1e-6
    N = np.where((N * V).sum(2, keepdims=True) < 0, -N, N)
    dep = np.where(A, ch["Depth.Z"], 80).astype(np.float32)
    light = cv2.resize(sum(sh["Combined." + x] * w for x, w in zip("RGB", (.21, .72, .07))).astype(np.float32), (W, H))
    hero = ((who == 1) | (who == 2)) & A; chars = (who > 0) & A; glow = (mat == 8) & A
    face = ((mat == 1) | (mat == 2)) & A
    img = alb.copy()
    if o.get("pal"):   # flat art: snap every colour to a small palette
        P = np.float32([c(h) for h in o["pal"]])
        d = np.stack([((img - p) ** 2 * np.float32([.8, 1.2, .9])).sum(2) for p in P], 2)
        img = np.where((hero | (mat >= 9))[..., None], P[d.argmin(2)], img)
    for mid, col in o.get("recolor", {}).items(): img[mat == mid] = c(col)
    lf = smooth(o.get("lo", .3), o.get("hi", .85), light)
    mode = o["mode"]
    if mode == "soft":
        shade = mix(full(c(o["shade"])), full(c(o["lit"])), lf)
        shaded = img * shade * o.get("gain", 1.0)
        shaded = np.where(face[..., None], img * c(o["lit"]) if o.get("faceflat") else mix(img, shaded, .45), shaded)
    else:   # hard two-tone
        step = smooth(.47, .53, lf)
        if mode == "cel":
            ndl = (N * norm(o["key"])).sum(2); step = np.where(hero, smooth(-.02, .06, ndl) * np.where(face, 1, step), step)
        shaded = img * mix(full(c(o["shade"])), full(c(o["lit"])), step) * o.get("gain", 1.0)
        lf = np.where(face, 1, step)
        shaded = np.where(face[..., None], img * c(o["lit"]), shaded)
    img = np.where((A & ~glow)[..., None], shaded, img).astype(np.float32)
    if o.get("ao"):   # contact darkening from the light pass
        img *= np.where(A & ~glow & ~face, 1 - o["ao"] * (1 - smooth(.12, .55, light)), 1)[..., None]
    if o.get("sheen"):
        half = V + norm(o["key"]); half /= np.linalg.norm(half, axis=2, keepdims=True) + 1e-6
        img += (np.clip((N * half).sum(2), 0, 1) ** 24 * lf * A * ~glow * ~face * o["sheen"])[..., None]
    if o.get("paint"):
        small = cv2.resize((img.clip(0, 1) * 255).astype(np.uint8), (1600, 900), interpolation=cv2.INTER_AREA)
        p = cv2.stylization(small, sigma_s=18, sigma_r=.25) if o.get("oil") else cv2.edgePreservingFilter(small, flags=1, sigma_s=30, sigma_r=.3)
        p = cv2.resize(p, (W, H)).astype(np.float32) / 255
        img = np.where(face[..., None], img, p * (1 + (noise(3, 40, 9) - .5)[..., None] * o["paint"] + (noise(4, 9) - .5)[..., None] * o["paint"] * .6)).astype(np.float32)
    # ---- sky
    sky = grad(o["sky"]).copy()
    if o.get("sun"):
        x, y, r, col = o["sun"]; cv2.circle(sky, (x * 2, y * 2), r * 2, [float(v) for v in c(col)], -1, cv2.LINE_AA)
    if o.get("clouds"):
        d = noise(8, 260, 420) * .65 + noise(9, 90, 150) * .35
        sky = mix(sky, full(c(o["clouds"])), smooth(.56, .575 if o.get("hard") else .72, d) * smooth(.75, .35, yy / H))
    if o.get("stars"):
        rng = np.random.RandomState(4)
        for _ in range(o["stars"]):
            cv2.circle(sky, (int(rng.uniform(0, W)), int(rng.uniform(0, H * .7))), int(rng.choice((1, 2, 2, 3, 4))), [float(v) for v in (.75, .85, 1.0)], -1, cv2.LINE_AA)
    if o.get("cumulus"): sky = cumulus(sky, *o["cumulus"])
    img = np.where(A[..., None], img, sky).astype(np.float32)
    if o.get("haze"):   # air between you and the far land
        near_, far_, amt, col = o["haze"]
        k = smooth(near_, far_, dep) ** .8 * amt * A
        img = mix(img, full(c(col)), k)
    if o.get("fog"):
        start, span, amt, col = o["fog"]
        img = mix(img, full(c(col)), np.clip((dep - start) / span, 0, 1) * amt * A * ~chars * ~glow)
    if o.get("dof"):
        far = smooth(o["dof"][0], o["dof"][0] + 3, dep)
        img = mix(img, blur(img, o["dof"][1]), far * ~chars)
    # ---- rim light
    for col, dx, k in o.get("rim", []):
        px = 12
        M = np.float32([[1, 0, -dx * px], [0, 1, px * .6]])
        d2 = cv2.warpAffine(dep, M, (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        r = blur(((d2 - dep > .25) & chars & ~face).astype(np.float32), 1.2) * chars
        img = img + (r * k)[..., None] * c(col) * (1 - img * .35)
    # ---- outlines
    if o.get("line", 0) > 0:
        inv = (1 / dep).astype(np.float32)
        sil = (np.abs(cv2.Laplacian(inv, cv2.CV_32F)) > .012) | diff(who.astype(np.float32), .5)
        inner = np.zeros((H, W), bool)
        if o.get("inner"):
            inner = (diff(mat.astype(np.float32), .5) | diff(N, .6)) & A & ~face & (mat != 11 if o.get("noleaf") else True)
        facey = cv2.dilate(face.astype(np.uint8), np.ones((5, 5))).astype(bool)
        sil &= ~(facey & ~diff(who.astype(np.float32), .5))
        wd = o["line"]
        if o.get("charonly"):
            near = cv2.dilate(chars.astype(np.uint8), np.ones((5, 5))).astype(bool); sil &= near; inner &= chars
        heavy = cv2.dilate(sil.astype(np.uint8), np.ones((3, 3)), iterations=max(1, int(round(wd))))
        thin = (inner & ~facey).astype(np.uint8)
        if wd >= 2: thin = cv2.dilate(thin, np.ones((3, 3)))
        e = np.clip(cv2.GaussianBlur(np.maximum(heavy * 1.0, thin * o.get("thin", .7)).astype(np.float32), (0, 0), .8) * 1.2, 0, 1)
        if o.get("wobble"):
            mx = xx + (noise(21, 14) - .5) * o["wobble"]; my = yy + (noise(22, 14) - .5) * o["wobble"]
            e = cv2.remap(e, mx, my, cv2.INTER_LINEAR)
        lc = img * .3 if o.get("colline") else full(c(o.get("lc", "15101c")))
        img = mix(img, lc, e * o.get("la", 1.0))
    # ---- graphic treatments
    if o.get("manga"):
        lum = img @ np.float32([.25, .65, .1])
        accent = (hero & (alb[..., 0] > .55) & (alb[..., 1] < .55) & (alb[..., 2] < .35))
        paper = c("f2ede2")
        g = np.select([lum > .66, lum > .42, lum > .22], [1.0, .78, .42], .1).astype(np.float32)
        u, v = (xx + yy) * .707, (xx - yy) * .707
        dots = ((np.sin(u / 2.4) * np.sin(v / 2.4)) > .15).astype(np.float32)
        hatch = (np.mod(u + noise(5, 30) * 12, 13) < 3.2).astype(np.float32)
        g = np.where((lum > .42) & (lum <= .66) & A, 1 - dots * .55, g); g = np.where((lum > .22) & (lum <= .42) & A, .75 - hatch * .7, g)
        g = np.where(e > .3, .05, g)
        out = g[..., None] * paper
        out = mix(out, full(c("d8342c")) * (.55 + .45 * g)[..., None], accent.astype(np.float32))
        img = out.astype(np.float32)
    if o.get("halftone"):
        u, v = (xx + yy) * .707, (xx - yy) * .707
        cell = 16.0; d = np.hypot(np.mod(u, cell) - cell / 2, np.mod(v, cell) - cell / 2)
        dark = ((1 - lf) * A).astype(np.float32)
        img = mix(img, img * .55, smooth(5.6, 4.4, d) * np.maximum(dark, (~A) * smooth(.25, 1, yy / H)))
    if o.get("speed"):
        fx, fy = info["pts"]["head"]; ang = np.arctan2(yy - fy * 2, xx - fx * 2); r = np.hypot(xx - fx * 2, yy - fy * 2)
        rng = np.random.RandomState(6); k = rng.rand(720)
        s = (k[((ang + np.pi) / (2 * np.pi) * 719).astype(int)] > .8) * smooth(750, 1250, r)
        img = mix(img, full(c("ffffff")), s * (~chars) * .85)
    # ---- emissive glow, weapon light and sparks
    fx = np.zeros((H, W, 3), np.float32)
    if glow.any():
        g = img * glow[..., None]; fx += (blur(g, 14) * .7 + blur(g, 60) * 1.0) * o.get("gbloom", o.get("bloom", .8))
    P = {k: np.float32(v) * 2 for k, v in info["pts"].items()}
    rng = np.random.RandomState(n)
    if o.get("blade"):
        col = c(o["blade"]); core = np.zeros((H, W), np.float32)
        a = P["grip"] + (P["tip"] - P["grip"]) * .45
        cv2.line(core, tuple(int(v) for v in a), tuple(int(v) for v in P["tip"]), 1.0, 12, cv2.LINE_AA)
        fx += (blur(core, 6) * .9 + blur(core, 24) * 2.4 + blur(core, 70) * 3)[..., None] * col
    if o.get("arc"):   # a crescent left by the blade, centred on the body
        col, a0, a1 = o["arc"]; mid = P["mid"]; rad = float(np.linalg.norm(P["tip"] - mid))
        core = np.zeros((H, W), np.float32)
        t = np.linspace(0, 1, 60); ang = np.radians(a0 + (a1 - a0) * t)
        outer = np.stack([mid[0] + rad * np.cos(ang), mid[1] + rad * np.sin(ang)], 1)
        inner_ = np.stack([mid[0] + (rad - 110 * t ** 1.5) * np.cos(ang), mid[1] + (rad - 110 * t ** 1.5) * np.sin(ang)], 1)
        for i in range(59):
            cv2.fillConvexPoly(core, np.int32([outer[i], outer[i + 1], inner_[i + 1], inner_[i]]), float(t[i]), cv2.LINE_AA)
        core *= ~(hero & (dep < np.linalg.norm(cam - np.float32([0, 0, 1]))))
        fx += (blur(core, 3) * .8 + blur(core, 22) * .9)[..., None] * c(col) + (blur(core, 2) * .35)[..., None]
    if o.get("orb"):
        col = c(o["orb"]); p = P["hand"] + np.float32([60, -10]); d = np.hypot(xx - p[0], yy - p[1])
        ang = np.arctan2(yy - p[1], xx - p[0])
        ring = np.exp(-((d - 150) / 5) ** 2) * (.6 + .4 * np.sin(ang * 12)) + np.exp(-((d - 105) / 3) ** 2) * (np.sin(ang * 5 + 1) > 0)
        fx += (np.exp(-(d / 60) ** 2) * 1.6 + np.exp(-(d / 190) ** 2) * .7 + ring)[..., None].astype(np.float32) * col + (np.exp(-(d / 28) ** 2))[..., None].astype(np.float32)
        for _ in range(70):
            q = p + rng.normal(0, 170, 2); star(fx, q[0], q[1], rng.gamma(1.4, 2.4), col * .6 + .4)
    if o.get("sparks"):
        num, col = o["sparks"]; col = c(col)
        for i in range(num):
            if "tip" in P and i % 2:
                q = P["grip"] + (P["tip"] - P["grip"]) * rng.beta(2, 1.2) + rng.normal(0, 90, 2)
            else: q = np.float32([rng.uniform(0, W), rng.uniform(0, H)])
            star(fx, q[0], q[1], rng.gamma(1.3, 2.3), col * rng.uniform(.6, 1.1))
    img = img + fx * (1 - img * .4)
    # ---- grade
    br = np.clip(img - .82, 0, None); img = img + (blur(br, 14) * .5 + blur(br, 60) * .7) * o.get("bloom", .5)
    img = img.clip(0, 1.4); img = np.where(img > .88, .88 + .12 * np.tanh((img - .88) / .12), img).astype(np.float32)
    lum = (img @ np.float32([.25, .65, .1]))[..., None]
    img = lum + (img - lum) * o.get("sat", 1.0); img = (img - .5) * o.get("con", 1.0) + .5
    img *= (1 - o.get("vig", .2) * smooth(.14, .55, (xx / W - .5) ** 2 * 1.3 + (yy / H - .5) ** 2))[..., None]
    if o.get("grain"): img += ((noise(31, 3) - .5) * o["grain"])[..., None]
    out = cv2.resize((img.clip(0, 1) * 255).astype(np.uint8), (1600, 900), interpolation=cv2.INTER_AREA)[..., ::-1].copy()
    cv2.rectangle(out, (24, 24), (116, 116), (20, 14, 22), -1)
    (tw, th), _ = cv2.getTextSize(str(o.get("label", n)), cv2.FONT_HERSHEY_DUPLEX, 1.9, 4)
    cv2.putText(out, str(o.get("label", n)), (70 - tw // 2, 70 + th // 2), cv2.FONT_HERSHEY_DUPLEX, 1.9, (255, 255, 255), 4, cv2.LINE_AA)
    for col, t in (((20, 14, 22), 7), ((255, 255, 255), 2)):
        cv2.putText(out, o["name"], (136, 82), cv2.FONT_HERSHEY_DUPLEX, 1.1, col, t, cv2.LINE_AA)
    return out


exec(open(f"{T}/looks.py").read())
if __name__ == "__main__":
    for n in [int(a) for a in sys.argv[1:]] or range(1, 21):
        cv2.imwrite(f"{T}/out/{n:02d}.png", draw(n, LOOKS[n])); print(n, flush=True)
