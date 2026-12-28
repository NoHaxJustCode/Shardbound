"""Town corner pieces for Unreal: FBX in centimetres, PNG textures, box collision (UCX_).

    python unreal.py <out_dir> <asset> [...]
"""
import os, sys, math
import numpy as np, bpy
from mathutils import Matrix, Vector
import kit as K, arena, town, guardian
from kit import rng, rot

FLAT = {"ivy": "M_Leaf", "blade": "M_LeafLight", "dark": "M_LeafDark", "lit": "M_LampGlow", "crystal": "M_CrystalGlow", "amber": "M_Amber", "eye": "M_Eye"}
GLOW = {"lit": ("#ffc766", 2.0), "crystal": ("#38d3d6", 0.8), "amber": ("#f5a12a", 0.9), "eye": ("#ffd45a", 3.0),
        "ivy": ("#5c8a33", 0), "blade": ("#8aaa40", 0), "dark": ("#35603c", 0)}


def mats():
    M = town.mats()
    M["teal_wood"] = town.wood("tealwood", "#1d4a50", "#2f7377", "#57a29b"); M["dark_eye"] = K.plain("eyeink", "#1a1410", 0.2)
    return M


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("UCX_")]


def apply_modifiers(objs):
    for o in objs:
        for m in o.modifiers:
            if m.type == "BEVEL": m.segments = 1
        if o.modifiers:
            select([o])
            for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)


def join(objs, name):
    select(objs)
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    return o


def flat_material(kind):
    name = FLAT[kind]
    if name in bpy.data.materials: return bpy.data.materials[name]
    color, emit = GLOW[kind]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = K.srgb(color)
    if emit:
        b.inputs["Emission Color"].default_value = K.srgb(color); b.inputs["Emission Strength"].default_value = emit
    return m


def bake(o, name, out, size, normal):
    s = bpy.context.scene
    select([o])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0)
    bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(margin=0.0015)
    bpy.ops.object.mode_set(mode="OBJECT")
    s.cycles.samples = 8; s.render.bake.margin = 6
    imgs = {}
    for suffix, kind in (("D", "DIFFUSE"), ("N", "NORMAL")):
        if suffix == "N" and not normal: continue
        px = size if suffix == "D" else size // 2
        img = bpy.data.images.new(f"T_{name}_{suffix}", px, px, alpha=False)
        if suffix == "N": img.colorspace_settings.name = "Non-Color"
        for m in o.data.materials:
            t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
        select([o])
        bpy.ops.object.bake(type=kind, **({"pass_filter": {"COLOR"}} if kind == "DIFFUSE" else {}))
        if suffix == "N":  # Unreal reads green the other way up
            a = np.empty(px * px * 4, np.float32); img.pixels.foreach_get(a); a[1::4] = 1 - a[1::4]; img.pixels.foreach_set(a)
        img.filepath_raw = f"{out}/T_{name}_{suffix}.png"; img.file_format = "PNG"
        s.render.image_settings.compression = 100
        img.save()
        imgs[suffix] = img
    m = bpy.data.materials.new("M_" + name); m.use_nodes = True
    n = m.node_tree; b = n.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    t = n.nodes.new("ShaderNodeTexImage"); t.image = imgs["D"]; n.links.new(t.outputs[0], b.inputs["Base Color"])
    o.data.materials.clear(); o.data.materials.append(m)


def combine(name, out, size=1024, normal=False):
    """Everything in the scene becomes one mesh SM_<name>: one painted atlas, plus plain slots for leaves and glows."""
    objs = meshes(); apply_modifiers(objs)
    paint, flat = [], []
    for o in objs:
        kind = o.data.materials[0].name.split(".")[0]
        if kind in FLAT:
            o.data.materials[0] = flat_material(kind); flat.append(o)
        else:
            paint.append(o)
    parts = []
    if paint:
        p = join(paint, "paint"); bake(p, name, out, size, normal); parts.append(p)
    parts += flat
    return join(parts, "SM_" + name)


def ucx(mesh_name, verts, faces):
    k = sum(o.name.startswith(f"UCX_{mesh_name}_") for o in bpy.context.scene.objects) + 1
    me = bpy.data.meshes.new("u"); me.from_pydata([tuple(v) for v in verts], [], faces)
    o = bpy.data.objects.new(f"UCX_{mesh_name}_{k:02d}", me); bpy.context.scene.collection.objects.link(o)


BOXF = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def boxv(c, size):
    h = np.array(size) / 2
    return np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h + c


def export(path, objs, **kw):
    select(objs)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "ARMATURE"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", add_leaf_bones=False, mesh_smooth_type="FACE", path_mode="STRIP", **kw)


# ------------------------------------------------------------ the walk-in house, 8 x 10 m, two floors
class Solid:
    """A box that is both drawn and solid."""
    def __init__(self, P): self.P, self.col = P, []
    def __call__(self, mat, c, size, solid=True):
        self.P.box(mat, c, size)
        if solid: self.col.append(boxv(c, size))


def wall(S, mat, axis, at, a, b, z0, z1, openings=(), t=0.3):
    """A wall along x or y with real holes: openings are (middle, width, bottom, top)."""
    def piece(u0, u1, w0, w1):
        if u1 - u0 < .01 or w1 - w0 < .01: return
        c, s = [(u0 + u1) / 2, at, (w0 + w1) / 2], [u1 - u0, t, w1 - w0]
        if axis == "y": c, s = [c[1], c[0], c[2]], [s[1], s[0], s[2]]
        S(mat, c, s)
    u = a
    for m, w, lo, hi in sorted(openings):
        lo, hi = max(lo, z0), min(hi, z1)
        piece(u, m - w / 2, z0, z1); piece(m - w / 2, m + w / 2, z0, lo); piece(m - w / 2, m + w / 2, hi, z1); u = m + w / 2
    piece(u, b, z0, z1)


def frame(P, axis, at, m, w, lo, hi, out, shutters=False):
    """Timber round an opening, on the outer face."""
    def box(mat, u, z, su, sz, d=0.0, depth=.42):
        c, s = [u, at + out * d, z], [su, depth, sz]
        if axis == "y": c, s = [c[1], c[0], c[2]], [s[1], s[0], s[2]]
        P.box(mat, c, s)
    for sx in (-1, 1): box("timber", m + sx * (w / 2 + .06), (lo + hi) / 2, .12, hi - lo)
    box("timber", m, hi + .07, w + .34, .14)
    if lo > .01 and lo != 3.0:
        box("trim", m, lo - .06, w + .3, .12, .05, .5)
        box("timber", m, (lo + hi) / 2, .05, hi - lo, 0, .08); box("timber", m, (lo + hi) / 2, w, .05, 0, .08)
    if shutters:
        for sx in (-1, 1):
            for i in range(3): box("teal_wood", m + sx * (w / 2 + .17 + i * .11), (lo + hi) / 2, .1, hi - lo, .2, .05)


FRONT = [(0, 1.2, 0, 2.4), (-2.4, 1.0, 1.0, 2.2), (2.4, 1.0, 1.0, 2.2)]
UP_FRONT = [(-2.0, .9, 3.9, 5.0), (1.2, .9, 3.9, 5.0)]
BACK = [(-1.5, 1.0, 1.0, 2.2)]
UP_BACK = [(0, 1.0, 3.9, 5.0)]
SIDE = [(-2.5, 1.0, 1.0, 2.2)]


def shell(M, P, S):
    stone = K.Soup()
    for y, out in ((-5, -1), (5, 1)):  # front and back
        for a, b in (((-4, -.6), (.6, 4)) if y < 0 else ((-4, 4),)):
            arena.course_wall(stone, (a, y + out * .14), (b, y + out * .14), .75, .14, 0, .25)
        ground, upper = (FRONT, UP_FRONT) if y < 0 else (BACK, UP_BACK)
        wall(S, "plaster", "x", y - out * .15, -4, 4, 0, 3.0, ground)
        wall(S, "plaster", "x", y - out * .15, -4, 4, 3.0, 5.4, upper)
        for m, w, lo, hi in ground + upper:
            frame(P, "x", y - out * .15, m, w, lo, hi, out, lo > 0)
        for z, h in ((2.95, .2), (5.35, .18)): P.box("timber", (0, y + out * .02, z), (8.1, .1, h))
        for x in (-3.93, -3.0, -.3, 2.3, 3.93): P.box("timber", (x, y + out * .01, 4.18), (.14, .06, 2.3))
        for x in (-3.93, 3.93): P.box("timber", (x, y + out * .01, 1.5), (.14, .06, 3.0))
    for x, out in ((-4, -1), (4, 1)):
        wall(S, "plaster", "y", x - out * .15, -4.7, 4.7, 0, 3.0, SIDE if x < 0 else ())
        wall(S, "plaster", "y", x - out * .15, -4.7, 4.7, 3.0, 5.4)
        if x < 0:
            for m, w, lo, hi in SIDE: frame(P, "y", x - out * .15, m, w, lo, hi, out, True)
        for z, h in ((2.95, .2), (5.35, .18)): P.box("timber", (x + out * .02, 0, z), (.1, 10.1, h))
        for y in (-4.93, -1.6, 1.6, 4.93): P.box("timber", (x + out * .01, y, 2.7), (.06, .14, 5.4))
        P.s("plaster").add([[x - .3 * out, -5, 5.4], [x, -5, 5.4], [x - .3 * out, 5, 5.4], [x, 5, 5.4], [x - .3 * out, 0, 7.4], [x, 0, 7.4]],
                           [[0, 2, 4], [1, 5, 3], [0, 4, 5, 1], [2, 3, 5, 4], [0, 1, 3, 2]])
    stone.build("plinth", M["wall"], .02)
    # Ground floor boards, and the upper floor with its stairwell open.
    for x in np.arange(-3.7 + .2, 3.7, .4): P.box("plank", (x, 0, -.02 + rng.uniform(0, .005)), (.385, 9.4, .06))
    S.col.append(boxv((0, 0, -.1), (8, 10, .2)))
    for c, s in (((-.8, 0, 2.9), (5.8, 9.4, .2)), ((2.9, -2.85, 2.9), (1.6, 3.7, .2)), ((2.9, 3.95, 2.9), (1.6, 1.5, .2)), ((3.65, 1.1, 2.9), (.1, 4.2, .2))):
        S("plank", c, s)
    for y in (-3.6, -1.6, .4, 2.4, 4.0): P.box("timber", (-.8, y, 2.72), (5.8, .18, .18))
    for i in range(15):  # stairs: 20 cm rise, 28 cm step, 1.5 m wide
        P.box("plank", (2.85, -1.0 + i * .28 + .14, (i + 1) * .1), (1.5, .28, (i + 1) * .2))
    for y in (-1.0, .4, 1.8, 3.15): S("timber", (2.05, y, 3.5), (.09, .09, 1.0), False)
    S("timber", (2.05, 1.1, 4.0), (.1, 4.3, .09), False); S.col.append(boxv((2.05, 1.1, 3.5), (.1, 4.3, 1.0)))
    S.col.append(boxv((2.85, -1.05, 3.5), (1.5, .1, 1.0))); P.box("timber", (2.85, -1.05, 4.0), (1.6, .09, .09))
    for i in range(4): P.box("trim", (0, -5.2 - i * .02, .03 - i * .02), (1.7, .5 - i * .08, .05))


def shell_collision(name, S):
    for v in S.col: ucx(name, v, BOXF)
    v = [(x, y, z) for x in (2.1, 3.6) for y, z in ((-1.0, -.1), (-1.0, 0), (3.2, 3.0), (3.2, -.1))]
    ucx(name, v, [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])


def roof(M, P):
    eave, ridge, run = 5.4, 7.4, 5.45
    rise = ridge - eave + .28; slope = math.atan2(rise, run); L = math.hypot(run, rise); rows = int(L / .3)
    for side in (-1, 1):
        P.box("timber", (0, side * run / 2, eave - .3 + rise / 2), (8.6, L, .08), rot(-side * slope, 0, 0))
        for r in range(rows):
            t = r / rows; y = side * run * (1 - t); z = eave - .3 + rise * t + .09
            x = -4.45 + (r % 2) * .17
            while x < 4.45:
                P.box("shingle", (x + .17, y + rng.normal(0, .01), z + rng.normal(0, .007)), (.33, .44, .06), rot(-side * (slope - .09), 0, rng.normal(0, .015)))
                x += .34
        for x in (-4.45, 4.45): P.box("timber", (x, side * run / 2, eave - .3 + rise / 2 + .1), (.14, L, .2), rot(-side * slope, 0, 0))
    for x in np.arange(-4.45, 4.4, .4): P.tube("shingle", (x, 0, ridge + .12), (x + .43, 0, ridge + .12), .15, k=8)


def interior(M, P, S):
    stone = K.Soup()
    # Kitchen: hearth on the left wall.
    for dy in (-.8, .8): arena.course_wall(stone, (-3.45, .6 + dy - .18), (-3.45, .6 + dy + .18), 1.4, .5, 0, .24)
    K.block(stone, (-3.45, .6, 1.52), (.62, 2.1, .24), None, .06); K.block(stone, (-3.55, .6, 2.2), (.4, 1.0, 1.1), None, .03)
    stone.build("hearth", M["wall"], .015)
    S.col.append(boxv((-3.45, .6, .8), (.6, 2.1, 1.6)))
    for i in range(5): P.tube("timber", (-3.55, .25 + i * .17, .08 + .05 * (i % 2)), (-3.2, .35 + i * .14, .1), .05, k=7)
    for i in range(5): P.ball("lit", (-3.4, .35 + i * .13, .2), (.14, .12, .24), 6, .2)
    P.tube("iron", (-3.4, .6, .55), (-3.4, .6, .85), .2, .24); P.tube("iron", (-3.4, .6, .85), (-3.4, .6, 1.4), .008)

    def table(x, y, z, w, d, h):
        S.col.append(boxv((x, y, z + h / 2), (w, d, h)))
        P.box("plank", (x, y, z + h), (w, d, .07))
        for sx in (-1, 1):
            for sy in (-1, 1): P.box("timber", (x + sx * (w / 2 - .08), y + sy * (d / 2 - .08), z + h / 2), (.08, .08, h))
    table(-1.2, 1.2, 0, 1.5, .9, .75)
    for x, y in ((-1.7, .5), (-.7, .5), (-1.2, 1.95)): table(x, y, 0, .36, .36, .45)
    P.ball("bread", (-1.45, 1.2, .86), (.3, .22, .15)); P.tube("clay", (-.85, 1.35, .79), (-.85, 1.35, 1.02), .09, .06)
    for dx, dy in ((-.2, -.2), (.15, .22)): P.tube("clay", (-1.2 + dx, 1.2 + dy, .79), (-1.2 + dx, 1.2 + dy, .83), .1, .14)
    for z in (1.3, 1.8):  # shelves on the back wall
        P.box("plank", (1.6, 4.55, z), (2.0, .3, .05))
        for i in range(6): P.tube("clay" if i % 2 else "cream", (.8 + i * .32, 4.55, z + .03), (.8 + i * .32, 4.55, z + .24), .09, .055 + .02 * (i % 3))
    town.barrel(P, 3.25, 4.2); town.crate(P, -3.3, 4.25, 0, .6, .15); S.col += [boxv((3.25, 4.2, .42), (.7, .7, .84)), boxv((-3.3, 4.25, .3), (.6, .6, .6))]
    P.box("red", (-1.0, -1.4, .022), (2.2, 1.5, .012)); P.box("cream", (-1.0, -1.4, .03), (1.9, 1.2, .012))
    # Attic: Wren's bed, a chest, a stool with a candle.
    S.col.append(boxv((-2.6, 3.4, 3.3), (1.3, 2.2, .6)))
    P.box("timber", (-2.6, 3.4, 3.22), (1.3, 2.2, .22))
    for sx in (-.62, .62):
        for sy, h in ((-1.07, .6), (1.07, 1.0)): P.box("timber", (-2.6 + sx, 3.4 + sy, 3 + h / 2), (.1, .1, h))
    P.box("sheet", (-2.6, 3.4, 3.42), (1.18, 2.08, .2)); P.box("teal", (-2.6, 3.0, 3.54), (1.24, 1.35, .08)); P.ball("sheet", (-2.6, 4.15, 3.6), (.8, .45, .22))
    P.box("plank", (-3.3, 1.5, 3.25), (.55, 1.0, .5)); S.col.append(boxv((-3.3, 1.5, 3.25), (.55, 1.0, .5)))
    for y in (1.2, 1.8): P.box("iron", (-3.3, y, 3.26), (.58, .07, .53))
    table(-1.4, 4.2, 3.0, .45, .45, .5)
    P.tube("cream", (-1.4, 4.2, 3.53), (-1.4, 4.2, 3.68), .03); P.ball("lit", (-1.4, 4.2, 3.73), (.04, .04, .08), 7)
    P.box("red", (-1.0, 1.0, 3.012), (1.8, 2.4, .012))


def paving(M, P):
    from shapely.geometry import Polygon, box
    S = K.Soup(); y = -2.0
    while y < 1.99:
        h = min(.4, 2 - y); x = -2.0
        while x < 1.99:
            w = min(rng.uniform(.34, .62), 2 - x)
            if 2 - x - w < .2: w = 2 - x
            c = np.array([x + w / 2, y + h / 2]); a = np.linspace(0, 2 * math.pi, 9)[:-1] + .39
            ring = c + np.c_[np.cos(a) * w * .56, np.sin(a) * h * .56] * rng.uniform(.93, 1.06, (8, 1))
            arena.slab(S, Polygon(ring).intersection(box(x + .006, y + .006, x + w - .006, y + h - .006)), rng.normal(0, .004), .008, .01)
            x += w
        y += h
    S.build("cobbles", M["cobble"]); P.box("moss", (0, 0, -.14), (4, 4, .1))


PROPS = {
    "Stall": (lambda M, P: town.stall(M, P, 0, 0), [((0, -.3, .5), (2.4, .8, 1.0))]),
    "Barrel": (lambda M, P: town.barrel(P, 0, 0), [((0, 0, .42), (.7, .7, .84))]),
    "Crate": (lambda M, P: town.crate(P, 0, 0), [((0, 0, .3), (.6, .6, .6))]),
    "Lamp": (lambda M, P: town.lamp(P, 0, 0, False), [((0, 0, 1.3), (.2, .2, 2.6))]),
    "Tree": (lambda M, P: town.tree(M, P, 0, 0), [((0, 0, 1.2), (.6, .6, 2.4))]),
    "Goat": (lambda M, P: town.goat(P, 0, 0, 0), [((.1, 0, .5), (1.0, .4, 1.0))]),
    "Laundry": (lambda M, P: town.laundry(P, (-1.5, 0, 0), (1.5, 0, 0)), []),
    "Gate": (lambda M, P: town.gate(M, P, 0, 0), [((-1.75, 0, 2.0), (1.5, 1.5, 4.0)), ((1.75, 0, 2.0), (1.5, 1.5, 4.0)), ((0, .2, 1.7), (2.4, .5, 3.4)),
                                                  ((4.4, 0, 1.0), (4.2, .65, 2.1)), ((-2.8, 0, .8), (.8, .65, 1.6))]),
    "Paving_4m": (paving, [((0, 0, -.1), (4, 4, .2))]),
}


def build(name, out):
    K.reset(); M = mats(); P = town.Parts(); S = Solid(P)
    if name == "House":
        for part, fn in (("House_Shell", shell), ("House_Roof", None), ("House_Interior", interior)):
            K.reset(); M = mats(); P = town.Parts(); S = Solid(P)
            fn(M, P, S) if fn else roof(M, P)
            P.build(M, smooth=("bread", "clay"))
            o = combine(part, out, 2048, part == "House_Shell")
            if part == "House_Shell": shell_collision(o.name, S)
            else:
                for v in S.col: ucx(o.name, v, BOXF)
            export(f"{out}/{o.name}.fbx", [o] + [u for u in bpy.context.scene.objects if u.name.startswith("UCX_")])
        return
    fn, cols = PROPS[name]
    fn(M, P); P.build(M, smooth=("bread", "apple", "green", "goat", "horn", "clay", "dark_eye"))
    o = combine(name, out, 2048 if name == "Gate" else 1024, name in ("Gate", "Paving_4m"))
    for c, s in cols: ucx(o.name, boxv(c, s), BOXF)
    export(f"{out}/{o.name}.fbx", [o] + [u for u in bpy.context.scene.objects if u.name.startswith("UCX_")])


def golem(out):
    """A skeletal mesh with one rigid bone per stone, and one animation per file, facing +X."""
    K.reset(); g = guardian.Golem(); guardian.YAW = math.radians(90); g.pose()
    bpy.context.view_layer.update()
    parts = g.p; rest = {k: o.matrix_world.copy() for k, o in parts.items()}
    objs = list(parts.values()); apply_modifiers(objs)
    # Bake paint on the stones while they are still separate from the glowing parts.
    glow = {k for k in parts if k.startswith(("spike", "core", "eye"))}
    for k, o in parts.items():
        o.data.transform(rest[k]); o.matrix_world = Matrix.Identity(4)
        o.vertex_groups.new(name=k).add(range(len(o.data.vertices)), 1.0, "REPLACE")
        if k in glow:
            kind = "eye" if k.startswith("eye") else "amber"
            o.data.materials[0] = flat_material(kind)
    stones = join([o for k, o in parts.items() if k not in glow], "paint")
    bake(stones, "Guardian", out, 2048, True)
    mesh = join([stones] + [parts[k] for k in glow], "SK_Guardian")
    arm = bpy.data.armatures.new("Armature"); ao = bpy.data.objects.new("Armature", arm); bpy.context.scene.collection.objects.link(ao)
    select([ao]); bpy.ops.object.mode_set(mode="EDIT")
    root = arm.edit_bones.new("root"); root.head, root.tail = (0, 0, 0), (0, 0, .3)
    for k in parts:
        b = arm.edit_bones.new(k); at = rest[k].translation; b.head, b.tail = at, at + Vector((0, 0, .25)); b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = ao; mesh.modifiers.new("skin", "ARMATURE").object = ao
    export(f"{out}/SK_Guardian.fbx", [ao, mesh], bake_anim=False)
    # Posing moves stand-in objects; the bones follow their motion away from the rest pose.
    for k in parts:
        e = bpy.data.objects.new("pose_" + k, None); bpy.context.scene.collection.objects.link(e)
        e.dimensions  # a plain stand-in
        g.p[k] = type("Stand", (), {})()
        g.p[k].obj = e; g.p[k].matrix_world = rest[k]; g.p[k].dimensions = Vector((0, 0, .5))
    poses = guardian.frames()
    ao.animation_data_create()
    bones = {k: arm.bones[k].matrix_local.copy() for k in rest}
    for clip, order, step in (("Idle", [0, 1, 2, 3, 0], 12), ("Walk", [4, 5, 6, 7, 8, 9, 10, 11, 4], 4), ("Slam", [0, 12, 13, 13, 14, 15, 0], 6)):
        act = bpy.data.actions.new("A_Guardian_" + clip); ao.animation_data.action = act
        last = {}
        for i, index in enumerate(order):
            g.pose(**poses[index])
            for k in rest:
                pb = ao.pose.bones[k]; pb.rotation_mode = "QUATERNION"
                m = bones[k].inverted() @ g.p[k].matrix_world @ rest[k].inverted() @ bones[k]
                loc, q, _ = m.decompose()
                if k in last: q.make_compatible(last[k])
                last[k] = q
                pb.location, pb.rotation_quaternion = loc, q
                pb.keyframe_insert("location", frame=1 + i * step); pb.keyframe_insert("rotation_quaternion", frame=1 + i * step)
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 1 + (len(order) - 1) * step
        export(f"{out}/A_Guardian_{clip}.fbx", [ao], bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:]:
        golem(out) if name == "Guardian" else build(name, out)
        print("DONE", name, flush=True)
