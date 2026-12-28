"""Pictures from mira.blend: Cycles light passes, then a painted-anime finish (soft two-tone light, violet shade, brown ink)."""
import bpy, numpy as np, cv2, math, sys, os, OpenEXR, Imath
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = os.environ.get("OUT", HERE + "build/"); os.makedirs(OUT, exist_ok=True)
def setup(samples):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = samples; c.use_denoising = False; c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; sc.render.film_transparent = True; sc.view_settings.view_transform = "Raw"; sc.render.threads_mode = "AUTO"; c.filter_width = 1.0
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; b = [n for n in w.node_tree.nodes if n.type == "BACKGROUND"][0]; b.inputs[0].default_value = (.75, .86, 1, 1); b.inputs[1].default_value = .55
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 3.2; s.angle = math.radians(1.2); o = bpy.data.objects.new("sun", s); sc.collection.objects.link(o)
    cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.clip_end = 50; co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co
    vl = sc.view_layers[0]
    for p in ("diffuse_direct", "diffuse_indirect", "diffuse_color", "glossy_direct", "glossy_indirect", "glossy_color", "emit", "normal", "z", "object_index", "ambient_occlusion"): 
        if hasattr(vl, "use_pass_" + p): setattr(vl, "use_pass_" + p, True)
    g = {}
    for o_ in bpy.data.objects:
        if o_.type == "MESH": k = o_.name if o_.name.startswith(("SK_", "SM_")) else "hair" if o_.name.startswith("hair") else "face" if o_.name.startswith("skin_") and "ody" not in o_.name else o_.name; o_.pass_index = g.setdefault(k, len(g) + 1)
    return o, co, g
def read(p):   # Blender writes one part per pass
    d = {}
    for q in OpenEXR.File(p, separate_channels=True).parts:
        for k, c in q.channels.items(): d[k if k.count(".") > 1 else q.name() + "." + k] = np.asarray(c.pixels, np.float32)
    return d, None
DEPTH = 1.
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055)
def shot(sun, cam, G, az, el, centre, span, px, name, ss=2, ink=1., sunrel=(-.42, .80, .42)):
    sc = bpy.context.scene; a, e = math.radians(az), math.radians(el); d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); cam.location = Vector(centre) + d * 10 * max(1, span / 2); cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    W, H = px; cam.data.ortho_scale = span * max(1, W / H); sc.render.resolution_x, sc.render.resolution_y = W * ss, H * ss
    r = Vector((-math.sin(a), math.cos(a), 0)); f = Vector((math.cos(a), math.sin(a), 0)); L = r * sunrel[0] + f * sunrel[2] + Vector((0, 0, sunrel[1])); sun.rotation_euler = L.to_track_quat("Z", "Y").to_euler()
    im = sc.render.image_settings; im.media_type = "MULTI_LAYER_IMAGE" if hasattr(im, "media_type") else None; im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; sc.render.filepath = OUT + name + ".exr"; bpy.ops.render.render(write_still=True)
    return finish(OUT + name + ".exr", G, (W, H), ss, ink)
def finish(p, G, size, ss, ink):
    D, st = read(p); al = next(v for k, v in D.items() if k.endswith("Combined.A")); g = lambda n: next(np.stack([D[k] for k in (q + ".R", q + ".G", q + ".B")], -1) for q in sorted({k.rsplit(".", 1)[0] for k in D if k.endswith(".R")}) if q.split(".")[-1] == n)
    alb, dd, di = g("Diffuse Color"), g("Diffuse Direct"), g("Diffuse Indirect"); gl = g("Glossy Color") * (g("Glossy Direct") + g("Glossy Indirect")); em = g("Emission"); 
    N = np.stack([next(v for k, v in D.items() if k.endswith("Normal." + c)) for c in "XYZ"], -1); Z = next(v for k, v in D.items() if "Depth" in k); I = np.round(next(v for k, v in D.items() if "Index" in k))
    direct = dd.max(-1) / 1.02; amb = di.max(-1); amb = cv2.GaussianBlur(amb, (0, 0), 1.2 * ss); direct = cv2.bilateralFilter(direct.astype(np.float32), 5, .15, 1.5 * ss)
    face = np.isin(I, [G["face"]]); t = .62 * sm(direct, .10, .30) + .38 * sm(direct, .52, .95); t = np.where(face, sm(direct, .06, .42), t); occ = np.clip(amb / .55, .25, 1.15)
    shade = np.array([.36, .37, .62]) * (.55 + .55 * occ[..., None]); lit = np.array([1.10, 1.03, .93]) * (.88 + .14 * occ[..., None]); k = t[..., None]; term = np.exp(-((t - .35) / .22) ** 2)[..., None] * np.array([.10, .015, -.01]) * np.where(I == G["face"], 1.6, .5)[..., None]
    skinshade = np.array([.70, .50, .56]) * (.62 + .45 * occ[..., None]); isk = np.isin(I, [v for q, v in G.items() if q == "face" or q.startswith("skin_")])[..., None]; shade = np.where(isk, skinshade, shade)
    c = alb * (shade * (1 - k) + lit * k + term) + gl * (.35 + .65 * k) * np.array([1, .98, .94]) + em; c = c / (1 + .10 * c); c = np.clip(srgb(np.clip(c, 0, 1)), 0, 1)
    l = c.mean(-1, keepdims=True); c = np.clip(l + (c - l) * 1.10, 0, 1)
    # ink: silhouette, joins between pieces, then creases
    a8 = al; sil = cv2.dilate(a8, np.ones((3, 3))) - cv2.erode(a8, np.ones((3, 3))); gr = lambda q: np.hypot(cv2.Sobel(q, cv2.CV_32F, 1, 0), cv2.Sobel(q, cv2.CV_32F, 0, 1)); idx = np.zeros_like(I); 
    for ax in (0, 1): idx = np.maximum(idx, (np.abs(I - np.roll(I, 1, ax)) > 0).astype(np.float32))
    Zc = np.where(Z > 1e4, np.median(Z[Z < 1e4]) if (Z < 1e4).any() else 0, Z).astype(np.float32) / DEPTH; lap = np.abs(cv2.Laplacian(Zc, cv2.CV_32F, ksize=3)); px = 1 / ss; n = sum(gr(cv2.GaussianBlur(N[..., i], (0, 0), .8)) for i in range(3)); dz = sm(lap, .012, .05); cr = sm(n, 1.6, 4.2) * .55
    line = np.maximum(np.maximum(idx * .7, dz), np.where(face, 0, cr)); line = cv2.GaussianBlur(line.astype(np.float32), (0, 0), .45 * ss) * 1.15; line = np.maximum(line * .75, np.clip(cv2.GaussianBlur(sil.astype(np.float32), (0, 0), .5 * ss) * 1.2, 0, 1)) * ink
    own = np.clip(c * .32, 0, 1) * .55 + np.array([42, 34, 48]) / 255 * .45 * 1.0; line = np.clip(line, 0, .92)[..., None]; c = c * (1 - line) + own * line; al = np.clip(cv2.GaussianBlur(cv2.dilate(al, np.ones((2, 2))), (0, 0), .4), 0, 1)
    rgba = np.dstack([c * al[..., None], al]).astype(np.float32); rgba = cv2.resize(rgba, size, interpolation=cv2.INTER_AREA); rgba[..., :3] /= np.maximum(rgba[..., 3:], 1e-4); return (np.clip(rgba, 0, 1) * 255).astype(np.uint8)
def on(rgba, bg=(150, 160, 138)): a = rgba[..., 3:] / 255.; return (rgba[..., :3] * a + np.array(bg) * (1 - a)).astype(np.uint8)
def save(p, a): cv2.imwrite(p, cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA if a.shape[2] == 4 else cv2.COLOR_RGB2BGR))
if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=OUT + "mira.blend"); sun, cam, G = setup(int(os.environ.get("SPP", 24))); M = np.load(OUT + "pose.npz"); h = M["head"]; hc = h[:3, :3] @ np.array([.02, 0, 1.50]) + h[:3, 3]; fw = h[:3, 0]; faz = math.degrees(math.atan2(fw[1], fw[0])); fel = math.degrees(math.asin(fw[2])); w = sys.argv[1:] or ["face", "full"]; s = int(os.environ.get("PX", 560))
    if "face" in w: save(OUT + "face.png", np.hstack([on(shot(sun, cam, G, faz + a, fel + e, hc, .36, (s, s), f"f{i}")) for i, (a, e) in enumerate(((0, 0), (-42, 4), (-90, 0)))]))
    if "body" in w: save(OUT + "body.png", np.hstack([on(shot(sun, cam, G, -50, 25, c, sp_, (s, s), f"b{i}")) for i, (c, sp_) in enumerate((((0, 0, .98), .62), ((0, 0, .55), .75), ((.2, .15, .2), .75)))]))
    if "full" in w: r = shot(sun, cam, G, -50, 40, (.12, 0, .74), 1.75, (int(s * 2.0), int(s * 1.7)), "full"); save(OUT + "full_a.png", r); save(OUT + "full.png", on(r))
