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


def lancer():
    b = [oval(0, 20.5, 13, 3.5, "#000000", opacity=.3),
         # lance, held upright at the right side
         path("M15.5 20 L16.8 -17 L18.2 -17 L17.5 20 Z", "#d9d4c4", width=.9),
         path("M17.5 -27 L21 -18.5 L17.5 -15 L14 -18.5 Z", "#e8f4f8", width=1),
         path("M17.5 -26 L17.5 -16 L20 -18.6 Z", "#a8c4d4", None),
         path("M13.5 -13.5 Q17.5 -16 21.5 -13.5 Q20 -9 17.5 -8 Q15 -9 13.5 -13.5 Z", "#37c4b4", width=.8),
         # cape and legs
         path("M-9 -2 Q-19 10 -15 19 Q-7 15 -3 17 L6 2 Z", "#1f8f8a"),
         path("M-6 11 L-7 20 L-2 20 L-1 12 Z", "#4a5068"), path("M1 12 L2 20 L7 20 L6 11 Z", "#4a5068"),
         # coat
         path("M-8 -2 Q0 -5 8 -2 L10 13 Q0 17 -10 13 Z", "#f1ead6"),
         path("M-8 -2 L-2 -3 L-4 14 L-10 13 Z", "#37c4b4", width=.9),
         path("M8 -2 L2 -3 L4 14 L10 13 Z", "#2aa79c", width=.9),
         rect(-8.5, 6, 17, 2.6, "#c9a85a", 1, INK, .7),
         oval(-9.5, 0, 4.2, 3.6, "#cfd9e2", INK, 1), oval(9.5, 0, 4.2, 3.6, "#cfd9e2", INK, 1),
         oval(15.8, 5, 2.6, 2.6, "#f6cfa8", INK, .9),
         # head and hair
         path("M-11 -10 Q-14 -1 -10 3 Q-9 -3 -7 -4 Z", "#b9d6e6"),
         oval(0, -10, 9.6, 9.2, "#f9d8b4", INK, 1.2)]
    b += eyes("#1fa59a")
    b += [path("M-11 -9 Q-13 -23 0 -23.5 Q13 -23 11 -9 Q9 -13 7.5 -16 Q6 -12 2 -12.5 Q3 -15 2.5 -17 Q-2 -11.5 -7.5 -11 Q-6.5 -13 -6.5 -15 Q-9 -13 -11 -9 Z", "#dcecf5"),
          path("M-6 -20.5 Q0 -23 6 -20", "none", "#ffffff", 1.4),
          path("M0 -23 Q3 -27.5 8 -25 Q4 -25 3 -22.5 Z", "#dcecf5", width=.9)]
    save("lancer", (-24, -28, 48, 52), b, 4)


def blade():
    b = [oval(0, 20.5, 13, 3.5, "#000000", opacity=.3),
         # broad sword resting on the shoulder
         path("M9 -1 L17 -24 L23 -26 L22.5 -19.5 L14 2 Z", "#8b93a7", width=1.1),
         path("M12 -2 L20.5 -23.5", "none", "#e6ebf5", 1.2),
         path("M5.5 -2.5 L17.5 3 L16.5 5.5 L4.5 0 Z", "#e3a53a", width=.9),
         path("M9 2.5 L6.5 10 L9.5 11 L12.5 4 Z", "#5a3b2e", width=.8),
         # scarf, legs, coat
         path("M-7 -4 Q-20 -3 -21 8 Q-14 3 -8 4 Z", "#e2722f"),
         path("M-7 11 L-8 20 L-2 20 L-1 12 Z", "#343748"), path("M1 12 L2 20 L8 20 L7 11 Z", "#343748"),
         path("M-9 -2 Q0 -5 9 -2 L9 13 Q0 16 -9 13 Z", "#3d4054"),
         path("M-9 -2 L-3 -3 L-1 14 L-9 13 Z", "#e3a53a", width=.9),
         path("M-7 -4 Q0 2 7 -4 L5 1 Q0 4 -5 1 Z", "#e2722f", width=.9),
         rect(-9, 7, 18, 2.8, "#7a4a32", 1, INK, .7), rect(-2, 6.4, 4, 4, "#f0c85a", .8, INK, .7),
         path("M-13 -3 L-6 -4 L-7 4 L-12 3 Z", "#8b93a7"),
         oval(8.6, 6, 2.6, 2.6, "#e8b58c", INK, .9),
         oval(0, -10, 9.6, 9.2, "#f1c39a", INK, 1.2)]
    b += eyes("#d9861f")
    b += [path("M-11 -7 L-14 -13 L-10 -13.5 L-13 -20 L-6.5 -19 L-7 -25 L-1 -21.5 L3 -26 L5 -21 L11 -23 L9.5 -17.5 L14 -15 L10.5 -13 L11 -7 L8 -13 L6 -11.5 L4.5 -15.5 L0 -11.5 L-.5 -15 L-5 -11 L-6 -14 Z", "#7a2f2a"),
          path("M-5 -19.5 L0 -20.5 L3 -23", "none", "#d8664a", 1.3)]
    save("blade", (-24, -28, 48, 52), b, 4)


def sentinel():
    b = [oval(0, 19, 18, 4, "#000000", opacity=.32),
         path("M-13 10 L-14 20 L-5 20 L-4 11 Z", "#5d5a6b"), path("M4 11 L5 20 L14 20 L13 10 Z", "#5d5a6b"),
         path("M-15 -9 L-7 -15 L7 -15 L15 -9 L13 11 L0 15 L-13 11 Z", "#8a8598", width=1.4),
         path("M0 -15 L7 -15 L15 -9 L13 11 L0 15 Z", "#6f6a80", None),
         path("M-22 -10 L-13 -16 L-10 -4 L-17 1 L-22 -3 Z", "#9b96a9", width=1.3),
         path("M22 -10 L13 -16 L10 -4 L17 1 L22 -3 Z", "#7a758a", width=1.3),
         path("M-21 2 L-13 0 L-12 12 L-19 14 Z", "#8a8598", width=1.2),
         path("M21 2 L13 0 L12 12 L19 14 Z", "#6f6a80", width=1.2),
         path("M-8 -21 L0 -23 L8 -21 L9 -11 L0 -7 L-9 -11 Z", "#a39eb2", width=1.3),
         path("M-6.5 -15.5 L-1.5 -13.8 L-6 -12.8 Z", "#ff5a3c", None),
         path("M6.5 -15.5 L1.5 -13.8 L6 -12.8 Z", "#ff5a3c", None),
         path("M0 -4 L4 1.5 L0 8 L-4 1.5 Z", "#ff6a48", width=1),
         path("M0 -2 L1.8 1.5 L0 5 Z", "#ffd2a0", None),
         path("M-11 -4 L-7 1 L-9 6 M9 -6 L7 -2", "none", INK, .8)]
    save("sentinel", (-24, -24, 48, 48), b, 8)


def moth():
    save("moth", (-12, -10, 24, 20), [
        oval(0, 1, 11, 9, "#fff2a8", opacity=.18),
        path("M-1 0 Q-12 -10 -11 -1 Q-10 3 -1 2 Z", "#f7e7a0", width=.8),
        path("M1 0 Q12 -10 11 -1 Q10 3 1 2 Z", "#f7e7a0", width=.8),
        path("M-1 2 Q-8 9 -3 8 Q-1 6 0 3 Q1 6 3 8 Q8 9 1 2 Z", "#e8b866", width=.7),
        oval(0, 1, 1.8, 4.5, "#ffb347", INK, .7),
        path("M-.5 -3 Q-3 -7 -4.5 -6.5 M.5 -3 Q3 -7 4.5 -6.5", "none", INK, .6)], 4)


def floor():
    r = random.Random(7)
    b = [rect(0, 0, 1920, 1200, "#2b343a")]
    y = 0
    while y < 1200:
        h = r.choice((80, 96, 112))
        x = -r.randint(0, 80)
        while x < 1920:
            w = r.randint(90, 170)
            tone = r.choice(("#343f45", "#323d43", "#364147", "#303b41", "#353f48"))
            b.append(rect(x + 2, y + 2, w - 4, h - 4, tone, 9))
            b.append(path(f"M{x + 9} {y + 5} H{x + w - 11}", "none", "#4a575c", 1.6, 'opacity="0.55"'))
            if r.random() < .18:
                cx, cy = x + r.randint(20, w - 30), y + r.randint(18, h - 30)
                b.append(path(f"M{cx} {cy} l{r.randint(6, 16)} {r.randint(2, 10)} l{r.randint(-4, 10)} {r.randint(6, 14)}",
                              "none", "#283136", 1.4))
            if r.random() < .09:
                for _ in range(5):
                    b.append(oval(x + r.randint(4, 30), y + h - r.randint(3, 14), r.randint(3, 8), r.randint(2, 4),
                                  "#3d5a4a", opacity=.55))
            x += w
        y += h
    save("floor", (0, 0, 1920, 1200), b)


def wall(name, w, h):
    r = random.Random(w * 31 + h)
    b = [rect(0, 0, w, h, "#3a3550")]
    flat = w >= h
    length, depth = (w, h) if flat else (h, w)
    at = 0
    while at < length:
        size = min(r.randint(52, 84), length - at)
        tone = r.choice(("#726b90", "#6b6488", "#797297"))
        x, y, bw, bh = (at, 0, size, depth) if flat else (0, at, depth, size)
        b.append(rect(x + 1.5, y + 1.5, max(bw - 3, 1), max(bh - 3, 1), tone, 5, INK, 1.2))
        b.append(rect(x + 4, y + 4, max(bw - 8, 1), 3, "#a29cc0", 1.5, opacity=.7))
        at += size
    save(name, (0, 0, w, h), b)


def pillar():
    save("pillar", (0, 0, 120, 120), [
        rect(1, 1, 118, 118, "#4b4566", 8, INK, 2),
        rect(5, 5, 110, 82, "#837ca2", 6, INK, 1.4), rect(10, 9, 100, 5, "#b3adcf", 2, opacity=.75),
        rect(22, 22, 76, 50, "#736c92", 4, INK, 1.2),
        path("M60 27 L76 47 L60 67 L44 47 Z", "#4fd3c4", INK, 1.6),
        path("M60 31 L60 63 L47 47 Z", "#a5f2e8", None),
        rect(8, 91, 32, 24, "#615a80", 3, INK, 1), rect(44, 91, 32, 24, "#575172", 3, INK, 1),
        rect(80, 91, 32, 24, "#615a80", 3, INK, 1)])


def ledge():
    b = [rect(1, 1, 318, 38, "#4b4566", 7, INK, 2)]
    for i in range(5):
        b += [rect(4 + i * 63, 4, 60, 22, "#837ca2", 4, INK, 1.2), rect(9 + i * 63, 7, 50, 4, "#b3adcf", 2, opacity=.7),
              rect(7 + i * 63, 29, 54, 8, "#615a80", 2)]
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
    wall("wall_long", 1920, 40)
    wall("wall_side", 40, 1200)
    pillar()
    ledge()
    house("house", 240, 160)
    house("hall", 360, 120)
    rock()
