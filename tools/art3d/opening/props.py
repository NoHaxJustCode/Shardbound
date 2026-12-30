"""Tutorial village props: a village marker (waypost) and a training dummy, using the town's own drawn textures.
    python props.py <fbx_out_dir> <picture.png>
FBX in centimetres, pivot at ground centre, front faces +X, UCX_ box collision, material slots M_<town texture>."""
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector
from kit import *

def slot(n):
    """A material named like the town's slots, showing that texture (or a glow)."""
    name = "M_" + n
    if name not in bpy.data.materials:
        tex = f"{TOWN}/T_{n}_D.png"
        m = mat("#6ed7cd", flat=True, name=name) if n == "CrystalGlow" else mat(tex=tex, name=name)
        m.name = name
    return bpy.data.materials[name]

def uv(o):
    """World-scale box mapping, one metre per tile."""
    me = o.data; layer = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co + o.location
            layer.data[li].uv = [v[i] for i in range(3) if i != a]
    return o

def rod(m, a, b, r, k=8):
    a, b = Vector(a), Vector(b); d = b - a
    o = prism(m, (0, 0, 0), r, r, d.length, k, 0, 0); o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); return uv(o)

def marker():
    stone_, wood, teal, iron, gold = (slot(n) for n in ("StoneTrim", "Timber", "ClothTeal", "Iron", "Gold"))
    P = [uv(prism(stone_, (0, 0, 0), .55, .48, .22, 8, 0, 0)), uv(prism(stone_, (0, 0, .22), .36, .32, .18, 8, 0, 0)),
         rod(wood, (0, 0, .4), (0, 0, 2.45), .085)]
    for z, a, ln in ((1.85, .0, .75), (1.55, 2.2, .65)):   # two blank direction boards: no place names yet
        c, s = math.cos(a), math.sin(a)
        v = [(x * c - y * s, x * s + y * c, zz) for y in (-.035, .035) for x, zz in ((.05, z - .12), (ln - .18, z - .12), (ln, z), (ln - .18, z + .12), (.05, z + .12))]
        P.append(uv(mesh("board", v, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)], wood, 0)))
    P += [uv(box(iron, (0, 0, 2.5), (.3, .3, .06), 0, 0)), gem(slot("CrystalGlow"), (0, 0, 2.86), .17, .3, 0), uv(box(iron, (0, 0, 3.2), (.22, .22, .05), 0, 0))]
    P += [rod(gold, (x, y, 2.53), (x * .7, y * .7, 3.19), .018, 5) for x in (-.12, .12) for y in (-.12, .12)]
    P.append(uv(mesh("pennant", [(0, -.09, 2.35), (0, -.6, 2.3), (0, -.42, 2.15), (0, -.6, 2.0), (0, -.09, 1.98)], [(0, 1, 2, 3, 4)], teal, 0)))
    return P, [((0, 0, 1.6), (.4, .4, 3.2))]

def dummy():
    wood, straw, cream, teal, iron = (slot(n) for n in ("Timber", "Straw", "ClothCream", "ClothTeal", "Iron"))
    P = [uv(box(wood, (0, 0, .07), (1.0, .16, .14), a, 0)) for a in (math.pi / 4, -math.pi / 4)]
    P += [rod(wood, (0, 0, .1), (0, 0, 1.0), .075), rod(wood, (0, -.62, 1.38), (0, .62, 1.38), .055)]
    # sack body and head: stacked rings so the outline reads soft and stuffed
    for m, rings in ((straw, ((.8, .17), (.95, .29), (1.2, .31), (1.45, .27), (1.55, .12))), (cream, ((1.55, .11), (1.66, .2), (1.84, .19), (1.95, .06)))):
        for (z0, r0), (z1, r1) in zip(rings, rings[1:]): P.append(uv(prism(m, (0, 0, z0), r0, r1, z1 - z0, 12, 0, 0)))
    P += [uv(prism(iron, (0, 0, z), r, r, .05, 12, 0, 0)) for z, r in ((.93, .295), (1.53, .14))]
    for r, m, x in ((.19, cream, .315), (.13, teal, .33), (.065, cream, .345)):   # aim rings; no red, which means danger
        v = [(x, r * math.cos(i * math.pi / 8), 1.18 + r * math.sin(i * math.pi / 8)) for i in range(16)]
        P.append(uv(mesh("ring", v, [tuple(range(16))], m, 0)))
    for y in (-.66, .66):
        P += [uv(prism(straw, (0, y, 1.26), .11, .06, .2, 10, 0, 0))]
    return P, [((0, 0, 1.0), (.62, .62, 2.0)), ((0, 0, 1.38), (.16, 1.4, .24))]

def export(name, parts, boxes, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
    col = []
    for i, (at, size) in enumerate(boxes):
        c = box(slot("Timber"), at, size, 0, 0); c.name = f"UCX_{name}_{i:02d}"; c.data.materials.clear(); col.append(c)
    bpy.ops.object.select_all(action="DESELECT"); [x.select_set(True) for x in [o] + col]
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.export_scene.fbx(filepath=f"{path}/{name}.fbx", use_selection=True, apply_unit_scale=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    for c in col: bpy.data.objects.remove(c)
    return o

if __name__ == "__main__":
    fbx_out, picture = sys.argv[1:3]; os.makedirs(fbx_out, exist_ok=True); reset()
    built = []
    for name, f, y in (("SM_Village_Marker", marker, -1.0), ("SM_Training_Dummy", dummy, 1.0)):
        parts, boxes = f(); o = export(name, parts, boxes, fbx_out); o.location.y = y; outline(o, .012); built.append(o)
        print(name, len(o.data.polygons), "faces", [round(v, 2) for v in o.dimensions])
    for x in range(-1, 2):
        for y in range(-1, 2): town("SM_Paving_4m", (x * 4, y * 4, -.02), ink=.008)
    aim(camera(48), (8.4, -3.0, 3.1), (0, 0, 1.55)); render(picture, samples=12)
    a = bpy.data.images.load(picture); px = np.array(a.pixels[:], np.float32).reshape(-1, 4)
    px[:, :3] = px[:, :3] * px[:, 3:] + np.array([.45, .58, .75], np.float32) * (1 - px[:, 3:]); px[:, 3] = 1
    a.pixels = px.ravel(); a.filepath_raw = picture; a.file_format = "PNG"; a.save()
