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
    return W_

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

_protos = []
def tree_protos():
    """Four round-crowned trees, built once and then placed again and again."""
    _protos.clear()
    for k, leaf in enumerate((("3f6f2c", "a8c24a"), ("356a35", "86b552"), ("4d7a28", "c4c850"), ("2f5f38", "78a85a"))):
        before = set(bpy.data.objects); random.seed(20 + k)
        h0 = W_["H"]; W_["H"] = lambda x, y: .1
        W_["tree"](0, 0, 5.0, leaf, 300); W_["H"] = h0
        parts = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        for o in parts: o.hide_render = True
        _protos.append(parts)

def tree(x, y, z, scale=1.0, k=0, rz=0.0, parent=None):
    g = kit.empty((x, y, z), parent); g.scale = (scale,) * 3; g.rotation_euler.z = rz
    for o in _protos[k % len(_protos)]:
        c = o.copy(); bpy.context.scene.collection.objects.link(c); c.parent = g; c.hide_render = False
    return g

def wedge_keep(a0, a1, R, extra=None):
    def keep(x, y):
        a = math.atan2(y, x) % math.tau
        return (a - a0) % math.tau < (a1 - a0) and math.hypot(x, y) < R and (not extra or extra(x, y))
    return keep
