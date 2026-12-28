"""Renders a figure's sixteen frames into one 4x4 sheet: python sprites.py lancer|blade|sentinel out.webp [frame,frame]"""
import math
import os
import sys
import tempfile

import bpy
import numpy as np

import fighters
import guardian
import lib
import paint

# Game pixels covered by one cell, where the feet stand in it (from its centre, y down), and pixels rendered per game pixel.
CELLS = {"lancer": ((252, 156), (-18, 48), 2.5), "blade": ((252, 156), (-18, 48), 2.5), "sentinel": ((420, 344), (58, 82), 2.0)}


def frame(kind, index, path):
    lib.reset()
    bpy.context.scene.render.threads_mode = "FIXED"
    bpy.context.scene.render.threads = int(os.environ.get("ART_THREADS", "2"))
    lib.sun()
    (w, h), (fx, fy), scale = CELLS[kind]
    if kind == "sentinel":
        objects, turn = guardian.build(guardian.poses()[index]), 38
    else:
        make = fighters.lancer if kind == "lancer" else fighters.swordsman
        objects, turn = make(fighters.frames(kind)[index]).finish(), -22
    for ob in objects:
        ob.rotation_euler.z = math.radians(turn)
    lib.catcher()
    lib.camera(-fx, fy, w, h, scale, math.radians(36 if kind == "sentinel" else 33))
    lib.render(path, 20)
    p = paint.load(path)
    colour, alpha = paint.sprite(p, line=3 if kind == "sentinel" else 2, brush=3, ink_power=.92)
    return np.dstack([colour, alpha])


if __name__ == "__main__":
    kind, out = sys.argv[1:3]
    which = [int(i) for i in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(16)
    cells = {}
    with tempfile.TemporaryDirectory() as folder:
        for i in which:
            cells[i] = frame(kind, i, f"{folder}/{i}.exr")
    blank = np.zeros_like(next(iter(cells.values())))
    if len(sys.argv) > 3:
        sheet = np.concatenate([cells[i] for i in which], 1)
    else:
        sheet = np.concatenate([np.concatenate([cells.get(r * 4 + c, blank) for c in range(4)], 1) for r in range(4)], 0)
    paint.save(out, sheet[..., :3], sheet[..., 3])
