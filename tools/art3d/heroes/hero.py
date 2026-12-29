"""Builds a hero in the rest pose. `python hero.py` makes Mira, the Lancer; `WHO=cael python hero.py` makes Cael, the Blade. Result: build/<name>.blend."""
import os, pickle
from base import *
import cv2, time
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = os.environ.get("OUT", HERE + "build/"); os.makedirs(OUT, exist_ok=True)
WHO = os.environ.get("WHO", "mira")
MOOD = [float(x) for x in os.environ.get("MOOD", ".18,.05,-.02").split(",")]   # Cael's resting face: how narrow the eyes are, how much they slant, how far the brows angle down
HEAD, FZ, NECK = dict(mira=(.86, 0., 1.352), cael=(.87, .119, 1.462))[WHO]; B = Body(HERE + "source/HairSample_%s.glb" % ("Female" if WHO == "mira" else "Male"), HEAD, FZ, *((.24, .13, (.88, .90, .90, .88)) if WHO == "mira" else (MOOD[0], .05, (.95, .95, .95, .93), MOOD[1]))); J = B.j; BN = B.bones
M = {b: np.eye(4) for b in BN}; PIECES = []   # everything is built in the rest pose; game.py puts it on a skeleton
CH = {}   # hanging parts: chain name -> (parent bone, joints), filled in by wear.py and hair.py
def rgb(h): return lin(h)
def put(name, v, f, mat, W=None, bone=None, n=None, uv=None, rest=None, posed=False, sub=0, solid=0):
    """Pose a rest-space mesh and hand it to Blender. `rest` keeps textures stuck to the cloth."""
    v = np.asarray(v, float)
    if not posed and W is None and not bone: W = B.weigh(v)
    q = v; o = obj((q, f), mat, name=name); me = o.data; a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(v if rest is None else rest, np.float32).ravel())
    if uv is not None:
        l = me.uv_layers.new(name="UV"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); l.data.foreach_set("uv", (uv[li] if isinstance(uv, np.ndarray) else np.concatenate(uv)).astype(np.float32).ravel())
    if solid: s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = solid; s.offset = 0
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    if bone: g = o.vertex_groups.new(name=bone); g.add(range(len(v)), 1., "REPLACE")
    elif isinstance(W, dict): [vgroup(o, k, w) for k, w in W.items()]
    elif W is not None: [vgroup(o, k, W[:, i]) for i, k in enumerate(BN)]
    PIECES.append(o); return o
def vgroup(o, name, w):
    if w.max() > .004:
        g = o.vertex_groups.new(name=name); r = np.round(w, 3)
        for x in np.unique(r[r > .003]): g.add(np.nonzero(r == x)[0].tolist(), float(x), "REPLACE")
# ------------------------------------------------------------------ materials
def material(name, col, rough=.75, metal=0., img=None, alpha=False, emit=0., **_):
    """One flat colour, or one clean picture. Light and shade are added by the game's two-tone shader (see cel.py)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = [n for n in t.nodes if n.type == "BSDF_PRINCIPLED"][0]; b.inputs["Base Color"].default_value = (*rgb(col), 1)
    if img is not None:
        i = t.nodes.new("ShaderNodeTexImage"); i.image = img; t.links.new(i.outputs[0], b.inputs["Base Color"])
        if alpha: t.links.new(i.outputs[1], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
def image(name, a):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True); q = np.ones((h, w, 4), np.float32); q[..., :a.shape[2]] = a; im.pixels.foreach_set(q[::-1].ravel()); im.pack(); return im
def pix(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
C_IV, C_TE, C_INK, C_GO, C_LE, C_CH, C_ST = "#e6dcc8", "#2f7b7e", "#27333f", "#c49a4a", "#4b3a38", "#2d2e37", "#a7b0b6"
C_SK, C_SS, C_BR, IRIS = "#f2d2bf", "#c98f88", "#173940", ("#14323a", "#24767a", "#1a4f58", "#74d3c4", "#0d1c22")
if WHO == "cael": C_TE, C_INK, C_LE, C_CH, C_ST = "#c4642c", "#2f2b38", "#5a4034", "#26242c", "#9aa0aa"; C_SK, C_SS, C_BR, IRIS = "#ecc6ae", "#bd8279", "#1d1a22", ("#3a1f12", "#b8641f", "#6e3514", "#f4b04a", "#1a0f0c")   # C_TE is his orange
IVORY = material("ivory", C_IV); TEAL = material("teal", C_TE); INKC = material("ink", C_INK); CHAR = material("charcoal", C_CH)
GOLD = material("gold", C_GO, .3, 1.); STEEL = material("steel", C_ST, .25, 1.); LEATHER = DARKL = material("leather", C_LE, .5); GEM = material("gem", "#7fe0d2" if WHO == "mira" else "#ffb545", .15); WOOD = material("shaft", "#39323a", .5)
# ------------------------------------------------------------------ clean cloth: flat colour, one hem, one emblem
hexc = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def shard(cx, cy, s): return [np.array([(cx, cy - 1.25 * s), (cx + .42 * s, cy - .15 * s), (cx + .10 * s, cy + .55 * s), (cx - .02 * s, cy - .2 * s)]), np.array([(cx - .10 * s, cy - .95 * s), (cx - .10 * s, cy + .05 * s), (cx + .02 * s, cy + 1.2 * s), (cx - .45 * s, cy - .05 * s)])]
def cloth_image(name, w, h, base, trim, thread, emblem=None, side=True, hem=.07):
    im = np.ones((h, w, 3)) * hexc(base); H = int(hem * h); e = int(.03 * w) if side else 0; t = max(3, int(h * .007))
    def rect(x0, y0, x1, y1, col): im[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = hexc(col)
    rect(0, h - H, w, h, trim); rect(0, h - H - t, w, h - H + t, thread)
    if side: rect(0, 0, e, h, trim); rect(w - e, 0, w, h, trim); rect(e - t / 2, 0, e + t, h - H, thread); rect(w - e - t, 0, w - e + t / 2, h - H, thread)
    if emblem:
        q = np.zeros((h, w), np.uint8); x, y, s = emblem[0] * w, emblem[1] * h, emblem[2] * w; [cv2.fillPoly(q, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4) for p in shard(x, y, s)]; a = q[..., None] / 255.; im = im * (1 - a) + hexc(emblem[3]) * a
    return image(name, im)
# ------------------------------------------------------------------ cloth simulation
def simulate(sheets, colliders, frames=46, wind=(0, 0, 0)):
    tmpw = None; bpy.context.scene.frame_set(1)
    """sheets: [(object, pin weights)]. Real folds: gravity, wind, collision with the posed body."""
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; tmp = []
    for o in colliders:
        c = o.modifiers.new("col", "COLLISION"); o.collision.thickness_outer = .006; o.collision.cloth_friction = 8; tmp.append(o)
    if any(wind):
        bpy.ops.object.effector_add(type="WIND", location=(0, 0, 0)); w = bpy.context.object; tmpw = w; w.rotation_euler = Vector(wind).to_track_quat("Z", "Y").to_euler(); w.field.strength = np.linalg.norm(wind); w.field.noise = 1.5; w.field.flow = .3
    for o, pin, stiff in sheets:
        g = o.vertex_groups.new(name="pin"); [g.add([i], float(x), "REPLACE") for i, x in enumerate(pin) if x > 0]
        c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 7; s.mass = .22; s.tension_stiffness = s.compression_stiffness = 18 * stiff; s.shear_stiffness = 6 * stiff; s.bending_stiffness = .35 * stiff; s.air_damping = 1.2; s.vertex_group_mass = "pin"; s.pin_stiffness = 1
        c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = .005; c.collision_settings.use_self_collision = False
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for o, *_ in sheets:
        e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", v); o.modifiers.remove(o.modifiers["cloth"]); o.data.vertices.foreach_set("co", v); o.data.update()
    for o in tmp: o.modifiers.remove(o.modifiers["col"])
    if tmpw: bpy.data.objects.remove(tmpw)
def cloth(name, G, img, nu, nv, W=None, bone=None):
    """Control grid in rest space -> posed sheet with a painted texture."""
    v, f = sheet(G, nu, nv); uv = np.c_[np.tile(np.linspace(0, 1, nv), nu), np.repeat(np.linspace(1, 0, nu), nv)]
    m = material(name, "#ffffff", .85, img=img)
    return put(name, v, f, m, W=None if W is None else W(v), bone=bone, uv=uv)
for f in ("common.py", *(("wear.py", "hair.py") if WHO == "mira" else ("cael_wear.py", "cael_hair.py")[bool(os.environ.get("HAIR_ONLY")):])): exec(compile(open(HERE + f).read(), f, "exec"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + WHO + ".blend", compress=True); pickle.dump(dict(j=J, chains=CH, bones=BN, keys=B.keys), open(OUT + WHO + ".pkl", "wb"))
