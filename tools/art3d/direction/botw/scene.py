"""Builds one shot (posed heroes + place), applies its geometry style, renders flat passes.
    python scene.py <shot number>      -> out/<n>_id.exr, out/<n>_sh.exr, out/<n>.json
compose.py turns the passes into the finished picture."""
import bpy, bmesh, math, sys, json, random
import numpy as np
from mathutils import Matrix, Vector, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view as w2c

T = "/tmp/tw"
SHOT = int(sys.argv[-1]); random.seed(SHOT)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
MAT = dict(bg=0, Face=1, Eyes=2, Body=3, Hair=4, Cloth=5, Gear=6, Spear=7, Sword=7, glow=8, env=9, ground=10, leaf=11, Guardian=12, Eye=8, Amber=8)
IMG = {}


def pixels(path):
    if path not in IMG:
        im = bpy.data.images.load(path); w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
        IMG[path] = (a.reshape(h, w, 4), im)
    return IMG[path]


def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def hexc(h): return np.float32([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


# ---------------- materials: every surface writes albedo, id, owner, position and normal
CACHE = {}


def aov_mat(mid, who=0, tex=None, col=None, alpha=False, attr=False, glow=False):
    key = (mid, who, tex, None if col is None else tuple(col), alpha, attr)
    if key in CACHE: return CACHE[key]
    m = bpy.data.materials.new("m%d" % len(CACHE)); m.use_nodes = True; n = m.node_tree; n.nodes.clear()
    o = n.nodes.new("ShaderNodeOutputMaterial"); e = n.nodes.new("ShaderNodeEmission"); last = e.outputs[0]; gt = None
    if col is not None: e.inputs[0].default_value = (*lin(np.float32(col)), 1)
    if attr:
        at = n.nodes.new("ShaderNodeAttribute"); at.attribute_name = "c"; n.links.new(at.outputs["Color"], e.inputs[0])
    if tex:
        t = n.nodes.new("ShaderNodeTexImage"); t.image = pixels(tex)[1]; n.links.new(t.outputs[0], e.inputs[0])
        if alpha:
            mx = n.nodes.new("ShaderNodeMixShader"); tr = n.nodes.new("ShaderNodeBsdfTransparent")
            n.links.new(t.outputs["Alpha"], mx.inputs[0]); n.links.new(tr.outputs[0], mx.inputs[1]); n.links.new(last, mx.inputs[2]); last = mx.outputs[0]
            gt = n.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; n.links.new(t.outputs["Alpha"], gt.inputs[0])
    n.links.new(last, o.inputs[0]); g = n.nodes.new("ShaderNodeNewGeometry")
    for nm, val in (("mat", mid), ("who", who)):
        a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = nm; a.inputs["Value"].default_value = val
        if gt:
            x = n.nodes.new("ShaderNodeMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = val; n.links.new(gt.outputs[0], x.inputs[0]); n.links.new(x.outputs[0], a.inputs["Value"])
    for nm, sk in (("pos", "Position"), ("nrm", "Normal")):
        a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = nm; src = g.outputs[sk]
        if gt:
            x = n.nodes.new("ShaderNodeVectorMath"); x.operation = "SCALE"; n.links.new(src, x.inputs[0]); n.links.new(gt.outputs[0], x.inputs["Scale"]); src = x.outputs[0]
        n.links.new(src, a.inputs["Color"])
    CACHE[key] = m
    return m


def make(name, verts, faces, mat, colours=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
    if colours is not None:
        at = me.color_attributes.new("c", "FLOAT_COLOR", "CORNER")
        per = np.repeat(np.concatenate([lin(colours), np.ones((len(colours), 1))], 1), [len(f) for f in faces], 0)
        at.data.foreach_set("color", per.astype(np.float32).ravel())
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


# ---------------- geometry styles
def tris_of(o):
    """world-space triangles, uvs and material slot of an object's evaluated mesh"""
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world, np.float32); co = co @ M[:3, :3].T + M[:3, 3]
    lt = me.loop_triangles; n = len(lt)
    vi = np.empty(n * 3, np.int32); lt.foreach_get("vertices", vi); li = np.empty(n * 3, np.int32); lt.foreach_get("loops", li)
    mi = np.empty(n, np.int32); lt.foreach_get("material_index", mi)
    uvl = me.uv_layers.active
    if uvl:
        uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[li].reshape(n, 3, 2)
    else: uv = np.zeros((n, 3, 2), np.float32)
    P = co[vi].reshape(n, 3, 3); ev.to_mesh_clear()
    return P, uv, mi


def sample_tex(tex, uv):
    a = pixels(tex)[0]; h, w = a.shape[:2]
    x = np.clip((np.mod(uv[:, 0], 1) * w).astype(int), 0, w - 1); y = np.clip((np.mod(uv[:, 1], 1) * h).astype(int), 0, h - 1)
    return a[y, x]


def voxelize(items, size, who, mid_override=None, name="vox"):
    """items: [(object, [(tex or None, colour, mid)] per slot)]. Replaces them with cubes."""
    pts, cols, mids = [], [], []
    rng = np.random.RandomState(1)
    for o, slots in items:
        P, uv, mi = tris_of(o)
        area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        k = np.minimum((area / size ** 2 * 7).astype(int) + 2, 4000)
        t = np.repeat(np.arange(len(P)), k)
        r1, r2 = np.sqrt(rng.rand(len(t))), rng.rand(len(t))
        b = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1).astype(np.float32)
        p = (P[t] * b[..., None]).sum(1); u = (uv[t] * b[..., None]).sum(1)
        for s, (tex, colour, mid) in enumerate(slots):
            sel = mi[t] == s
            if not sel.any(): continue
            if tex:
                c = sample_tex(tex, u[sel]); keep = c[:, 3] > .5
                pts.append(p[sel][keep]); cols.append(c[keep, :3]); mids.append(np.full(keep.sum(), mid))
            else:
                pts.append(p[sel]); cols.append(np.tile(colour, (sel.sum(), 1))); mids.append(np.full(sel.sum(), mid))
        bpy.data.objects.remove(o)
    p = np.concatenate(pts); c = np.concatenate(cols); m = np.concatenate(mids)
    q = np.floor(p / size).astype(np.int64) + 4096
    key = (q[:, 0] << 26) | (q[:, 1] << 13) | q[:, 2]
    keys, first, inv = np.unique(key, return_index=True, return_inverse=True)
    n = np.bincount(inv); colr = np.stack([np.bincount(inv, c[:, i]) / n for i in range(3)], 1)
    colr = np.round(colr * 24) / 24
    cells = q[first]; mm = m[first].astype(int)
    faces = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
             (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
             (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}
    for mid in np.unique(mm):
        V, C = [], []
        for d, quad in faces.items():
            nb = cells + d; nk = (nb[:, 0] << 26) | (nb[:, 1] << 13) | nb[:, 2]
            open_ = (mm == mid) & ~np.isin(nk, keys)
            base = (cells[open_] - 4096).astype(np.float32)
            V.append((base[:, None, :] + np.float32(quad)[None]) * size); C.append(colr[open_])
        V = np.concatenate(V).reshape(-1, 3); C = np.concatenate(C)
        F = np.arange(len(V)).reshape(-1, 4).tolist()
        make(name, V, F, aov_mat(int(mid), who, attr=True), C)


def lowpoly(o, slots, who, ratio):
    """Decimated, flat shaded, one colour per facet."""
    P, uv, mi = tris_of(o)
    n = len(P); me = bpy.data.meshes.new("lp")
    me.from_pydata([tuple(map(float, v)) for v in P.reshape(-1, 3)], [], np.arange(n * 3).reshape(-1, 3).tolist())
    l = me.uv_layers.new(); l.data.foreach_set("uv", uv.astype(np.float32).ravel())
    for s in slots: me.materials.append(aov_mat(s[2], who, col=(.5, .5, .5)))
    me.polygons.foreach_set("material_index", mi)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bm.to_mesh(me); bm.free()
    tmp = bpy.data.objects.new("lp", me); sc.collection.objects.link(tmp); bpy.data.objects.remove(o)
    d = tmp.modifiers.new("d", "DECIMATE"); d.ratio = ratio
    P, uv, mi = tris_of(tmp); bpy.data.objects.remove(tmp)
    for s, (tex, colour, mid) in enumerate(slots):
        sel = mi == s
        if not sel.any(): continue
        Q = P[sel]; k = len(Q)
        if tex:
            w = [(1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1)]
            cs = np.stack([sample_tex(tex, (uv[sel] * np.float32(b)[None, :, None]).sum(1)) for b in w], 1)
            col = np.median(cs[..., :3], 1)
        else: col = np.tile(colour, (k, 1))
        make("lp", Q.reshape(-1, 3), np.arange(k * 3).reshape(-1, 3).tolist(), aov_mat(mid, who, attr=True), col)


# ---------------- import
def fbx(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def slots_of(o, folder, hero=True):
    out = []
    for m in o.data.materials:
        slot = m.name.split(".")[0][2:]; kind = slot.split("_")[-1]
        tex = f"{folder}/T_{slot}_D.png"
        import os
        if not os.path.exists(tex): tex = None
        mid = MAT.get(kind if hero else ("leaf" if "Leaf" in slot else "env"), 9)
        if kind in ("Eye", "Amber", "LampGlow", "CrystalGlow"): mid = 8
        if kind == "Guardian": mid = 12
        col = {"Eye": hexc("ffd45a"), "Amber": hexc("f5a52d"), "LampGlow": hexc("ffc86e"), "CrystalGlow": hexc("6ed7cd")}.get(kind, hexc("6f7f4f"))
        out.append((tex, col, mid))
    return out


def aim(arm, bone, child, d):
    pb = arm.pose.bones[bone]; M = arm.matrix_world
    a = M @ pb.head; cur = ((M @ arm.pose.bones[child].head) - a).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    pb.matrix = M.inverted() @ Matrix.Translation(a) @ q.to_matrix().to_4x4() @ Matrix.Translation(-a) @ M @ pb.matrix
    bpy.context.view_layer.update()


def turn(arm, bone, axis, deg):
    pb = arm.pose.bones[bone]; M = arm.matrix_world; a = M @ pb.head
    pb.matrix = M.inverted() @ Matrix.Translation(a) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-a) @ M @ pb.matrix
    bpy.context.view_layer.update()


CHAIN = dict(lu=("upperarm_l", "lowerarm_l"), ll=("lowerarm_l", "hand_l"), ru=("upperarm_r", "lowerarm_r"), rl=("lowerarm_r", "hand_r"),
             lt=("thigh_l", "calf_l"), lc=("calf_l", "foot_l"), rt=("thigh_r", "calf_r"), rc=("calf_r", "foot_r"))


def hero(W, at=(0, 0, 0), yaw=0, clip="Idle", frame=1, pose=None, lean=0, head=0, weapon=None, face=None,
         chibi=False, style="keep", size=.04, lift=0, keephead=False, drop_weapon=False):
    """pose: dict of CHAIN keys to directions in the hero's own frame (x forward, +y left, z up)."""
    who = 1 if W == "mira" else 2
    at = (at[0], at[1], at[2] if len(at) > 2 else 0)
    d = f"{T}/{W}"
    objs = fbx(f"{d}/SK_{W.title()}.fbx"); arm = next(o for o in objs if o.type == "ARMATURE")
    clipname = {"Attack": "Lance_Attack" if W == "mira" else "Slash_Attack"}.get(clip, clip)
    cl_objs = fbx(f"{d}/A_{W.title()}_{clipname}.fbx"); cl = next(o for o in cl_objs if o.type == "ARMATURE")
    sc.frame_set(frame); bpy.context.view_layer.update()
    basis = {pb.name: cl.pose.bones[pb.name].matrix.copy() for pb in arm.pose.bones if pb.name in cl.pose.bones}
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    for b in arm.data.bones:
        if not b.parent: walk(b)
    for name in order:
        if name in basis:
            arm.pose.bones[name].matrix = basis[name]; bpy.context.view_layer.update()
    for o in cl_objs: bpy.data.objects.remove(o)
    if lean: turn(arm, "spine_01", "Y", lean)
    if head: turn(arm, "head", "Y", head)
    for k, v in (pose or {}).items(): aim(arm, *CHAIN[k], v)
    if chibi:
        for b, s in (("head", 1.75), ("thigh_l", .68), ("thigh_r", .68), ("upperarm_l", .82), ("upperarm_r", .82)):
            arm.pose.bones[b].scale = arm.pose.bones[b].scale * s
        bpy.context.view_layer.update()
    wp = [o for o in fbx(f"{d}/SM_{W.title()}_{'Spear' if W == 'mira' else 'Sword'}.fbx") if o.type == "MESH"]
    grip = arm.matrix_world @ arm.pose.bones["weapon_r"].matrix
    loc, q, _ = grip.decompose()
    for o in wp:
        o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(o.matrix_world.to_scale().x, 4)
    bpy.context.view_layer.update()
    V = [o.matrix_world @ v.co for o in wp for v in o.data.vertices]
    far = max(V, key=lambda p: (p - loc).length)
    if W == "mira": far = min(V, key=lambda p: (p - loc).dot(far - loc))    # the blade end, not the butt
    tip = far.copy()
    if weapon:
        cur = (tip - loc).normalized(); R = cur.rotation_difference(Vector(weapon).normalized()).to_matrix().to_4x4()
        R = Matrix.Translation(loc) @ R @ Matrix.Translation(-loc)
        for o in wp: o.matrix_world = R @ o.matrix_world
        tip = R @ tip
        bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        if o.data.shape_keys:
            for k, v in (face or {}).items():
                if k in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[k].value = v
    bpy.context.view_layer.update()
    if drop_weapon:
        for o in wp: bpy.data.objects.remove(o)
        wp = []
    # stand on the ground (or lift above it)
    low = min(float(tris_of(o)[0][:, :, 2].min()) for o in meshes)
    place = Matrix.Translation((at[0], at[1], at[2] + lift - low)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in [arm] + wp:
        top = o
        while top.parent: top = top.parent
        top.matrix_world = place @ top.matrix_world
    bpy.context.view_layer.update()
    out = dict(grip=place @ loc, tip=place @ tip, mid=place @ Vector((0, 0, 1.0 - low)))
    head_p = arm.matrix_world @ arm.pose.bones["head"].head
    out["head"] = head_p.copy(); out["hand"] = arm.matrix_world @ arm.pose.bones["hand_l"].head
    parts = [(o, slots_of(o, d)) for o in meshes + wp]
    if style == "keep":
        for o, slots in parts:
            for i, (tex, col, mid) in enumerate(slots):
                o.data.materials[i] = aov_mat(mid, who, tex=tex, col=None if tex else col, alpha=mid == 2)
    elif style == "voxel":
        smooth = [p for p in parts if keephead and ("Head" in p[0].name or "Hair" in p[0].name)]
        for o, slots in smooth:
            for i, (tex, col, mid) in enumerate(slots): o.data.materials[i] = aov_mat(mid, who, tex=tex, alpha=mid == 2)
        voxelize([p for p in parts if p not in smooth], size, who)
    elif style == "lowpoly":
        for o, slots in parts:
            eyes = any(s[2] == 2 for s in slots)
            r = .2 if eyes else (.035 if "Hair" in o.name else (.16 if len(o.data.polygons) < 12000 else .012))
            if "Head" in o.name:    # faces stay readable: decimating eye cards turns them into black patches
                for i, (tex, col, mid) in enumerate(slots): o.data.materials[i] = aov_mat(mid, who, tex=tex, alpha=mid == 2)
            else: lowpoly(o, slots, who, r)
    return out


def guardian(at, yaw, clip="Slam", frame=14, style="keep", size=.09):
    objs = fbx(f"{T}/SK_Guardian.fbx"); arm = next(o for o in objs if o.type == "ARMATURE")
    cl_objs = fbx(f"{T}/A_Guardian_{clip}.fbx"); cl = next(o for o in cl_objs if o.type == "ARMATURE")
    for pb in arm.pose.bones:
        if pb.name in cl.pose.bones:
            c = pb.constraints.new("COPY_TRANSFORMS"); c.target, c.subtarget = cl, pb.name
    sc.frame_set(frame); bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == "MESH"]
    low = min(float(tris_of(o)[0][:, :, 2].min()) for o in meshes)
    place = Matrix.Translation((at[0], at[1], at[2] - low)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in (arm, cl):
        while o.parent: o = o.parent
        o.matrix_world = place @ o.matrix_world
    bpy.context.view_layer.update()
    parts = [(o, slots_of(o, T)) for o in meshes]
    for o, slots in parts:
        if style == "keep":
            for i, (tex, col, mid) in enumerate(slots): o.data.materials[i] = aov_mat(mid, 3, tex=tex, col=None if tex else col)
        elif style == "lowpoly": lowpoly(o, slots, 3, .12)
    if style == "voxel": voxelize(parts, size, 3)


def prop(name, x, y, yaw=0, style="keep", size=.1, z=0.0):
    objs = fbx(f"{T}/SM_{name}.fbx")
    for o in [o for o in objs if o.name.startswith("UCX_")]: bpy.data.objects.remove(o); objs.remove(o)
    meshes = [o for o in objs if o.type == "MESH"]
    place = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in meshes:
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = place @ w
    bpy.context.view_layer.update()
    parts = [(o, slots_of(o, T, False)) for o in meshes]
    if style == "voxel": voxelize(parts, size, 0)
    else:
        for o, slots in parts:
            if style == "lowpoly": lowpoly(o, slots, 0, .35 if len(o.data.polygons) < 3000 else .12)
            else:
                for i, (tex, col, mid) in enumerate(slots): o.data.materials[i] = aov_mat(mid, 0, tex=tex, col=None if tex else col)


# ---------------- simple places
def ground(kind, colours, size=30, cell=.5):
    cs = [hexc(c) for c in colours]
    if kind == "flat":
        make("g", [(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [(0, 1, 2, 3)], aov_mat(10, col=cs[0])); return
    if kind == "tiles":     # large hand-laid slabs
        V, F, C = [], [], []
        for i in range(-int(14 / cell), int(8 / cell)):
            for j in range(-int(12 / cell), int(12 / cell)):
                x, y = i * cell + (j % 2) * cell / 2, j * cell; g = cell * .02; n = len(V)
                V += [(x + g, y + g, 0), (x + cell - g, y + g, 0), (x + cell - g, y + cell - g, 0), (x + g, y + cell - g, 0)]
                F.append((n, n + 1, n + 2, n + 3)); C.append(cs[0] * random.uniform(.92, 1.06))
        make("g", V, F, aov_mat(10, attr=True), np.clip(np.float32(C), 0, 1))
        make("u", [(-size, -size, -.01), (size, -size, -.01), (size, size, -.01), (-size, size, -.01)], [(0, 1, 2, 3)], aov_mat(10, col=cs[0] * .72)); return
    if kind == "poly":      # faceted triangles with gentle rises away from the action
        N = 48; step = 36 / N; V = []
        for i in range(N + 1):
            for j in range(N + 1):
                x, y = -24 + i * step + random.uniform(-.25, .25), -18 + j * step + random.uniform(-.25, .25)
                far = max(0, -x - 4) * .12 + max(0, abs(y) - 5) * .18
                V.append((x, y, far * (1 + .5 * random.random()) + random.uniform(-.025, .025)))
        F, C = [], []
        for i in range(N):
            for j in range(N):
                a = i * (N + 1) + j
                for f in ((a, a + N + 1, a + N + 2), (a, a + N + 2, a + 1)):
                    F.append(f); p = V[f[0]]; path = abs(p[1] - .1 * p[0]) < 1.3 and len(cs) > 1
                    C.append((cs[1] if path else cs[0]) * random.uniform(.88, 1.1))
        make("g", V, F, aov_mat(10, attr=True), np.clip(np.float32(C), 0, 1)); return
    if kind == "blocks":    # a floor of cubes: path down the middle, grass at the sides
        V, F, C = [], [], []
        for i in range(int(-16 / cell), int(7 / cell)):
            for j in range(int(-11 / cell), int(11 / cell)):
                x, y = i * cell, j * cell
                path = abs(y + mnoise.noise((x * .4, 0, 0)) * 1.2) < 1.7
                rise = 0 if path else max(0, int((max(0, abs(y) - 3.5) * .35 + max(0, -x - 6) * .3) / cell + mnoise.noise((x * .7, y * .7, 1)) * .8)) * cell
                h = rise - (0 if path else 0); col = (cs[1] if path else cs[0]) * random.uniform(.86, 1.1)
                lo = -cell
                p = [(x, y, lo), (x + cell, y, lo), (x + cell, y + cell, lo), (x, y + cell, lo),
                     (x, y, h), (x + cell, y, h), (x + cell, y + cell, h), (x, y + cell, h)]
                n = len(V); V += p
                for f in ((4, 5, 6, 7), (1, 2, 6, 5), (0, 1, 5, 4), (2, 3, 7, 6)):
                    F.append(tuple(n + k for k in f)); C.append(col if f[0] == 4 or path else hexc("8a6446") * random.uniform(.9, 1.05))
        make("g", V, F, aov_mat(10, attr=True), np.clip(np.float32(C), 0, 1))


def column(x, y, h=9, r=.75, col="8a86a0"):
    N = 160; V, F = [], []
    for z in (0, h):
        for i in range(N):
            t = i / N * math.tau; rr = r * (1 - .07 * abs(math.sin(t * 10)))
            V.append((x + rr * math.cos(t), y + rr * math.sin(t), z))
    F = [(i, (i + 1) % N, (i + 1) % N + N, i + N) for i in range(N)]
    make("col", V, F, aov_mat(9, col=hexc(col)))


def box(x0, x1, y0, y1, z0, z1, col, mid=9):
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    make("b", V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], aov_mat(mid, col=hexc(col)))


def rock(at, r, col, sub=1, squash=.7, mid=9, jitter=.35):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co *= 1 + random.uniform(-jitter, jitter); v.co.z *= squash
    V = [Vector(at) + v.co for v in bm.verts]; F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    make("rock", V, F, aov_mat(mid, attr=True), np.clip(np.float32([hexc(col) * random.uniform(.85, 1.12) for _ in F]), 0, 1))


def pine(x, y, h, style="lowpoly", col="3f7d55", size=.14):
    made = []
    def cone(z, r, hh, n=7, c=col):
        V = [(x + r * math.cos(i / n * math.tau), y + r * math.sin(i / n * math.tau), z) for i in range(n)] + [(x, y, z + hh)]
        F = [(i, (i + 1) % n, n) for i in range(n)]
        o = make("pine", V, F, aov_mat(11, col=hexc(c) * random.uniform(.9, 1.1) if style != "voxel" else hexc(c))); made.append(o)
    for k, (z, r) in enumerate(((.25, .42), (.45, .34), (.65, .25))): cone(h * z, h * r, h * .36)
    box(x - .06 * h / 2, x + .06 * h / 2, y - .06 * h / 2, y + .06 * h / 2, 0, h * .3, "6b4a33")
    if style == "voxel":
        voxelize([(o, [(None, hexc(col) * random.uniform(.85, 1.15), 11)]) for o in made], size, 0)


def village(style="keep", size=.1, paving=True):
    if paving:
        for i in range(-4, 2):
            for j in range(-2, 3): prop("Paving_4m", i * 4, j * 4)
    for n, x, y, yaw in (("Backdrop_House_A", -11, -5.5, 80), ("Backdrop_House_B", -12.5, .5, 90), ("Backdrop_House_A", -11, 6.5, 100),
                         ("Backdrop_House_B", -5, -8.5, 0), ("Backdrop_House_A", -5, 8.5, 180)):
        prop(n, x, y, yaw, style, size)
    for n, x, y, yaw in (("Stall", -4.5, -4.2, 30), ("Barrel", -3.2, 3.6, 0), ("Crate", -2.6, 4.2, 20), ("Barrel", -3.9, 4.1, 0),
                         ("Tree", -6, 4.6, 0), ("Lamp", -3.5, -3.0, 0)):
        prop(n, x, y, yaw, style, size * .6)


def woods(style="lowpoly", size=.14):
    for _ in range(46):
        x = random.uniform(-18, -5); y = random.uniform(-11, 11)
        if abs(y) < 2.2 and x > -9: continue
        z = max(0, -x - 4) * .1 + max(0, abs(y) - 5) * .15
        before = set(bpy.data.objects)
        pine(x, y, random.uniform(1.8, 3.4), style, random.choice(("3f7d55", "4f8f5a", "2f6a58", "6a9a4f")), size)
        for o in set(bpy.data.objects) - before: o.location.z += z


def campfire(style):
    for i in range(9):
        t = i / 9 * math.tau; rock((.45 * math.cos(t), .45 * math.sin(t), .07), .13, "8d8a94")
    for t in (0, 1.1, 2.2):
        box(-.35, .35, -.05, .05, .05, .15, "6b4a33")
        bpy.context.view_layer.objects.active
        sc.collection.objects[-1].rotation_euler.z = t
    for r, h, c in ((.22, .75, "ff7a2a"), (.14, .55, "ffb53a"), (.08, .35, "fff0a0")):
        V = [(r * math.cos(i / 5 * math.tau), r * math.sin(i / 5 * math.tau), .12) for i in range(5)] + [(.04, 0, h)]
        make("flame", V, [(i, (i + 1) % 5, 5) for i in range(5)], aov_mat(8, col=hexc(c)))


def hall():
    for y in (-2.9, 2.9, -6.5, 6.5): column(-5.5, y)
    box(-9, -8.6, -14, -1.1, 0, 12, "55506e"); box(-9, -8.6, 1.1, 14, 0, 12, "55506e")
    box(-12, -11.9, -1.2, 1.2, 0, 10, "ffffff", 8)
    box(-30, 9, -20, 20, -.3, -.005, "6a6282", 10)


import os
exec(open(f"{T}/" + os.environ.get("SHOTS", "shots.py")).read())
cfg = SHOTS[SHOT]
if os.environ.get("EXPORT"):   # land only, for the engine: no heroes
    hero = lambda W, **k: dict()
info = cfg["build"]() or {}
if os.environ.get("EXPORT"):
    out_ = os.environ["EXPORT"]; os.makedirs(out_, exist_ok=True)
    matcol = {m.name: key[3] for key, m in CACHE.items()}
    inst = {d.name for d, _ in globals().get("PROTO", {}).values()}
    def bake(o):   # constant-colour pieces carry their colour in the vertices, like the rest
        me = o.data
        if "c" in me.color_attributes: return True
        col = matcol.get(me.materials[0].name) if me.materials else None
        if col is None: return False
        at = me.color_attributes.new("c", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.tile(np.float32([*lin(np.float32(col)), 1]), len(me.loops)))
        return True
    def save(objs, name):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        bpy.ops.export_scene.fbx(filepath=f"{out_}/SM_Wild_{name}.fbx", use_selection=True, colors_type="SRGB", apply_unit_scale=True, mesh_smooth_type="FACE")
        print("EXPORTED", name, len(o.data.vertices))
    groups = {}
    for o in list(sc.collection.objects):
        if o.type == "MESH" and o.data.name not in inst and bake(o): groups.setdefault(o.name.split(".")[0].title(), []).append(o)
    for nm, objs in groups.items(): save(objs, nm)
    for key, (data, shadow) in globals().get("PROTO", {}).items():
        o = bpy.data.objects.new(key, data); sc.collection.objects.link(o); save([o], "P_" + key); bpy.data.objects.remove(o)
    if "PLACE" in globals():
        json.dump(PLACE, open(f"{out_}/placement.json", "w"), separators=(",", ":"))
    sys.exit(0)
cam = bpy.data.cameras.new("c"); cam.sensor_width = 36; cam.lens = cfg.get("lens", 45)
co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
pos, look = Vector(cfg["cam"]), Vector(cfg["look"]); co.location = pos
co.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
co.rotation_euler.rotate_axis("Z", math.radians(cfg.get("roll", 0)))

sc.render.engine = "CYCLES"; c = sc.cycles; r = sc.render; c.device = "CPU"
sc.view_settings.view_transform = "Standard"; r.film_transparent = True
vl = sc.view_layers[0]; vl.use_pass_z = True
for nm, t in (("mat", "VALUE"), ("who", "VALUE"), ("pos", "COLOR"), ("nrm", "COLOR")):
    a = vl.aovs.add(); a.name, a.type = nm, t
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .55


def render(path, w, h, samples, denoise, filt, override):
    r.resolution_x, r.resolution_y, c.filter_width = w, h, filt
    c.samples, c.use_adaptive_sampling, c.use_denoising, c.denoiser = samples, False, denoise, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces = 3, 2; vl.material_override = override
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "32"
    r.filepath = path; bpy.ops.render.render(write_still=True)


render(f"{T}/out/{SHOT}_id.exr", 3200, 1800, 1, False, .01, None)
# light pass: one sun with soft edge and sky light, on plain white
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 2.6; sun.angle = math.radians(cfg.get("sunsoft", 2))
so = bpy.data.objects.new("s", sun); sc.collection.objects.link(so)
so.rotation_euler = Vector(cfg.get("sun", (.6, -.45, .66))).to_track_quat("Z", "Y").to_euler()
white = bpy.data.materials.new("white"); white.use_nodes = True
n = white.node_tree; n.nodes.clear(); o_ = n.nodes.new("ShaderNodeOutputMaterial"); d_ = n.nodes.new("ShaderNodeBsdfDiffuse")
d_.inputs[0].default_value = (.8, .8, .8, 1); n.links.new(d_.outputs[0], o_.inputs[0])
render(f"{T}/out/{SHOT}_sh.exr", 1600, 900, 20, True, 1.3, white)


def scr(p):
    q = w2c(sc, co, Vector(p)); return [q.x * 1600, (1 - q.y) * 900]


json.dump(dict(cam=list(pos), pts={k: scr(v) for k, v in info.items()}), open(f"{T}/out/{SHOT}.json", "w"))
print("SHOT DONE", SHOT)
