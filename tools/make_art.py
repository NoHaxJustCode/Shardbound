#!/usr/bin/env python3
"""Writes the original prototype art as SVG into game/art. Deterministic: run again and nothing changes."""
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "game" / "art"
INK = "#1c1a2e"


def save(name, box, body, scale=1):
    x, y, w, h = box
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * scale}" height="{h * scale}" viewBox="{x} {y} {w} {h}">\n'
        + "\n".join(body) + "\n</svg>\n", encoding="utf-8", newline="\n")


def path(d, fill, stroke=INK, width=1.2, extra=""):
    line = f' stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{line} {extra}/>'


def rect(x, y, w, h, fill, rx=0, stroke=None, width=1.0, opacity=1.0):
    line = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" opacity="{opacity}"{line}/>'


def oval(cx, cy, rx, ry, fill, stroke=None, width=1.0, opacity=1.0):
    line = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{opacity}"{line}/>'


def eyes(iris):
    out = []
    for x in (-3.6, 3.6):
        out += [oval(x, -9.2, 1.9, 2.5, "#ffffff"), oval(x + .2, -8.9, 1.5, 2.1, iris),
                oval(x + .3, -8.6, .7, 1.1, INK), oval(x - .3, -9.9, .6, .7, "#ffffff"),
                path(f"M{x - 2.2} -11.4 Q{x} -12.8 {x + 2.2} -11.4", "none", INK, 1.1)]
    return out + [path("M-1.2 -4.8 Q0 -4 1.2 -4.8", "none", "#8a4a4a", .7)]


def grad(name, top, bottom, x2=0, y2=1):
    return (f'<defs><linearGradient id="{name}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>')


def shadow(cx, cy, rx, ry):
    return oval(cx, cy, rx, ry, "#10151f", opacity=.38)


# Figures are drawn facing right in a three-quarter fighting stance, feet at y = 0.
def lancer():
    b = [grad("hair", "#e4fbf6", "#6fbfb6"), grad("cape", "#3fae9f", "#1d5f63"), grad("coat", "#fffaf0", "#c9bfa6"),
         grad("steel", "#ffffff", "#8fb6c4"), shadow(4, 0, 30, 6),
         # cape streaming behind
         path("M-4 -50 Q-30 -52 -46 -30 Q-38 -32 -33 -27 Q-40 -20 -42 -11 Q-22 -22 -10 -22 L4 -40 Z", "url(#cape)", width=1.4),
         path("M-6 -46 Q-26 -44 -37 -31", "none", "#8fe0d2", 1.2), path("M-10 -34 Q-24 -28 -33 -20", "none", "#144b50", 1.2),
         # pony tail
         path("M-3 -68 Q-24 -76 -34 -60 Q-27 -62 -25 -59 Q-32 -52 -31 -43 Q-22 -55 -14 -55 L-2 -58 Z", "url(#hair)", width=1.3),
         # back leg, front leg
         path("M-8 -26 L-16 -12 L-22 -2 L-13 0 L-8 -10 L0 -22 Z", "#4c4a5c"),
         path("M-22 -10 L-13 -7 L-12 0 L-24 0 Z", "#8a5f42"), path("M-21 -9 L-14 -7", "none", "#e8c27a", 1.3),
         path("M0 -26 L10 -18 L11 -3 L20 -1 L19 -20 L8 -30 Z", "#5a586c"),
         path("M9 -12 L19 -11 L21 0 L9 0 Z", "#9a6b48"), path("M10 -10 L19 -9", "none", "#e8c27a", 1.3),
         # coat, tabard, belt
         path("M-9 -50 Q1 -55 10 -49 L12 -30 L19 -17 L6 -20 L2 -12 L-7 -22 L-15 -16 L-9 -32 Z", "url(#coat)", width=1.4),
         path("M-1 -52 L6 -50 L4 -30 L8 -16 L1 -14 L-3 -31 Z", "#2f9d92", width=.9),
         path("M-10 -32 L12 -31 L12 -26 L-11 -27 Z", "#7a4f36", width=.9), rect(0, -32.5, 6, 6, "#f0cd6a", 1, INK, .9),
         path("M-9 -48 L-1 -40 L-4 -52 Z", "#2f9d92", width=.9),
         # rear arm
         path("M-7 -47 L-12 -36 L-2 -33 L2 -37 L-5 -39 Z", "url(#coat)"),
         # head
         oval(1, -63, 11.5, 11.5, "#f8d6b2", INK, 1.3),
         path("M10 -62 L14 -59.5 L11 -58 Z", "#f8d6b2", width=.8),
         oval(6.5, -62.5, 2.1, 2.9, "#ffffff"), oval(7.1, -62.2, 1.6, 2.4, "#1d9d92"), oval(7.3, -62, .8, 1.3, INK),
         oval(6.6, -63.6, .7, .8, "#ffffff"), path("M3.5 -66.2 Q7 -67.6 10.2 -65.4", "none", INK, 1.3),
         path("M6 -55.5 Q8.5 -55 10 -56.2", "none", "#8a4a4a", .9),
         path("M-12 -60 Q-16 -79 1 -78.5 Q17 -79 14 -64 L11 -70 L9 -65.5 L6 -71 Q4 -66 -1 -65 L1 -70 Q-4 -64 -6 -54 L-9 -59 L-12 -52 Q-13 -57 -12 -60 Z", "url(#hair)", width=1.3),
         path("M-6 -74 Q1 -77.5 8 -74", "none", "#ffffff", 1.8), oval(-11, -64, 3.2, 3.6, "#f0cd6a", INK, 1),
         # shoulder guard
         path("M-13 -49 Q-6 -57 2 -50 L0 -43 Q-7 -46 -12 -41 Z", "url(#steel)", width=1.2),
         # the lance, thrust low and forward
         path("M-24 -27 L40 -44 L41 -41 L-23 -24 Z", "#6e5238", width=.9),
         path("M36 -47 L44 -49 L46 -41 L38 -38 Z", "#f0cd6a", width=1),
         path("M43 -50 L70 -53 L47 -40 Z", "url(#steel)", width=1.3), path("M45 -46 L66 -52", "none", "#ffffff", 1),
         path("M38 -47 Q32 -52 29 -47 Q34 -45 36 -43 Z", "#3fc4b2", width=.8),
         # front arm and hands
         path("M6 -48 L16 -42 L22 -38 L19 -33 L10 -36 L3 -42 Z", "url(#coat)"),
         path("M15 -42 L22 -39 L19 -33 L13 -36 Z", "#8a5f42", width=1),
         oval(21, -37.5, 3.6, 3.6, "#f8d6b2", INK, 1), oval(-3, -33, 3.4, 3.4, "#f8d6b2", INK, 1)]
    save("lancer", (-50, -84, 124, 92), b, 3)


def blade():
    b = [grad("hair", "#ffb25c", "#b8481f"), grad("cloak", "#fff6e2", "#c3b394"), grad("edge", "#fff3c4", "#e08a2c"),
         shadow(2, 0, 28, 6),
         path("M-2 -52 Q-28 -52 -44 -36 Q-36 -36 -32 -32 Q-38 -26 -38 -17 Q-22 -30 -8 -26 L6 -42 Z", "url(#cloak)", width=1.4),
         path("M-30 -36 Q-22 -42 -10 -44", "none", "#e08a2c", 1.8),
         path("M-8 -26 L-15 -13 L-24 -3 L-15 0 L-7 -11 L2 -22 Z", "#3a3346"),
         path("M-24 -12 L-14 -8 L-14 0 L-26 0 Z", "#6e4630"),
         path("M0 -26 L12 -17 L12 -3 L22 -1 L21 -20 L9 -30 Z", "#473e54"),
         path("M11 -12 L21 -11 L24 0 L11 0 Z", "#7c5036"), path("M12 -10 L21 -9", "none", "#f0c064", 1.3),
         path("M-10 -50 Q0 -55 11 -49 L12 -30 L15 -19 L4 -22 L-3 -15 L-12 -24 L-9 -34 Z", "#4a3b3a", width=1.4),
         path("M-3 -51 L8 -49 L6 -36 L0 -32 Z", "#c9772f", width=.9),
         path("M-10 -32 L12 -31 L12 -26 L-11 -27 Z", "#8a5f42", width=.9), rect(1, -32.5, 6, 6, "#f0cd6a", 1, INK, .9),
         path("M-8 -46 L6 -30", "none", "#c9a06a", 2.2),
         oval(1, -63, 11.5, 11.5, "#eeb98c", INK, 1.3), path("M10 -62 L14 -59.5 L11 -58 Z", "#eeb98c", width=.8),
         oval(6.5, -62, 2.1, 2.6, "#ffffff"), oval(7.1, -61.8, 1.6, 2.2, "#c9701b"), oval(7.3, -61.6, .8, 1.2, INK),
         oval(6.6, -63, .6, .7, "#ffffff"), path("M3 -66.8 L10.5 -64.6", "none", INK, 1.7),
         path("M6 -55.5 L10 -56", "none", "#7a3a32", 1),
         path("M-11 -57 L-19 -60 L-13 -65 L-21 -73 L-10 -73 L-12 -83 L-2 -77 L3 -86 L7 -77 L17 -81 L13 -72 L21 -68 L13 -66 L15 -61 L10 -68 L8 -64 L5 -70 L1 -65 L-1 -70 L-5 -61 L-6 -66 Z", "url(#hair)", width=1.3),
         path("M-7 -73 L1 -76 L5 -81", "none", "#ffd99a", 1.6),
         path("M-12 -50 Q-5 -58 4 -50 L1 -43 Q-6 -46 -11 -41 Z", "#d9a441", width=1.2),
         path("M5 -48 L15 -42 L22 -35 L17 -31 L9 -36 L2 -43 Z", "#4a3b3a"),
         path("M14 -42 L23 -36 L18 -31 L11 -37 Z", "#8a5f42", width=1),
         path("M23 -39 L62 -24 L70 -18 L59 -18 L21 -31 Z", "url(#edge)", width=1.3),
         path("M26 -35 L63 -21", "none", "#ffffff", 1.1),
         path("M24 -44 L28 -43 L21 -26 L17 -28 Z", "#f0cd6a", width=1),
         path("M20 -36 L10 -39 L9 -35 L19 -32 Z", "#5a3b2e", width=.9),
         oval(20, -35, 3.8, 3.8, "#eeb98c", INK, 1)]
    save("blade", (-50, -90, 124, 98), b, 3)


def rockpiece(d, light=False, dark=False):
    fill = "url(#lit)" if light else "url(#deep)" if dark else "url(#mid)"
    return path(d, fill, width=1.6)


def moss(points):
    return path(points, "#7f9c45", "#465c2a", 1)


def sentinel():
    """A hulking guardian, hunched, fists to the ground, facing left toward the party's usual side."""
    b = [grad("lit", "#c9c8c0", "#8b8a86"), grad("mid", "#a3a19c", "#696873"), grad("deep", "#75737c", "#47465a"),
         grad("amber", "#fff0a8", "#e8861f"), shadow(3, 0, 58, 11),
         # far arm
         rockpiece("M22 -70 L42 -66 L50 -44 L36 -36 L26 -48 Z", dark=True),
         rockpiece("M36 -40 L54 -44 L60 -18 L52 -6 L36 -8 L32 -24 Z", dark=True),
         # crystals on the back
         path("M10 -92 L18 -116 L26 -94 Z", "url(#amber)", width=1.4), path("M22 -88 L36 -108 L36 -84 Z", "url(#amber)", width=1.4),
         path("M0 -94 L4 -108 L11 -94 Z", "url(#amber)", width=1.2),
         path("M18 -112 L20 -96", "none", "#ffffff", 1.2),
         # legs
         rockpiece("M-18 -36 L-2 -34 L-2 -16 L-14 -8 L-26 -20 Z"), rockpiece("M-28 -16 L-8 -14 L-4 -1 L-30 0 Z", dark=True),
         rockpiece("M6 -34 L24 -38 L32 -20 L20 -10 L8 -18 Z", dark=True), rockpiece("M14 -16 L34 -16 L38 -1 L12 0 Z", dark=True),
         # torso
         rockpiece("M-26 -76 L-4 -94 L24 -92 L40 -74 L32 -46 L18 -30 L-14 -32 L-28 -52 Z"),
         rockpiece("M-26 -74 L-6 -90 L6 -66 L-10 -50 L-26 -54 Z", light=True),
         rockpiece("M6 -66 L34 -70 L28 -46 L8 -40 Z", dark=True),
         path("M-10 -50 L8 -40 L2 -32 L-12 -36 Z", "url(#deep)", width=1.4),
         # core
         path("M-12 -64 L-4 -54 L-12 -42 L-20 -53 Z", "url(#amber)", width=1.6),
         path("M-12 -60 L-12 -46 L-17 -53 Z", "#fff6c8", None),
         # head, low and forward
         rockpiece("M-38 -86 L-24 -98 L-6 -94 L-4 -78 L-18 -70 L-34 -74 Z", light=True),
         path("M-36 -88 L-44 -100 L-28 -94 Z", "url(#mid)", width=1.3), path("M-10 -96 L-2 -108 L-2 -92 Z", "url(#mid)", width=1.3),
         path("M-38 -84 L-22 -82 L-24 -77 L-34 -78 Z", "#2a2836", width=1),
         path("M-35 -82.5 L-28 -81.5 L-29 -79.5 L-33 -80 Z", "#ffd23f", None),
         # shoulder boulders
         rockpiece("M14 -94 L38 -96 L52 -80 L44 -64 L24 -68 Z"), rockpiece("M-46 -80 L-30 -92 L-20 -72 L-28 -58 L-48 -62 Z"),
         # near arm and fist
         rockpiece("M-48 -64 L-30 -60 L-36 -38 L-52 -36 Z", dark=True),
         rockpiece("M-58 -40 L-34 -42 L-28 -24 L-32 -8 L-54 -6 L-64 -20 Z", light=True),
         rockpiece("M-58 -10 L-46 -14 L-44 -1 L-58 0 Z"), rockpiece("M-45 -14 L-33 -13 L-32 0 L-44 -1 Z", dark=True),
         moss("M-46 -78 L-31 -90 L-25 -80 L-31 -77 L-34 -81 L-39 -74 L-42 -77 Z"),
         moss("M16 -92 L37 -94 L48 -83 L40 -84 L36 -78 L31 -86 L24 -83 Z"),
         moss("M-24 -96 L-8 -93 L-10 -88 L-15 -91 L-18 -86 Z"),
         moss("M-56 -38 L-38 -40 L-42 -33 L-47 -36 L-50 -30 Z"),
         path("M-48 -30 L-40 -22 L-44 -14 M14 -60 L24 -56 L22 -48 M-2 -84 L6 -78", "none", INK, 1.1),
         path("M-22 -92 L-10 -90 M-54 -34 L-40 -36 M-2 -88 L14 -89", "none", "#eceadf", 1.6)]
    save("sentinel", (-68, -120, 136, 134), b, 3)


def moth():
    save("moth", (-12, -10, 24, 20), [
        oval(0, 1, 11, 9, "#fff2a8", opacity=.18),
        path("M-1 0 Q-12 -10 -11 -1 Q-10 3 -1 2 Z", "#f7e7a0", width=.8),
        path("M1 0 Q12 -10 11 -1 Q10 3 1 2 Z", "#f7e7a0", width=.8),
        path("M-1 2 Q-8 9 -3 8 Q-1 6 0 3 Q1 6 3 8 Q8 9 1 2 Z", "#e8b866", width=.7),
        oval(0, 1, 1.8, 4.5, "#ffb347", INK, .7),
        path("M-.5 -3 Q-3 -7 -4.5 -6.5 M.5 -3 Q3 -7 4.5 -6.5", "none", INK, .6)], 4)


def poly(points):
    return "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in points) + " Z"


def tuft(r, x, y):
    out = []
    for _ in range(r.randint(3, 6)):
        dx = r.randint(-12, 12)
        out.append(path(f"M{x + dx} {y} q{r.randint(-5, 5)} {-r.randint(6, 12)} {r.randint(-7, 7)} {-r.randint(9, 17)}",
                        "none", r.choice(("#5f7d34", "#82a047", "#99b356")), 2.2))
    return out


def flowers(r, x, y):
    return [oval(x + r.randint(-14, 14), y + r.randint(-9, 9), 2.6, 2.2, "#fbf7e4") for _ in range(r.randint(3, 7))]


def floor():
    r = random.Random(7)
    b = [rect(0, 0, 1920, 1200, "#454d43")]
    # A jittered grid gives uneven flagstones with grass in the joints.
    cols, rows = 15, 13
    pts = [[(c * 1920 / cols + (r.uniform(-30, 30) if 0 < c < cols else 0),
             w * 1200 / rows + (r.uniform(-25, 25) if 0 < w < rows else 0)) for c in range(cols + 1)] for w in range(rows + 1)]
    for w in range(rows):
        for c in range(cols):
            quad = [pts[w][c], pts[w][c + 1], pts[w + 1][c + 1], pts[w + 1][c]]
            cx, cy = sum(q[0] for q in quad) / 4, sum(q[1] for q in quad) / 4
            stone = [(x + (cx - x) * .025, y + (cy - y) * .035) for x, y in quad]
            tone = r.choice(("#77796f", "#707269", "#7d7e73", "#6b6e69", "#7a776c"))
            b.append(path(poly(stone), tone, "#3c443b", 1.6))
            b.append(path(f"M{stone[3][0]:.0f} {stone[3][1] - 3:.0f} L{stone[0][0] + 3:.0f} {stone[0][1] + 3:.0f} "
                          f"L{stone[1][0] - 3:.0f} {stone[1][1] + 3:.0f}", "none", "#96978a", 1.8))
            if r.random() < .3:
                x, y = stone[0][0] + r.randint(20, 50), stone[0][1] + r.randint(14, 34)
                b.append(path(f"M{x:.0f} {y:.0f} l{r.randint(6, 18)} {r.randint(2, 10)} l{r.randint(-4, 12)} {r.randint(6, 16)}",
                              "none", "#4d5049", 1.6))
    # A small worn seal. No large rings: on this floor a ring means an attack warning.
    for radius, width in ((90, 5),):
        b.append(oval(960, 600, radius, radius, "none", "#565a50", width, .8))
    b.append(path("M960 525 L1015 600 L960 675 L905 600 Z", "none", "#565a50", 6, 'opacity=".8"'))
    b.append(path("M932 582 L960 625 L988 582", "none", "#565a50", 6, 'opacity=".8"'))
    # Grass follows some of the joints, thickest near the walls.
    for w in range(rows + 1):
        for c in range(cols):
            (x0, y0), (x1, y1) = pts[w][c], pts[w][c + 1]
            near = min(x0, 1920 - x0, y0, 1200 - y0) < 180
            if r.random() < (.75 if near else .28):
                for k in range(9):
                    f = k / 8
                    b.append(oval(round(x0 + (x1 - x0) * f + r.randint(-5, 5)), round(y0 + (y1 - y0) * f + r.randint(-4, 4)),
                                  r.randint(8, 17), r.randint(4, 9), r.choice(("#56713a", "#627f40", "#4c6535"))))
                b += tuft(r, round((x0 + x1) / 2), round((y0 + y1) / 2) + 4)
    for _ in range(110):
        x, y = r.randint(0, 1920), r.randint(0, 1200)
        edge = min(x, 1920 - x, y, 1200 - y)
        if edge < 200 or r.random() < .3:
            for _ in range(4):
                b.append(oval(x + r.randint(-24, 24), y + r.randint(-12, 12), r.randint(8, 22), r.randint(5, 11), "#56713a", opacity=.8))
            b += tuft(r, x, y)
            if r.random() < .4:
                b += flowers(r, x + 10, y)
    # Patches of sun through leaves.
    for _ in range(46):
        b.append(oval(r.randint(0, 1920), r.randint(0, 1200), r.randint(40, 120), r.randint(20, 60), "#fff2bd", opacity=.07))
    for _ in range(40):
        b.append(oval(r.randint(0, 1920), r.randint(0, 1200), r.randint(40, 110), r.randint(20, 55), "#1b2a26", opacity=.13))
    save("floor", (0, 0, 1920, 1200), b)


def block(r, x, y, w, h):
    """One stone seen from above and a little in front: lit top, darker face."""
    face = h * .42
    out = [rect(x, y, w, h, "#6c6a72", 4, INK, 1.6),
           rect(x + 2, y + 2, w - 4, h - face - 2, r.choice(("#b3b1a8", "#a8a69f", "#bcb9ad")), 3),
           path(f"M{x + 5} {y + 5} H{x + w - 6}", "none", "#e3e1d4", 2)]
    if r.random() < .22:
        out.append(oval(x + r.randint(8, max(9, int(w) - 8)), y + 6, r.randint(7, 14), r.randint(3, 6), "#7f9c45", opacity=.95))
    return out


def wall(name, w, h):
    r = random.Random(w * 31 + h)
    b = [rect(0, 0, w, h, "#55535c")]
    flat = w >= h
    at, length = 0, w if flat else h
    while at < length:
        size = min(r.randint(46, 80), length - at)
        b += block(r, at, 0, size, h) if flat else block(r, 0, at, w, size)
        at += size
    save(name, (0, 0, w, h), b)


def crystal(x, y, h):
    w = h * .34
    return [oval(x, y - h * .5, w * 2.2, h * .75, "#8ff5e6", opacity=.2),
            path(f"M{x} {y - h} L{x + w} {y - h * .68} L{x + w * .8} {y} L{x - w * .8} {y} L{x - w} {y - h * .68} Z", "#6fe0d2", width=1.8),
            path(f"M{x} {y - h} L{x} {y} L{x - w * .8} {y} L{x - w} {y - h * .68} Z", "#b9fbf0", None),
            path(f"M{x - w * .4} {y - h * .66} L{x - w * .35} {y - h * .18}", "none", "#ffffff", 2)]


def banner(x, y, h):
    return [rect(x - 34, y - 6, 68, 9, "#c99b45", 3, INK, 1.5),
            path(f"M{x - 27} {y + 3} H{x + 27} V{y + h} L{x} {y + h - 24} L{x - 27} {y + h} Z", "#a8414a", width=2),
            path(f"M{x - 21} {y + 8} V{y + h - 15} M{x + 21} {y + 8} V{y + h - 15}", "none", "#e0b45a", 2.5),
            path(f"M{x} {y + 26} L{x + 13} {y + 44} L{x} {y + 66} L{x - 13} {y + 44} Z", "none", "#f0cd7a", 3),
            path(f"M{x - 6} {y + 40} L{x} {y + 50} L{x + 6} {y + 40}", "none", "#f0cd7a", 3)]


def column(r, x, base, h, w=56):
    out = [oval(x + 14, base, w * .75, 9, "#1d2a22", opacity=.5)]
    y = base
    while y > base - h:
        size = min(r.randint(26, 38), y - (base - h))
        y -= size
        jitter = r.randint(-3, 3)
        out += [rect(x - w / 2 + jitter, y, w, size, "#aeaca2", 3, INK, 1.6),
                rect(x + w * .08 + jitter, y + 2, w * .4, size - 4, "#85838a", 2),
                path(f"M{x - w / 2 + 5 + jitter} {y + 4} H{x + jitter}", "none", "#e3e1d4", 2)]
    out.append(rect(x - w * .66, base - h - 14, w * 1.32, 18, "#bfbcaf", 3, INK, 1.8))
    return out


def vine(r, x, y, drop):
    out = [path(f"M{x} {y} q{r.randint(-16, 16)} {drop / 2} {r.randint(-10, 10)} {drop}", "none", "#4d6b2f", 3)]
    for _ in range(int(drop / 9)):
        out.append(oval(x + r.randint(-11, 11), y + r.randint(0, int(drop)), 6, 4, r.choice(("#6f9140", "#8aab4c", "#577a33"))))
    return out


def bushes(r, x, y, spread, count):
    out = []
    for _ in range(count):
        out.append(oval(x + r.randint(-spread, spread), y + r.randint(-spread // 2, spread // 2), r.randint(18, 40), r.randint(14, 30),
                        r.choice(("#2f4a32", "#3d5e38", "#4f7340", "#628a48")), "#1e3325", 1))
    return out


def surround():
    """The ruins beyond the walls. Outside the arena, so nothing here can be walked into."""
    r = random.Random(11)
    b = [rect(0, 0, 2400, 1680, "#243a2c")]
    for _ in range(520):
        x, y = r.randint(0, 2400), r.randint(0, 1680)
        if not (250 < x < 2150 and 250 < y < 1430):
            b += bushes(r, x, y, 30, 3)
    # North: a broken arcade with banners and crystals.
    for i, x in enumerate(range(330, 2160, 200)):
        h = r.choice((150, 175, 120, 185))
        b += column(r, x, 236, h)
        if i % 3 == 0:
            b.append(path(f"M{x} {236 - h} Q{x + 100} {236 - h - 90} {x + 200} {236 - h + 10}", "none", "#1c1a2e", 30))
            b.append(path(f"M{x} {236 - h} Q{x + 100} {236 - h - 90} {x + 200} {236 - h + 10}", "none", "#a9a79e", 25))
        if i % 3 == 1:
            b += banner(x + 100, 96, 120)
        if i % 3 == 2:
            b += [rect(x + 74, 204, 52, 34, "#99978f", 3, INK, 1.6)] + crystal(x + 100, 206, 62)
        b += vine(r, x - 16, 236 - h - 8, r.randint(40, 90))
    for x in range(250, 2180, 70):
        b += bushes(r, x, 238, 20, 2)
    # West and east.
    for y in range(420, 1460, 230):
        for x, flag in ((172, 1), (2228, -1)):
            b += column(r, x, y, r.choice((110, 150, 90)))
            b += vine(r, x + 14, y - 100, 60)
            b += [rect(x - 26 + flag * 8, y + 66, 52, 30, "#99978f", 3, INK, 1.6)] + crystal(x + flag * 8, y + 68, 56)
    for x in range(300, 2150, 90):
        b += bushes(r, x, 1500, 34, 3)
    save("surround", (0, 0, 2400, 1680), b)


def pillar():
    r = random.Random(5)
    b = [rect(1, 1, 118, 118, "#55535c", 8, INK, 2.4)]
    b += [rect(5, 5, 110, 76, "#b5b3a9", 6, INK, 1.6), path("M11 11 H108", "none", "#e8e6da", 3),
          rect(19, 17, 82, 52, "#97958e", 4, INK, 1.4)]
    for x in (8, 45, 82):
        b += block(r, x, 84, 30, 32)
    b += crystal(60, 62, 56)
    b += [oval(18, 74, 16, 7, "#7f9c45"), oval(101, 12, 14, 6, "#7f9c45")]
    b += vine(r, 104, 14, 60)
    save("pillar", (0, 0, 120, 120), b)


def ledge():
    r = random.Random(9)
    b = [rect(0, 0, 320, 40, "#55535c", 4, INK, 2)]
    x = 2
    while x < 318:
        w = min(r.randint(44, 70), 318 - x)
        b += block(r, x, 2, w, 36)
        x += w
    b += vine(r, 60, 6, 28) + vine(r, 250, 6, 30)
    save("ledge", (0, 0, 320, 40), b)


def house(name, w, h):
    b = [rect(1, 1, w - 2, h - 2, "#6b4a3c", 8, INK, 2),
         rect(6, 6, w - 12, h * .62, "#b4574a", 6, INK, 1.6),
         path(f"M6 {h * .34} H{w - 6}", "none", "#e8896e", 4)]
    for x in range(22, w - 14, 24):
        b.append(path(f"M{x} 10 V{h * .62}", "none", "#8c3f39", 1.6))
    top = h * .68
    b.append(rect(8, top, w - 16, h - top - 6, "#e9d8b4", 3, INK, 1.2))
    for x in (22, w - 50):
        b += [rect(x, top + 6, 28, h - top - 20, "#7fd4e0", 3, INK, 1.4),
              path(f"M{x + 14} {top + 6} V{h - 14}", "none", INK, 1)]
    b.append(rect(w / 2 - 14, top + 3, 28, h - top - 9, "#7a4a32", 5, INK, 1.4))
    save(name, (0, 0, w, h), b)


def rock():
    save("rock", (0, 0, 120, 120), [
        path("M10 3 L58 1 L112 5 L119 40 L117 108 L96 119 L22 117 L2 100 L1 22 Z", "#56705f", INK, 2.2),
        path("M14 8 L58 6 L106 10 L110 52 L82 70 L30 66 L9 44 Z", "#789780", INK, 1.2),
        path("M9 44 L30 66 L22 112 L6 98 Z", "#47604f", None),
        path("M82 70 L110 52 L112 104 L94 113 Z", "#3f5647", None),
        path("M30 66 L82 70 L94 113 L22 112 Z", "#4f6857", INK, 1),
        path("M20 14 L56 11", "none", "#b7d3b4", 3),
        path("M70 22 L82 6 L90 30 L78 40 Z", "#8fe3d2", INK, 1.4),
        path("M58 30 L64 18 L72 38 L63 42 Z", "#c4f6ea", INK, 1.2)])


if __name__ == "__main__":
    lancer()
    blade()
    sentinel()
    moth()
    floor()
    surround()
    wall("wall_long", 1920, 40)
    wall("wall_side", 40, 1200)
    pillar()
    ledge()
    house("house", 240, 160)
    house("hall", 360, 120)
    rock()
