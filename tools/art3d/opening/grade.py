"""Paints the two renders from land.py into one picture: soft two-tone light with real shadows, a painted sky with
heaped clouds, haze on far land, bloom. After tools/art3d/direction/botw/compose.py, at 1920x1080."""
import json, math
import numpy as np, cv2, OpenEXR

W, H = 1920, 1080
SKY = [(0, "2f72c4"), (.42, "7fb8ee"), (.66, "d6ebee"), (1, "f6eed0")]
GRADE = {
    "archive": dict(sky=SKY, shade="6d84ad", lit="fff3d6", haze=(55, 330, .9, "bcd9ea"), clouds=(2, [(250, 340, 240, 110), (1650, 280, 280, 125), (1280, 150, 150, 55), (640, 190, 130, 50)])),
    "break": dict(sky=[(0, "231a52"), (.4, "7a4a8a"), (.68, "e58a78"), (1, "ffd9a0")], shade="5c5590", lit="ffdcb4", haze=(70, 260, .55, "c98aa0"), clouds=(6, [(260, 800, 330, 130), (900, 1010, 420, 150), (1650, 860, 320, 140), (1500, 330, 180, 60), (380, 250, 160, 55)])),
    "five": dict(sky=SKY, shade="6d84ad", lit="fff6de", haze=(20, 85, .75, "bcd9ea"), clouds=(5, [(300, 870, 340, 130), (1100, 960, 420, 150), (1760, 800, 280, 120), (240, 300, 180, 70), (1500, 210, 220, 80)])),
    "gate": dict(sky=[(0, "3a63b0"), (.4, "8fb0e0"), (.66, "ffdcae"), (1, "ffeccc")], shade="6a6c9e", lit="ffe6b8", haze=(35, 260, .85, "d9c4c8"), clouds=(8, [(300, 250, 230, 90), (1550, 200, 250, 95), (900, 120, 140, 50)])),
    "title": dict(sky=SKY, shade="6d84ad", lit="fff6de", haze=None, clouds=(9, [(300, 850, 380, 160), (1620, 880, 400, 170), (960, 1030, 420, 130)])),
    "cael": dict(sky=[(0, "3567b8"), (.42, "8fb6e4"), (.66, "ffe0ae"), (1, "ffeecb")], shade="68699c", lit="ffe8bc", haze=(22, 300, .86, "d2c6cc"), clouds=(12, [(260, 300, 250, 110), (900, 170, 160, 60), (1700, 330, 270, 120)])),
    "mira": dict(sky=SKY, shade="6d84ad", lit="fff6de", haze=(22, 300, .86, "bcd9ea"), clouds=(14, [(330, 280, 270, 120), (1080, 160, 150, 60), (1650, 300, 250, 115)])),
}
def c(h): return np.float32([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * np.asarray(t, np.float32)[..., None]
def noise(seed, s):
    r = np.random.RandomState(seed).rand(int(H / s) + 3, int(W / s) + 3).astype(np.float32)
    return cv2.resize(r, (int(W / s + 3) * s, int(H / s + 3) * s), interpolation=cv2.INTER_CUBIC)[:H, :W]
def blur(a, s):
    if s > 6:
        k = max(2, int(s / 3)); return cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // k, H // k), interpolation=cv2.INTER_AREA), (0, 0), s / k), (W, H))
    return cv2.GaussianBlur(a, (0, 0), s)

_sky = {}
def sky(shot):
    """Gradient and clouds: many overlapping puffs, white on top and blue-grey underneath."""
    if shot not in _sky:
        o = GRADE[shot]; y = np.linspace(0, 1, H, dtype=np.float32)
        col = np.stack([np.interp(y, [s[0] for s in o["sky"]], [c(s[1])[i] for s in o["sky"]]) for i in range(3)], 1).astype(np.float32)
        base = np.repeat(col[:, None], W, 1); seed, groups = o["clouds"]; rng = np.random.RandomState(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); m = np.zeros((H, W), np.float32)
        for cx, cy, wid, hei in groups:
            g = np.zeros((H, W), np.float32)
            for _ in range(80):
                u = rng.uniform(-1, 1); r = hei * (1 - u * u * .7) * rng.uniform(.32, .66)
                cv2.circle(g, (int(cx + u * wid), int(cy - r * rng.uniform(.5, 1.3))), int(r) + 5, 1.0, -1, cv2.LINE_AA)
            g[int(cy):] = 0; m = np.maximum(m, g)
        mx = xx + (noise(51, 60) - .5) * 60 + (noise(52, 18) - .5) * 18 + (noise(55, 7) - .5) * 6
        my = yy + (noise(53, 60) - .5) * 50 + (noise(54, 18) - .5) * 14 + (noise(56, 7) - .5) * 5
        m = blur(cv2.remap(m, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR), 1.6)
        under = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, -14], [0, 1, -36]]), (W, H)), 0, 1)
        top = blur(np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, 8], [0, 1, 32]]), (W, H)), 0, 1), 7)
        warm = c(o["lit"])
        body = mix(mix(np.float32(np.broadcast_to(c(o["sky"][2][1]), base.shape)), np.float32(np.broadcast_to(warm, base.shape)), np.full((H, W), .6, np.float32)), np.float32(np.broadcast_to(np.minimum(warm * 1.05, 1), base.shape)), top)
        body = mix(body, np.float32(np.broadcast_to(c(o["shade"]) * 1.3, base.shape)).clip(0, 1), blur(under, 12) * .8 * (1 - top))
        _sky[shot] = mix(base, body, m * .96).astype(np.float32)
    return _sky[shot]

def load(p):
    ch = {}
    for part in OpenEXR.File(p, separate_channels=True).parts:
        for k, v in part.channels.items(): ch[".".join(k.split(".")[-2:])] = v.pixels
    return ch

def paint(prefix, shot, t=0.0):
    """prefix: path without _c.exr / _l.exr. Returns the picture as float RGB."""
    o = GRADE[shot]; ch = load(prefix + "_c.exr"); li = load(prefix + "_l.exr")
    A = ch["Combined.A"].astype(np.float32).clip(0, 1)
    col = np.dstack([ch["Combined." + x] for x in "RGB"]).astype(np.float32) / np.maximum(A, 1e-4)[..., None]
    col = col.clip(0, 1); col = np.where(col <= .0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - .055).astype(np.float32)
    flag = next(v for k, v in ch.items() if k.startswith("flag")).astype(np.float32).clip(0, 1)
    dep = np.where(A > .02, next(v for k, v in ch.items() if "Depth" in k or k.endswith(".Z")), 600).astype(np.float32)
    light = sum(li["Combined." + x].astype(np.float32) * w for x, w in zip("RGB", (.21, .72, .07)))
    light = cv2.GaussianBlur(cv2.resize(light, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), .9)
    lf = smooth(.12, .5, light); high = smooth(.55, .95, light)
    img = col * mix(np.float32(np.broadcast_to(c(o["shade"]), col.shape)), np.float32(np.broadcast_to(c(o["lit"]), col.shape)), lf) * (1.04 + .12 * high)[..., None]
    img = mix(img, col, np.minimum(flag * 1.0, 1))
    get = lambda n: next((v.astype(np.float32).clip(0, 1) for k, v in ch.items() if k.startswith(n)), np.zeros((H, W), np.float32))
    who, face = get("who"), get("face"); hero = who.max() > .5
    img = mix(img, col * c(o["lit"]), face)
    img *= 1 + ((noise(3, 9) - .5) * .07 + (noise(4, 36) - .5) * .09)[..., None] * ((1 - flag) * (1 - who))[..., None]   # a little brushwork, never on people
    if o["haze"]:
        near, far, amt, hz = o["haze"]; k = smooth(near, far, dep) ** .8 * amt * (1 - flag * .6)
        img = mix(img, np.float32(np.broadcast_to(c(hz), img.shape)), k)
    if hero:                 # the far land goes soft behind the figure; the figure gets a warm rim and a fine coloured line
        d = np.where(who > .5, dep, 600); hd = float(np.percentile(dep[who > .9], 50))
        back = smooth(hd + 3, hd + 16, dep) * (1 - who)
        img = mix(img, blur(img, 4.5), back)
        for dx, strength in ((-1, .6), (1, .25)):
            d2 = cv2.warpAffine(dep, np.float32([[1, 0, -dx * 7], [0, 1, 4]]), (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
            r = blur(((d2 - dep > .25) & (who > .5) & (face < .5)).astype(np.float32), 1.0) * who
            img = img + (r * strength)[..., None] * c("fff2c4") * (1 - img * .35)
        inv = (1 / dep).astype(np.float32)
        near = cv2.dilate((who > .5).astype(np.uint8), np.ones((3, 3)))
        edge = ((np.abs(cv2.Laplacian(inv, cv2.CV_32F)) > .012) & (near > 0) & (face < .5)).astype(np.uint8)
        e = np.clip(cv2.GaussianBlur(cv2.dilate(edge, np.ones((2, 2))).astype(np.float32), (0, 0), .7) * 1.1, 0, 1)
        img = mix(img, img * .32, e * .7)
    s = sky(shot); drift = int(t * 9)
    s = np.roll(s, drift, 1) if drift else s
    out = img * A[..., None] + s * (1 - A[..., None])
    glow = out * (flag * A)[..., None]
    out = out + (blur(glow, 10) * .42 + blur(glow, 45) * .55) * (1 - out * .4)
    br = np.clip(out - .84, 0, None); out = out + blur(br, 12) * .45 + blur(br, 50) * .5
    out = np.where(out > .9, .9 + .1 * np.tanh((out - .9) / .1), out).astype(np.float32)
    lum = (out @ np.float32([.25, .65, .1]))[..., None]; out = lum + (out - lum) * 1.14; out = (out - .5) * 1.03 + .5
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    out *= (1 - .14 * smooth(.14, .55, (xx / W - .5) ** 2 * 1.3 + (yy / H - .5) ** 2))[..., None]
    return out.clip(0, 1)
