"""Shared pieces for the opening shots: the drawn look (flat colour, one hard shadow, ink outline), simple shapes, rendering."""
import os, sys, math
import bpy, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(HERE + "/../../..")
TOWN = ROOT + "/art-source/environment/town"
from quality import W, H, FPS, SAMPLES
INK = "#15131a"
SUN = Vector((-.55, -.62, .56)).normalized()

def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return [f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _cache.clear()

_cache = {}
def mat(colour="#ffffff", tex=None, flat=False, shade="#77719c", name=None):
    """Flat colour (or a town texture), one hard shade edge unless flat (lights, sky)."""
    key = name or (colour, tex, flat, shade)
    if key in _cache: return _cache[key]
    m = bpy.data.materials.new("m"); m.use_nodes = True; t = m.node_tree; N, K = t.nodes, t.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission")
    if tex:
        i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(tex, check_existing=True); base = i.outputs[0]
    else:
        v = N.new("ShaderNodeRGB"); v.outputs[0].default_value = (*lin(colour), 1); base = v.outputs[0]
    if not flat:
        g = N.new("ShaderNodeNewGeometry"); d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
        K.new(g.outputs["Normal"], d.inputs[0]); d.inputs[1].default_value = SUN
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; K.new(d.outputs["Value"], lt.inputs[0]); lt.inputs[1].default_value = .12
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"
        K.new(lt.outputs[0], x.inputs[0]); K.new(base, x.inputs[6]); x.inputs[7].default_value = (*lin(shade), 1); base = x.outputs[2]
    K.new(base, e.inputs[0]); K.new(e.outputs[0], out.inputs[0]); _cache[key] = m
    return m

def shell():
    if "_hull" in _cache: return _cache["_hull"]
    m = bpy.data.materials.new("hull"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N, K = t.nodes, t.links
    o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*lin(INK), 1)
    r = N.new("ShaderNodeBsdfTransparent"); g = N.new("ShaderNodeNewGeometry"); x = N.new("ShaderNodeMixShader")
    K.new(g.outputs["Backfacing"], x.inputs[0]); K.new(e.outputs[0], x.inputs[1]); K.new(r.outputs[0], x.inputs[2]); K.new(x.outputs[0], o.inputs[0])
    _cache["_hull"] = m
    return m

def outline(o, width):
    if not width or o.type != "MESH": return o
    n = len(o.data.materials)
    for _ in range(n): o.data.materials.append(shell())
    s = o.modifiers.new("ink", "SOLIDIFY"); s.thickness = width / max(o.matrix_world.to_scale().x, 1e-6)
    s.offset = 1; s.use_rim = False; s.use_flip_normals = True; s.material_offset = n
    return o

def mesh(name, verts, faces, m, ink=.02, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    if parent: o.parent = parent
    return outline(o, ink)

def prism(m, at, r0, r1, h, k=4, turn=math.pi / 4, ink=.02, parent=None, name="p"):
    v = [(r * math.cos(turn + i * 2 * math.pi / k), r * math.sin(turn + i * 2 * math.pi / k), z) for r, z in ((r0, 0), (r1, h)) for i in range(k)]
    f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))]
    o = mesh(name, v, f, m, ink, parent); o.location = at
    return o

def box(m, at, size, rz=0, ink=.02, parent=None):
    x, y, z = [s / 2 for s in size]
    v = [(a, b, c) for c in (-z, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh("b", v, f, m, ink, parent); o.location = at; o.rotation_euler.z = rz
    return o

def gem(m, at, r, h, ink=.02, parent=None):
    v = [(r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, h), (0, 0, -h)]
    f = [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)]
    o = mesh("g", v, f, m, ink, parent); o.location = at
    return o

def empty(at=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("e", None); bpy.context.scene.collection.objects.link(o); o.location = at
    if parent: o.parent = parent
    return o

def fbx(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def town(name, at=(0, 0, 0), rz=0, ink=.018):
    """One exported town piece with its drawn textures."""
    glow = {"M_LampGlow": "#ffc86e", "M_CrystalGlow": "#6ed7cd", "M_Amber": "#f5a52d", "M_Eye": "#ffd45a"}
    new = fbx(f"{TOWN}/{name}.fbx"); hold = empty(at); hold.rotation_euler.z = rz
    ucx = [o for o in new if o.name.startswith("UCX")]; new = [o for o in new if o not in ucx]
    for o in ucx: bpy.data.objects.remove(o)
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            slot = m.name.split(".")[0]; tex = f"{TOWN}/T_{slot[2:]}_D.png"
            o.data.materials[i] = mat(glow[slot], flat=True) if slot in glow else mat(tex=tex) if os.path.exists(tex) else mat("#8d8a86")
        outline(o, ink)
    for o in [o for o in new if o.parent is None]:
        o.parent = hold
    return hold

def camera(lens=40):
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); c.data.lens = lens; c.data.clip_end = 500
    bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c
    return c

def aim(c, pos, look, lens=None):
    c.location = pos; c.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    if lens: c.data.lens = lens

def render(path, w=W, h=H, samples=SAMPLES):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles
    c.samples = samples; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 0; c.transparent_max_bounces = 32
    sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    sc.render.use_persistent_data = False
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return Vector(a).lerp(Vector(b), t)
