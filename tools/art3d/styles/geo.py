"""The street rebuilt from simple solids, with the Lancer, rendered as passes: what each point is (role), its light,
depth, facing and height.    python geo.py <town|dream|slant> <out_dir> [width]
"""
import sys, os, math
import numpy as np, bpy
from mathutils import Vector, Matrix

MIRA = os.environ.get("MIRA", "/tmp/mira")
kind, out = sys.argv[1], sys.argv[2]; width = int(sys.argv[3]) if len(sys.argv) > 3 else 1600
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(5)
ROLES = ["sky", "ground", "ground2", "wall", "wall2", "wall3", "roof", "trim", "hole", "accent", "stair", "leaf", "trunk",
         "glow", "stone", "crystal", "far", "hskin", "hhair", "hcloth", "hgear", "hspear", "path"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
soups = {}


def add(role, verts, faces, lean=0.0, base=0.0):  # "role#flag" groups cast no shadow
    v = np.array(verts, float)
    if kind == "slant" and lean:
        v[:, 0] += lean * np.maximum(v[:, 2] - base, 0)
    s = soups.setdefault(role, ([], [], [0]))
    s[0].append(v); s[1].extend([[i + s[2][0] for i in f] for f in faces]); s[2][0] += len(v)


BOXF = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def box(role, c, size, lean=0.0, rz=0.0):
    h = np.array(size) / 2
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h
    if rz:
        ca, sa = math.cos(rz), math.sin(rz); v = v @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
    add(role, v + c, BOXF, lean)


def prism(role, x, y, z0, z1, r0, r1, k=4, turn=math.pi / 4, lean=0.0):
    t = np.arange(k) * 2 * math.pi / k + turn
    ring = lambda r, z: np.c_[x + r * np.cos(t), y + r * np.sin(t), np.full(k, z)]
    add(role, np.r_[ring(r0, z0), ring(max(r1, .002), z1)],
        [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)] + [list(range(k - 1, -1, -1)), list(range(k, 2 * k))], lean)


def dome(role, x, y, z, r, k=20, sy=1.0, lean=0.0):
    for i in range(7):
        a, b = i / 7 * math.pi / 2, (i + 1) / 7 * math.pi / 2
        prism(role, x, y, z + r * sy * math.sin(a), z + r * sy * math.sin(b), r * math.cos(a), r * math.cos(b), k, 0, lean)


def arch_wall(role, face, at, a, b, z0, z1, openings, t=.4, lean=0.0, reveal="hole"):
    """A wall with round-headed openings: (middle, width, sill, springing). face 'x' runs along x at y=at."""
    def put(r, u0, u1, lo0, lo1, hi, d=0.0, th=t):
        v = []
        for u, lo in ((u0, lo0), (u1, lo1)):
            for dep in (-th / 2, th / 2):
                for z in (lo, hi):
                    v.append((u, at + dep + d, z) if face == "x" else (at + dep + d, u, z))
        add(r, v, BOXF, lean)
    u = a
    for m, w, sill, spring in sorted(openings):
        r = w / 2
        if m - r > u: put(role, u, m - r, z0, z0, z1)
        if sill > z0: put(role, m - r, m + r, z0, z0, sill)
        n = 14
        for i in range(n):
            u0, u1 = m - r + w * i / n, m - r + w * (i + 1) / n
            c0, c1 = spring + math.sqrt(max(r * r - (u0 - m) ** 2, 0)), spring + math.sqrt(max(r * r - (u1 - m) ** 2, 0))
            put(role, u0, u1, c0, c1, z1)
        u = m + r
    if b > u: put(role, u, b, z0, z0, z1)


def backing(face, at, m, w, sill, spring, role="hole", depth=.45, into=1, lean=0.0):
    """What is seen through an opening."""
    c = (m, at + into * depth, (sill + spring + w / 2) / 2) if face == "x" else (at + into * depth, m, (sill + spring + w / 2) / 2)
    s = (w + .1, .05, spring + w / 2 - sill) if face == "x" else (.05, w + .1, spring + w / 2 - sill)
    box(role, c, s, lean)


def stairs(role, x, y, z, n, dx, dy, rise=.22, width=1.4, solid=True):
    for i in range(n):
        h = rise * (i + 1)
        cx, cy = x + dx * (i + .5), y + dy * (i + .5)
        sx, sy = (abs(dx) + .01, width) if dx else (width, abs(dy) + .01)
        box(role, (cx, cy, z + (h / 2 if solid else h - rise / 2)), (sx, sy, h if solid else rise))


def windows(face, at, us, z, w, into, lit=False, lean=0.0):
    for u in us:
        c = lambda du, dz, d: (u + du, at + d, z + dz) if face == "x" else (at + d, u + du, z + dz)
        s = lambda a, b, d: (a, d, b) if face == "x" else (d, a, b)
        box("glow" if lit else "hole", c(0, 0, -into * .02), s(w, w * 1.35, .06), lean)
        prism_r = w / 2
        for i in range(10):
            a0, a1 = i / 10 * math.pi, (i + 1) / 10 * math.pi
            v = []
            for a in (a0, a1):
                for d in (-into * .02 - .03, -into * .02 + .03):
                    for zz in (w * .675, w * .675 + prism_r * math.sin(a)):
                        p = c(prism_r * math.cos(a), zz, d); v.append(p)
            add("glow" if lit else "hole", v, BOXF, lean)
        box("trim", c(0, -w * .72, -into * .08), s(w * 1.3, .1, .18), lean)


def round_tree(x, y, h=2.2, r=.8):
    prism("trunk", x, y, 0, h, .12, .08, 8)
    dome("leaf", x, y, h + r * .7, r, 16); 
    for i in range(7):
        a, b = -i / 7 * math.pi / 2, -(i + 1) / 7 * math.pi / 2
        prism("leaf", x, y, h + r * .7 + r * math.sin(b), h + r * .7 + r * math.sin(a), r * math.cos(b), r * math.cos(a), 16, 0)


def cone_tree(x, y, h=3.0):
    prism("trunk", x, y, 0, .5, .1, .1, 6); prism("leaf", x, y, .45, h, .65, 0, 7, 0)


def lamp(x, y):
    prism("hole", x, y, 0, 2.6, .06, .04, 8); box("hole", (x + .2, y, 2.6), (.45, .05, .05))
    prism("glow", x + .42, y, 2.16, 2.48, .13, .16, 4); prism("accent", x + .42, y, 2.48, 2.72, .24, 0, 4)


def guardian(x, y, s=1.0):
    def b(c, size, rz=0.0): box("stone", (x + c[0] * s, y + c[1] * s, c[2] * s), tuple(v * s for v in size), 0, rz)
    b((0, 0, 1.55), (1.5, .9, 1.1)); b((0, -.05, .8), (.8, .65, .6), .2); b((0, -.35, 2.3), (.65, .6, .55))
    for sx in (-1, 1):
        b((sx * 1.0, 0, 1.9), (.75, .75, .7), sx * .4); b((sx * 1.15, -.15, 1.15), (.45, .45, .9)); b((sx * 1.2, -.4, .42), (.75, .75, .7), sx * .2)
        b((sx * .42, .05, .3), (.55, .65, .6)); box("glow", (x + sx * .16 * s, y - .67 * s, 2.34 * s), (.14 * s, .05, .09 * s))
    for dx, h in ((-.35, .7), (.05, 1.0), (.42, .6)):
        prism("crystal", x + dx * s, y + .2 * s, 2.05 * s, (2.05 + h) * s, .17 * s, 0, 4)
    prism("crystal", x, y - .5 * s, 1.55 * s, 1.95 * s, .14 * s, 0, 4); prism("crystal", x, y - .5 * s, 1.15 * s, 1.55 * s, 0.002, .14 * s, 4)


# ------------------------------------------------------------ the street
dream = kind == "dream"
# Paving: big square slabs, and a path leading to the gate.
for i in range(-9, 9):
    for j in range(-14, 6):
        x, y = i * 1.2, j * 1.2
        if dream and (x < -4.6 or x > 4.9) and y > -13: continue
        on_path = -1.3 < x < 1.1
        box("path" if on_path else "ground" if (i + j) % 2 else "ground2", (x + .6, y + .6, -.15), (1.19, 1.19, .3))
if not dream:
    box("ground2", (0, 0, -.5), (70, 70, .3))
# Left: a tall house with an arched door and a balcony, its face turned to the street.
lx = -4.6
arch_wall("wall", "y", lx, -10.6, -5.4, 0, 6.2, [(-8.0, 1.3, 0, 1.8)], lean=.05)
backing("y", lx, -8.0, 1.3, 0, 1.8, "hole", into=-1, lean=.05)
box("wall", (lx - 2.2, -8.0, 3.1), (4.0, 5.2, 6.2), .05)
windows("y", lx + .22, (-9.6, -8.0, -6.4), 4.3, .62, -1, lean=.05)
box("trim", (lx + .1, -8.0, 6.3), (.75, 5.5, .22), .05)
box("accent", (lx + .55, -8.0, 3.1), (.75, 2.4, .16), .05)
for y in np.arange(-9.1, -6.8, .28): box("trim", (lx + .88, y, 3.45), (.06, .06, .6), .05)
box("trim", (lx + .88, -8.0, 3.78), (.1, 2.4, .08), .05)
prism("roof", lx - 1.9, -8.0, 6.4, 8.9, 3.6, 0, 4, math.pi / 4, .05)
# Left, further: a narrow tower with a dome.
arch_wall("wall2", "x", -3.0, -6.9, -4.3, 0, 7.6, [(-5.6, 1.1, 0, 1.7), (-5.6, .7, 4.0, 4.9)], lean=-.06)
backing("x", -3.0, -5.6, 1.1, 0, 1.7, lean=-.06); backing("x", -3.0, -5.6, .7, 4.0, 4.9, "glow", lean=-.06)
box("wall2", (-5.6, -1.9, 3.8), (2.6, 1.8, 7.6), -.06)
box("trim", (-5.6, -2.2, 7.7), (2.95, 2.7, .2), -.06)
if kind == "slant": prism("roof", -5.6 - .46, -2.2, 7.8, 11.4, 1.5, 0, 4, math.pi / 4, -.06)
else: dome("roof", -5.6, -2.2, 7.8, 1.25, sy=1.25); prism("accent", -5.6, -2.2, 9.3, 10.1, .08, 0, 6)
# Right: stairs up to an arcade, and a bridge to the far tower.
rx = 4.9
arch_wall("wall3", "y", rx, -10.2, -3.0, 0, 3.0, [(-8.6, 1.5, 0, 1.45), (-6.5, 1.5, 0, 1.45), (-4.4, 1.5, 0, 1.45)], lean=-.04)
for m in (-8.6, -6.5, -4.4): backing("y", rx, m, 1.5, 0, 1.45, "hole", .9, 1, -.04)
box("wall3", (rx + 2.4, -6.6, 1.5), (2.9, 7.2, 3.0), -.04)
box("trim", (rx + .1, -6.6, 3.08), (.8, 7.4, .18), -.04)
arch_wall("wall", "y", rx + 1.2, -9.4, -3.6, 3.1, 6.1, [(-8.0, 1.0, 3.1, 4.3), (-6.0, 1.0, 3.6, 4.5), (-4.6, .8, 3.6, 4.5)], lean=-.04)
for m, w, s in ((-8.0, 1.0, 3.1), (-6.0, 1.0, 3.6), (-4.6, .8, 3.6)): backing("y", rx + 1.2, m, w, s, 4.4, "glow" if m == -6.0 else "hole", .4, 1, -.04)
box("wall", (rx + 2.9, -6.5, 4.6), (2.4, 5.8, 3.0), -.04)
prism("roof", rx + 2.6, -6.5, 6.15, 8.2, 3.4, 0, 4, math.pi / 4, -.04)
stairs("stair", 2.5, -2.3, 0, 14, .24, 0, .22, 1.3)
box("stair", (6.6, -2.3, 1.5), (1.6, 1.3, 3.1))
# The gate across the far end, and the guardian beside it.
gy = 1.6
arch_wall("wall2", "x", gy, -3.4, 3.4, 0, 6.0, [(0, 3.2, 0, 3.0)], 1.0)
arch_wall("trim", "x", gy - .56, -2.0, 2.0, 0, 4.9, [(0, 3.2, 0, 3.0)], .12)
box("trim", (0, gy, 6.12), (7.2, 1.35, .24))
for sx in (-1, 1):
    box("wall", (sx * 3.6, gy, 3.6), (1.1, 1.2, 7.2)); prism("roof", sx * 3.6, gy, 7.2, 9.0 if kind != "slant" else 10.2, .92, 0, 4)
    box("accent", (sx * 2.4, gy - .66, 3.9), (.8, .06, 2.2)); prism("trim", sx * 2.4, gy - .7, 2.6, 2.8, 0.002, .4, 3, math.pi / 2)
box("wall2", (-6.4, gy + .6, 1.7), (4.4, .8, 3.4)); box("wall2", (6.4, gy + .6, 1.7), (4.4, .8, 3.4))
prism("crystal", 0, gy, 6.25, 7.6, .45, 0, 4)
guardian(2.55, -.4, 1.05)
# Market stall.
sx_, sy_ = -3.1, -6.2
for px in (-.9, .9):
    for py in (-.5, .5): box("trunk", (sx_ + px, sy_ + py, 1.05), (.08, .08, 2.1))
box("trim", (sx_, sy_, .75), (2.0, 1.1, .12)); box("wall3", (sx_, sy_ - .5, .4), (2.0, .08, .7))
for i in range(8):
    u = sx_ - 1.14 + i * .325
    add("accent" if i % 2 else "trim", [(u, sy_ - .9, 1.95), (u + .325, sy_ - .9, 1.95), (u + .325, sy_ + .7, 2.55), (u, sy_ + .7, 2.55),
                                         (u, sy_ - .9, 1.9), (u + .325, sy_ - .9, 1.9), (u + .325, sy_ + .7, 2.5), (u, sy_ + .7, 2.5)],
        [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])
for i in range(16): prism(("accent", "glow", "leaf")[i % 3], sx_ - .8 + (i % 6) * .3, sy_ - .2 + (i // 6) * .25, .81, .99, .1, .06, 8)
for x, y in ((3.9, -9.6), (-3.6, -10.3), (3.1, -1.0), (-3.0, -1.2)): lamp(x, y)
round_tree(-3.5, -3.9, 2.0, .85); round_tree(3.9, -3.0 if not dream else -1.4, 1.5, .55)
for x, y, h in ((4.3, -10.6, 2.4), (4.55, -9.9, 1.7), (-4.2, -4.6, 2.0), (-4.4, -11.2, 2.2)): cone_tree(x, y, h)
for x, y in ((2.4, -6.9), (2.9, -6.7), (2.65, -6.85)): prism("trunk", x, y, 0, .7 if x != 2.65 else 1.2, .26, .26, 12)
# Flags strung across the street.
for row, (yy, z) in enumerate(((-6.0, 5.6), (-2.6, 6.4))):
    for i in range(22):
        t = (i + .5) / 22; x = -4.5 + 9.6 * t; zz = z - .8 * math.sin(math.pi * t)
        add(("accent" if i % 3 == 0 else "trim" if i % 3 == 1 else "crystal") + "#flag", [(x - .17, yy, zz), (x + .17, yy, zz), (x, yy, zz - .42)], [[0, 1, 2]])
        x1, z1 = x + 9.6 / 22, z - .8 * math.sin(math.pi * (i + 1.5) / 22)
        if i < 21: add("hole", [(x, yy, zz + .02), (x1, yy, z1 + .02), (x1, yy, z1 + .005), (x, yy, zz + .005)], [[0, 1, 2, 3]])
# Behind the gate: the rest of the town.
for i in range(46):
    x = rng.uniform(-30, 30); y = rng.uniform(9, 36); h = rng.uniform(3, 9) + max(0, y - 16) * .25
    if dream and abs(x) < 3: continue
    w = rng.uniform(1.6, 3.6); r = ("far", "far", "wall2")[i % 3]; base = 0 if not dream else rng.uniform(-6, 1)
    box(r, (x, y, base + h / 2), (w, w, h), .03 * (-1) ** i)
    if i % 3 == 0: dome("roof", x + (.03 * (-1) ** i * h if kind == "slant" else 0), y, base + h, w * .55)
    else: prism("roof", x + (.03 * (-1) ** i * h if kind == "slant" else 0), y, base + h, base + h + w * (1.6 if kind == "slant" else .8), w * .76, 0, 4)
    windows("x", y - w / 2 - .02, (x,), base + h - 1.2, .5, 1)
if dream:
    for x, y, z, s in ((-9, 4, 6.5, 2.2), (9.5, 6, 9.0, 2.8), (-4, 14, 12.5, 2.0), (5.5, -1, 9.4, 1.2), (-8.5, -5, 9.8, 1.0), (13, 0, 3.5, 2.0)):
        box("wall2", (x, y, z), (s, s, s * .35)); prism("wall3", x, y, z - s * 1.3, z - s * .17, 0.002, s * .7, 4)
        arch_wall("wall", "x", y, x - s * .35, x + s * .35, z + s * .17, z + s, [(x, s * .36, z + s * .17, z + s * .5)], s * .3)
        prism("roof", x, y, z + s, z + s * 1.7, s * .5, 0, 4)
    stairs("stair", -9, 4, 6.8, 18, .42, .1, .2, .9, False)
    for x in (-7.5, 7.8):
        for y in (-9, -3, 3): prism("wall3", x, y, -12, -.2, .5, .7, 4); box("trim", (x, y, -.1), (1.3, 1.3, .2))

for role, (vs, fs, _) in soups.items():
    me = bpy.data.meshes.new(role); me.from_pydata(np.concatenate(vs), [], fs); me.validate()
    ob = bpy.data.objects.new(role, me); sc.collection.objects.link(ob)
    if role.endswith("#flag"): ob.visible_shadow = False


def material(role, tex=None, alpha=False):
    m = bpy.data.materials.new(role + (os.path.basename(tex) if tex else "")); m.use_nodes = True
    n = m.node_tree; n.nodes.clear()
    o = n.nodes.new("ShaderNodeOutputMaterial"); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.5, .5, .5, 1)
    last = e.outputs[0]
    if tex:
        t = n.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex); n.links.new(t.outputs[0], e.inputs[0])
        if alpha:
            mix = n.nodes.new("ShaderNodeMixShader"); tr = n.nodes.new("ShaderNodeBsdfTransparent")
            n.links.new(t.outputs["Alpha"], mix.inputs[0]); n.links.new(tr.outputs[0], mix.inputs[1]); n.links.new(last, mix.inputs[2]); last = mix.outputs[0]
    n.links.new(last, o.inputs[0])
    g = n.nodes.new("ShaderNodeNewGeometry")
    a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "role"; a.inputs["Value"].default_value = ROLES.index(role)
    for name, sock in (("pos", "Position"), ("nrm", "True Normal")):
        a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = name; n.links.new(g.outputs[sock], a.inputs["Color"])
    a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "ident"; n.links.new(g.outputs["Random Per Island"], a.inputs["Value"])
    return m


for ob in list(sc.collection.objects):
    ob.data.materials.append(material(ob.name.split("#")[0]))

# ------------------------------------------------------------ the Lancer
hero_at, hero_yaw = (-1.05, -8.6, 0.0), 108
before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{MIRA}/SK_Mira.fbx"); mira = [o for o in bpy.data.objects if o not in before]
arm = next(o for o in mira if o.type == "ARMATURE")
# The clip file has its own rest pose, so its keys cannot be played on the mesh's skeleton. Import its skeleton too and
# have every bone follow it in world space.
before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{MIRA}/A_Mira_Idle.fbx")
clip = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
for pb in arm.pose.bones:
    if pb.name in clip.pose.bones:
        c = pb.constraints.new("COPY_TRANSFORMS"); c.target, c.subtarget = clip, pb.name
sc.frame_set(1)
holder = bpy.data.objects.new("holder", None); sc.collection.objects.link(holder)
holder.location = hero_at; holder.rotation_euler.z = math.radians(hero_yaw)
for o in (arm, clip):
    while o.parent: o = o.parent
    o.parent = holder
bpy.context.view_layer.update()
before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{MIRA}/SM_Mira_Spear.fbx")
for o in [o for o in bpy.data.objects if o not in before and o.type == "MESH"]:
    scale = o.matrix_world.to_scale().x
    loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose()
    o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    mira.append(o)
cache = {}
for o in mira:
    if o.type != "MESH": continue
    for i, m in enumerate(o.data.materials):
        slot = m.name.split(".")[0][2:]
        part = slot.split("_")[1]
        role = {"Face": "hskin", "Eyes": "hskin", "Body": "hskin", "Hair": "hhair", "Cloth": "hcloth", "Gear": "hgear", "Spear": "hspear"}[part]
        if slot not in cache: cache[slot] = material(role, f"{MIRA}/T_{slot}_D.png", part == "Eyes")
        o.data.materials[i] = cache[slot]

# ------------------------------------------------------------ camera, light, render
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True
cam = bpy.data.cameras.new("c"); cam.lens = 24; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
pos, look = Vector((.15, -14.3, 2.6)), Vector((.15, -5.0, 1.9))
co.location = pos; co.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .45
L = bpy.data.lights.new("s", "SUN"); L.energy = 3.0; L.angle = math.radians(.3)
so = bpy.data.objects.new("s", L); sc.collection.objects.link(so)
so.rotation_euler = Vector((-.62, -.5, .6) if kind != "slant" else (-.36, -.8, .5)).to_track_quat("Z", "Y").to_euler()
vl = sc.view_layers[0]; vl.use_pass_z = True
for name, t in (("role", "VALUE"), ("ident", "VALUE"), ("pos", "COLOR"), ("nrm", "COLOR")):
    a = vl.aovs.add(); a.name, a.type = name, t
r = sc.render


def render(path, samples, denoise):
    c = sc.cycles; c.samples = samples; c.use_adaptive_sampling = False; c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 3; c.diffuse_bounces = 2
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "32"
    r.filepath = path; bpy.ops.render.render(write_still=True)


# What each point is: one hard sample at double size, so edges stay exact and are smoothed when scaled down.
r.resolution_x, r.resolution_y = width * 2, width * 9 // 8
sc.cycles.filter_width = .01
render(f"{out}/{kind}_id.exr", 1, False)
r.resolution_x, r.resolution_y = width, width * 9 // 16
sc.cycles.filter_width = 1.5
if os.environ.get("IDS_ONLY"): sys.exit(0)
white = bpy.data.materials.new("white"); white.use_nodes = True
n = white.node_tree; n.nodes.clear(); o = n.nodes.new("ShaderNodeOutputMaterial"); d = n.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.8, .8, .8, 1); n.links.new(d.outputs[0], o.inputs[0])
vl.material_override = white
render(f"{out}/{kind}_light.exr", 24, True)
