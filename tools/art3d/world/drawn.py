"""Hand-drawn, tiling game textures in natural colours: flat paint with soft variation and ink, and a normal map cut
from the same drawing. The drawing tools come from ../styles/rich.py, so the game textures match the approved pictures.
"""
import os, sys
import numpy as np, cv2
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "styles"))
import rich as D

N = D.N
INK = np.float32([43, 33, 28])
# slot: (colour, drawing, ink strength, relief). Names match the material slots already in the FBX files; "ClothRed" is
# now a muted blue because red is kept for danger.
SLOTS = {
    "Plaster": ("dccfb2", "plaster", .6, 2.5), "Plank": ("8c6844", "grain", .75, 3.0), "Timber": ("65492f", "grain", .8, 3.0),
    "TealWood": ("5b7d6c", "grain", .7, 2.5), "Stone": ("a5a093", "stone", .7, 4.0), "StoneTrim": ("c0b59f", "stone", .5, 3.0),
    "Cobble": ("aa9e8a", "stone", .55, 3.5), "Shingle": ("aa603f", "clay", .6, 2.5), "ClothRed": ("527385", "weave", .45, 1.2),
    "ClothTeal": ("41796e", "weave", .45, 1.2), "ClothCream": ("ded0ac", "weave", .4, 1.2), "ClothSheet": ("e4dfd2", "weave", .35, 1.2),
    "Grass": ("70843f", "blades", .6, 2.0), "Leaf": ("5f7c38", "leaf", .55, 0), "LeafLight": ("85a04c", "leaf", .5, 0),
    "LeafDark": ("455d32", "leaf", .5, 0), "Iron": ("55535a", "stone", .5, 0), "Glass": ("4d6676", "glass", .8, 0),
    "Clay": ("ad6a43", "clay", .55, 0), "Straw": ("cdb27a", "blades", .55, 0), "Goat": ("e4ddcc", "blades", .25, 0),
    "Horn": ("6f5d48", "grain", .6, 0), "Bread": ("bb8243", "clay", .6, 0), "Apple": ("c39a3c", "clay", .4, 0),
    "Cabbage": ("87a262", "leaf", .5, 0), "Ink": ("1c1612", "flat", 0, 0), "Petal": ("e6ddd4", "flat", 0, 0), "Gold": ("c79d4c", "stone", .35, 0),
}


def hx(s): return np.float32([int(s[i:i + 2], 16) for i in (0, 2, 4)])


def strokes(n, length, angle, spread, width=2, value=150):
    """Short pen strokes, wrapping at the edges."""
    ink = np.zeros((N, N), np.uint8)
    for _ in range(n):
        p = D.rng.uniform(0, N, 2); a = angle + D.rng.uniform(-spread, spread); L = D.rng.uniform(*length)
        D.wrapped(ink, np.array([p, p + L * np.array([np.cos(a), np.sin(a)])]), value, width)
    return ink


def drawing(kind):
    soft = lambda a, b, c: (1 + (D.tnoise(256, a) - .5) * b + (D.tnoise(32, a + 1) - .5) * c + (D.tnoise(4, a + 2) - .5) * .06).astype(np.float32)
    if kind == "plaster":
        return D.plaster(1)
    if kind == "grain":  # boards are already separate pieces in the models, so only grain, knots and nicks
        shade = soft(20, .16, .1); ink = np.zeros((N, N), np.uint8)
        for _ in range(150):
            x, y = D.rng.uniform(0, N, 2)
            D.wrapped(ink, D.wobble(np.array([x, y]), (x + D.rng.uniform(-10, 10), y + D.rng.uniform(90, 420)), 5, 12), int(D.rng.integers(90, 190)), 3)
        for _ in range(7):
            k = (int(D.rng.integers(40, N - 40)), int(D.rng.integers(40, N - 40)))
            cv2.ellipse(ink, k, (13, 30), 0, 0, 360, 210, 4, cv2.LINE_AA); cv2.ellipse(ink, k, (5, 11), 0, 0, 360, 210, -1, cv2.LINE_AA)
        return shade, ink
    if kind == "stone":
        shade = soft(30, .24, .12); ink = np.zeros((N, N), np.uint8)
        for _ in range(16): D.crack(ink, shade, D.rng.uniform(0, N, 2), int(D.rng.integers(3, 8)), 4)
        D.speckle(ink, 700, 4, 130)
        return shade, np.maximum(ink, strokes(260, (10, 34), .9, .15, 2, 100))
    if kind == "clay":
        return soft(40, .26, .14), np.maximum(strokes(320, (12, 40), 1.5, .2, 3, 110), strokes(60, (6, 14), 0, 3, 3, 170))
    if kind == "weave":
        return D.weave()
    if kind == "blades":
        return soft(50, .24, .16), strokes(1500, (18, 52), -1.57, .7, 3, 170)
    if kind == "leaf":
        ink = strokes(90, (260, 460), -.8, .15, 7, 200)
        return soft(60, .2, .14), np.maximum(ink, strokes(520, (40, 110), .4, .2, 4, 120))
    if kind == "glass":
        ink = np.zeros((N, N), np.uint8); shade = soft(70, .2, .05)
        for x in range(0, N, N // 3): D.wrapped(ink, np.array([[x, 0], [x, N - 1]]), 235, 16)
        shade[np.clip(np.add.outer(np.arange(N), np.arange(N)) % 512, 0, 511) < 70] *= 1.25
        return shade, ink
    return np.ones((N, N), np.float32), np.zeros((N, N), np.uint8)


def albedo(colour, shade, ink, strength):
    col = hx(colour) * shade[..., None]
    a = (ink.astype(np.float32) / 255 * strength)[..., None]
    return (col * (1 - a) + INK * a).clip(0, 255).astype(np.uint8)


def normal(shade, ink, relief):
    """Ink lines become grooves. Green points down the picture, as Unreal reads it."""
    wrap = lambda a: cv2.copyMakeBorder(a, 16, 16, 16, 16, cv2.BORDER_WRAP)
    h = cv2.GaussianBlur(wrap(shade * .5 - ink.astype(np.float32) / 255), (0, 0), 2.5)
    dx = cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=.125)[16:-16, 16:-16] * relief * 8
    dy = cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=.125)[16:-16, 16:-16] * relief * 8
    n = np.dstack([-dx, -dy, np.ones_like(dx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * .5 + .5) * 255 + .5).astype(np.uint8) & 0xFC


def save(path, rgb):
    Image.fromarray(rgb).quantize(192, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)


def repaint(path, strength=.6):
    """Draw cracks and pen grain over a texture that was baked from a model (the guardian)."""
    img = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    shade, ink = drawing("stone")
    size = (img.shape[1], img.shape[0])
    shade, ink = cv2.resize(shade, size), cv2.resize(ink, size).astype(np.float32)[..., None] / 255 * strength
    grey = img @ np.float32([.3, .59, .11])
    img = (grey[..., None] * .5 + img * .5) * np.float32([1.04, 1.02, .94]) * shade[..., None]  # weathered, less violet
    save(path, (img * (1 - ink) + INK * ink).clip(0, 255).astype(np.uint8))


def textures(out, tiled):
    for slot, (colour, kind, strength, relief) in SLOTS.items():
        shade, ink = drawing(kind)
        if kind == "grain" and slot in tiled: shade, ink = shade.T.copy(), ink.T.copy()  # U runs along the board
        col = albedo(colour, shade, ink, strength)
        size = 1024 if slot in tiled else 256
        if size != N: col = cv2.resize(col, (size, size), interpolation=cv2.INTER_AREA)
        save(f"{out}/T_{slot}_D.png", col)
        if slot in tiled and relief:
            Image.fromarray(normal(shade, ink, relief)).save(f"{out}/T_{slot}_N.png", optimize=True)
