"""Turns build/mira.blend into game files: one skeleton with Unreal's mannequin bone names, light meshes, baked textures, expressions and animations.
`python game.py model` makes the mesh and textures (build/game.blend); `python game.py export` writes the FBX files."""
import bpy, numpy as np, math, os, pickle, sys, cv2
from mathutils import Matrix
from base import *
from anim import *
WHO = os.environ.get("WHO", "mira"); NM = WHO.capitalize(); ARM = "Spear" if WHO == "mira" else "Sword"; HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = os.environ.get("OUT", HERE + "build/"); DST = os.environ.get("DST", HERE + "../../../art-source/characters/" + WHO + "/"); os.makedirs(DST, exist_ok=True)
rig = pickle.load(open(OUT + WHO + ".pkl", "rb")); SK = Skeleton(rig["j"], rig["chains"])
def sel(objs, act=None):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = act or objs[0]
def joined(objs, name):
    sel(objs); bpy.ops.object.join() if len(objs) > 1 else None; o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o
def coords(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3)
def bake(o, tex, kind, size, socket=None, margin=12):
    """Bake one channel of the painted materials into a single picture."""
    im = bpy.data.images.new("bake", size, size, float_buffer=False); im.colorspace_settings.name = "sRGB" if kind == "D" else "Non-Color"; undo = []
    for m in {s.material for s in o.material_slots}:
        t = m.node_tree; n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.nodes.active = n; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); out = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL"); e = t.nodes.new("ShaderNodeEmission")
        if kind == "D":
            q = b.inputs["Base Color"]; t.links.new(q.links[0].from_socket, e.inputs[0]) if q.links else setattr(e.inputs[0], "default_value", q.default_value)
        elif kind == "ORM":
            a = t.nodes.new("ShaderNodeAmbientOcclusion"); a.inputs["Distance"].default_value = .06; a.samples = 8; c = t.nodes.new("ShaderNodeCombineColor"); t.links.new(a.outputs["AO"], c.inputs[0]); c.inputs[1].default_value = b.inputs["Roughness"].default_value; c.inputs[2].default_value = b.inputs["Metallic"].default_value; t.links.new(c.outputs[0], e.inputs[0])
        if kind != "N": t.links.new(e.outputs[0], out.inputs["Surface"])
        undo.append((t, b, out))
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 8 if kind != "N" else 2; sc.render.bake.margin = margin; sel([o])
    if kind == "N": sc.render.bake.normal_g = "NEG_Y"   # Unreal reads green downwards
    bpy.ops.object.bake(type="NORMAL" if kind == "N" else "EMIT")
    for t, b, out in undo: t.links.new(b.outputs[0], out.inputs["Surface"])
    im.filepath_raw = DST + f"T_{NM}_{tex}_{kind}.png"; im.file_format = "PNG"; im.save(); return im
def simple(name, base, alpha=False, normal=None, rough=.7):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(base, check_existing=True); t.links.new(n.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if alpha: t.links.new(n.outputs[1], b.inputs["Alpha"])
    if normal: i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(normal, check_existing=True); i.image.colorspace_settings.name = "Non-Color"; q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(i.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"])
    return m
def texture_of(o): return next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
def write(im, path, size=None):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = (np.clip(a.reshape(im.size[1], im.size[0], 4)[::-1], 0, 1) * 255).astype(np.uint8); a = cv2.resize(a, size, interpolation=cv2.INTER_AREA) if size else a; cv2.imwrite(path, cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)) if path else None; return a
def line_width(o):
    """Vertex colour, red = how thick the outline is there: none on the drawn eyes, thinner on the face, fading out with the tips of the hair."""
    v = coords(o); w = np.ones(len(v)); names = [m.name for m in o.data.materials]; ec = {}
    for p in o.data.polygons:
        k = names[p.material_index]
        if "Eyes" in k: w[list(p.vertices)] = 0
        elif "Face" in k: w[list(p.vertices)] = .7; [ec.__setitem__(q, ec.get(q, 0) + 1) for q in p.edge_keys]
    w[[i for q, c in ec.items() if c == 1 for i in q]] = 0
    if "Hair" in o.name: e = np.array([q.vertices[:] for q in o.data.edges]); l = np.full(len(v), 9.); d = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); [np.minimum.at(l, e[:, j], d) for j in (0, 1)]; w = np.clip(l / .2, .08, 1)
    a = o.data.color_attributes.new("Line", "BYTE_COLOR", "CORNER"); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", li); a.data.foreach_set("color_srgb", np.c_[np.repeat(w[li][:, None], 3, 1), np.ones(len(li))].astype(np.float32).ravel()); o.data.color_attributes.active_color = a
HANG = ("cape", "front", "back", "side", "scarf")
CLOTHY = ("ivory", "teal", "ink", "charcoal", "tails", "front", "back", "side", "cape", "capeL", "capeR", "scarf")
def model():   # ONLY=Cloth bakes just that one and keeps the others already in DST
    bpy.ops.wm.open_mainfile(filepath=OUT + WHO + ".blend"); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); O = [o for o in bpy.data.objects if o.type == "MESH"]
    skin = [o for o in O if o.name.startswith("skin_")]; hair = [o for o in O if o.name.split(".")[0] in ("hair", "scalp", "hairtie")]; spear = [o for o in O if o.name.startswith("spear_")]; wear = [o for o in O if o not in skin + hair + spear]
    # lighter meshes: merge away what the 3-4 mm working grid does not need
    for o in wear + spear:
        k = o.name.split(".")[0]; [o.modifiers.remove(m) for m in list(o.modifiers) if m.type == "SUBSURF"]; n = len(o.data.vertices)
        if n > 900 and not k.startswith(HANG):
            d = o.modifiers.new("d", "DECIMATE"); d.ratio = max(.05, min(1, {"tunic": 3600, "corset": 2600, "leggings": 3400, "boot": 3200, "bootR": 3200, "mantle": 2600, "under": 1600, "underR": 1600, "glove": 1500, "gloveR": 1500, "sleeve": 1000, "sleeveR": 1000}.get(k, 1300) / (2 * n)))
        elif k.startswith(HANG): o.modifiers.new("d", "DECIMATE").ratio = .42; o.modifiers.move(len(o.modifiers) - 1, 0)
        sel([o]); [bpy.ops.object.modifier_apply(modifier=m.name) for m in list(o.modifiers)]
        if k.startswith(HANG): o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    face = [o for o in skin if o["face"]]; body = [o for o in skin if not o["face"]][0]
    # skin that clothes always cover is removed so it can never poke through
    import bmesh
    bm = bmesh.new(); bm.from_mesh(body.data); hid = (lambda p: p.z < 1.445 or .10 < abs(p.y) < (.60 if p.y < 0 else .62)) if WHO == "cael" else lambda p: .12 < abs(p.y) < .535 or (p.z < 1.285 and abs(p.y) < .165 and not (p.z > 1.26 and p.x > .0 and abs(p.y) < .07)) or (abs(p.y) < .165 and abs(p.y) > .085 and p.z < 1.34) or p.z < .80 or .372 < abs(p.y) < .535
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(hid(v.co) for v in f.verts)], context="FACES"); bm.to_mesh(body.data); bm.free()
    # eyes, lashes, brows and mouth share one picture
    parts = [o for o in face if "Face_00" not in o.data.materials[0].name]; skinface = [o for o in face if o not in parts][0]; cell = 1024; at = np.zeros((2 * cell, 4 * cell, 4), np.uint8); keep = {}
    for i, o in enumerate(parts):
        a = write(texture_of(o), None, (cell, cell)); r, c = divmod(i, 4); 
        if "Mouth" in o.data.materials[0].name or "White" in o.data.materials[0].name: a[..., 3] = 255
        at[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = a; l = o.data.uv_layers[0].data; uv = np.empty(len(l) * 2, np.float32); l.foreach_get("uv", uv); uv = np.clip(uv.reshape(-1, 2), .002, .998); uv = np.c_[(uv[:, 0] + c) / 4, (uv[:, 1] + 1 - r) / 2]; l.foreach_set("uv", uv.astype(np.float32).ravel())
    cv2.imwrite(DST + f"T_{NM}_Eyes_D.png", cv2.cvtColor(cv2.resize(at, (2048, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_RGBA2BGRA)); write(texture_of(skinface), DST + f"T_{NM}_Face_D.png"); write(texture_of(body), DST + f"T_{NM}_Body_D.png", (1024, 1024)); write(next(texture_of(o) for o in hair if o.name.startswith("hair")), DST + f"T_{NM}_Hair_D.png")
    # painted materials into pictures
    big = {"Cloth": [], "Gear": [], ARM: spear}
    for o in wear: big["Cloth" if o.data.materials[0].name.split(".")[0] in CLOTHY else "Gear"].append(o)
    done = {}
    for k, L in big.items():
        for o in L:
            if not o.data.uv_layers: o.data.uv_layers.new(name="UV")
            o.data.uv_layers[0].name = "UV"
        o = joined(L, k); o.data.uv_layers.new(name="Atlas"); o.data.uv_layers["Atlas"].active = True; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0015, area_weight=.4); bpy.ops.object.mode_set(mode="OBJECT")
        for m in {s.material for s in o.material_slots}:   # old pictures keep reading their own layout
            for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]:
                if not n.inputs[0].links: u = m.node_tree.nodes.new("ShaderNodeUVMap"); u.uv_map = "UV"; m.node_tree.links.new(u.outputs[0], n.inputs[0])
        done[k] = o
    for k, o in done.items():
        for x in done.values(): x.hide_render = False
        size = {"Cloth": 2048, "Gear": 2048, ARM: 1024}[k]; [bake(o, k, q, size) for q in ("D", "ORM") if k in os.environ.get("ONLY", k)]; print("baked", k, len(o.data.polygons), flush=True)
    for k, o in done.items():
        o.data.uv_layers.remove(o.data.uv_layers["UV"]); o.data.materials.clear(); o.data.materials.append(simple(f"M_{NM}_" + k, DST + f"T_{NM}_{k}_D.png")); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    def dress(L, name, mat): 
        for o in L: o.data.uv_layers[0].name = "Atlas"; o.data.materials.clear(); o.data.materials.append(mat)
        return joined(L, name)
    F = dress([skinface], "Face", simple(f"M_{NM}_Face", DST + f"T_{NM}_Face_D.png")); E = dress(parts, "Eyes", simple(f"M_{NM}_Eyes", DST + f"T_{NM}_Eyes_D.png", alpha=True, rough=.3)); H = dress(hair, "Hair", simple(f"M_{NM}_Hair", DST + f"T_{NM}_Hair_D.png", rough=.45)); Bd = dress([body], "Body", simple(f"M_{NM}_Body", DST + f"T_{NM}_Body_D.png"))
    head = joined([F, E], f"SK_{NM}_Head"); outfit = joined([Bd, done["Cloth"], done["Gear"]], f"SK_{NM}_Outfit"); H.name = H.data.name = f"SK_{NM}_Hair"; sp = done[ARM]; sp.name = sp.data.name = f"SM_{NM}_{ARM}"
    # skeleton in centimetres, arms lowered into an A pose, adult height
    for o in (head, outfit, H): SK.dress(o)
    sp.data.transform(Matrix.Scale(100 * SK.scale, 4)); [sp.vertex_groups.remove(g) for g in list(sp.vertex_groups)]
    # The shader draws one hard shadow, so the front of the tunic is lit like a plain curved torso: no small islands of shade.
    if WHO == "mira": v, n = coords(outfit), np.array([q.vector for q in outfit.data.vertex_normals]); st = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1); w = (st(0, 3, v[:, 0]) * st(15, 12, np.abs(v[:, 1])) * st(116, 121, v[:, 2]) * st(143, 138, v[:, 2]))[:, None]; c = unit(np.c_[v[:, 0] + 3, v[:, 1] * 1.1, np.full(len(v), 1.)]); outfit.data.normals_split_custom_set_from_vertices(unit(n * (1 - .8 * w) + c * .8 * w).tolist())
    for o in (head, outfit, H, sp): line_width(o)
    arm = SK.build(); 
    for o in (head, outfit, H): o.parent = arm; m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm
    sc.unit_settings.scale_length = .01
    for o in (head, outfit, H, sp): o.data.calc_loop_triangles(); z = coords(o)[:, 2]; print(o.name, "tris", len(o.data.loop_triangles), "z", z.min().round(1), z.max().round(1), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + WHO + "_game.blend", compress=True)
def fbx(path, objs, anim=False):
    sel(objs); bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", axis_forward="-Y", axis_up="Z", bake_space_transform=False, mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, primary_bone_axis="X", secondary_bone_axis="Y", use_armature_deform_only=False, bake_anim=anim, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0, path_mode="STRIP", colors_type="SRGB")
def export():
    bpy.ops.wm.open_mainfile(filepath=OUT + WHO + "_game.blend"); sc = bpy.context.scene; sc.render.fps = FPS; g = bpy.data.objects.get; arm = g("Armature"); fbx(DST + f"SK_{NM}.fbx", [arm, g(f"SK_{NM}_Head"), g(f"SK_{NM}_Hair"), g(f"SK_{NM}_Outfit")]); fbx(DST + f"SM_{NM}_{ARM}.fbx", [g(f"SM_{NM}_{ARM}")])
    for name, fn in ANIMS[WHO].items():
        frames = SK.bake(fn); SK.key(arm, frames, NM + "_" + name); sc.frame_start, sc.frame_end = 0, len(frames) - 1; fbx(DST + f"A_{NM}_{name}.fbx", [arm], True); print(name, len(frames), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + WHO + "_anim.blend", compress=True)
if __name__ == "__main__": {"model": model, "export": export}[sys.argv[1]]()
