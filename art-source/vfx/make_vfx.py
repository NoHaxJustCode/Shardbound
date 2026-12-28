#!/usr/bin/env python3
"""Builds the original effect textures and meshes. Needs numpy and Pillow. Seeded, so the output is repeatable.

Textures are white shapes with alpha, so Niagara can tint them. Meshes are OBJ, in centimetres, Z up,
with a radius of 100 cm unless noted, so a scale of 1 is one metre.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
TAU = 2 * np.pi
rng = np.random.default_rng(7)

# The painted danger edge sits this far out, as a share of half the texture. Decals are sized to match.
EDGE = 0.9375


def grid(size):
    v = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(v, v)
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def band(v, centre, width):
    return np.exp(-(((v - centre) / width) ** 2))


def noise(size, cells, octaves=4):
    """Tileable value noise, 0 to 1."""
    total, amp, norm = np.zeros((size, size)), 1.0, 0.0
    for o in range(octaves):
        n = cells * 2 ** o
        lattice = rng.random((n, n))
        p = np.arange(size) * n / size
        i = p.astype(int)
        f = p - i
        f = f * f * (3 - 2 * f)
        j = (i + 1) % n
        top = lattice[np.ix_(i, i)] * (1 - f) + lattice[np.ix_(i, j)] * f
        bottom = lattice[np.ix_(j, i)] * (1 - f) + lattice[np.ix_(j, j)] * f
        total += amp * (top * (1 - f[:, None]) + bottom * f[:, None])
        norm += amp
        amp *= 0.55
    return total / norm


def save(name, alpha, rgb=None):
    a = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    if rgb is None:
        rgb = np.full(a.shape + (3,), 255, np.uint8)
    Image.fromarray(np.dstack([rgb, a]), "RGBA").save(OUT / "textures" / f"T_FX_{name}.png")


def strokes(size, segments, width):
    """Soft lines from (x0, y0, x1, y1, weight) segments in -1..1 space."""
    out = np.zeros((size, size))
    for x0, y0, x1, y1, w in segments:
        wide = width * w
        pad = wide * 3
        lo = lambda v: max(0, int((v - pad + 1) / 2 * size))
        hi = lambda v: min(size, int((v + pad + 1) / 2 * size) + 2)
        cols, rows = slice(lo(min(x0, x1)), hi(max(x0, x1))), slice(lo(min(y0, y1)), hi(max(y0, y1)))
        v = (np.arange(size) + 0.5) / size * 2 - 1
        x, y = np.meshgrid(v[cols], v[rows])
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.hypot(x - x0 - t * dx, y - y0 - t * dy)
        out[rows, cols] = np.maximum(out[rows, cols], np.exp(-((d / wide) ** 2)))
    return out


def textures():
    x, y, r, th = grid(256)
    save("Glow", np.exp(-r * r * 6) * smooth(1, 0.7, r))
    save("Spark", np.exp(-(y / 0.045) ** 2) * np.clip(1 - np.abs(x), 0, 1) ** 1.5 * smooth(-1, 0.7, x))
    star = np.exp(-np.abs(x * y) * 90) * np.clip(1 - r, 0, 1) ** 1.6
    save("Flare", star + np.exp(-r * r * 40))

    # Sixteen puffs on a 4 x 4 sheet: a cluster of soft lobes that swells, curls and thins out.
    x, y, r, th = grid(256)
    wx, wy = noise(256, 5, 4) - 0.5, noise(256, 5, 4) - 0.5
    fine = noise(256, 10, 4)
    lobes = [(*(rng.normal(0, 0.24, 2)), rng.uniform(0.2, 0.34)) for _ in range(14)]
    sheet = np.zeros((1024, 1024))
    for k in range(16):
        t = k / 15
        curl = 0.18 + 0.3 * t
        px = x + np.roll(wx, k * 4, 0) * curl
        py = y + np.roll(wy, k * 4, 1) * curl
        density = np.zeros_like(x)
        for cx, cy, size in lobes:
            grow = 0.8 + 0.7 * t
            d = np.hypot(px - cx * grow, py - cy * grow) / (size * (0.75 + 0.5 * t))
            density += np.exp(-d ** 3)
        body = 1 - np.exp(-density * 1.4)
        eaten = smooth(t * 0.7 - 0.35, t * 0.7 + 0.35, np.roll(fine, k * 6, 0))
        sheet[k // 4 * 256:(k // 4 + 1) * 256, k % 4 * 256:(k % 4 + 1) * 256] = (
            body * eaten * (1 - t * 0.55) * (0.6 + 0.6 * np.roll(fine, k * 3, 1)) * smooth(1, 0.75, r))
    save("Smoke_4x4", sheet)

    tile = noise(512, 4, 6)
    save("Noise", np.ones_like(tile), np.repeat((tile * 255).astype(np.uint8)[..., None], 3, 2))

    # For arc meshes and ribbons: U runs from tail to head, V from outer edge to inner.
    u, v = np.meshgrid(np.linspace(0, 1, 512), np.linspace(0, 1, 256))
    streak = noise(512, 8, 4)[::2]
    streak = np.stack([np.roll(streak[i], 0) for i in range(256)])
    lines = noise(256, 64, 2)[:, :1]  # one value per row gives lengthwise streaks
    body = np.exp(-v * 3.2) * (0.45 + 0.9 * lines) * (0.75 + 0.5 * streak)
    edge = band(v, 0.07, 0.035)
    tail = smooth(0.0, 0.75, u + (streak - 0.5) * 0.35)
    save("Slash", (body + edge) * tail * smooth(1.0, 0.96, u) * smooth(0, 0.04, v) * smooth(1, 0.8, v))
    save("Trail", (band(v, 0.5, 0.09) + 0.5 * band(v, 0.5, 0.26) * (0.6 + 0.8 * streak)) * u ** 1.4)

    x, y, r, th = grid(512)
    n = noise(512, 8, 4)
    save("Shockwave", band(r + (n - 0.5) * 0.05, 0.86, 0.025) + 0.55 * smooth(0.45, 0.86, r) * smooth(0.9, 0.86, r) * n)

    # Danger floor. The bright rim's outer side is exactly the damage boundary.
    rim = smooth(EDGE - 0.035, EDGE - 0.02, r) * smooth(EDGE + 0.004, EDGE - 0.004, r)
    inner = 0.5 * smooth(EDGE - 0.3, EDGE - 0.03, r) ** 2 * smooth(EDGE, EDGE - 0.004, r)
    save("WarnRim", rim + inner)

    # Cracks. Alpha is the crack; the red channel is the distance from the centre, so a material can
    # grow them outward with: show where R <= WindupProgress.
    segments = []

    def walk(px, py, heading, width, reach):
        while np.hypot(px, py) < reach and width > 0.12:
            heading += rng.normal(0, 0.45)
            outward = np.arctan2(py, px) if np.hypot(px, py) > 0.05 else heading
            heading += 0.35 * np.angle(np.exp(1j * (outward - heading)))
            step = rng.uniform(0.04, 0.1)
            qx, qy = px + np.cos(heading) * step, py + np.sin(heading) * step
            if np.hypot(qx, qy) > EDGE - 0.02:
                break
            segments.append((px, py, qx, qy, width))
            if rng.random() < 0.16:
                walk(qx, qy, heading + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2), width * 0.55, reach)
            px, py, width = qx, qy, width * 0.93

    for i in range(11):
        walk(0.0, 0.0, TAU * i / 11 + rng.uniform(-0.2, 0.2), 1.0, EDGE)
    cracks = strokes(512, segments, 0.016) + 0.35 * strokes(512, segments, 0.05) * smooth(EDGE, EDGE - 0.02, r)
    growth = (np.clip(r / EDGE, 0, 1) * 255).astype(np.uint8)
    save("Crack", cracks, np.dstack([growth, growth, growth]))

    # Frost: ferns of ice branching at sixty degrees, over a grainy rime.
    segments = []

    def fern(px, py, heading, length, width, depth):
        steps = max(2, int(length / 0.055))
        for i in range(steps):
            heading += rng.normal(0, 0.07)
            qx, qy = px + np.cos(heading) * length / steps, py + np.sin(heading) * length / steps
            if np.hypot(qx, qy) > EDGE - 0.02:
                return
            fade = 1 - 0.6 * i / steps
            segments.append((px, py, qx, qy, width * fade))
            if depth and rng.random() < 0.8:
                for side in (-1, 1):
                    fern(qx, qy, heading + side * 1.05, length * (1 - i / steps) * rng.uniform(0.25, 0.5),
                         width * 0.6 * fade, depth - 1)
            px, py = qx, qy

    for i in range(13):
        fern(0.0, 0.0, TAU * i / 13 + rng.uniform(-0.2, 0.2), EDGE * rng.uniform(0.7, 1.0), 1.0, 2)
    n = noise(512, 24, 4)
    rime = smooth(0.4, 0.75, n) * (0.25 + 0.45 * smooth(0.3, EDGE, r)) + 0.3 * smooth(0.45, 0.8, noise(512, 6, 5))
    save("Frost", (strokes(512, segments, 0.006) * (0.7 + 0.6 * n) + rime) * smooth(EDGE, EDGE - 0.02, r))

    def circle(radius, width):
        return band(r, radius, width)

    def polyline(points, weight=1.0):
        return [(*points[i], *points[(i + 1) % len(points)], weight) for i in range(len(points))]

    def at(radius, a):
        return (radius * np.cos(a), radius * np.sin(a))

    # Starfall: a star chart.
    segments = polyline([at(0.7, TAU * i * 3 / 7) for i in range(7)])
    for i in range(48):
        a = TAU * i / 48
        segments.append((*at(0.78, a), *at(0.82 if i % 4 else 0.87, a), 0.8))
    for i in range(7):
        cx, cy = at(0.7, TAU * i / 7)
        for j in range(4):
            dx, dy = at(0.07, TAU * j / 4 + 0.78)
            segments.append((cx - dx, cy - dy, cx + dx, cy + dy, 0.9))
    chart = strokes(512, segments, 0.006) + circle(EDGE - 0.01, 0.008) + circle(0.76, 0.005) + circle(0.3, 0.006)
    save("StarChart", chart)

    # Hold: a stopped clock of runes.
    segments = []
    for i in range(12):
        a = TAU * i / 12
        segments.append((*at(0.66, a), *at(0.8, a), 1.6 if i % 3 == 0 else 1.0))
        glyph = [at(0.86, a + rng.uniform(-0.07, 0.07)) for _ in range(2)] + [at(0.91, a + rng.uniform(-0.07, 0.07))]
        segments += polyline(glyph, 0.7)
    segments += [(0, 0, *at(0.55, -1.9), 1.8), (0, 0, *at(0.38, 0.5), 2.4)]
    save("ClockRunes", strokes(512, segments, 0.008) + circle(EDGE - 0.01, 0.009) + circle(0.82, 0.005) + circle(0.62, 0.006))


def write_obj(name, vertices, faces, uvs=None):
    with (OUT / "meshes" / f"SM_FX_{name}.obj").open("w") as f:
        f.write(f"o SM_FX_{name}\n")
        for p in vertices:
            f.write("v {:.3f} {:.3f} {:.3f}\n".format(*p))
        for t in uvs or []:
            f.write("vt {:.4f} {:.4f}\n".format(*t))
        for face in faces:
            f.write("f " + " ".join(f"{i + 1}/{i + 1}" if uvs else str(i + 1) for i in face) + "\n")


def arc(name, sweep, inner, lift=0.0, steps=64):
    """A flat band with U along the sweep and V from the outer edge inward."""
    vertices, uvs, faces = [], [], []
    for i in range(steps + 1):
        u = i / steps
        a = sweep * (u - 0.5)
        for v, radius in ((0, 100.0), (1, inner)):
            vertices.append((radius * np.cos(a), radius * np.sin(a), lift * v))
            uvs.append((u, 1 - v))
    for i in range(steps):
        k = i * 2
        faces.append((k + 1, k, k + 2, k + 3))
    write_obj(name, vertices, faces, uvs)


def lathe(name, rings, sides, jitter=0.0, scale=(1, 1, 1)):
    """Rings of (radius, height) from bottom to top, closed by the end points. Flat facets."""
    vertices = []
    for radius, z in rings:
        for s in range(sides):
            a = TAU * s / sides
            j = 1 + rng.uniform(-jitter, jitter)
            vertices.append((radius * j * np.cos(a) * scale[0], radius * j * np.sin(a) * scale[1],
                             (z + rng.uniform(-jitter, jitter) * 30) * scale[2]))
    faces = []
    for k in range(len(rings) - 1):
        for s in range(sides):
            a, b = k * sides + s, k * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range((len(rings) - 1) * sides, len(rings) * sides)))
    write_obj(name, vertices, faces)


def meshes():
    arc("SlashArc", TAU * 0.4, 45.0)
    arc("SlashRing", TAU * 0.96, 55.0, lift=12)
    arc("Wall", TAU, 100.0, lift=100)  # an open cylinder, 1 m tall: shockwave skirt and safe-ring barrier
    lathe("Crystal", [(14, 0), (22, 45), (17, 75), (1, 120)], 6, 0.12)
    lathe("Shard", [(1, -25), (9, -5), (1, 40)], 4, 0.25)
    for n in range(3):
        lathe(f"Rock{n + 1}", [(14, -22), (30, -8), (27, 12), (11, 24)], 7, 0.3)
    lathe("Slab", [(62, -10), (58, 14)], 5, 0.25, (1, 0.7, 1))


textures()
meshes()
print(len(list((OUT / "textures").glob("*.png"))), "textures,", len(list((OUT / "meshes").glob("*.obj"))), "meshes")
