"""Shared pieces for the world art: noise, meshes, painted materials, light, camera and rendering.

One metre is 80 game units. X runs right, Y away from the camera, Z up. Game (x, y) is world (x / 80, -y / 80).
"""
import math, os
import bpy, cv2, numpy as np
import OpenEXR

UNIT = 80.0
ELEV = math.radians(40)
# Towards the sun, shared with the heroes' shader (there Y is up and Z is towards the camera).
SUN = np.array([-0.42, -0.42, 0.80]); SUN = SUN / np.linalg.norm(SUN)
TEX = os.environ.get("WORLD_TEX", "/home/user/tex")
rng = np.random.default_rng(7)


def srgb(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)


# ---------------------------------------------------------------- noise
_tab = np.random.default_rng(99).random((256, 256))


def noise(x, y, scale=1.0, octaves=3, seed=0):
    """Smooth value noise in 0..1."""
    x, y = np.asarray(x, float) / scale + seed * 17.3, np.asarray(y, float) / scale + seed * 9.1
    out, amp, total = 0.0, 1.0, 0.0
    for _ in range(octaves):
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = _tab[i % 256, j % 256], _tab[(i + 1) % 256, j % 256]
        c, d = _tab[i % 256, (j + 1) % 256], _tab[(i + 1) % 256, (j + 1) % 256]
        out = out + amp * ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v)
        total += amp
        amp, x, y = amp * 0.5, x * 2.03 + 5.2, y * 2.03 + 1.7
    return out / total


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- meshes
class Soup:
    """Collects many small shapes into one object, which keeps Blender quick."""

    def __init__(self):
        self.v, self.f, self.n = [], [], 0

    def add(self, verts, faces):
        self.v.append(np.asarray(verts, float))
        self.f.extend([[i + self.n for i in f] for f in faces])
        self.n += len(verts)

    def build(self, name, material, bevel=0.0, smooth_shade=False):
        if not self.v:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(self.v), [], self.f)
        return finish(me, name, material, bevel, smooth_shade)


def finish(me, name, material, bevel=0.0, smooth_shade=False):
    me.materials.append(material)
    if smooth_shade:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 2, "ANGLE", math.radians(35)
    return ob


def tris(name, verts, faces, material, smooth_shade=False):
    """A big mesh of equal-sized faces straight from arrays."""
    verts, faces = np.asarray(verts, np.float32), np.asarray(faces, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel())
    k = faces.shape[1]
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    return finish(me, name, material, 0, smooth_shade)


def rot(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def hull(points):
    from scipy.spatial import ConvexHull
    points = np.asarray(points, float)
    h = ConvexHull(points)
    # Merge coplanar triangles into the flat facets a mason would leave.
    groups = {}
    for tri, eq in zip(h.simplices, h.equations):
        groups.setdefault(tuple(np.round(eq, 3)), (eq, set()))[1].update(tri)
    faces = []
    for eq, idx in groups.values():
        idx = np.array(sorted(idx)); p = points[idx]; c = p.mean(0); n = eq[:3]
        u = p[0] - c; u /= np.linalg.norm(u); w = np.cross(n, u)
        faces.append(list(idx[np.argsort(np.arctan2((p - c) @ w, (p - c) @ u))]))
    return points, faces


def block(soup, center, size, r=None, chip=0.12, wobble=0.02):
    """A dressed stone: a box with worn corners, a few of them broken off."""
    size = np.asarray(size, float); pts = []
    m = size.min()
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = np.array([sx, sy, sz]); corner = s * size / 2 + rng.uniform(-wobble, wobble, 3) * m
                cut = m * (rng.uniform(1.5, 3.2) * chip if rng.random() < 0.22 else rng.uniform(0.1, 0.5) * chip)
                for a in range(3):
                    p = corner.copy(); p[a] -= s[a] * cut * rng.uniform(0.6, 1.5); pts.append(p)
    v, f = hull(pts)
    soup.add((v @ r.T if r is not None else v) + np.asarray(center), f)


def leaves(name, pos, normal, size, material, shape="ivy", down=None):
    """One small folded leaf per position, facing roughly along its normal."""
    pos, normal = np.asarray(pos, float), np.asarray(normal, float)
    n = len(pos)
    size = np.broadcast_to(np.asarray(size, float), n)[:, None, None]
    normal = normal + rng.normal(0, 0.38, (n, 3)); normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    d = np.tile([0, 0, -1.0], (n, 1)) if down is None else np.asarray(down, float)
    d = d + rng.normal(0, 0.45, (n, 3))
    d -= (d * normal).sum(1, keepdims=True) * normal; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    s = np.cross(d, normal)
    if shape == "ivy":
        out = np.array([[0, -.45], [.38, -.5], [.3, -.12], [.6, .08], [.24, .2], [0, .75]])
    elif shape == "round":
        out = np.array([[0, -.5], [.3, -.38], [.42, 0], [.33, .33], [.16, .52], [0, .66]])
    else:  # long
        out = np.array([[0, -.6], [.13, -.35], [.2, 0], [.16, .35], [.08, .6], [0, .85]])
    k = len(out)
    right = np.c_[out, np.abs(out[:, 0]) * 0.35]
    left = right[1:-1] * [-1, 1, 1]
    local = np.r_[right, left]
    v = pos[:, None] + size * (local[None, :, :1] * s[:, None] + local[None, :, 1:2] * d[:, None] + local[None, :, 2:] * normal[:, None])
    f = []
    for i in range(k - 2):  # fan from the stalk, folded along the middle
        f.append([0, i + 1, i + 2])
        a, b = k + i, k + i + 1
        f.append([0, b if i + 2 < k - 1 else k - 1, a])
    f = np.array(f)
    faces = (f[None] + np.arange(n)[:, None, None] * len(local)).reshape(-1, 3)
    return tris(name, v.reshape(-1, 3), faces, material)


def grass(name, pos, height, material, blades=6):
    pos = np.repeat(np.asarray(pos, float), blades, 0); n = len(pos)
    h = np.repeat(np.broadcast_to(np.asarray(height, float), n // blades), blades) * rng.uniform(.55, 1.15, n)
    a = rng.uniform(0, 2 * math.pi, n); lean = rng.uniform(.15, .75, n) * h; w = h * 0.13 + 0.006
    d = np.c_[np.cos(a), np.sin(a), np.zeros(n)]; s = np.c_[-np.sin(a), np.cos(a), np.zeros(n)]
    pos = pos + d * rng.uniform(0, .035, n)[:, None]
    up = np.array([0, 0, 1.0])
    mid = pos + d * (lean * .35)[:, None] + up * (h * .6)[:, None]
    v = np.stack([pos - s * w[:, None], pos + s * w[:, None], mid + s * w[:, None] * .8, mid - s * w[:, None] * .8,
                  pos + d * lean[:, None] + up * h[:, None]], 1)
    f = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]])
    return tris(name, v.reshape(-1, 3), (f[None] + np.arange(n)[:, None, None] * 5).reshape(-1, 3), material)


# ---------------------------------------------------------------- painted textures and materials
def painted(name, kind="diff"):
    """A photographed CC0 stone, boiled down to brush-like patches of light and dark."""
    out = f"/tmp/world-tex/{name}_{kind}.png"
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im = cv2.imread(f"{TEX}/{name}_{kind}.jpg")
        im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)
        if kind == "diff":
            g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
            g = g - cv2.GaussianBlur(cv2.copyMakeBorder(g, 200, 200, 200, 200, cv2.BORDER_WRAP), (0, 0), 70)[200:-200, 200:-200]
            g = np.clip(127 + g / g.std() * 44, 0, 255).astype(np.uint8)
            big = cv2.copyMakeBorder(g, 40, 40, 40, 40, cv2.BORDER_WRAP)
            big = cv2.cvtColor(big, cv2.COLOR_GRAY2BGR)
            for _ in range(2):
                big = cv2.pyrMeanShiftFiltering(big, 7, 26)
                big = cv2.medianBlur(big, 7)
            im = big[40:-40, 40:-40]
        cv2.imwrite(out, im)
    return bpy.data.images.load(out, check_existing=True)


class Nodes:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.t = self.m.node_tree; self.t.nodes.clear()

    def __call__(self, kind, _out=0, _set=None, **inputs):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in inputs.items():
            s = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n.outputs[_out]

    def math(self, op, a, b=0.0, clamp=False):
        return self("Math", _set={"operation": op, "use_clamp": clamp}, i0=a, i1=b)

    def ramp(self, fac, stops, mode="LINEAR"):
        n = self.t.nodes.new("ShaderNodeValToRGB"); e = n.color_ramp.elements
        n.color_ramp.interpolation = mode
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, (srgb(c) if isinstance(c, str) else (c, c, c, 1))
        self.t.links.new(fac, n.inputs[0])
        return n.outputs[0]

    def mix(self, fac, a, b, mode="MIX"):
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type, n.blend_type, n.clamp_result = "RGBA", mode, False
        for i, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[2]

    def island(self):
        return self("NewGeometry", _out="Random Per Island")

    def done(self, shader, ident=None):
        self.t.links.new(shader, self.t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        n = self.t.nodes.new("ShaderNodeOutputAOV"); n.aov_name = "ident"
        self.t.links.new(ident if ident is not None else self.island(), n.inputs["Value"])
        return self.m


def stone(name, tones=("#5c5a69", "#85818b", "#a9a3a0", "#cdc4b4"), moss=0.5, scan="rock_boulder_dry", size=0.55, ink=1.0, floor=False):
    """Painted stone: patches of tone, light worn edges, cool dark joints, moss where water would sit."""
    n = Nodes(name)
    pos = n("NewGeometry", _out="Position"); isl = n.island()
    # Each stone looks at its own part of the scan.
    shift = n("CombineXYZ", X=n.math("MULTIPLY", isl, 37.0), Y=n.math("MULTIPLY", isl, 91.0), Z=n.math("MULTIPLY", isl, 53.0))
    at = n("VectorMath", _set={"operation": "ADD"}, i0=n("VectorMath", _set={"operation": "SCALE"}, i0=pos, Scale=size), i1=shift)
    def tex(img, data=False):
        o = n("TexImage", _set={"image": img, "projection": "BOX", "projection_blend": 0.25}, Vector=at)
        if data: img.colorspace_settings.name = "Non-Color"
        return o
    grain = tex(painted(scan))
    big = n("TexNoise", Vector=at, Scale=1.7, Detail=3.0, Roughness=0.55)
    tone = n.math("ADD", n.math("MULTIPLY", grain, 0.55), n.math("MULTIPLY", big, 0.55))
    tone = n.math("ADD", tone, n.math("MULTIPLY", n.math("SUBTRACT", isl, 0.5), 0.34))
    col = n.ramp(tone, [(0.22, tones[0]), (0.45, tones[1]), (0.66, tones[2]), (0.92, tones[3])])
    # A few stones lean warm, a few cool.
    hue = n.ramp(n.math("FRACT", n.math("MULTIPLY", isl, 7.31)), [(0.0, "#c9cbe6"), (0.4, "#e6e2e4"), (0.7, "#f0e6d6"), (1.0, "#dfe6d2")])
    col = n.mix(0.75, col, hue, "MULTIPLY")
    # Worn edges catch light: the bevelled normal differs from the true one there.
    soft = n("Bevel", _set={"samples": 4}, Radius=0.035)
    edge = n.math("SUBTRACT", 1.0, n("VectorMath", _out="Value", _set={"operation": "DOT_PRODUCT"}, i0=soft, i1=n("NewGeometry", _out="Normal")))
    edge = n.math("MULTIPLY", n.math("MULTIPLY", edge, 3.2, True), n.ramp(big, [(0.35, 0.15), (0.6, 1.0)]))
    col = n.mix(n.math("MULTIPLY", edge, 0.55), col, srgb("#e9dfca"))
    ao = n("AmbientOcclusion", _out="AO", _set={"samples": 6}, Distance=0.30)
    joint = n.ramp(ao, [(0.25, 1.0), (0.85, 0.0)])
    col = n.mix(n.math("MULTIPLY", joint, 0.75), col, n.mix(1.0, col, srgb("#7d74a0"), "MULTIPLY"))
    if moss:
        up = n("SeparateXYZ", _out="Z", Vector=n("NewGeometry", _out="Normal"))
        patch = n("TexNoise", Vector=pos, Scale=1.5, Detail=5.0, Roughness=0.62)
        m = n.math("ADD", n.math("ADD", patch, n.math("MULTIPLY", joint, 0.16)), n.math("MULTIPLY", up, 0.10 if floor else 0.17))
        m = n.math("ADD", m, n.math("MULTIPLY", n.math("SUBTRACT", grain, 0.5), 0.18))
        edge0 = 0.98 - 0.36 * moss
        mask = n.ramp(m, [(edge0, 0.0), (edge0 + 0.025, 1.0)])
        green = n.ramp(n("TexNoise", Vector=pos, Scale=7.0, Detail=3.0), [(0.3, "#4f6b2c"), (0.5, "#7a9438"), (0.68, "#a5b54c")])
        col = n.mix(n.math("MULTIPLY", mask, 0.88), col, green)
    height = n.math("ADD", n.math("MULTIPLY", grain, 0.6), n.math("MULTIPLY", n("TexNoise", Vector=at, Scale=6.0, Detail=4.0), 0.5))
    if moss:
        height = n.math("ADD", height, n.math("MULTIPLY", mask, 0.8))
    carved = n("NormalMap", Strength=0.35, Color=tex(painted(scan, "nor_gl"), True))
    bump = n("Bump", Strength=0.55, Distance=0.022, Height=height, Normal=carved)
    return n.done(n("BsdfDiffuse", Color=col, Roughness=0.6, Normal=bump))


def foliage(name, stops=("#33552f", "#55802f", "#86a83a", "#b9cc55"), glow=0.35):
    n = Nodes(name); isl = n.island()
    pos = n("NewGeometry", _out="Position")
    t = n.math("ADD", n.math("MULTIPLY", isl, 0.55), n.math("MULTIPLY", n("TexNoise", Vector=pos, Scale=1.1, Detail=2.0), 0.5))
    col = n.ramp(t, [(0.2, stops[0]), (0.45, stops[1]), (0.66, stops[2]), (0.9, stops[3])])
    s = n("MixShader", Fac=glow, i1=n("BsdfDiffuse", Color=col), i2=n("BsdfTranslucent", Color=col))
    return n.done(s)


def plain(name, color, rough=0.6, metal=0.0, emit=0.0, noise_amt=0.12):
    n = Nodes(name)
    v = n("TexNoise", Vector=n("NewGeometry", _out="Position"), Scale=4.0, Detail=4.0)
    c = n.mix(noise_amt * 2, srgb(color), n.ramp(v, [(0.3, "#777788"), (0.7, "#ffffff")]), "MULTIPLY")
    b = n("BsdfPrincipled", Base_Color=c, Roughness=rough, Metallic=metal, Emission_Color=srgb(color), Emission_Strength=emit)
    return n.done(b)


def crystal(name, deep="#0f8f9c", mid="#38d3d6", light="#d2fff6", emit=0.55):
    """Facets painted by which way they face, with a glow from inside."""
    n = Nodes(name)
    g = n("NewGeometry", _out="Normal")
    d = n("VectorMath", _out="Value", _set={"operation": "DOT_PRODUCT"}, i0=g, i1=tuple(SUN))
    streak = n("TexNoise", Vector=n("VectorMath", _set={"operation": "MULTIPLY"}, i0=n("NewGeometry", _out="Position"), i1=(5, 5, 1.4)), Scale=1.6, Detail=2.0)
    t = n.math("ADD", n.math("MULTIPLY", d, 0.42), n.math("MULTIPLY", streak, 0.75))
    col = n.ramp(t, [(0.12, deep), (0.42, mid), (0.72, light)])
    b = n("BsdfPrincipled", Base_Color=col, Roughness=0.15, Emission_Color=col, Emission_Strength=emit)
    # Every facet gets its own line.
    ident = n("VectorMath", _out="Value", _set={"operation": "DOT_PRODUCT"}, i0=n("NewGeometry", _out="True Normal"), i1=(0.31, 0.57, 0.43))
    return n.done(b, ident)


# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"
    s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("sky"); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = srgb("#b3c1ec"); bg.inputs[1].default_value = 0.72
    L = bpy.data.lights.new("sun", "SUN"); L.energy, L.angle, L.color = 4.7, math.radians(1.0), srgb("#ffeabc")[:3]
    ob = bpy.data.objects.new("sun", L); s.collection.objects.link(ob)
    from mathutils import Vector
    ob.rotation_euler = Vector(SUN).to_track_quat("Z", "Y").to_euler()
    vl = s.view_layers[0]
    vl.use_pass_normal = vl.use_pass_z = True
    a = vl.aovs.add(); a.name, a.type = "ident", "VALUE"
    return s


def shoot(path, center, width_m, height_m, px_per_m, samples=32, transparent=False, z=0.0):
    """Orthographic picture whose middle is the ground point `center`. height_m is measured on the screen."""
    s = bpy.context.scene
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.clip_end = 200
    ob = bpy.data.objects.new("cam", cam); s.collection.objects.link(ob); s.camera = ob
    ob.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
    ob.location = (center[0], center[1] - 60 * math.cos(ELEV), z + 60 * math.sin(ELEV))
    w, h = round(width_m * px_per_m), round(height_m * px_per_m)
    cam.sensor_fit = "HORIZONTAL"; cam.ortho_scale = width_m
    r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent = transparent; r.use_persistent_data = True
    c = s.cycles; c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.04
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"; c.max_bounces, c.diffuse_bounces = 4, 2
    c.sample_clamp_indirect = 3.0; c.pixel_filter_type = "BLACKMAN_HARRIS"
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    r.image_settings.color_depth = "16"; r.filepath = path
    bpy.ops.render.render(write_still=True)


def read(path):
    ch = {}
    with OpenEXR.File(path, separate_channels=True) as f:
        for part in f.parts:
            for k, v in part.channels.items():
                ch[k.split(".", 1)[1]] = v.pixels.astype(np.float32)
    return ch


def develop(path, line=1.0, px=1.0):
    """Turns a render into the finished picture: ink lines, a touch of colour grading. Returns BGRA 8-bit."""
    ch = read(path)
    rgb = np.dstack([ch[f"Combined.{c}"] for c in "BGR"]); a = np.clip(ch["Combined.A"], 0, 1)
    rgb = np.where(a[..., None] > 1e-3, rgb / np.maximum(a, 1e-3)[..., None], 0)
    nrm = np.dstack([ch[f"Normal.{c}"] for c in "XYZ"]); z = np.minimum(ch["Depth.Z" if "Depth.Z" in ch else "Depth.V"], 100.0)
    ident = ch[next(k for k in ch if k.startswith("ident"))]
    def step(im):
        im = im if im.ndim == 3 else im[..., None]
        k = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
        im = np.ascontiguousarray(im.astype(np.float32))
        hi, lo = cv2.dilate(im, k), cv2.erode(im, k)
        d = hi - lo
        return d.sum(2) if d.ndim == 3 else d
    # A flat floor seen at 40 degrees already changes depth from row to row, so the threshold allows for it.
    form = smooth(0.55, 1.3, step(nrm)) * 0.40
    part = smooth(0.03, 0.16, step(ident)) * 0.42
    sil = smooth(0.10, 0.35, step(z)) * 0.80
    ink = np.maximum(np.maximum(form, part), sil) * line
    if px > 1.4:
        ink = np.maximum(ink, cv2.GaussianBlur(ink, (0, 0), 0.6 * px) * 1.1)
    ink = np.clip(ink, 0, 0.9)[..., None]
    col = np.clip(rgb, 0, None)
    col = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 1e-6), 1 / 2.4) - 0.055)
    dark = np.array([0x30, 0x22, 0x2A]) / 255.0
    col = col * (1 - ink) + (col * 0.30 + dark * 0.55) * ink
    lum = col.mean(2, keepdims=True); col = lum + (col - lum) * 1.14
    return (np.clip(np.dstack([col, a]), 0, 1) * 255 + 0.5).astype(np.uint8)
