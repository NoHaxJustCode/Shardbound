"""Shared body, bones, poses and garment tools for every human character. Metres; faces +X, left is +Y, up is +Z."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
from kit import *
import bmesh
SH, HP = .150, .083
def mirror(p): return np.array(p) * [1, -1, 1]
J = dict(hips=A(0, 0, .93), spine=A(0, 0, 1.04), chest=A(.005, 0, 1.17), neck=A(-.012, 0, 1.385), head=A(.0, 0, 1.455), top=A(.01, 0, 1.75),
         sho=A(-.005, SH, 1.335), elb=A(-.015, SH + .155, 1.145), wri=A(.015, SH + .305, .965), han=A(.03, SH + .355, .90),
         hip=A(0, HP, .91), kne=A(.012, HP + .012, .50), ank=A(-.012, HP + .018, .085), toe=A(.13, HP + .03, .03),
         tail0=A(-.101, 0, 1.668), tail1=A(-.27, 0, 1.70), tail2=A(-.45, 0, 1.55), tail3=A(-.57, 0, 1.30),
         cape0=A(-.09, 0, 1.36), cape1=A(-.17, 0, 1.12), cape2=A(-.22, 0, .90), cape3=A(-.26, 0, .58))
for k in ("sho", "elb", "wri", "han", "hip", "kne", "ank", "toe"): J[k + "R"] = mirror(J[k])
BONES = [("hips", None, "hips", "spine"), ("spine", "hips", "spine", "chest"), ("chest", "spine", "chest", "neck"), ("neck", "chest", "neck", "head"), ("head", "neck", "head", "top")]
for s in ("", "R"):
    BONES += [("arm" + s, "chest", "sho" + s, "elb" + s), ("fore" + s, "arm" + s, "elb" + s, "wri" + s), ("hand" + s, "fore" + s, "wri" + s, "han" + s),
              ("thigh" + s, "hips", "hip" + s, "kne" + s), ("shin" + s, "thigh" + s, "kne" + s, "ank" + s), ("foot" + s, "shin" + s, "ank" + s, "toe" + s)]
for c, p in (("tail", "head"), ("cape", "chest")):
    for i in range(3): BONES.append((f"{c}{i}", p if i == 0 else f"{c}{i-1}", f"{c}{i}", f"{c}{i+1}"))
SEG = {b: (J[a], J[z]) for b, _, a, z in BONES}
PARENT = {b: p for b, p, _, _ in BONES}

# ---- signed distance tools
def cone(p, a, b, ra, rb, q=(1, 1, 1)):
    q = np.asarray(q, np.float32); a, b = np.asarray(a) * q, np.asarray(b) * q; p = p * q
    d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * (t * t * (3 - 2 * t)))
def smin(a, b, k):
    h = np.maximum(k - abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
class Figure:
    """Proportions of one person. Garments are the same field pushed outward, so they always fit."""
    def __init__(s, female=True, bulk=1.0):
        s.f, s.b = female, bulk
    def arm(s, p, r=""):
        a, e, w, b = J["sho" + r], J["elb" + r], J["wri" + r], s.b
        m = e + (w - e) * .32; u = a + (e - a) * .45
        return smin(smin(cone(p, a, u, .047 * b, .041 * b), cone(p, u, e, .041 * b, .033 * b), .02), smin(cone(p, e, m, .033 * b, .037 * b), cone(p, m, w, .037 * b, .023 * b), .02), .02)
    def leg(s, p, r=""):
        h, k, f, b = J["hip" + r], J["kne" + r], J["ank" + r], s.b
        o = A(0, .004 * (1 if r == "" else -1), 0); t = h + (k - h) * .35; c = k + (f - k) * .30 + A(-.016, 0, 0)
        d = smin(cone(p, h + o, t + o + A(.006, 0, 0), .083 * b, .077 * b), cone(p, t + o, k, .077 * b, .046 * b), .03)
        return smin(d, smin(cone(p, k, c, .046 * b, .053 * b), cone(p, c, f, .053 * b, .030 * b), .03), .03)
    def foot(s, p, r=""):
        f, t = J["ank" + r], J["toe" + r]
        return smin(cone(p, f + A(-.020, 0, -.045), t + A(-.02, 0, .0), .034, .026), cone(p, f, f + A(.050, 0, -.040), .032, .030), .04)
    def torso(s, p):
        f = s.f; y = (1, .74, 1)
        d = cone(p, (-.008, 0, .93), (-.004, 0, .985), .108 if f else .100, .098 if f else .098, (1, .74, 1))
        d = smin(d, cone(p, (.0, 0, 1.0), (.0, 0, 1.10), .082 if f else .096, .076 if f else .096, (1, .80, 1)), .06)
        d = smin(d, cone(p, (-.004, 0, 1.15), (-.010, 0, 1.285), .083 if f else .102, .092 if f else .110, (1, .72, 1)), .06)
        d = smin(d, cone(p, (-.012, -.11, 1.335), (-.012, .11, 1.335), .042 if f else .056, .042 if f else .056), .06)
        if f:
            for q in (-1, 1): d = smin(d, cone(p, (.050, q * .045, 1.225), (.062, q * .048, 1.215), .046, .044), .025)
            for q in (-1, 1): d = smin(d, cone(p, (-.045, q * .05, .925), (-.045, q * .05, .92), .070, .07), .05)
        else:
            for q in (-1, 1): d = smin(d, cone(p, (.05, q * .02, 1.27), (.045, q * .10, 1.28), .055, .055), .05)
        return d
    def neck(s, p): return cone(p, J["neck"] + A(-.0, 0, -.03), J["head"] + A(.008, 0, .04), .043 if s.f else .054, .038 if s.f else .050)
    def body(s, p, arms=True, legs=True, neck=True):
        d = s.torso(p)
        if neck: d = smin(d, s.neck(p), .035)
        for r in ("", "R"):
            if arms: d = smin(d, s.arm(p, r), .035)
            if legs: d = smin(d, s.leg(p, r), .022)
        return d

def solid(fn, lo, hi, res=.0075):
    """Field -> (verts, faces, smooth normals)."""
    v, f = sdf_mesh(lambda g: fn(g).astype(np.float32), lo, hi, res)
    e = .004; n = np.stack([fn(v + np.eye(3)[i] * e) - fn(v - np.eye(3)[i] * e) for i in range(3)], 1)
    return v, [q[::-1] for q in f], unit(n)
def along(p, a, b): d = np.asarray(b) - np.asarray(a); return ((p - a) @ d) / (d @ d)

# ---- weights
def weights(v, bones, k=.022):
    D = np.stack([np.linalg.norm(v - SEG[b][0] - np.clip(along(v, *SEG[b]), 0, 1)[:, None] * (SEG[b][1] - SEG[b][0]), axis=1) for b in bones], 1)
    w = np.exp(-(D - D.min(1, keepdims=True)) / k); w[w < .03] = 0
    return {b: (w / w.sum(1, keepdims=True))[:, i] for i, b in enumerate(bones)}
BODYB = ["hips", "spine", "chest", "neck", "arm", "armR", "fore", "foreR", "thigh", "thighR", "shin", "shinR"]

# ---- parts
class Part:
    """One swappable piece (body, hair, armour, cloak, weapon): many meshes, a colour each, joined per material."""
    def __init__(s, name): s.name, s.m = name, []
    def add(s, mesh, colour, w, kind="cloth", t=None, M=None):
        """w: bone name, dict of weights, or list of bones to weigh by distance"""
        v, f = np.asarray(mesh[0], float), mesh[1]; n = mesh[2] if len(mesh) > 2 else None
        if M is not None:
            v = xf(M, v); n = None if n is None else unit(n @ np.linalg.inv(M[:3, :3]))
            if np.linalg.det(M[:3, :3]) < 0: f = [q[::-1] for q in f]
        if isinstance(w, str): w = {w: np.ones(len(v))}
        elif isinstance(w, list): w = weights(v, w)
        if n is None: n = vnormals(v, f)
        c = np.asarray(colour(v) if callable(colour) else np.tile(lin(colour), (len(v), 1)))
        s.m.append((v, f, n, c, w, kind, np.zeros((len(v), 2)) if t is None else t))
    def build(s, arm, mats, ao=None):
        out = []
        for kind in dict.fromkeys(m[5] for m in s.m):
            ms = [m for m in s.m if m[5] == kind]; V = np.concatenate([m[0] for m in ms]); F = []; o = 0
            for m in ms: F += [tuple(i + o for i in q) for q in m[1]]; o += len(m[0])
            ob_ = obj((V, F), mats[kind], name=f"{s.name}_{kind}"); me = ob_.data
            N = np.concatenate([m[2] for m in ms]); me.normals_split_custom_set_from_vertices(N.tolist())
            C = np.concatenate([m[3] for m in ms]); a = np.ones(len(V)) if ao is None else np.concatenate([even(m, ao(m[0], m[2])) for m in ms])
            setcol(me, np.c_[C, a]); T_ = np.concatenate([m[6] for m in ms])
            uv = me.uv_layers.new(name="UV"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", T_[li].astype(np.float32).ravel())
            o = 0
            for m in ms:
                for b, w in m[4].items():
                    g = ob_.vertex_groups.get(b) or ob_.vertex_groups.new(name=b)
                    for i in np.nonzero(w > .01)[0]: g.add([int(i + o)], float(w[i]), "REPLACE")
                o += len(m[0])
            ob_.parent = arm; q = ob_.modifiers.new("rig", "ARMATURE"); q.object = arm; out.append(ob_)
        return out
def vnormals(v, f):
    n = np.zeros_like(v)
    for q in f:
        a = v[q[0]]; c = sum((np.cross(v[q[i]] - a, v[q[i + 1]] - a) for i in range(1, len(q) - 1)), np.zeros(3))
        for i in q: n[i] += c
    return unit(n)
def thick(G, t, nu=20, nv=20):
    """Control grid -> closed cloth of thickness t with smooth normals."""
    v, f = sheet(G, nu, nv); n = vnormals(v, f); k = len(v)
    F = [tuple(q) for q in f] + [tuple(i + k for i in q[::-1]) for q in f]
    ring = [j for j in range(nv)] + [i * nv + nv - 1 for i in range(1, nu)] + [(nu - 1) * nv + j for j in range(nv - 2, -1, -1)] + [i * nv for i in range(nu - 2, 0, -1)]
    F += [(ring[i], ring[(i + 1) % len(ring)], ring[(i + 1) % len(ring)] + k, ring[i] + k)[::-1] for i in range(len(ring))]
    return np.vstack([v + n * t / 2, v - n * t / 2]), F, np.vstack([n, -n])

# ---- armature and poses
def armature():
    a = bpy.data.armatures.new("rig"); o = bpy.data.objects.new("Rig", a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    for b, p, x, z in BONES:
        e = a.edit_bones.new(b); e.head, e.tail = J[x].tolist(), J[z].tolist(); e.use_connect = False
        if p: e.parent = a.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT"); return o
def euler(r): return R("z", r[2]) @ R("y", r[1]) @ R("x", r[0])
def turn(M, pivot, r): return T(*pivot) @ euler(r) @ T(*-np.asarray(pivot))
def swing(a0, b0, a1, b1, side0, side1):
    """Matrix that carries segment a0-b0 onto a1-b1, keeping the hinge side."""
    return frame(a1, np.asarray(b1) - a1, side1) @ np.linalg.inv(frame(a0, np.asarray(b0) - a0, side0))
def solve(p):
    """Pose dict -> matrix per bone (rest space to posed space). Angles in degrees, +y bends forward."""
    M = {}; g = lambda k, d=(0, 0, 0): p.get(k, d)
    M["hips"] = T(*g("move")) @ turn(None, J["hips"], g("hips")); M["spine"] = M["hips"] @ turn(None, J["spine"], g("spine")); M["chest"] = M["spine"] @ turn(None, J["chest"], g("chest"))
    M["neck"] = M["chest"] @ turn(None, J["neck"], g("neck")); M["head"] = M["neck"] @ turn(None, J["head"], g("head"))
    sd = A(*unit(A(*g("shaft", (1, 0, 0)))))
    for r in ("", "R"):
        s = 1 if r == "" else -1; a0 = xf(M["chest"], J["sho" + r] + A(*g("shrug" + r))); w = A(*g("hand" + r, tuple(xf(M["chest"], J["wri" + r]))))
        e, w = ik(a0, w, np.linalg.norm(J["elb"] - J["sho"]), np.linalg.norm(J["wri"] - J["elb"]), g("elbow" + r, (-.6, s * .8, -.6)))
        hinge0 = unit(np.cross(J["elb" + r] - J["sho" + r], A(1, 0, 0))); n = np.cross(e - a0, w - e); q = unit(np.cross(J["elb" + r] - J["sho" + r], J["wri" + r] - J["elb" + r]))
        n = unit(n) if np.linalg.norm(n) > 1e-4 else q
        M["arm" + r] = swing(J["sho" + r], J["elb" + r], a0, e, q, n); M["fore" + r] = swing(J["elb" + r], J["wri" + r], e, w, q, n)
        G = GRIP[r]; f = unit(w - e); M["hand" + r] = frame(w, sd * g("flip" + r, 1), f) @ np.linalg.inv(G)
        h0 = xf(M["hips"], J["hip" + r]); f0 = A(*g("foot" + r, tuple(J["ank" + r]))); pole = g("knee" + r, (1, s * .1, 0))
        k, f1 = ik(h0, f0, np.linalg.norm(J["kne"] - J["hip"]), np.linalg.norm(J["ank"] - J["kne"]), pole)
        side = unit(np.cross(A(0, 0, -1), A(*unit(A(*pole))))); q = unit(np.cross(A(0, 0, -1), A(1, 0, 0)))
        M["thigh" + r] = swing(J["hip" + r], J["kne" + r], h0, k, q, side); M["shin" + r] = swing(J["kne" + r], J["ank" + r], k, f1, q, side)
        yaw, pitch = g("step" + r, (0, 0)); M["foot" + r] = T(*f1) @ R("z", yaw) @ R("y", pitch) @ T(*-J["ank" + r])
    for c, par in (("tail", "head"), ("cape", "chest")):
        P = M[par]
        for i in range(3): P = P @ turn(None, J[f"{c}{i}"], g(f"{c}{i}")); M[f"{c}{i}"] = P
    return M
GRIP = {r: frame(J["wri" + r], (1, 0, 0), J["han" + r] - J["wri" + r]) for r in ("", "R")}
def pose(arm, p, frame_=None):
    M = solve(p)
    for b, *_ in BONES:
        pb = arm.pose.bones[b]; pb.rotation_mode = "QUATERNION"; pb.matrix = Matrix((M[b] @ np.array(arm.data.bones[b].matrix_local)).tolist()); bpy.context.view_layer.update()
        if frame_ is not None: pb.keyframe_insert("location", frame=frame_); pb.keyframe_insert("rotation_quaternion", frame=frame_)
    return M
def hand(part, r, colour, glove=None):
    """A fist closed round a shaft that runs along the grip axis."""
    G = GRIP[r]; o = A(0, 0, .058); M = G @ T(*o); b = "hand" + r; s = .62
    if r: M = M @ S(1, -1, 1)
    ms = [tr(M @ S(s), sweep([(-.05, -.030, -.075), (0, -.040, -.02), (0, -.035, .04)], [.040, .056, .05], [.036, .034, .032], n=12, m=9, hint=(0, 1, 0)))]
    for i in range(4):
        x = -.054 + i * .036; a = np.radians([200, 130, 60, 0, -60]); q = np.c_[np.full(5, x), np.cos(a) * .045, np.sin(a) * .045]
        ms.append(tr(M @ S(s), sweep(q, [.0225] * 5, n=8, m=11, hint=(1, 0, 0))))
    a = np.radians([190, 260, 320]); ms.append(tr(M @ S(s), sweep(np.c_[[-.07, -.045, -.01], np.cos(a) * .052, np.sin(a) * .052], [.027, .025, .02], n=8, m=8, hint=(1, 0, 0))))
    for i, m in enumerate(ms): part.add(m, glove if (glove and i == 0) else colour, b, "cloth" if glove and i == 0 else "skin")
    return M
def occlusion(objs):
    """Baked soft creases, stored in vertex alpha: 1 open, 0 buried."""
    from mathutils.bvhtree import BVHTree
    g = np.random.default_rng(1).normal(size=(28, 3)); g = unit(g)
    V = []; F = []; o = 0
    for m in objs: V.append(m[0]); F += [tuple(i + o for i in q) for q in m[1]]; o += len(m[0])
    tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), F)
    def fn(v, n):
        out = np.zeros(len(v))
        for i in range(len(v)):
            d = g * np.sign(g @ n[i])[:, None]; w = d @ n[i]; o_ = Vector(v[i] + n[i] * .006)
            out[i] = sum(wi for wi, di in zip(w, d) if tree.ray_cast(o_, Vector(di), .22)[0] is None) / w.sum()
        return out
    return fn
def even(m, a, rounds=6):
    """Spreads baked creases so they read as soft paint, not blotches."""
    e = np.array([(q[i], q[(i + 1) % len(q)]) for q in m[1] for i in range(len(q)) if len(q) < 8]); n = np.bincount(e.ravel(), minlength=len(a)) + 1e-6
    for _ in range(rounds): a = .4 * a + .6 * (np.bincount(e[:, 0], a[e[:, 1]], len(a)) + np.bincount(e[:, 1], a[e[:, 0]], len(a))) / n
    return a
def anime(v):
    x,y,z=v.T.copy(); k=np.clip((.15-z)/1.15,0,1); y=y*(1-.46*k**1.7)*(1+.05*np.exp(-((z+.3)/.22)**2)); x=x*(1-.30*k**1.5)+.13*k**1.5
    f=x>0; x=np.where(f,x*.93,x); return np.c_[x,y,z*1.0-.06*k**4]
