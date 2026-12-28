"""Draws the passes from preview.py.    python preview_draw.py <out_dir> [view ...]"""
import sys, os
import numpy as np, cv2
from looks import W, H, exr, stroke, soft, paint, grad, hx, noise
from rich import clouds

INK = hx("2b211c")
out = sys.argv[1]
for name in sys.argv[2:] or ["1-arriving", "2-house-door", "3-inside"]:
    c = exr(f"/tmp/preview_{name}_id.exr"); l = exr(f"/tmp/preview_{name}_light.exr")
    role = np.rint(c["role.X"]).astype(np.uint8); role[role > 4] = 3; role[c["Combined.A"] < .5] = 0
    alb = np.dstack([c["Combined." + x] for x in "RGB"]).clip(0, 1).astype(np.float32)
    img = (np.where(alb <= .0031308, alb * 12.92, 1.055 * alb ** (1 / 2.4) - .055) * 255).astype(np.float32)
    light = cv2.resize(sum(l["Combined." + x] * w for x, w in zip("RGB", (.21, .72, .07))).astype(np.float32), (W, H))
    nrm = np.dstack([c["nrm." + x] for x in "RGB"]).astype(np.float32); z = c["pos.B"]; dep = np.where(role, c["Depth.Z"], 500)
    hero, leaf, inside = role == 3, role == 2, name == "3-inside"
    lit = (role > 0) & (role != 4)
    if inside:  # soft warm light indoors, so no hard step
        k = np.clip(.5 + .6 * light, .5, 1.12)
        img *= np.where(lit, k, 1)[..., None]
        img *= 1 + lit[..., None] * (np.float32([1.06, .98, .86]) - 1)
    else:
        sh = soft((light + (noise(11, 24) - .5) * .05 < .5) & lit, 1.2)
        img *= np.where(lit, np.clip(.86 + .18 * light / .9, 0, 1.06), 1)[..., None]
        img *= 1 + (sh * ~hero)[..., None] * (np.float32([.60, .63, .78]) - 1)
        img *= 1 + (sh * hero)[..., None] * (np.float32([.78, .76, .86]) - 1)
        img *= 1 + ((1 - sh) * lit * ~hero)[..., None] * (np.float32([1.07, 1.02, .93]) - 1)
        walls = (role == 1) & (np.abs(nrm[..., 2]) < .5)
        paint(img, np.clip((.8 - z) / .8, 0, 1) * walls * (.25 + .3 * noise(41, 40)), hx("4f4638"))
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None].repeat(W, 1)
    sky = grad([(0, "6f9dc2"), (.4, "b7d0d8"), (.65, "e8e2cc")], yy); clouds(sky)
    img += (np.clip((dep - 16) / 40, 0, 1) * .6 * (role > 0))[..., None] * (hx("c3cfd0") - img)
    img = np.where(role[..., None] == 0, sky, img).astype(np.float32)
    # Outlines from depth, facing and surface kind: the post-process the engine needs.
    lap = np.abs(cv2.Laplacian((1.0 / dep).astype(np.float32), cv2.CV_32F))
    diff = lambda a, t: np.maximum(np.abs(a - np.roll(a, 1, 0)), np.abs(a - np.roll(a, 1, 1))).reshape(H, W, -1).max(2) > t
    sil = (lap > .006) | diff(role.astype(np.float32), .5)
    crease = diff(nrm, .5) & (dep < 30)
    near = dep < 12
    paint(img, stroke(sil & ~leaf & near, 1.6, .8, .8), INK)
    paint(img, stroke(sil & ~leaf & ~near & (dep < 45), .8, .6, .4), INK, .7)
    paint(img, stroke(crease & ~leaf & ~hero & near, .7, .8, .8, 5), INK, .75)
    paint(img, stroke(crease & ~leaf & ~hero & ~near, .45, .5, .4, 5), INK, .45)
    paint(img, stroke(sil & leaf & (dep < 25), .5, .5, .4, 6), INK, .45)
    glow = cv2.resize((role == 4).astype(np.float32), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    img += (cv2.resize(cv2.GaussianBlur(glow, (0, 0), 10), (W, H)) * .4)[..., None] * hx("ffd48a")
    img += ((noise(31, 3) - .5) * 10)[..., None]
    cv2.imwrite(f"{out}/{name}.png", cv2.resize(img.clip(0, 255).astype(np.uint8), (1600, 900), interpolation=cv2.INTER_AREA)[..., ::-1])
    print(name, flush=True)
