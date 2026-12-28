"""Town corner pieces for Unreal: FBX in centimetres, PNG textures, box collision (UCX_).

    python unreal.py <out_dir> <asset> [...]
"""
import os, sys, math
import numpy as np, bpy, cv2
from PIL import Image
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
                             apply_scale_options="FBX_SCALE_NONE", add_leaf_bones=False, mesh_smooth_type="FACE", path_mode="RELATIVE", use_tspace=True, **kw)


# ------------------------------------------------------------ shared tiling textures
# slot: (scan, four tones dark to light, metres per repeat, grain follows the longest edge, relief strength)
TILES = {
    "Plaster": ("painted_plaster_wall", ("#c2a883", "#dcc79f", "#ecdab4", "#f8eccc"), 2.4, False, 2.0),
    "Plank": ("rough_wood", ("#54371f", "#7d5835", "#9f764b", "#c59c6c"), 1.2, True, 2.0),
    "Timber": ("rough_wood", ("#33201a", "#4f3424", "#6d4a31", "#916a48"), 1.0, True, 2.2),
    "TealWood": ("rough_wood", ("#173f46", "#266068", "#3b8488", "#66aaa2"), 1.0, True, 1.8),
    "Stone": ("rock_boulder_dry", ("#65636f", "#8d898f", "#b3aba4", "#dbd0bb"), 1.4, False, 2.2),
    "StoneTrim": ("rock_boulder_dry", ("#7a7780", "#a39d9c", "#c7beb0", "#e8decb"), 1.2, False, 1.8),
    "Cobble": ("rock_boulder_dry", ("#6b6570", "#928a8a", "#b2a794", "#d6c8ab"), 1.1, False, 2.4),
    "Shingle": ("seaside_rock", ("#70292a", "#9d4238", "#bf5f44", "#db825a"), 0.9, False, 2.0),
    "ClothRed": ("rough_linen", ("#6a2130", "#8f303a", "#aa4446", "#c4625a"), 0.7, False, 1.6),
    "ClothTeal": ("rough_linen", ("#17555c", "#217176", "#30908f", "#55b0a8"), 0.7, False, 1.6),
    "ClothCream": ("rough_linen", ("#c3ab7c", "#dcc799", "#ecdcb4", "#f8eed2"), 0.7, False, 1.6),
    "ClothSheet": ("rough_linen", ("#c6c2ba", "#dbd7ce", "#eae6dd", "#f8f5ee"), 0.7, False, 1.6),
    "Grass": ("leafy_grass", ("#415c29", "#5d7a33", "#7f9a41", "#a9b856"), 3.0, False, 1.5),
}
PLAIN = {"Iron": "#2c2b33", "Glass": "#35506e", "Clay": "#b06a44", "Straw": "#d9b463", "Goat": "#e9e2d2", "Horn": "#6b5a48",
         "Bread": "#d08a3c", "Apple": "#c43b2e", "Cabbage": "#8cae4a", "Ink": "#1a1410", "Petal": "#fffbe8", "Gold": "#d9a441",
         "Leaf": "#578534", "LeafLight": "#86a63e", "LeafDark": "#355e3b"}
SLOT = {"plaster": "Plaster", "plank": "Plank", "wood": "Plank", "timber": "Timber", "tealwood": "TealWood", "wall": "Stone", "floor": "Stone",
        "ring": "Stone", "trim": "StoneTrim", "cobble": "Cobble", "shingle": "Shingle", "red2": "ClothRed", "cloth": "ClothRed",
        "teal": "ClothTeal", "cream": "ClothCream", "sheet": "ClothSheet", "mossground": "Grass", "iron": "Iron", "glass": "Glass",
        "clay": "Clay", "straw": "Straw", "heart": "Straw", "goat": "Goat", "horn": "Horn", "bread": "Bread", "apple": "Apple", "cab": "Cabbage",
        "eyeink": "Ink", "petal": "Petal", "gold": "Gold", "ivy": "Leaf", "blade": "LeafLight", "dark": "LeafDark"}
GLOWSLOT = {"lit": "M_LampGlow", "crystal": "M_CrystalGlow"}


def hexbgr(h):
    return [int(h[i:i + 2], 16) for i in (5, 3, 1)]


def textures(out):
    for slot, (scan, tones, _, _, relief) in TILES.items():
        g = cv2.cvtColor(cv2.resize(cv2.imread(f"{K.TEX}/{scan}_diff.jpg"), (1024, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        wrap = lambda im, n: cv2.copyMakeBorder(im, n, n, n, n, cv2.BORDER_WRAP)
        g = g.astype(np.float32)
        g = g - cv2.GaussianBlur(wrap(g, 256), (0, 0), 90)[256:-256, 256:-256]  # no large blotches that would show the repeat
        g = np.clip(.5 + g / (g.std() + 1e-3) * .17, 0, 1)
        soft = cv2.cvtColor(wrap((g * 255).astype(np.uint8), 32), cv2.COLOR_GRAY2BGR)
        soft = cv2.medianBlur(cv2.pyrMeanShiftFiltering(soft, 8, 22), 5)[32:-32, 32:-32, 0] / 255.0
        t = soft * .65 + g * .35
        stops = np.array([hexbgr(c) for c in tones], np.float32)
        col = np.dstack([np.interp(t, [.15, .4, .6, .85], stops[:, c]) for c in range(3)]).astype(np.uint8)
        Image.fromarray(col[..., ::-1]).quantize(256, method=Image.Quantize.MEDIANCUT).save(f"{out}/T_{slot}_D.png", optimize=True)
        n = cv2.resize(cv2.imread(f"{K.TEX}/{scan}_nor_gl.jpg"), (1024, 1024), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 127.5 - 1
        n[..., :2] *= relief; n[..., 1] *= -1  # Unreal reads green downwards
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        n = ((n * .5 + .5) * 255 + .5).astype(np.uint8) & 0xFC
        Image.fromarray(n).save(f"{out}/T_{slot}_N.png", optimize=True)
    for slot, c in PLAIN.items():
        Image.new("RGB", (32, 32), c).save(f"{out}/T_{slot}_D.png")


def slot_material(out, name):
    """A material that carries its textures into the FBX, named so that the import script finds them again."""
    if "M_" + name in bpy.data.materials: return bpy.data.materials["M_" + name]
    m = bpy.data.materials.new("M_" + name); m.use_nodes = True
    n = m.node_tree; b = n.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .85
    for suffix in ("D", "N"):
        path = f"{out}/T_{name}_{suffix}.png"
        if not os.path.exists(path): continue
        t = n.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
        if suffix == "D":
            n.links.new(t.outputs[0], b.inputs["Base Color"])
        else:
            t.image.colorspace_settings.name = "Non-Color"
            nm = n.nodes.new("ShaderNodeNormalMap"); n.links.new(t.outputs[0], nm.inputs["Color"]); n.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


def unwrap(o, slot):
    """UVs measured in metres, so every surface is equally sharp whatever its size."""
    me = o.data
    tile, grain = (TILES[slot][2], TILES[slot][3]) if slot in TILES else (1.0, False)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    uv = np.zeros((len(me.loops), 2), np.float32)
    for p in me.polygons:
        ids = list(p.vertices); v = co[ids]; n = np.array(p.normal)
        if grain:
            e = np.roll(v, -1, 0) - v; e = e[np.argmax((e * e).sum(1))]; e = e / (np.linalg.norm(e) + 1e-9)
            f = np.cross(n, e)
        else:
            a = int(np.argmax(np.abs(n)))
            e, f = np.eye(3)[1 if a == 0 else 0], np.eye(3)[1 if a == 2 else 2]
        uv[p.loop_start:p.loop_start + p.loop_total] = np.c_[v @ e, v @ f] / tile
    layer = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.ravel())


def combine(name, out):
    """Everything in the scene becomes one mesh SM_<name>, with one slot for each shared material."""
    objs = meshes(); apply_modifiers(objs)
    for o in objs:
        kind = o.data.materials[0].name.split(".")[0]
        if kind in GLOWSLOT:
            if GLOWSLOT[kind] not in bpy.data.materials:
                m = flat_material(kind); m.name = GLOWSLOT[kind]
            o.data.materials[0] = bpy.data.materials[GLOWSLOT[kind]]
        else:
            slot = SLOT[kind]; unwrap(o, slot); o.data.materials[0] = slot_material(out, slot)
    return join(objs, "SM_" + name)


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


H = 3.5            # ground storey: taller than the town plan's 3 m, to give a following camera room
EAVE = H + 2.5     # attic wall
RIDGE = EAVE + 2.2


def along(P, axis, at):
    """Boxes placed by (position along the wall, height), on a wall running along x or y."""
    def box(mat, u, z, su, sz, d=0.0, depth=.1):
        c, s = [u, at + d, z], [su, depth, sz]
        if axis == "y": c, s = [c[1], c[0], c[2]], [s[1], s[0], s[2]]
        P.box(mat, c, s)
    return box


def frame(P, axis, at, m, w, lo, hi, out, shutters=False, curtain=None):
    """Timber round an opening, outside and in."""
    box = along(P, axis, at)
    for side in (out, -out):  # the outer face, then the room's face
        for sx in (-1, 1): box("timber", m + sx * (w / 2 + .06), (lo + hi) / 2, .12, hi - lo, side * .17, .09)
        box("timber", m, hi + .08, w + .34, .16, side * .18, .12)
        if lo > .01: box("trim" if side == out else "plank", m, lo - .06, w + .34, .12, side * .2, .2)
    if lo > .01:
        box("timber", m, (lo + hi) / 2, .05, hi - lo, 0, .07); box("timber", m, (lo + hi) / 2, w, .05, 0, .07)
    if shutters:
        for sx in (-1, 1):
            for i in range(3): box("teal_wood", m + sx * (w / 2 + .17 + i * .11), (lo + hi) / 2, .1, hi - lo, out * .2, .05)
        box("plank", m, lo - .2, w + .1, .2, out * .32, .22)
        for i in range(14):
            c = [m + rng.uniform(-w / 2, w / 2), at + out * .32, lo - .05 + rng.uniform(0, .08)]
            if axis == "y": c = [c[1], c[0], c[2]]
            P.ball("green" if i % 3 else "apple", c, (.11, .11, .1), 6, .15)
    if curtain:
        for sx in (-1, 1):
            for k in range(4): box(curtain, m + sx * (w / 2 - .02 + k * .06), (lo + hi) / 2 + .02, .065, hi - lo + .1, -out * (.23 + .02 * (k % 2)), .03)
        box("iron", m, hi + .12, w + .7, .03, -out * .25, .03)


FRONT = [(0, 1.2, 0, 2.4), (-2.4, 1.1, 1.0, 2.4), (2.4, 1.1, 1.0, 2.4)]
UP_FRONT = [(-2.0, 1.0, H + .9, H + 2.0), (1.2, 1.0, H + .9, H + 2.0)]
BACK = [(-1.5, 1.1, 1.0, 2.4)]
UP_BACK = [(0, 1.1, H + .9, H + 2.0)]
SIDE = [(-2.5, 1.1, 1.0, 2.4)]


def lantern(P, x, y, z, nx, ny):
    """A lamp on a wall bracket, standing out along (nx, ny)."""
    c = np.array([x + nx * .22, y + ny * .22, z])
    P.box("iron", ((x + c[0]) / 2, (y + c[1]) / 2, z + .2), (.04 + abs(nx) * .22, .04 + abs(ny) * .22, .04))
    P.box("lit", c, (.12, .12, .18))
    for sx in (-1, 1):
        for sy in (-1, 1): P.box("iron", c + [sx * .07, sy * .07, 0], (.018, .018, .22))
    P.tube("iron", c + [0, 0, .1], c + [0, 0, .2], .12, .02, 4); P.box("iron", c - [0, 0, .11], (.17, .17, .025))


def shell(M, P, S):
    stone = K.Soup()
    for y, out in ((-5, -1), (5, 1)):  # front and back
        for a, b in (((-4, -.75), (.75, 4)) if y < 0 else ((-4, 4),)):
            arena.course_wall(stone, (a, y + out * .14), (b, y + out * .14), .85, .16, 0, .24)
        ground, upper = (FRONT, UP_FRONT) if y < 0 else (BACK, UP_BACK)
        wall(S, "plaster", "x", y - out * .15, -4, 4, 0, H, ground)
        wall(S, "plaster", "x", y - out * .15, -4, 4, H, EAVE, upper)
        for m, w, lo, hi in ground + upper:
            frame(P, "x", y - out * .15, m, w, lo, hi, out, lo > 0, "red" if lo > 0 else None)
        for z, h in ((H - .05, .22), (EAVE - .06, .18)): P.box("timber", (0, y + out * .02, z), (8.1, .1, h))
        for x in (-3.93, -.3, 2.3, 3.93): P.box("timber", (x, y + out * .01, (H + EAVE) / 2), (.15, .07, EAVE - H))
        for x in (-3.93, -1.15, 1.15, 3.93): P.box("timber", (x, y + out * .01, H / 2), (.15, .07, H))
        for x0, x1, s in ((-3.9, -2.7, 1), (2.7, 3.9, -1)):
            P.box("timber", ((x0 + x1) / 2, y + out * .02, (H + EAVE) / 2), (.11, .06, math.hypot(x1 - x0, EAVE - H - .3)), rot(0, s * math.atan2(x1 - x0, EAVE - H - .3), 0))
    for x, out in ((-4, -1), (4, 1)):
        wall(S, "plaster", "y", x - out * .15, -4.7, 4.7, 0, H, SIDE if x < 0 else ())
        wall(S, "plaster", "y", x - out * .15, -4.7, 4.7, H, EAVE)
        if x < 0:
            for m, w, lo, hi in SIDE: frame(P, "y", x - out * .15, m, w, lo, hi, out, True, "red")
        for z, h in ((H - .05, .22), (EAVE - .06, .18)): P.box("timber", (x + out * .02, 0, z), (.1, 10.1, h))
        for y in (-4.93, -1.6, 1.6, 4.93): P.box("timber", (x + out * .01, y, EAVE / 2), (.07, .15, EAVE))
        y0 = RIDGE
        P.s("plaster").add([[x - .3 * out, -5, EAVE], [x, -5, EAVE], [x - .3 * out, 5, EAVE], [x, 5, EAVE], [x - .3 * out, 0, y0], [x, 0, y0]],
                           [[0, 2, 4], [1, 5, 3], [0, 4, 5, 1], [2, 3, 5, 4], [0, 1, 3, 2]])
    stone.build("plinth", M["wall"], .02)
    # Stone round the door, the door itself standing open against the inside wall, and a lamp beside it.
    for sx in (-1, 1):
        z = 0
        while z < 2.4:
            h = min(rng.uniform(.3, .42), 2.4 - z); w = .3 if int(z * 10) % 2 else .22
            P.box("trim", (sx * (.6 + w / 2), -5.06, z + h / 2), (w, .14, h - .015)); z += h
    for i in range(-3, 4): P.box("trim", (i * .24, -5.07, 2.53 + .03 * (3 - abs(i))), (.23, .16, .24))
    for i in range(6): P.box("plank", (-.68 - .095 - i * .193, -4.6, 1.19), (.187, .07, 2.34))
    for z in (.35, 1.2, 2.05): P.box("iron", (-1.25, -4.555, z), (1.0, .02, .08))
    P.tube("iron", (-1.7, -4.55, 1.1), (-1.7, -4.48, 1.1), .06, k=10)
    S.col.append(boxv((-1.26, -4.6, 1.2), (1.16, .08, 2.36)))
    lantern(P, 1.05, -5.0, 2.2, 0, -1)
    # Boards, the upper floor with its stairwell, beams and joists seen from below.
    P.box("timber", (0, 0, -.07), (7.5, 9.5, .04))
    for x in np.arange(-3.625, 3.7, .25): P.box("plank", (x, 0, -.02 + rng.uniform(0, .004)), (.246, 9.4, .06))
    S.col.append(boxv((0, 0, -.1), (8, 10, .2)))
    for c, s in (((-.8, 0, H - .1), (5.8, 9.4, .2)), ((2.9, -2.95, H - .1), (1.6, 3.5, .2)), ((2.9, 3.97, H - .1), (1.6, 1.46, .2)), ((3.65, 1.0, H - .1), (.1, 4.5, .2))):
        S("plank", c, s)
    for y in (-3.2, -.8, 1.6, 4.0):
        P.box("timber", (-.8, y, H - .32), (5.8, .2, .24))
        for x in (-3.6, 1.95): P.box("timber", (x, y, H - .62), (.14, .14, .6), rot(0, .75 if x < 0 else -.75, 0))
    for x in np.arange(-3.3, 2.0, .6): P.box("timber", (x, 0, H - .25), (.08, 9.4, .09))
    for y in np.arange(-4.6, 4.7, .3): P.box("plank", (-.8, y, H + .004), (5.8, .285, .012))
    rise = H / 17
    for i in range(17):
        y = -1.2 + i * .26 + .13
        P.box("plank", (2.85, y - .02, (i + 1) * rise - .03), (1.5, .3, .06))
        P.box("timber", (2.85, y + .04, (i + 1) * rise / 2 - .03), (1.46, .2, (i + 1) * rise - .05))
    for y in (-1.2, .3, 1.8, 3.2): P.box("timber", (2.05, y, H + .5), (.1, .1, 1.0))
    for y in np.arange(-1.05, 3.2, .25): P.box("plank", (2.05, y, H + .45), (.04, .06, .9))
    P.box("timber", (2.05, 1.0, H + 1.0), (.12, 4.55, .09)); S.col.append(boxv((2.05, 1.0, H + .5), (.1, 4.5, 1.0)))
    S.col.append(boxv((2.85, -1.25, H + .5), (1.5, .1, 1.0))); P.box("timber", (2.85, -1.25, H + 1.0), (1.6, .09, .1))
    for y in (-1.25,):
        for x in np.arange(2.2, 3.6, .25): P.box("plank", (x, y, H + .45), (.06, .04, .9))
    for i in range(3): P.box("trim", (0, -5.25 - i * .02, .03 - i * .02), (1.9, .55 - i * .1, .05))
    # Inside: a panelled lower wall and posts.
    def panel(axis, at, a, b, into, skip=()):
        box = along(P, axis, at)
        u = a + .1
        while u < b - .05:
            if not any(abs(u - m) < w / 2 + .1 for m, w, lo, hi in skip if lo < 1.0): box("plank", u, .48, .19, .96, into * .025, .03)
            elif not any(abs(u - m) < w / 2 + .1 for m, w, lo, hi in skip if lo < .1): box("plank", u, .44, .19, .88, into * .025, .03)
            u += .2
    for axis, at, a, b, into, skip in (("x", -4.7, -3.7, 3.7, 1, FRONT), ("x", 4.7, -3.7, 3.7, -1, BACK), ("y", -3.7, -4.7, 4.7, 1, SIDE), ("y", 3.7, -4.7, -1.3, -1, ())):
        panel(axis, at, a, b, into, skip)
    for x in (-3.66, 3.66):
        for y in (-4.66, -1.6, 4.66): P.box("timber", (x, y, H / 2), (.14, .14, H))


def shell_collision(name, S):
    for v in S.col: ucx(name, v, BOXF)
    v = [(x, y, z) for x in (2.1, 3.6) for y, z in ((-1.2, -.1), (-1.2, 0), (3.22, H), (3.22, -.1))]
    ucx(name, v, [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])


def roof(M, P):
    eave, ridge, run = EAVE, RIDGE, 5.45
    rise = ridge - eave + .28; slope = math.atan2(rise, run); L = math.hypot(run, rise); rows = int(L / .3)
    for side in (-1, 1):
        tilt = rot(-side * slope, 0, 0)
        for i in range(int(8.6 / .25)):  # boards seen from the attic
            P.box("plank", (-4.18 + i * .25, side * run / 2, eave - .3 + rise / 2), (.254, L, .05), tilt)
        for x in np.arange(-3.5, 3.6, 1.4): P.box("timber", (x, side * run / 2, eave - .3 + rise / 2 - .11), (.14, L - .2, .16), tilt)
        for r in range(rows):
            t = r / rows; y = side * run * (1 - t); z = eave - .3 + rise * t + .09
            x = -4.45 + (r % 2) * .17
            while x < 4.45:
                P.box("shingle", (x + .17, y + rng.normal(0, .01), z + rng.normal(0, .007)), (.33, .44, .06), rot(-side * (slope - .09), 0, rng.normal(0, .015)))
                x += .34
        for x in (-4.45, 4.45): P.box("timber", (x, side * run / 2, eave - .3 + rise / 2 + .1), (.14, L, .2), tilt)
    P.box("timber", (0, 0, ridge - .24), (8.0, .2, .22))
    for x in (-2.1, 2.1):  # tie beams and king posts
        P.box("timber", (x, 0, eave + .72), (.16, 6.4, .18)); P.box("timber", (x, 0, (eave + .72 + ridge - .3) / 2), (.16, .16, ridge - eave - 1.0))
    for x in np.arange(-4.45, 4.4, .4): P.tube("shingle", (x, 0, ridge + .12), (x + .43, 0, ridge + .12), .15, k=8)


def interior(M, P, S):
    def solid(c, s): S.col.append(boxv(c, s))

    def table(x, y, z, w, d, h, collide=True):
        if collide: solid((x, y, z + h / 2), (w, d, h))
        for i in range(int(w / .15) or 1):
            n = int(w / .15) or 1
            P.box("plank", (x - w / 2 + (i + .5) * w / n, y, z + h), (w / n - .006, d, .06))
        for sx in (-1, 1):
            for sy in (-1, 1): P.box("timber", (x + sx * (w / 2 - .07), y + sy * (d / 2 - .07), z + h / 2), (.07, .07, h))
        P.box("timber", (x, y, z + h - .08), (w - .14, d - .14, .07))

    def pot(x, y, z, r, h, mat="clay"):
        P.tube(mat, (x, y, z), (x, y, z + h * .7), r * .75, r, 12); P.tube(mat, (x, y, z + h * .7), (x, y, z + h), r, r * .6, 12)
        P.tube("timber", (x, y, z + h), (x, y, z + h + .02), r * .65, k=12)

    def shelf(x, y, z, w):
        P.box("plank", (x, y, z), (w, .3, .045))
        for sx in (-1, 1): P.box("timber", (x + sx * (w / 2 - .1), y + .05, z - .12), (.05, .2, .2))
        for i in range(int(w / .28)):
            px = x - w / 2 + .18 + i * .28
            if i % 3 == 2: P.box("red" if i % 2 else "teal", (px, y, z + .13), (.07, .2, .22)); P.box("cream", (px + .08, y, z + .12), (.06, .2, .2))
            else: pot(px, y, z + .023, .065 + .02 * (i % 2), .15 + .05 * (i % 3), "clay" if i % 2 else "cream")

    # Kitchen: hearth and chimney breast on the left wall.
    stone = K.Soup()
    for dy in (-.85, .85): arena.course_wall(stone, (-3.45, .6 + dy - .2), (-3.45, .6 + dy + .2), 1.45, .5, 0, .22)
    for i in range(5): K.block(stone, (-3.34, -.36 + i * .48, 1.57), (.72, .47, .22), None, .06)
    z = 1.7
    while z < H - .1:
        for i in range(3): K.block(stone, (-3.52, .14 + i * .46, z + .15), (.36, .45, .29), None, .05)
        z += .3
    for i in range(4): arena.slab(stone, __import__("shapely.geometry", fromlist=["box"]).box(-3.2, -.3 + i * .46, -2.65, .13 + i * .46), .03, .006, .004)
    stone.build("hearth", M["wall"], .015)
    solid((-3.45, .6, .85), (.65, 2.2, 1.7))
    for i in range(5): P.tube("timber", (-3.55, .25 + i * .17, .08 + .05 * (i % 2)), (-3.18, .35 + i * .14, .1), .05, k=8)
    for i in range(7): P.ball("lit", (-3.38, .3 + i * .1, .2 + .05 * (i % 2)), (.1, .09, .24), 6, .25)
    P.tube("iron", (-3.38, .6, .55), (-3.38, .6, .88), .2, .25, 14); P.tube("iron", (-3.38, .6, .88), (-3.38, .6, 1.5), .008)
    for y, r, h in ((-.1, .08, .2), (.25, .06, .28), (1.15, .1, .18), (1.45, .06, .14)): pot(-3.3, y, 1.68, r, h)
    for i, y in enumerate((-.75, 2.0)):
        P.tube("iron", (-3.66, y, 2.2), (-3.56, y, 2.2), .015); P.tube("iron", (-3.55, y, 1.8), (-3.52, y, 1.8), .18, k=16); P.box("iron", (-3.54, y, 2.05), (.02, .04, .34))
    # Table and seats, left of the way in.
    table(-1.5, 1.6, 0, 1.6, .95, .76)
    for x, y in ((-2.0, .85), (-1.0, .85), (-2.0, 2.35), (-1.0, 2.35)): table(x, y, 0, .38, .38, .46)
    P.ball("bread", (-1.8, 1.6, .87), (.32, .23, .15)); P.ball("bread", (-1.55, 1.8, .85), (.2, .2, .12)); pot(-1.1, 1.75, .79, .09, .24)
    for x, y in ((-1.9, 1.3), (-1.15, 1.35), (-1.9, 1.95)):
        P.tube("clay", (x, y, .79), (x, y, .82), .09, .13, 14); P.tube("cream", (x + .2, y, .79), (x + .2, y, .89), .035, .045, 10)
    # Back wall: shelves and a dresser.
    for z in (1.55, 2.05): shelf(1.0, 4.5, z, 2.2)
    solid((1.0, 4.4, .5), (2.0, .55, 1.0))
    P.box("plank", (1.0, 4.42, .48), (2.0, .52, .9)); P.box("timber", (1.0, 4.4, .96), (2.12, .62, .07)); P.box("timber", (1.0, 4.42, .05), (2.06, .56, .1))
    for i in range(3):
        x = .36 + i * .64
        P.box("timber", (x, 4.15, .47), (.56, .025, .72)); P.box("plank", (x, 4.135, .47), (.46, .02, .62)); P.ball("iron", (x + .17, 4.11, .5), (.05, .05, .05), 7)
    for x, r, h in ((.3, .12, .3), (.75, .08, .18), (1.7, .1, .26)): pot(x, 4.4, 1.0, r, h)
    for i in range(9):  # herbs and onions drying under a beam
        x = -2.9 + i * .34
        P.tube("straw", (x, 1.6, H - .45), (x, 1.6, H - .75 - .08 * (i % 3)), .007, k=5)
        for k in range(5): P.ball("green" if i % 3 else "straw" if i % 2 else "apple", (x + rng.normal(0, .025), 1.6 + rng.normal(0, .025), H - .8 - .08 * (i % 3) - k * .05), (.09, .09, .1), 6, .3)
    town.barrel(P, 3.25, 4.25); town.barrel(P, 2.55, 4.35, .75); town.crate(P, -3.3, 4.3, 0, .6, .15); town.crate(P, -3.32, 4.3, .6, .42, -.3)
    solid((3.25, 4.25, .42), (.7, .7, .84)); solid((2.55, 4.35, .31), (.55, .55, .62)); solid((-3.3, 4.3, .5), (.6, .6, 1.0))
    for x, y in ((-3.3, -3.9), (-3.25, -3.2), (3.3, -4.2)):  # sacks and baskets
        P.ball("cream", (x, y, .3), (.52, .48, .66), 10, .05); P.ball("cream", (x, y, .66), (.22, .22, .16), 8, .2); P.tube("straw", (x, y, .58), (x, y, .62), .09)
        solid((x, y, .3), (.5, .5, .6))
    table(3.35, -3.1, 0, .5, 1.3, .8); P.tube("straw", (3.35, -3.4, .83), (3.35, -3.4, 1.0), .16, .22, 14)
    for i in range(9): P.ball("apple" if i % 3 else "green", (3.35 + rng.uniform(-.1, .1), -3.4 + rng.uniform(-.1, .1), 1.02 + .03 * (i % 2)), (.11, .11, .1), 8)
    for y in (-4.55,):
        for i in range(4):
            x = 1.2 + i * .28
            P.tube("iron", (x, y - .12, 1.75), (x, y, 1.75), .012)
        P.box("teal", (1.35, -4.6, 1.35), (.36, .08, .8)); P.box("red", (1.9, -4.6, 1.45), (.32, .08, .6))
    P.box("red", (-.2, -1.6, .022), (2.4, 1.9, .012)); P.box("cream", (-.2, -1.6, .03), (2.05, 1.55, .012)); P.box("teal", (-.2, -1.6, .037), (1.1, .8, .01))
    lantern(P, -3.7, -1.3, 2.2, 1, 0); lantern(P, -.2, 4.7, 2.3, 0, -1); lantern(P, 3.7, -2.0, 2.2, -1, 0)
    # Attic: Wren's bed, desk, toys and drawings.
    solid((-2.6, 3.4, H + .3), (1.3, 2.2, .6))
    P.box("timber", (-2.6, 3.4, H + .22), (1.3, 2.2, .22))
    for sx in (-.62, .62):
        for sy, h in ((-1.07, .6), (1.07, 1.05)): P.box("timber", (-2.6 + sx, 3.4 + sy, H + h / 2), (.1, .1, h)); P.ball("timber", (-2.6 + sx, 3.4 + sy, H + h + .05), (.14, .14, .14), 8)
    for i in range(5): P.box("plank", (-3.04 + i * .22, 4.47, H + .68), (.2, .05, .55))
    P.box("sheet", (-2.6, 3.4, H + .42), (1.18, 2.08, .2)); P.box("teal", (-2.6, 3.0, H + .54), (1.24, 1.35, .09)); P.box("red", (-2.6, 2.6, H + .595), (1.25, .3, .02))
    P.ball("sheet", (-2.6, 4.15, H + .6), (.82, .46, .24), 12)
    solid((-3.3, 1.5, H + .25), (.55, 1.0, .5)); P.box("plank", (-3.3, 1.5, H + .25), (.55, 1.0, .5))
    for y in (1.2, 1.8): P.box("iron", (-3.3, y, H + .26), (.58, .07, .53))
    table(-1.4, 4.35, H, .45, .45, .52)
    P.tube("cream", (-1.4, 4.35, H + .55), (-1.4, 4.35, H + .72), .03); P.ball("lit", (-1.4, 4.35, H + .77), (.035, .035, .08), 7)
    table(-3.35, -2.4, H, .6, 1.3, .72); table(-2.75, -2.4, H, .36, .36, .42)
    for i, (dx, dy, a) in enumerate(((0, .2, .2), (.05, -.2, -.3), (-.1, .45, .1))): P.box("cream", (-3.35 + dx, -2.4 + dy, H + .76 + i * .002), (.22, .3, .006), rot(0, 0, a))
    pot(-3.4, -2.95, H + .75, .07, .18); P.tube("straw", (-3.4, -2.95, H + .9), (-3.36, -2.9, H + 1.2), .008, k=5); P.ball("petal", (-3.36, -2.9, H + 1.22), (.09, .09, .05), 8)
    for y, z, c, a in ((-3.0, 1.5, "cream", .05), (-2.55, 1.62, "cream", -.08), (-2.1, 1.45, "sheet", .1)):
        P.box(c, (-3.69, y, H + z), (.01, .34, .42), rot(a, 0, 0))
        P.box("teal" if y < -2.8 else "red", (-3.683, y, H + z), (.008, .14, .2), rot(a, 0, 0))
    for i, (x, y, k) in enumerate(((-1.6, 1.9, 1.0), (-1.25, 2.2, .7))):  # a toy guardian and a friend
        P.box("trim", (x, y, H + .14 * k), (.18 * k, .14 * k, .18 * k)); P.box("trim", (x, y, H + .29 * k), (.11 * k, .11 * k, .1 * k))
        for sx in (-1, 1): P.box("trim", (x + sx * .13 * k, y, H + .09 * k), (.06 * k, .08 * k, .18 * k))
    for i in range(5): P.box("red" if i % 2 else "teal_wood", (-.6 + .12 * i, 2.5 + rng.uniform(-.2, .2), H + .05), (.09, .09, .09), rot(0, 0, i))
    for c, s, m in (((-1.3, 1.6, H + .012), (2.4, 2.8, .012), "red"), ((-1.3, 1.6, H + .02), (2.0, 2.4, .01), "cream")): P.box(m, c, s)
    town.crate(P, 3.3, 3.9, H, .55, .2); town.barrel(P, 3.25, -4.2); solid((3.3, 3.9, H + .28), (.55, .55, .55)); solid((3.25, -4.2, .42), (.7, .7, .84))
    for i in range(3): P.ball("cream", (-3.3, -4.1 + i * .45, H + .22), (.45, .4, .48), 9, .08)
    solid((-3.3, -3.65, H + .25), (.5, 1.4, .5))
    lantern(P, -3.7, .2, H + 1.8, 1, 0); lantern(P, 3.7, -2.5, H + 1.8, -1, 0)


# ------------------------------------------------------------ what closes the end of a street
def far_house(M, P, w, d, h, seed):
    r = np.random.default_rng(seed)
    P.box("wall", (0, 0, .5), (w + .1, d + .1, 1.0)); P.box("plaster", (0, 0, h / 2), (w, d, h))
    top = h + d * .42
    slope = math.atan2(top - h + .2, d / 2 + .4); L = math.hypot(top - h + .2, d / 2 + .4)
    for s in (-1, 1):
        for i in range(int(L / .5)):
            t = (i + .5) / int(L / .5)
            P.box("shingle", (0, s * (d / 2 + .4) * (1 - t), h - .2 + (top - h + .2) * t + .05), (w + .7, .6, .09), rot(-s * (slope - .1), 0, 0))
    for x in (-w / 2, w / 2 - .2):
        P.s("plaster").add([[x, -d / 2, h], [x + .2, -d / 2, h], [x, d / 2, h], [x + .2, d / 2, h], [x, 0, top], [x + .2, 0, top]],
                           [[0, 2, 4], [1, 5, 3], [0, 4, 5, 1], [2, 3, 5, 4], [0, 1, 3, 2]])
    for y, out in ((-d / 2, -1), (d / 2, 1)):
        for z in (h * .5, h - .08): P.box("timber", (0, y + out * .03, z), (w + .06, .08, .16))
        for x in np.linspace(-w / 2 + .07, w / 2 - .07, 5): P.box("timber", (x, y + out * .02, h * .75), (.13, .07, h * .5))
        for x in (-w / 4, w / 4):
            for z in (h * .28, h * .73):
                P.box("timber", (x, y + out * .05, z), (.75, .08, .95)); P.box("lit" if r.random() < .15 else "glass", (x, y + out * .1, z), (.55, .05, .75))
                P.box("timber", (x, y + out * .13, z), (.06, .03, .75))
    P.box("wall", (w / 4, 0, top + .1), (.5, .5, 1.4)); P.box("trim", (w / 4, 0, top + .85), (.66, .66, .14))


def hills(M, P):
    """A ring of wooded hills 70 to 130 m out, so that no street ends in nothing."""
    na, nr = 96, 8
    a = np.linspace(0, 2 * math.pi, na, endpoint=False)
    v = []
    for j in range(nr):
        t = j / (nr - 1)
        for i, ang in enumerate(a):
            rad = 60 + 80 * t
            lift = math.sin(math.pi * min(1, t * 1.15)) ** 1.5 * (9 + 16 * float(K.noise(math.cos(ang) * 40, math.sin(ang) * 40, 14, 3, 5)))
            v.append((rad * math.cos(ang), rad * math.sin(ang), lift - .5))
    disc = [(60 * math.cos(t), 60 * math.sin(t), -.3) for t in a] + [(0, 0, -.3)]  # ground under the far houses
    P.s("moss").add(disc, [[i, (i + 1) % na, na] for i in range(na)])
    P.s("moss").add(v, [[j * na + i, (j + 1) * na + i, (j + 1) * na + (i + 1) % na, j * na + (i + 1) % na] for j in range(nr - 1) for i in range(na)])
    for k in range(900):
        i = rng.integers(na); j = rng.integers(1, nr - 2)
        c = np.array(v[j * na + i]) + rng.uniform(-2, 2, 3) * [1, 1, 0]
        s = rng.uniform(1.6, 3.4)
        P.ball("dark" if k % 3 else "ivy", c + [0, 0, s * .45], (s, s, s * 1.25), 6, .18)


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
    "Backdrop_House_A": (lambda M, P: far_house(M, P, 6.0, 5.0, 5.6, 1), [((0, 0, 2.8), (6, 5, 5.6))]),
    "Backdrop_House_B": (lambda M, P: far_house(M, P, 4.6, 4.4, 7.2, 2), [((0, 0, 3.6), (4.6, 4.4, 7.2))]),
    "Backdrop_Hills": (hills, []),
}


def build(name, out):
    if name == "House":
        for part, fn in (("House_Shell", shell), ("House_Roof", None), ("House_Interior", interior)):
            K.reset(); M = mats(); P = town.Parts(); S = Solid(P)
            fn(M, P, S) if fn else roof(M, P)
            P.build(M, smooth=("bread", "clay", "cream", "apple", "green"))
            o = combine(part, out)
            if part == "House_Shell": shell_collision(o.name, S)
            else:
                for v in S.col: ucx(o.name, v, BOXF)
            export(f"{out}/{o.name}.fbx", [o] + [u for u in bpy.context.scene.objects if u.name.startswith("UCX_")])
        return
    K.reset(); M = mats(); P = town.Parts()
    fn, cols = PROPS[name]
    fn(M, P); P.build(M, smooth=("bread", "apple", "green", "goat", "horn", "clay", "dark_eye", "moss"))
    o = combine(name, out)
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
        textures(out) if name == "Textures" else golem(out) if name == "Guardian" else build(name, out)
        print("DONE", name, flush=True)
