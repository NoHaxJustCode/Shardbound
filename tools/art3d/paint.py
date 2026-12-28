"""Turns the passes into a painted, inked anime picture. Pure numpy; no Blender needed."""
import cv2
import numpy as np
import OpenEXR


def load(path):
    layer = {}
    for part in OpenEXR.File(path, separate_channels=True).parts:
        channels = {k.split(".")[-1]: v.pixels.astype(np.float32) for k, v in part.channels.items()}
        name = part.name().split(".")[-1]
        layer[name] = channels
    rgb = {k: np.dstack([v[c] for c in "RGB"]) for k, v in layer.items() if "R" in v}
    return {"rgb": rgb["Combined"], "a": layer["Combined"]["A"], "alb": rgb["alb"], "glow": rgb["glow"],
            "ident": layer["ident"]["X"], "soft": layer["soft"]["X"], "cover": layer["cover"]["X"], "z": layer["Depth"]["Z"],
            "n": np.dstack([layer["Normal"][c] for c in "XYZ"])}


def kuwahara(img, radius):
    """Classic four-window filter: flattens into dabs of paint and keeps edges crisp."""
    k = radius + 1
    lum = img @ np.array([.3, .59, .11], np.float32)
    mean, m2 = cv2.boxFilter(img, -1, (k, k), borderType=cv2.BORDER_REFLECT), cv2.boxFilter(lum * lum, -1, (k, k), borderType=cv2.BORDER_REFLECT)
    ml = cv2.boxFilter(lum, -1, (k, k), borderType=cv2.BORDER_REFLECT)
    var = m2 - ml * ml
    s = radius // 2 + 1
    best, out = None, None
    for dy, dx in ((-s, -s), (-s, s), (s, -s), (s, s)):
        v = np.roll(var, (dy, dx), (0, 1))
        m = np.roll(mean, (dy, dx), (0, 1))
        if best is None:
            best, out = v.copy(), m.copy()
        else:
            take = v < best
            best[take], out[take] = v[take], m[take]
    return out


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ink(p, width, crease=.55, plant_ink=.28):
    """Line strength from outlines between pieces, depth jumps and sharp creases."""
    a, ident, z, n = p["a"], p["ident"], np.where(p["a"] > .5, p["z"], 1e5), p["n"]
    line = np.zeros_like(a)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        def d(m):
            return np.roll(m, (-dy, -dx), (0, 1))
        jump = np.clip(np.abs(z - d(z)) / 9 - .6, 0, 1)
        # Leaves and grass carry ids from .3 to .55: inked only where a clump ends.
        plant = (ident > .29) & (ident < .56)
        both = plant & (d(ident) > .29) & (d(ident) < .56)
        jump = jump * np.where(both, .3, np.where(plant | ((d(ident) > .29) & (d(ident) < .56)), .32 + plant_ink, 1))
        piece = step(np.abs(ident - d(ident)), .03, .06) * np.where(both, .15, np.where(plant | ((d(ident) > .29) & (d(ident) < .56)), plant_ink, .8))
        turn = np.clip((1 - (n * d(n)).sum(2)) - crease, 0, .5) * np.where(both, 0, 1.3)
        edge = np.abs(a - d(a)) > .4
        line = np.maximum(line, np.maximum.reduce([jump, piece, turn, edge * 1.0]))
    line[:2], line[-2:], line[:, :2], line[:, -2:] = 0, 0, 0, 0
    if width > 1:
        line = cv2.dilate(line, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width)))
    return cv2.GaussianBlur(line.astype(np.float32), (0, 0), .6)


def paint(p, exposure=1.0, brush=4, line=2, ink_power=.85, bloom=6, shade=(.40, .43, .62), lit=(1.12, 1.06, .95), plant_ink=.28):
    light = (p["rgb"] / .8 * exposure)
    lum = light @ np.array([.3, .59, .11], np.float32)
    lum = lum / np.maximum(p["a"], 1e-3)
    # Two soft steps, as an animator would paint shadow, half tone and light, over a little of the true gradient.
    tone = .55 * step(lum, .30, .52) + .45 * step(lum, .72, 1.0)
    tone = .72 * tone + .28 * np.clip(lum / 1.15, 0, 1.15)
    shade, lit = np.array(shade, np.float32), np.array(lit, np.float32)
    deep = step(lum, .02, .30)[..., None] * .45 + .55
    colour = p["alb"] * (shade * (1 - tone[..., None]) + lit * tone[..., None]) * deep
    colour += p["glow"]
    hi = step(lum, 1.05, 1.5)[..., None] * .12
    colour = colour * (1 - hi) + np.array([1, .97, .86], np.float32) * hi
    colour = np.clip(colour, 0, None)
    colour = np.where(colour <= .0031308, colour * 12.92, 1.055 * np.maximum(colour, 1e-6) ** (1 / 2.4) - .055).astype(np.float32)
    if brush:
        painted = kuwahara(colour, brush)
        soft = np.clip(p["soft"], 0, 1)[..., None]
        colour = colour * soft + painted * (1 - soft) if soft.max() > 0 else painted * .8 + colour * .2
    strength = ink(p, line, plant_ink=plant_ink)[..., None] * ink_power
    dark = colour * np.array([.24, .22, .30], np.float32)
    colour = colour * (1 - strength) + dark * strength
    if bloom:
        g = np.clip(p["glow"], 0, 1)
        colour = colour + cv2.GaussianBlur(g, (0, 0), bloom) * .8
    return np.clip(colour, 0, 1), np.clip(p["a"], 0, 1)


def save(path, colour, alpha=None):
    img = (colour[..., ::-1] * 255 + .5).astype(np.uint8)
    if alpha is not None:
        img = np.dstack([img, (alpha * 255 + .5).astype(np.uint8)])
    cv2.imwrite(path, img, [cv2.IMWRITE_WEBP_QUALITY, 92] if path.endswith(".webp") else [])


def sprite(p, shadow=(.07, .08, .16), depth=.62, **kw):
    """Painted figure on a clear ground, with its floor shadow. Returns straight-alpha colour and alpha."""
    cover = np.clip(p["cover"], 0, 1)
    fall = np.clip(p["a"] - cover, 0, 1) * depth
    w = cv2.GaussianBlur(cover, (0, 0), 3) + 1e-4
    solid = (cover > .5)[..., None]
    q = dict(p, a=cover)
    for name in ("alb", "glow"):
        near = cv2.GaussianBlur(p[name], (0, 0), 3) / w[..., None]
        q[name] = np.where(solid, p[name] / np.maximum(cover, .5)[..., None], np.where(w[..., None] > .002, near, 0)).astype(np.float32)
    lum = cv2.GaussianBlur(p["rgb"], (0, 0), 3) / w[..., None]
    lit = np.where(solid, p["rgb"] / np.maximum(cover, .5)[..., None], lum).astype(np.float32)
    q["rgb"] = lit * cover[..., None]
    bloom = kw.pop("bloom", 0)
    colour, _ = paint(q, bloom=bloom, **kw)
    alpha = cover + fall * (1 - cover)
    out = (colour * cover[..., None] + np.array(shadow, np.float32) * (fall * (1 - cover))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
    return np.clip(out, 0, 1), alpha
