"""Mira, the Lancer. `python mira.py` builds build/mira.blend; render.py then makes the pictures."""
import os, pickle
from base import *
import cv2, time
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = os.environ.get("OUT", HERE + "build/"); os.makedirs(OUT, exist_ok=True)
B = Body(HERE + "source/HairSample_Female.glb"); J = B.j; BN = B.bones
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
def material(name, col, rough=.75, metal=0., weave=0., grain=0., wear=None, vary=.16, dirt=.5, img=None, alpha=False, spec=.3, streak=False, emit=0., tint=None, bump=.4, scale=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = [n for n in N if n.type == "BSDF_PRINCIPLED"][0]
    def node(k, **i):
        n = N.new(k)
        for a, v in i.items():
            if a in n.inputs: n.inputs[a].default_value = v
            else: setattr(n, a, v)
        return n
    def mix(a, c, f, mode="MIX"):
        x = node("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for s, q in ((0, f), (6, a), (7, c)):
            if hasattr(q, "links"): L.new(q, x.inputs[s])
            else: x.inputs[s].default_value = q if s == 0 else (*q, 1)
        return x.outputs[2]
    at = node("ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]
    def noise(sc, det=4., d=0., vec=None): n = node("ShaderNodeTexNoise", Scale=sc * scale, Detail=det, Distortion=d); L.new(vec or at, n.inputs["Vector"]); return n.outputs["Fac"]
    def ramp(v, a, c): n = node("ShaderNodeMapRange", clamp=True); n.inputs[1].default_value = a; n.inputs[2].default_value = c; L.new(v, n.inputs[0]); return n.outputs[0]
    c = rgb(col)
    if img is not None:
        i = node("ShaderNodeTexImage"); i.image = img; c = i.outputs[0]
        if tint is not None: c = mix(c, tint, 1., "MULTIPLY")
        if alpha: L.new(i.outputs[1], b.inputs["Alpha"])
    INK = rgb("#2b211c"); times = lambda v, k: (lambda f: (L.new(v, f.inputs[0]), L.new(k, f.inputs[1]) if hasattr(k, "links") else setattr(f.inputs[1], "default_value", k), f.outputs[0])[2])(node("ShaderNodeMath", operation="MULTIPLY"))
    def along(x, y, z): n = node("ShaderNodeVectorMath", operation="MULTIPLY"); L.new(at, n.inputs[0]); n.inputs[1].default_value = (x, y, z); return n.outputs[0]
    def contact(d, lo, hi): a = node("ShaderNodeAmbientOcclusion", samples=8, Distance=d); return ramp(a.outputs["AO"], hi, lo)
    if vary and name != "hair":   # mixed by hand: patches of tone with a brush's edge, then short strokes
        c = mix(c, (.80, .84, .92), ramp(noise(6, 2, 1.), .47, .53), "MULTIPLY"); c = mix(c, (.66, .62, .66), times(ramp(noise(13, 2, .8), .555, .58), vary * 1.6), "MULTIPLY"); c = mix(c, (1.30, 1.24, 1.10), times(ramp(noise(17, 2, .6), .575, .60), vary * 1.5), "MULTIPLY")
        sv = along(150, 150, 14) if weave or img is not None else along(26, 26, 110); c = mix(c, INK, times(ramp(noise(1., 1, .3, sv), .60, .64), .42))
        if weave: c = mix(c, INK, times(ramp(noise(1., 1, .3, along(40, 40, 330)), .62, .66), .30)); c = mix(c, (1.22, 1.2, 1.12), times(ramp(noise(1., 1, .3, along(190, 190, 22)), .60, .63), .6), "MULTIPLY")
    if wear and vary:   # rubbed edges, picked out with a light brush
        bv = node("ShaderNodeBevel", samples=6, Radius=.0075); g = node("ShaderNodeNewGeometry"); dt = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(bv.outputs[0], dt.inputs[0]); L.new(g.outputs["Normal"], dt.inputs[1]); c = mix(c, rgb(wear), times(times(ramp(dt.outputs["Value"], .985, .93), ramp(noise(45, 2), .40, .46)), .75))
    if dirt > .2 and vary:   # shade in the folds, hatching where it deepens, ink where one thing meets another
        c = mix(c, (.46, .40, .48), times(contact(.045, .35, .85), dirt), "MULTIPLY"); w = node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", Scale=17., Distortion=1.2); L.new(at, w.inputs["Vector"])
        c = mix(c, INK, times(times(contact(.05, .45, .62), ramp(w.outputs["Fac"], .66, .80)), .55 * min(1, dirt * 2))); c = mix(c, INK, times(contact(.011, .50, .66), .88))
    elif dirt and not vary: c = mix(c, (.62, .42, .40), times(contact(.035, .35, .9), dirt), "MULTIPLY")
    if hasattr(c, "links"): L.new(c, b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec
    hs = []
    if weave:
        for ax in "XZ": w = node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=ax, Scale=190. * scale); L.new(at, w.inputs["Vector"]); hs.append((w.outputs["Fac"], weave))
        hs.append((noise(22, 3, 1.), 2.2 * weave))
    if grain: v = node("ShaderNodeTexVoronoi", Scale=150. * scale); L.new(at, v.inputs["Vector"]); hs += [(v.outputs["Distance"], grain), (noise(40, 6), grain * 1.5)]
    prev = None
    for h, s in hs:
        q = node("ShaderNodeBump", Strength=min(1, s * bump), Distance=.0016); L.new(h, q.inputs["Height"]); 
        if prev: L.new(prev, q.inputs["Normal"])
        prev = q.outputs[0]
    if prev: L.new(prev, b.inputs["Normal"])
    if emit: b.inputs["Emission Color"].default_value = (*rgb(col), 1); b.inputs["Emission Strength"].default_value = emit
    return m
def image(name, a):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True); q = np.ones((h, w, 4), np.float32); q[..., :a.shape[2]] = a; im.pixels.foreach_set(q[::-1].ravel()); im.pack(); return im
def pix(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
C_IV, C_TE, C_DT, C_GO, C_LE, C_LD, C_CH, C_ST = "#d8c8a6", "#457378", "#30505a", "#a67c3a", "#7d5435", "#4e3628", "#474340", "#8d949a"   # the street's own range: nothing brighter than its awnings
C_TH = "#b98a45"
IVORY = material("ivory", C_IV, .85, weave=.25, dirt=.6, vary=.24); TEAL = material("teal", C_TE, .85, weave=.25, dirt=.6, vary=.34); DTEAL = material("dteal", C_DT, .8, weave=.25, vary=.3)
GOLD = material("gold", C_GO, .32, metal=.75, wear="#e8cf8c", vary=.3, grain=.12, dirt=.8, spec=.6); LEATHER = material("leather", C_LE, .55, grain=.5, wear="#c0946a", vary=.45, dirt=.7, spec=.45); DARKL = material("darkleather", C_LD, .55, grain=.5, wear="#94705a", vary=.4, dirt=.6, spec=.45)
CHAR = material("charcoal", C_CH, .85, weave=.35, vary=.3); STEEL = material("steel", C_ST, .25, metal=.8, wear="#dfe3e0", vary=.25, dirt=.6, spec=.7); GEM = material("gem", "#74c9bf", .15, vary=0, dirt=0, emit=.3, spec=1); WOOD = material("shaft", "#5f452f", .45, grain=.3, wear="#a9835c", vary=.4, spec=.5)
# ------------------------------------------------------------------ painted cloth with embroidery
def shard(cx, cy, s): return [np.array([(cx, cy - 1.25 * s), (cx + .42 * s, cy - .15 * s), (cx + .10 * s, cy + .55 * s), (cx - .02 * s, cy - .2 * s)]), np.array([(cx - .10 * s, cy - .95 * s), (cx - .10 * s, cy + .05 * s), (cx + .02 * s, cy + 1.2 * s), (cx - .45 * s, cy - .05 * s)])]
def cloth_image(name, w, h, base, trim, thread, emblem=None, side=True, hem=.12, wear=0):
    c = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)]); im = np.ones((h, w, 3)) * c(base); r = np.random.default_rng(len(name)); 
    n = cv2.resize(r.random((h // 64 + 2, w // 64 + 2)), (w, h), interpolation=cv2.INTER_CUBIC) - .5; fib = cv2.GaussianBlur(r.random((h, w)), (0, 0), sigmaX=1.0, sigmaY=9) - .5; im *= (1 + .16 * n + .9 * fib)[..., None]
    m = np.zeros((h, w), np.uint8); e = int(.035 * w) if side else 0; H = int(hem * h)
    def band(mask, col, k=1.): 
        a = cv2.GaussianBlur(mask, (0, 0), 1.2)[..., None] / 255. * k; im[:] = im * (1 - a) + c(col) * a * (1 + .5 * fib[..., None]); e_ = np.zeros_like(mask); cv2.drawContours(e_, cv2.findContours((mask > 127).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, 255, max(2, w // 260), cv2.LINE_AA); a = e_[..., None] / 255. * .8 * k; im[:] = im * (1 - a) + c('#2b211c') * a
    q = m.copy(); cv2.rectangle(q, (0, h - H), (w, h), 255, -1)
    if side: cv2.rectangle(q, (0, 0), (e, h), 255, -1); cv2.rectangle(q, (w - e, 0), (w, h), 255, -1)
    band(q, trim); q = m.copy(); t = max(2, w // 220)
    for y in (h - H, h - int(H * .16)): cv2.line(q, (0, y), (w, y), 255, t * 2)
    if side:
        for x in (e, w - e): cv2.line(q, (x, 0), (x, h - H), 255, t * 2)
    k = max(3, round(w / (H * .85))); 
    for i in range(k):   # running pattern of split diamonds along the hem
        x = (i + .5) * w / k; y = h - H * .57; s = H * .27
        for p in shard(x, y, s): cv2.fillPoly(q, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        cv2.polylines(q, [np.int32([(x - s * 1.5, y), (x - s * .8, y - s * .5), (x - s * .8, y + s * .5)])], True, 255, t, cv2.LINE_AA)
    band(q, thread)
    if emblem:
        q = m.copy(); x, y, s = emblem[0] * w, emblem[1] * h, emblem[2] * w
        for p in shard(x, y, s): cv2.fillPoly(q, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        for a0 in (-1, 1): cv2.ellipse(q, (int(x), int(y)), (int(s * 1.15), int(s * 1.55)), 0, 90 - a0 * 90 - 62, 90 - a0 * 90 + 62, 255, t * 2, cv2.LINE_AA)
        band(q, emblem[3])
    st = m.copy()   # stitches
    if side:
        for x in (int(e * 1.35), int(w - e * 1.35)):
            for y in range(0, h - H, 26): cv2.line(st, (x, y), (x, y + 14), 255, t)
    band(st, thread, .5)
    if wear: g = np.clip((np.linspace(0, 1, h) - .72) / .28, 0, 1)[:, None] * np.clip(n * 2 + .5, 0, 1) * wear; im[:] = im * (1 - g[..., None]) + im * c("#a58a78") * g[..., None]
    if wear:   # a life on the road: darker hem, a sewn patch, a few pulled threads
        g = np.clip((np.linspace(0, 1, h) - .60) / .40, 0, 1)[:, None] ** 1.5 * (.55 + n); im[:] *= 1 - .42 * np.clip(g, 0, 1)[..., None]; ink = np.zeros((h, w), np.uint8)
        x, y, q = int(w * .80), int(h * .74), w // 16; P = np.int32([(x - q, y - q), (x + q, y - int(q * .8)), (x + int(q * .8), y + q), (x - int(q * .9), y + int(q * .9))]); pm = np.zeros((h, w), np.uint8); cv2.fillPoly(pm, [P], 255); im[pm > 0] = im[pm > 0] * .72 + c("#6d6a58") * .22; cv2.polylines(ink, [P], True, 220, t * 2, cv2.LINE_AA)
        for i in range(4):
            a, b_ = P[i].astype(float), P[(i + 1) % 4].astype(float); d = (b_ - a) / 7; nn = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9) * q * .22
            for j in range(1, 7): cv2.line(ink, tuple(np.int32(a + d * j - nn)), tuple(np.int32(a + d * j + nn)), 220, t * 2, cv2.LINE_AA)
        for _ in range(16): a = np.array([r.random() * w, r.random() * h * .85]); L_ = h * r.uniform(.05, .16); cv2.polylines(ink, [np.int32([a + (r.normal(0, 3), L_ * k / 8) for k in range(9)])], False, 150, max(1, t), cv2.LINE_AA)
        im[:] = im * (1 - ink[..., None] / 255.) + c("#2b211c") * ink[..., None] / 255.
    return image(name, np.clip(im, 0, 1))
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
    m = material(name, "#ffffff", .85, img=img, weave=.35, vary=.22, dirt=.15 if name == "cape" else .5); m.use_backface_culling = False
    return put(name, v, f, m, W=None if W is None else W(v), bone=bone, uv=uv)
exec(open(HERE + "wear.py").read()); exec(open(HERE + "hair.py").read()); bpy.ops.wm.save_as_mainfile(filepath=OUT + "mira.blend", compress=True); pickle.dump(dict(j=J, chains=CH, bones=BN, keys=B.keys), open(OUT + "rig.pkl", "wb"))
