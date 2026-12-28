"""Draws the exported Lancer with the look the game's shader should give her: flat colour, one hard shadow, clean outlines.
`python cel.py <shot> <out.png> [street.png]`. Shots: face, front, back (these two stand in the street), turn (four sides on grey)."""
import sys, os, math, bpy, numpy as np, cv2
from mathutils import Vector, Matrix
DST = os.environ.get("DST", "/tmp/mira_new/"); BL = os.environ.get("BLEND", os.path.dirname(os.path.abspath(__file__)) + "/build/game.blend"); shot, out = sys.argv[1:3]; W, H = 1600, 900; SS = float(os.environ.get("SS", 1.5)); INK = "#15131a"
lin = lambda h: [(lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]
SH = dict(Face="#c98f88", Eyes="#d8cfd8", Body="#c98f88", Hair="#7d86a8", Cloth="#8f88ab", Gear="#857fa3", Spear="#857fa3")   # what shade does to each colour (multiplied)
def hero(at=(0, 0, 0), yaw=0, line=.0022, sun=(-.3, -.75, .55), spear=True):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=DST + "SK_Mira.fbx"); O = [o for o in bpy.data.objects if o not in before]; arm = next(o for o in O if o.type == "ARMATURE")
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=DST + f"A_Mira_{os.environ.get('ANIM', 'Idle')}.fbx"); clip = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
    for b in arm.pose.bones:
        if b.name in clip.pose.bones: c = b.constraints.new("COPY_TRANSFORMS"); c.target, c.subtarget = clip, b.name
    bpy.context.scene.frame_set(int(os.environ.get("FRAME", 1))); h = bpy.data.objects.new("holder", None); bpy.context.scene.collection.objects.link(h); h.location = at; h.rotation_euler.z = math.radians(yaw)
    for o in (arm, clip): o.parent = h
    bpy.context.view_layer.update(); L = Vector(sun).normalized()
    if spear:
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=DST + "SM_Mira_Spear.fbx"); o = next(o for o in bpy.data.objects if o not in before and o.type == "MESH"); sc = o.matrix_world.to_scale().x; loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose(); o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(sc, 4); M = o.matrix_world.copy(); o.parent = h; o.matrix_world = M; O.append(o)
    ink = shell(); cache = {}
    for o in [o for o in O if o.type == "MESH" and "Head" in o.name]:   # eyes are drawn, so they get no outline of their own
        old = set(bpy.data.objects); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT"); O += [x for x in bpy.data.objects if x not in old]
    for o in [o for o in O if o.type == "MESH"]:
        names = [m.name.split(".")[0].split("_")[-1] for m in o.data.materials]
        for i, k in enumerate(names): cache.setdefault(k, cel(k, L)); o.data.materials[i] = cache[k]
        if names == ["Eyes"]: continue
        n = len(names)
        for _ in names: o.data.materials.append(ink)
        g = o.vertex_groups.new(name="hull"); w = np.ones(len(o.data.vertices))
        for p in o.data.polygons:
            k = names[p.material_index]
            if k in ("Eyes", "Face"): w[list(p.vertices)] = 0 if k == "Eyes" else .7
        e = np.array([q.vertices[:] for q in o.data.edges]); co = np.array([v.co for v in o.data.vertices]) * o.matrix_world.to_scale().x
        if names == ["Face"]:   # no lines round the eye openings and the mouth
            ec = {}; [ec.__setitem__(q, ec.get(q, 0) + 1) for p in o.data.polygons for q in p.edge_keys]; b = {i for q, c in ec.items() if c == 1 for i in q}; w[list(b)] = 0
        if names == ["Hair"]:   # lines thin out with the hair, so tips stay sharp
            l = np.full(len(co), 1.); d = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1); [np.minimum.at(l, e[:, j], d) for j in (0, 1)]; w = np.round(np.clip(l / (.9 * line), .08, 1), 2)
        for x in np.unique(w): g.add(np.nonzero(w == x)[0].tolist(), float(x), "REPLACE")
        s = o.modifiers.new("hull", "SOLIDIFY"); s.thickness = line / o.matrix_world.to_scale().x; s.offset = 1; s.use_rim = False; s.use_flip_normals = True; s.material_offset = n; s.vertex_group = "hull"
    return arm, h
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); return m, t, o
def shell():
    m, t, o = nodes("hull"); e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*lin(INK), 1); r = t.nodes.new("ShaderNodeBsdfTransparent"); g = t.nodes.new("ShaderNodeNewGeometry"); x = t.nodes.new("ShaderNodeMixShader"); l = t.nodes.new("ShaderNodeLightPath"); a = t.nodes.new("ShaderNodeMath"); a.operation = "MAXIMUM"; t.links.new(g.outputs["Backfacing"], a.inputs[0]); a.inputs[1].default_value = 0; t.links.new(a.outputs[0], x.inputs[0]); t.links.new(e.outputs[0], x.inputs[1]); t.links.new(r.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); return m
def cel(k, L):
    m, t, o = nodes("cel_" + k); N, K = t.nodes, t.links; i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(DST + f"T_Mira_{k}_D.png", check_existing=True); g = N.new("ShaderNodeNewGeometry")
    def math_(op, a, b): n = N.new("ShaderNodeMath"); n.operation = op; [K.new(q, n.inputs[j]) if hasattr(q, "links") else setattr(n.inputs[j], "default_value", q) for j, q in enumerate((a, b))]; return n.outputs[0]
    def dot(v): n = N.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; K.new(g.outputs["Normal"], n.inputs[0]); K.new(v, n.inputs[1]) if hasattr(v, "links") else setattr(n.inputs[1], "default_value", v); return n.outputs["Value"]
    def mul(a, c, f, mode="MULTIPLY"): n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; K.new(f, n.inputs[0]); K.new(a, n.inputs[6]); n.inputs[7].default_value = (*c, 1); return n.outputs[2]
    c = i.outputs[0]
    if k != "Eyes": c = mul(c, lin(SH[k]), math_("LESS_THAN", dot(L), {"Face": -.12, "Body": .05, "Hair": .02, "Cloth": -.06}.get(k, .10)), "DARKEN" if k in ("Face", "Body") else "MULTIPLY")
    if k in ("Gear", "Spear"):   # metal: one hard glint and one dark band
        s = N.new("ShaderNodeSeparateColor"); q = N.new("ShaderNodeTexImage"); q.image = bpy.data.images.load(DST + f"T_Mira_{k}_ORM.png", check_existing=True); q.image.colorspace_settings.name = "Non-Color"; K.new(q.outputs[0], s.inputs[0]); metal = math_("MULTIPLY", math_("GREATER_THAN", s.outputs[2], .5), math_("LESS_THAN", s.outputs[1], .275))
        h = N.new("ShaderNodeVectorMath"); h.operation = "ADD"; K.new(g.outputs["Incoming"], h.inputs[0]); h.inputs[1].default_value = L; h2 = N.new("ShaderNodeVectorMath"); h2.operation = "NORMALIZE"; K.new(h.outputs[0], h2.inputs[0]); c = mul(c, (1.9, 1.85, 1.75), math_("MULTIPLY", metal, math_("GREATER_THAN", dot(h2.outputs[0]), .955)))
    e = N.new("ShaderNodeEmission"); K.new(c, e.inputs[0]); last = e.outputs[0]
    if k == "Eyes": x = N.new("ShaderNodeMixShader"); r = N.new("ShaderNodeBsdfTransparent"); K.new(i.outputs[1], x.inputs[0]); K.new(r.outputs[0], x.inputs[1]); K.new(last, x.inputs[2]); last = x.outputs[0]
    K.new(last, o.inputs[0]); return m
def camera(pos, look, lens):
    sc = bpy.context.scene; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); c.data.lens = lens; sc.collection.objects.link(c); sc.camera = c; c.location = pos; c.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return c
def draw(w=W, h=H, path="/tmp/cel_%d.png" % os.getpid()):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 0; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = int(w * SS), int(h * SS); sc.render.filepath = path; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; bpy.ops.render.render(write_still=True); a = cv2.imread(path, -1).astype(np.float32) / 255; os.remove(path); return a
def rim(a, px):
    """A heavier line round the whole figure than inside it."""
    n = int(px * 2) * 2 + 1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); al = cv2.GaussianBlur(cv2.dilate(a[..., 3], k), (0, 0), .7); al = np.maximum(al, a[..., 3])[..., None]; ink = np.float32([int(INK[i:i + 2], 16) / 255 for i in (5, 3, 1)]); s = a[..., 3:]; return np.dstack([(a[..., :3] * s + ink * (al - s)) / np.maximum(al, 1e-4), al])
SHOTS = dict(back=dict(at=(-.35, -9.6, 0), yaw=100, pos=(.35, -13.6, 2.15), look=(.35, -5.0, .92), lens=24, line=.0050, sun=(-.62, -.5, .6), px=1.1), front=dict(at=(-.35, -10.1, 0), yaw=-66, pos=(.55, -13.6, 1.35), look=(.20, -10.1, .90), lens=31, line=.0040, sun=(-.62, -.5, .6), px=1.4), face=dict(at=(-1.05, -8.6, 0), yaw=-58, line=.0011, lens=66, sun=(-.55, -.62, .55), px=1.5))
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if shot == "turn":
        arm, h = hero(line=.0028, sun=(-.5, -.7, .6)); camera((0, -9, .92), (0, 0, .92), 150); r = []
        for y in [float(x) for x in os.environ.get("YAWS", "-90,-45,0,90").split(",")]: h.rotation_euler.z = math.radians(y); r.append(rim(draw(500, 900), 1.2))
        a = np.hstack(r); bg = np.float32([.70, .74, .76])
    else:
        q = SHOTS[shot]; arm, h = hero(q["at"], q["yaw"], q["line"], q["sun"], spear=shot != "face")
        if shot == "face": hd = arm.matrix_world @ arm.pose.bones["head"].head; q["look"] = hd + Vector((.17, 0, .03)); q["pos"] = q["look"] + Vector((0, -1.55, 0))
        camera(q["pos"], q["look"], q["lens"]); a = rim(draw(), q["px"] * SS); bg = cv2.resize(cv2.imread(sys.argv[3]), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255 if len(sys.argv) > 3 else np.float32([.70, .74, .76])
    im = a[..., :3] * a[..., 3:] + bg * (1 - a[..., 3:]); cv2.imwrite(out, (cv2.resize(im, None, fx=1 / SS, fy=1 / SS, interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype(np.uint8))
