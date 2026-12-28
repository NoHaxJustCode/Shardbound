"""The stone guardian: hunched, one fist forward, moss on its back, amber crystals and core."""
import math
import random
import sys

import bpy  # noqa: F401  (makes mathutils importable)
from mathutils import Vector

import lib
from lib import Heap, boulder, chisel, crystal, place, rgb, tint

HEAD = 126
STONE = [rgb(c) for c in ("#94948f", "#858688", "#a09d93", "#777a80")]


def build(pose=None, seed=4):
    # pose: {group: (pivot, (rx, ry, rz), (dx, dy, dz))}; groups are leg_near, leg_far, body, arm_near, arm_far.
    """Stands at the origin facing -X and a little toward the camera. About 150 tall."""
    r = random.Random(seed)
    stone, gems, leaves = Heap(seed), Heap(seed + 1), Heap(seed + 2)

    def rock(at, size, rot=(0, 0, 0), points=22, tone=None, squash=.5):
        stone.add_bmesh(place(boulder(r, size, points, min(size) * .035, squash), at, rot), tint(r, tone or r.choice(STONE), .1))

    marks = []

    def group(name):
        marks.append((name, len(stone.v), len(gems.v)))

    # Legs: short, wide and bent.
    for side, fx in ((-1, 34), (1, -26)):
        group("leg_near" if side < 0 else "leg_far")
        y = side * 46
        rock((fx * .7 + 8, y * .8, 50), (42, 38, 38), (0, side * .1, .2))
        rock((fx, y * 1.1, 32), (36, 36, 34), (0, .15, .1))
        rock((fx - 2, y * 1.15, 11), (50, 44, 24), (0, 0, .15), 20, squash=.4)
        for dy in (-13, 0, 13):
            rock((fx - 25, y * 1.15 + dy, 7), (18, 13, 14), squash=.4)
    group("body")
    # Pelvis, belly and a chest leaning well forward.
    rock((12, 0, 62), (50, 62, 32))
    rock((0, 0, 80), (54, 66, 34), (0, -.3, 0))
    for side in (-1, 1):
        rock((-20, side * 24, 102), (56, 54, 54), (side * -.1, -.4, 0), 28)
        rock((-40, side * 15, 86), (26, 27, 28), (0, -.3, side * -.2))
        rock((-30, side * 42, 88), (30, 24, 30), (0, -.3, side * -.3))
        rock((16, side * 26, 122), (48, 48, 40), (side * .15, .2, 0), 26)
    rock((10, 0, 128), (56, 46, 34), (0, -.1, 0), 26)
    # Shoulders in stacked plates.
    for side in (-1, 1):
        rock((-10, side * 68, 118), (64, 50, 54), (side * .25, -.1, 0), 30)
        rock((-2, side * 66, 140), (50, 42, 22), (side * .35, -.15, .2), 26, squash=.42)
        rock((-26, side * 78, 128), (30, 32, 28), (side * .3, -.3, .3))
    # Near arm: fist driven into the ground. Far arm: raised and cocked.
    group("arm_near")
    rock((-26, -80, 88), (36, 36, 42), (.2, -.3, 0))
    rock((-42, -83, 58), (46, 46, 50), (.05, -.25, .1), 28)
    rock((-46, -84, 66), (50, 50, 16), (.05, -.2, .1), 24, squash=.4)
    rock((-56, -82, 28), (50, 52, 38), (0, -.1, .1), 28)
    for dy in (-20, -7, 6, 19):
        rock((-78, -82 + dy, 25), (20, 14, 22), (0, .25, 0), 16, squash=.4)
        rock((-80, -82 + dy, 9), (17, 13, 16), (0, .1, 0), 16, squash=.4)
    rock((-58, -52, 22), (30, 16, 20), (0, .2, .5), 16)
    group("arm_far")
    rock((-36, 88, 104), (40, 36, 42), (-.2, -.5, 0))
    rock((-66, 92, 96), (54, 44, 44), (0, -.2, .1), 28)
    rock((-62, 92, 112), (44, 44, 14), (0, -.2, .1), 24, squash=.4)
    rock((-98, 90, 94), (42, 48, 42), (0, -.1, .1), 28)
    for dy in (-18, -6, 6, 18):
        rock((-120, 90 + dy, 98), (17, 13, 20), (0, .2, 0), 16, squash=.4)
        rock((-118, 90 + dy, 83), (17, 13, 16), (0, .2, 0), 16, squash=.4)
    group("body")
    # Head: a low wedge with brow, jaw, horns and crest, thrust ahead of the shoulders.
    light = rgb("#b0aea3")

    def carve(points, tone, bevel=1.0):
        # Points are given around the head's own centre.
        stone.add_bmesh(chisel(r, [(x * 1.15 - 58, y * 1.15, z * 1.15 + HEAD) for x, y, z in points], bevel, .1), tint(r, tone, .05))

    carve([(-22, s * 9, -8) for s in (-1, 1)] + [(-12, s * 15, 2) for s in (-1, 1)] + [(16, s * 17, 6) for s in (-1, 1)] +
          [(16, s * 15, -14) for s in (-1, 1)] + [(-20, s * 7, -18) for s in (-1, 1)], STONE[3])
    for s in (-1, 1):
        carve([(-27, s * 2, 6), (-22, s * 17, 9), (-24, s * 2, 14), (6, s * 19, 16), (6, s * 2, 24), (6, s * 19, 8), (-20, s * 17, 5)], light)
        carve([(-24, s * 3, -8), (-14, s * 15, -4), (-12, s * 16, -14), (-22, s * 3, -20), (6, s * 15, -16), (6, s * 16, -5)], light)
        carve([(-6, s * 16, 10), (8, s * 20, 8), (4, s * 15, 18), (24, s * 34, 40), (12, s * 24, 6)], STONE[1], .7)
        carve([(-10, s * 17, -4), (4, s * 19, 0), (2, s * 18, -14), (20, s * 27, -4)], STONE[0], .7)
        gems.add([(-58 - 28, s * 4, HEAD + 6), (-58 - 23, s * 18, HEAD + 11), (-58 - 21, s * 19, HEAD + 1), (-58 - 27.5, s * 5, HEAD - 4)],
                 [(0, 1, 2, 3)], rgb("#ffe486"), .95)
    carve([(-24, -2, 12), (-24, 2, 12), (6, -4, 22), (6, 4, 22), (18, 0, 48), (-6, 0, 30)], STONE[1], .7)
    # Core set in the chest, and crystals growing from the back.
    amber = [rgb(c) for c in ("#f59a24", "#ee8418", "#ffb63e")]
    core = [(-58, 0, 100), (-60, -19, 78), (-60, 19, 78), (-50, 0, 48), (-76, 0, 78)]
    gems.add(core, [(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2)], amber[2], .9)
    for x, y, h, rad, tx, ty in ((24, -22, 50, 9, .45, -.35), (32, -2, 62, 11, .5, .0), (26, 20, 46, 8.5, .4, .35), (12, -38, 30, 6.5, .2, -.6),
                                 (42, 14, 32, 7, .8, .25), (14, 38, 28, 6, .2, .6), (40, -18, 30, 6, .8, -.2)):
        v, f = crystal(r, h, rad)
        q = Vector((tx, ty, 1)).to_track_quat("Z", "Y")
        gems.add([q @ Vector(p) + Vector((x, y, 134)) for p in v], f, r.choice(amber))
    # Leaves and little hanging clumps caught on the shoulders and back.
    import bmesh  # noqa: F401
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(v) for v in stone.v], stone.f)
    clumps = [(r.gauss(4, 20), r.choice((-1, 1)) * r.gauss(56, 18)) for _ in range(13)] + [(-56, -82), (-66, 92), (10, 6), (20, -8)]
    owner = []
    for cx, cy in clumps:
        for _ in range(38):
            hit = tree.ray_cast(Vector((cx + r.gauss(0, 7), cy + r.gauss(0, 7), 300)), Vector((0, 0, -1)))
            if hit[0] is not None and hit[1].z > .2:
                first = stone.f[hit[2]][0]
                owner.append((len(leaves.v), next(name for name, v, _ in reversed(marks) if v <= first)))
                lib.leaf(leaves, hit[0] + hit[1] * 1.2, hit[1], r.uniform(2.6, 5), tint(r, r.choice(lib.GREENS[1:5]), .18), .3 + r.random() * .03)
    if pose:
        from mathutils import Euler

        def move(heap, start, end, name):
            if name in pose:
                pivot, turn, shift = pose[name]
                m, c = Euler(turn).to_matrix(), Vector(pivot)
                heap.v[start:end] = [tuple(m @ (Vector(v) - c) + c + Vector(shift)) for v in heap.v[start:end]]
        for i, (name, v, g) in enumerate(marks):
            after = marks[i + 1] if i + 1 < len(marks) else (None, len(stone.v), len(gems.v))
            move(stone, v, after[1], name)
            move(gems, g, after[2], name)
        for i, (v, name) in enumerate(owner):
            move(leaves, v, owner[i + 1][0] if i + 1 < len(owner) else len(leaves.v), name)
    objects = [stone.build("guardian", lib.stone_material(.56, 1.3, .015)), gems.build("gems", lib.crystal_material("amber", .22)),
               leaves.build("moss", lib.flat_material("leaf", soft=0))]
    return objects


NEAR, FAR, HIPS = (-10, -68, 118), (-10, 68, 118), (12, 0, 62)


def body(rx=0.0, ry=0.0, dx=0.0, dz=0.0):
    return HIPS, (rx, ry, 0), (dx, 0, dz)


def poses():
    """Four of rest, eight of walking, two of winding up, two of the slam."""
    out = []
    for k in range(4):
        s = math.sin(math.tau * k / 4)
        out.append(dict(body=body(0, s * .02, 0, s * 1.8), arm_near=(NEAR, (0, s * .02, 0), (0, 0, s * .8)), arm_far=(FAR, (0, -s * .06, 0), (0, 0, s * 2.5))))
    for k in range(8):
        a = math.tau * k / 8
        s, c = math.sin(a), math.cos(a)
        up, down = max(0, s), max(0, -s)
        out.append(dict(body=body(s * .05, .03, 0, abs(c) * 4), leg_near=((36, -34, 50), (0, .3 * c, 0), (0, 0, down * 12)), leg_far=((-24, 34, 50), (0, -.3 * c, 0), (0, 0, up * 12)),
                        arm_near=(NEAR, (0, -.35 * c, 0), (0, 0, up * 16)), arm_far=(FAR, (0, .3 * c - .35, 0), (0, 0, down * 12 - 6))))
    # The far fist goes up; the near one stays planted, so the head and chest are never hidden.
    for lift, lean in ((.55, .06), (1.15, .14)):
        out.append(dict(body=body(-.08 * lift, lean, 5, lift * 5), arm_near=(NEAR, (0, .10 * lift, 0), (2, 0, 2)), arm_far=(FAR, (.1 * lift, lift, 0), (6, 0, 16 * lift))))
    for drop in (1.0, .75):
        out.append(dict(body=body(0, -.22 * drop, -10, -12 * drop), arm_near=(NEAR, (0, -.12 * drop, 0), (-22, 0, -6 * drop)), arm_far=(FAR, (0, -.62 * drop, 0), (-14, 0, -24 * drop))))
    return out


def ground(size=900, colour="#8c8b84"):
    h = Heap()
    h.add([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [(0, 1, 2, 3)], rgb(colour), 0)
    return h.build("ground", lib.flat_material("ground"))


if __name__ == "__main__":
    lib.reset()
    lib.sun()
    for ob in build():
        ob.rotation_euler.z = math.radians(float(sys.argv[2]) if len(sys.argv) > 2 else 40)
    ground()
    lib.camera(-10, 62, 380, 270, 2.6, math.radians(38))
    lib.render(sys.argv[1], 32)
