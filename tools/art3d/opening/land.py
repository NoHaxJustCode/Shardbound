"""The soft open-world look for the cinematics. A frame is two renders: plain colour (with depth and a few masks) and,
at half size, the sun on white surfaces so that everything throws shadows. finish.py paints them into the picture."""
import os, sys, math, random, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise
import kit
from kit import HERE, W, H as HEIGHT, lin

SUNDIR = Vector((-.55, -.5, .62)).normalized()

def hexc(h): return np.float32([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def linear(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

_mats = {}
def aov_mat(mid, who=0, tex=None, col=None, alpha=False, attr=False, glow=False):
    """The material wild.py asks for: vertex colour or one flat colour. mid 8 glows."""
    flag = 1 if mid == 8 else 0
    key = (flag, tex, None if col is None else tuple(float(v) for v in col), attr)
    if key in _mats and _mats[key].name in bpy.data.materials: return _mats[key]
    m = bpy.data.materials.new("w"); m.use_nodes = True; n = m.node_tree; n.nodes.clear()
    o = n.nodes.new("ShaderNodeOutputMaterial"); e = n.nodes.new("ShaderNodeEmission")
    if col is not None: e.inputs[0].default_value = (*linear(np.float32(col)), 1)
    if attr:
        a = n.nodes.new("ShaderNodeAttribute"); a.attribute_name = "c"; n.links.new(a.outputs["Color"], e.inputs[0])
    n.links.new(e.outputs[0], o.inputs[0])
    a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "flag"; a.inputs["Value"].default_value = flag
    _mats[key] = m
    return m

def make(name, verts, faces, m, colours=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    return o

W_ = {}      # wild.py's own namespace, made fresh for every scene (it draws into the current Blender scene)
def reset():
    kit.reset(); kit.PAINT[0] = True; _mats.clear(); random.seed(5)
    W_.clear(); W_.update(bpy=bpy, bmesh=bmesh, math=math, random=random, np=np, mnoise=mnoise, Vector=Vector, Matrix=Matrix,
                          sc=bpy.context.scene, aov_mat=aov_mat, make=make, hexc=hexc, lin=linear)
    exec(compile(open(HERE + "/wild.py").read(), "wild.py", "exec"), W_)
    W_["H"] = lambda x, y: 0.0
    W_["smooth01"] = W_.get("smooth01")
    return W_

def plants(*names):
    """Builds the reusable plants and rocks from dense.py (the open-land sample), once per scene."""
    src = open(HERE + "/dense.py").read(); src = src[src.index("RND = "):src.index("def w_dense")]
    exec(compile(src, "dense.py", "exec"), W_)
    h0 = W_["H"]; W_["H"] = lambda x, y: 0.0
    L = W_; random.seed(3)
    for i, (base, tip) in enumerate((("5c8733", "bcd25e"), ("547d30", "a4c24c"), ("6d8c34", "dfd468"))):
        L["proto"](f"grass{i}", lambda: L["tuft"](170, .42, .2, base, tip, .008))
        L["proto"](f"tuft{i}", lambda: L["tuft"](34, .7, .5, base, tip, .05))
    for i, col in enumerate(("fff6e0", "ffd23a", "86a8ff", "f58fbc", "e8564a")): L["proto"](f"flower{i}", L["flower_patch"](col))
    for i, (leaf, h) in enumerate(((("356a2a", "a6c648"), 5.2), (("4a7c2c", "c3cc4e"), 4.4), (("2e5e33", "7cab46"), 6.2), (("a8622a", "e9b23e"), 4.6), (("b46a86", "f6bccb"), 4.0))):
        L["proto"](f"tree{i}", L["broad_tree"](leaf, h))
    L["proto"]("pine0", L["pine_tree"]("24492f", "6f9a4a")); L["proto"]("pine1", L["pine_tree"]("2b5644", "7faa62"))
    L["proto"]("bush0", lambda: L["leaves"]([(0, 0, .28, .42), (.34, .16, .2, .3), (-.3, -.12, .18, .32)], "356a2a", "a6c648", 900, .055, "bs"))
    L["proto"]("bush1", lambda: L["leaves"]([(0, 0, .24, .36), (-.28, .2, .18, .26)], "4a7c2c", "cfc04a", 900, .05, "bs"))
    for i, (col, sq) in enumerate((("9a988c", .7), ("a89d86", .52), ("8b8d93", .95))): L["proto"](f"rock{i}", L["rock_p"](col, 20 + i, sq))
    for i in range(3): L["proto"](f"crag{i}", L["crag"](i * 3 + 1))
    L["proto"]("bird", L["bird"])
    W_["H"] = h0

def put(name, x, y, z, rz=0.0, scale=1.0, sz=1.0, parent=None):
    data, shadow = W_["PROTO"][name]
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler.z = rz; o.scale = (scale, scale, scale * sz); o.visible_shadow = shadow
    if parent: o.parent = parent
    return o

def meadow(n_grass, n_flower, area, H, keep=None, parent=None, grass="grass", seed=1, size=(.8, 1.25)):
    """Grass tufts and flower patches scattered by instance over area() -> (x, y)."""
    r = random.Random(seed)
    for _ in range(n_grass):
        x, y = area(r)
        if not keep or keep(x, y): put(f"{grass}{r.randrange(3)}", x, y, H(x, y), r.uniform(0, 6.3), r.uniform(*size), parent=parent)
    for _ in range(n_flower):
        x, y = area(r)
        if not keep or keep(x, y): put(f"flower{int(mnoise.noise((x * .3, y * .3, 3)) * 5 + 2.5) % 5}", x, y, H(x, y), r.uniform(0, 6.3), r.uniform(.8, 1.3), parent=parent)

def disc(cx, cy, radius, p=.62):
    def f(r):
        d = radius * r.random() ** p; a = r.random() * math.tau
        return cx + d * math.cos(a), cy + d * math.sin(a)
    return f

def forest(n, area, H, keep=None, parent=None, scale=(.6, 1.15), seed=2, bushes=.12):
    """Woods in groups: broad trees in several greens with a few autumn and blossom ones, stands of pine, bushes."""
    r = random.Random(seed)
    for _ in range(n):
        x, y = area(r)
        if keep and not keep(x, y): continue
        if mnoise.noise((x * .05, y * .05, 21)) + .35 * mnoise.noise((x * .17, y * .17, 8)) > .08:
            kind = f"pine{r.randrange(2)}" if mnoise.noise((x * .028, y * .028, 40)) > .08 else f"tree{3 if r.random() < .06 else r.randrange(3)}"
            if r.random() < .014: kind = "tree4"
            put(kind, x, y, H(x, y) - .15, r.uniform(0, 6.3), r.uniform(*scale), parent=parent)
        elif r.random() < bushes: put(f"bush{r.randrange(2)}", x, y, H(x, y), r.uniform(0, 6.3), r.uniform(.8, 2.0), parent=parent)

def crags(spots, H, seed=6):
    """Tall layered rocks with pines on their heads: (x, y, width, height factor)."""
    r = random.Random(seed)
    for x, y, s, sz in spots:
        z = H(x, y) - 1.5; put(f"crag{r.randrange(3)}", x, y, z, r.uniform(0, 6), s, sz)
        for _ in range(9):
            put(f"pine{r.randrange(2)}", x + r.uniform(-s, s) * .5, y + r.uniform(-s, s) * .5, z + 2.6 * s * sz - .2, r.uniform(0, 6), r.uniform(.3, .6))

def peaks(a0=0, a1=180, near=195):
    W_["mountains"](near, 19, "6d8fae", False, 1.3, a0, a1); W_["mountains"](near + 55, 40, "839fc4", True, 4.7, a0, a1); W_["mountains"](near + 135, 68, "9db4d6", True, 9.1, a0, a1)

def group(name, parent=None, at=(0, 0, 0)):
    g = kit.empty(at, parent); g.name = name
    return g

def keep_new(before, parent):
    """Puts everything made since `before` under one parent, so a piece of land can move with what grows on it."""
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not parent and o.type != "CAMERA": o.parent = parent

def _passes():
    sc = bpy.context.scene; vl = sc.view_layers[0]; vl.use_pass_z = True
    for name in ("flag", "who", "face"):
        if name not in [a.name for a in vl.aovs]:
            a = vl.aovs.add(); a.name, a.type = name, "VALUE"
    if "sun" not in bpy.data.objects:
        s = bpy.data.lights.new("sun", "SUN"); s.energy = math.pi; s.angle = math.radians(1.5); o = bpy.data.objects.new("sun", s); sc.collection.objects.link(o)
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0
    white = bpy.data.materials.get("white")
    if not white:
        white = bpy.data.materials.new("white"); white.use_nodes = True; n = white.node_tree; n.nodes.clear()
        o = n.nodes.new("ShaderNodeOutputMaterial"); d = n.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); n.links.new(d.outputs[0], o.inputs[0])
    return sc, vl, white

def render(prefix, sun=SUNDIR, scale=1.0, samples=12):
    """Writes <prefix>_c.exr (colour, depth, flag) and <prefix>_l.exr (sunlight)."""
    sc, vl, white = _passes()
    bpy.data.objects["sun"].rotation_euler = Vector(sun).normalized().to_track_quat("Z", "Y").to_euler()
    sc.render.engine = "CYCLES"; c = sc.cycles; c.use_denoising = False; c.use_adaptive_sampling = False; c.transparent_max_bounces = 32
    sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.use_persistent_data = True
    im = sc.render.image_settings; im.media_type = "MULTI_LAYER_IMAGE"; im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "16"
    for suffix, w, h, n, filt, over in (("c", W, HEIGHT, samples, 1.25, None), ("l", W // 2, HEIGHT // 2, 8, 1.5, white)):
        vl.material_override = over; sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
        c.samples = n; c.filter_width = filt; c.max_bounces = 0
        sc.render.filepath = f"{prefix}_{suffix}.exr"; bpy.ops.render.render(write_still=True)
    vl.material_override = None

# ---------------- pieces of land
def smooth01(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def terrain(R, H, a0=0.0, a1=math.tau, path=None, under=None, fine=1.0):
    """A sheet of ground between two bearings, coloured like the meadow, with an optional dirt path and a rock underside."""
    rings = [0]
    step = .45 / fine
    while rings[-1] < R: rings.append(min(R, rings[-1] + step)); step *= 1.05
    seg = max(8, int(300 * fine * (a1 - a0) / math.tau))
    V, C, F = [], [], []
    g0, g1, dirt = hexc("5f9433"), hexc("a9bd45"), hexc("cfae77")
    for r in rings:
        for j in range(seg + 1):
            a = a0 + (a1 - a0) * j / seg; x, y = r * math.cos(a), r * math.sin(a)
            t = smooth01(mnoise.noise((x * .16, y * .16, 7)) + .5); c = g0 * (1 - t) + g1 * t
            if path and path(x, y): c = dirt * (1 + .12 * mnoise.noise((x * .8, y * .8, 2)))
            V.append((x, y, H(x, y))); C.append(c)
    n = seg + 1
    for i in range(len(rings) - 1):
        for j in range(seg):
            k = i * n + j; F.append((k, k + n, k + n + 1, k + 1))
    W_["vcol"]("land", V, F, C, 10)
    if under:            # cliffs: down the outer rim and down both cut sides
        edge = [(rings[-1] * math.cos(a0 + (a1 - a0) * j / seg), rings[-1] * math.sin(a0 + (a1 - a0) * j / seg)) for j in range(seg + 1)]
        side = lambda a, rs: [(r * math.cos(a), r * math.sin(a)) for r in rs]
        loop = side(a0, rings[1::2]) + edge[::2] + side(a1, rings[::-1][1::2])
        V, C, F = [], [], []
        cm = ((a0 + a1) / 2); mid = Vector((math.cos(cm) * R * .5, math.sin(cm) * R * .5, 0))
        layers = ((0, 1.0, "b9a37c"), (-.7, 1.0, "c9b48a"), (-1.4, .93, "8a7868"), (-under * .26, .94, "a8917a"), (-under * .34, .8, "776c70"), (-under * .55, .74, "968278"), (-under * .66, .55, "6f6670"), (-under, .15, "544f66"))
        for z, shrink, col in layers:
            for k, (x, y) in enumerate(loop):
                p = mid + (Vector((x, y, 0)) - mid) * shrink * (1 + (.16 * mnoise.noise((x * .25, y * .25, z * .5)) + .07 * mnoise.noise((x * 1.1, y * 1.1, z)) if z else 0))
                V.append((p.x, p.y, H(x, y) + z + (1.6 * mnoise.noise((x * .3, y * .3, z)) if z < -1 else 0)))
                C.append(hexc(col) * (1 + .22 * mnoise.noise((x * .55, y * .55, z * .9))))
        m = len(loop)
        for i in range(len(layers) - 1):
            for k in range(m):
                p, q = i * m + k, i * m + (k + 1) % m; F.append((p, q, q + m, p + m))
        W_["vcol"]("cliffs", V, F, C, 9)

def tree(x, y, z, scale=1.0, k=0, rz=0.0, parent=None):
    return put(("tree0", "tree1", "tree2", "pine0")[k % 4], x, y, z, rz, scale, parent=parent)

def wedge_keep(a0, a1, R, extra=None):
    def keep(x, y):
        a = math.atan2(y, x) % math.tau
        return (a - a0) % math.tau < (a1 - a0) and math.hypot(x, y) < R and (not extra or extra(x, y))
    return keep
