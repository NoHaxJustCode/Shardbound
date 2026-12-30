"""A posed character built on the CC0 pixiv 'HairSample' body. Metres; faces +X, left +Y, up +Z. Everything is skinned in numpy, so any pose or cloth step gives plain meshes."""
from kit import *
import json, struct
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation, Slerp
from scipy.ndimage import gaussian_filter, map_coordinates
VRM = {"J_Bip_C_Hips": "hips", "J_Bip_C_Spine": "spine", "J_Bip_C_Chest": "chest", "J_Bip_C_UpperChest": "chest2", "J_Bip_C_Neck": "neck", "J_Bip_C_Head": "head", "J_Adj_L_FaceEye": "head", "J_Adj_R_FaceEye": "head"}
FING = ["Thumb", "Index", "Middle", "Ring", "Little"]
for s, r in (("L", ""), ("R", "R")):
    VRM.update({f"J_Bip_{s}_Shoulder": "clav" + r, f"J_Bip_{s}_UpperArm": "arm" + r, f"J_Bip_{s}_LowerArm": "fore" + r, f"J_Bip_{s}_Hand": "hand" + r, f"J_Bip_{s}_UpperLeg": "thigh" + r, f"J_Bip_{s}_LowerLeg": "shin" + r, f"J_Bip_{s}_Foot": "foot" + r, f"J_Bip_{s}_ToeBase": "toe" + r,
                f"J_Sec_{s}_Bust1": "chest2", f"J_Sec_{s}_Bust2": "chest2", f"J_Sec_{s}_LowerSleeve": "fore" + r, f"J_Sec_{s}_TipSleeve": "hand" + r})
    for f in FING:
        for i in (1, 2, 3): VRM[f"J_Bip_{s}_{f}{i}"] = f"{f}{i}{r}"
def vnorm(v, f):
    n = np.zeros_like(v); by = {}
    for q in f: by.setdefault(len(q), []).append(q)
    for k, q in by.items():
        if k > 12: continue
        q = np.array(q); c = np.zeros((len(q), 3))
        for i in range(1, k - 1): c += np.cross(v[q[:, i]] - v[q[:, 0]], v[q[:, i + 1]] - v[q[:, 0]])
        for i in range(k): np.add.at(n, q[:, i], c)
    return unit(n)
class Body:
    def __init__(s, path, head=.86, fz=0., squint=.24, jaw=.13, slim=(.88, .90, .90, .88), slant=.13):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
        rot = lambda v: np.c_[v[:, 1], -v[:, 0], v[:, 2]]
        arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; s.J = {}
        for b in arm.data.bones: s.J[b.name] = rot(np.array([b.head_local]))[0]
        s.m = {}; raw = open(path, "rb").read(); js = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]]); s.keys = next(p["extras"]["targetNames"] for m in js["meshes"] for p in m["primitives"] if p.get("extras", {}).get("targetNames"))
        for name in ("Body", "Face"):
            o = bpy.data.objects[name]; me = o.data; V = rot(np.array([v.co for v in me.vertices])); g = {x.index: x.name for x in o.vertex_groups}
            W = [{} for _ in V]
            for i, v in enumerate(me.vertices):
                for e in v.groups: b = VRM.get(g[e.group], "hips" if "Skirt" in g[e.group] else "chest2"); W[i][b] = W[i].get(b, 0) + e.weight
            uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); mi = [m.name for m in me.materials]
            sk = me.shape_keys; SK = [rot(np.array([q.co for q in b.data])) for b in sk.key_blocks][1:] if sk else []
            for k, mn in enumerate(mi):
                if "CLOTH" in mn: continue
                P = [p for p in me.polygons if p.material_index == k]; idx = sorted({i for p in P for i in p.vertices}); re = {j: i for i, j in enumerate(idx)}
                s.m[mn] = dict(shapes=[q[idx] for q in SK], v=V[idx], f=[tuple(re[i] for i in p.vertices) for p in P], w=[W[i] for i in idx], uv=[uv[list(p.loop_indices)] for p in P], img=[n.image for n in me.materials[k].node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.outputs[0].links][0])
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        c = s.J["J_Bip_C_Head"] + A(0, 0, .0)
        def warp(v):   # calmer, narrower eyes for a grown fighter; the same bend for skin, lashes and every expression
            v = v - [0, 0, fz]
            w = np.exp(-(((np.abs(v[:, 1]) - .040) / .034) ** 2 + ((v[:, 2] - 1.482) / .030) ** 2) ** 2) * (v[:, 0] > .03); v = v.copy(); v[:, 2] += (1.476 - v[:, 2]) * squint * w + (np.abs(v[:, 1]) - .034) * slant * w
            st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); f = st(.02, .06, v[:, 0]); lo = st(1.452, 1.405, v[:, 2]) * f; v[:, 1] *= 1 - jaw * lo; v[:, 2] -= .006 * st(1.440, 1.410, v[:, 2]) * f; return v + [0, 0, fz]   # a narrower jaw and a finer chin
        for q, m in s.m.items():   # smaller head for an adult, heroic build
            k = np.array([w.get("head", 0) for w in m["w"]])[:, None]; fit = lambda v: (lambda u: u * (1 - k) + (c + (u - c) * head) * k)(warp(v) if m["shapes"] else v); m["v"], m["shapes"] = fit(m["v"]), [fit(q) for q in m["shapes"]]
        J = s.J; g = lambda n: J["J_Bip_" + n]
        s.j = dict(hips=g("C_Hips"), spine=g("C_Spine"), chest=g("C_Chest"), chest2=g("C_UpperChest"), neck=g("C_Neck"), head=g("C_Head"))
        for a, r in (("L", ""), ("R", "R")):
            s.j.update({"clav" + r: g(a + "_Shoulder"), "sho" + r: g(a + "_UpperArm"), "elb" + r: g(a + "_LowerArm"), "wri" + r: g(a + "_Hand"), "hip" + r: g(a + "_UpperLeg"), "kne" + r: g(a + "_LowerLeg"), "ank" + r: g(a + "_Foot"), "toe" + r: g(a + "_ToeBase")})
            for f in FING:
                for i in (1, 2, 3): s.j[f"{f}{i}{r}"] = g(f"{a}_{f}{i}")
        # Slimmer limbs and waist: everything closes in on its own bone, joints stay where they are.
        q = s.m[[k for k in s.m if "Body" in k][0]]
        for b, a, e, k in [x for r in ("", "R") for x in (("arm" + r, "sho" + r, "elb" + r, slim[0]), ("fore" + r, "elb" + r, "wri" + r, slim[1]), ("thigh" + r, "hip" + r, "kne" + r, slim[2]), ("shin" + r, "kne" + r, "ank" + r, slim[3]))]:
            w = np.array([z.get(b, 0) / sum(z.values()) for z in q["w"]])[:, None]; d = unit(s.j[e] - s.j[a]); u = q["v"] - s.j[a]; q["v"] = q["v"] - (u - (u @ d)[:, None] * d) * (1 - k) * w
        w = np.array([(z.get("spine", 0) + z.get("chest", 0) + .6 * z.get("hips", 0)) / sum(z.values()) for z in q["w"]])[:, None]; q["v"] = q["v"] * (1 - w * [0, .06, 0])
        # Dense surface samples: weights and distance for everything that is worn.
        b = s.m[[k for k in s.m if "Body" in k][0]]; s.skin = b; tri = np.array([(q[0], q[i], q[i + 1]) for q in b["f"] for i in range(1, len(q) - 1)]); n = vnorm(b["v"], b["f"])
        a, bb, c_ = b["v"][tri[:, 0]], b["v"][tri[:, 1]], b["v"][tri[:, 2]]; ar = np.linalg.norm(np.cross(bb - a, c_ - a), axis=1); rng = np.random.default_rng(0); t = rng.choice(len(tri), 400000, p=ar / ar.sum())
        u = rng.random((len(t), 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); u = np.c_[1 - u.sum(1), u]
        s.sp = (b["v"][tri[t]] * u[..., None]).sum(1); s.sn = unit((n[tri[t]] * u[..., None]).sum(1)); s.tree = cKDTree(s.sp); s.wtree = cKDTree(b["v"])
        s.bones = sorted({k for w in b["w"] for k in w}); s.W = np.zeros((len(b["v"]), len(s.bones)))
        for i, w in enumerate(b["w"]):
            for k, x in w.items(): s.W[i, s.bones.index(k)] = x
        s.W /= s.W.sum(1, keepdims=True)
    def field(s, lo, hi, res=.004, blur=1.2):
        """Signed distance to the skin on a grid; returns grid points, distance."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / res).astype(int) + 1
        key = (tuple(lo.round(5)), tuple(n), res, blur); s.cache = getattr(s, "cache", {})
        if key in s.cache: return s.cache[key]
        ax = [(lo[i] + np.arange(n[i]) * res).astype(np.float32) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
        def dist(q): d, i = s.tree.query(q, k=3, workers=4); return d.mean(1) * np.sign(((q[:, None] - s.sp[i]) * s.sn[i]).sum(-1).mean(1))
        c = [np.append(a[::4], a[-1] + 4 * res) for a in ax]; C = np.stack(np.meshgrid(*c, indexing="ij"), -1); D = dist(C.reshape(-1, 3)).reshape(C.shape[:3])
        from scipy.ndimage import zoom
        d = map_coordinates(D, np.stack(np.meshgrid(*[np.arange(k) / 4 for k in n], indexing="ij")), order=1, mode="nearest").ravel()
        near = np.abs(d) < .035; d[near] = dist(P.reshape(-1, 3)[near]); s.cache[key] = P, gaussian_filter(d.reshape(n).astype(np.float32), blur); return s.cache[key]
    def shell(s, fn, lo, hi, res=.004, blur=1.2):
        """Mesh of fn(points, skin distance) < 0, with smooth normals, skin weights carried over."""
        from skimage.measure import marching_cubes
        P, d = s.field(lo, hi, res, blur); f = fn(P, d); v, q, _, _ = marching_cubes(f.astype(np.float32), 0, spacing=(res,) * 3); g = np.stack(np.gradient(f, res), -1)
        n = unit(np.stack([map_coordinates(g[..., i], (v / res).T, order=1) for i in range(3)], 1)); return v + np.asarray(lo), [tuple(x) for x in q.tolist()], n
    def weigh(s, v, k=6, only=None):
        """Skin weights for worn points; `only` limits which bones may pull on them. Below the hips each leg keeps to itself."""
        only = None if not only else tuple(only) + (("chest2", "clav", "clavR") if "chest" in only else ()); s.wt = getattr(s, "wt", {}); out = np.zeros((len(v), len(s.bones))); low = v[:, 2] < .80
        for side, pick in ((0, ~low), (1, low & (v[:, 1] >= 0)), (-1, low & (v[:, 1] < 0))):
            if not pick.any(): continue
            if (only, side) not in s.wt:
                W = s.W * (np.array([b in only for b in s.bones]) if only else 1); y = s.skin["v"][:, 1]; g = np.nonzero((W.sum(1) > .35) & ((y * side > .001) if side else True))[0]; s.wt[only, side] = W[g] / W[g].sum(1, keepdims=True), cKDTree(s.skin["v"][g])
            W, t = s.wt[only, side]; d, i = t.query(v[pick], k=k); w = 1 / (d + .004) ** 2; W = (W[i] * w[..., None]).sum(1); out[pick] = W / W.sum(1, keepdims=True)
        return out
def euler(r): return R("z", r[2]) @ R("y", r[1]) @ R("x", r[0])
def turn(pivot, r): return T(*pivot) @ euler(r) @ T(*-np.asarray(pivot))
def seg(a0, b0, a1, b1, s0, s1): return frame(a1, np.asarray(b1) - a1, s1) @ np.linalg.inv(frame(a0, np.asarray(b0) - a0, s0))
def wrist(w0, s, pro, flex, dev):
    """A hand turned on its forearm, in degrees: pro = forearm roll (palm turning back or down), flex = towards the palm, dev = towards the thumb. Zero is a handshake."""
    return T(*w0) @ R("y", pro) @ R("x", -s * flex) @ R("z", -s * dev) @ T(*-np.asarray(w0))
rod_ = lambda s, t: A(math.cos(math.radians(t)), s * math.sin(math.radians(t)), 0)   # a weapon lies slightly slanted across the palm
LIMIT = np.array([75., 50., 24.]); EASE = np.array([55., 32., 15.])   # what a wrist can do, and what is comfortable
FIT = {}; clip01 = lambda x: min(1., max(0., x))
def closed(J):
    """How this hand closes on a round handle (left hand; the right one mirrors it): where the handle's middle lies from the wrist, how far each finger joint bends at a given slant, and the thumb. The handle rests on the palm and every finger bone touches it without sinking in."""
    from scipy.optimize import least_squares
    w = J["wri"]; key = tuple(np.round(w, 5))
    if key in FIT: return FIT[key]
    k = np.linalg.norm(J["Index1"] - w) / .0742; Rr, flesh = .0130, .0085 * k; cz = -.0235 * k - Rr + .003; slants = np.arange(-5, 26, 5.); near = lambda q, c, d: np.linalg.norm((q - c) - np.outer((q - c) @ d, d), axis=1)
    def bones(names, turns, tip):   # points along each bone after bending
        P = np.eye(4); out = []; js = [J[n] for n in names]; js.append(js[-1] + unit(js[-1] - js[-2]) * tip)
        for i, t in enumerate(turns): P = P @ turn(js[i], t); out.append(xf(P, js[i][None] * (1 - U) + js[i + 1][None] * U) - w)
        return out
    U = np.linspace(.15, 1, 5)[:, None]; miss = lambda q, c, d: (lambda g: np.r_[(np.minimum(g, 0) / .0012), np.min(np.abs(g)) / .0025])(near(q, c, d) - Rr - flesh)
    def finger(fn, c, sl):
        d = rod_(1, sl); f = lambda x: np.concatenate([miss(q, c, d) for q in bones([fn + "1", fn + "2", fn + "3"], [(-a, 0, 0) for a in x], .018 * k)] + [(x - [62, 62, 48]) / 60]); return least_squares(f, [60, 55, 45], bounds=([15, 10, 10], [95, 110, 85]), x_scale=30)
    ys = np.linspace(.048, .074, 7) * k; y = ys[int(np.argmin([sum(finger(fn, A(0, v, cz), 14).cost for fn in FING[1:]) for v in ys]))]; c = A(0, y, cz)
    T_ = {fn: np.array([finger(fn, c, a).x for a in slants]) for fn in FING[1:]}
    def thumb(sl):
        d = rod_(1, sl); goal = c + d * .043 * k + A(0, .003, -Rr - flesh)
        def f(x): b = bones(["Thumb1", "Thumb2", "Thumb3"], [x[:3], (0, 0, x[3]), (0, 0, x[4])], .024 * k); g = np.concatenate([near(q, c, d) for q in b]) - Rr - flesh; return np.r_[(b[2][-1] - goal) / .005, np.minimum(g, 0) / .002, x[:3] / [70, 70, 45], (x[3] - 18) / 40, (x[4] - 25) / 40]
        return min((least_squares(f, x0, bounds=([-75, -20, -45, -5, -5], [60, 90, 60, 60, 75]), x_scale=30) for x0 in ([-5, 26, 15, 16, 25], [-35, 45, 10, 20, 30], [10, 55, 20, 20, 30])), key=lambda o: o.cost).x
    H = np.array([thumb(a) for a in slants]); at = lambda t, sl: np.array([np.interp(sl, slants, t[:, i]) for i in range(t.shape[1])]); FIT[key] = (y, -cz), lambda fn, sl: at(H if fn == "Thumb" else T_[fn], sl); return FIT[key]
def grip(p, r, s, arm, w0, tgt, sd, hold, free, base, PALM):
    """The easiest way for an arm to hold the weapon near where the pose asks: roll, bend and lean of the wrist, swing of the elbow, slant in the palm."""
    from scipy.optimize import least_squares
    aim = float(p.get("aim" + r, 1.)); key = "_" + r; pc = w0 + A(0, s * PALM[0], -PALM[1])
    def hand(x):
        w = free if hold < 1e-3 else tgt.copy()
        for _ in range(4): e, w1, _, F = arm(w, x[3]); H = F @ wrist(w0, s, *x[:3]); c = xf(H, pc) - xf(H, w0); w = free * (1 - hold) + (tgt - c) * hold
        e, w1, _, F = arm(w, x[3]); return F @ wrist(w0, s, *x[:3]), F
    def cost(x):
        H, _ = hand(x); d = unit(H[:3, :3] @ rod_(s, x[4])); y = x[:3] - base; over = np.maximum(np.abs(x[:3]) - LIMIT * .85, 0) / 4; return np.r_[(d - sd) * 6 * aim * hold, y / EASE, over, x[3] / 35, max(0, abs(x[3]) - 45) / 8, (x[4] - 14) / 14, max(0, abs(x[4] - 12) - 9) / 1.2, keep(x)]
    was = p.get(key); keep = (lambda x: np.zeros(5)) if was is None else (lambda x: (x - was) / [16, 14, 10, 16, 14])   # and close to the frame before
    best = None
    for x0 in ([p[key]] if p.get(key) is not None else [np.r_[base, 0, 14], np.r_[base + [45, 0, 0], 0, 14], np.r_[base - [45, 0, 0], 0, 14]]):
        o = least_squares(cost, x0, x_scale=[30, 20, 12, 20, 8], max_nfev=40)
        if best is None or o.cost < best.cost: best = o
    p[key] = best.x; return hand(best.x)[0]
def solve(J, p):
    """Pose -> matrix per bone. `shaft` = (point, direction); `grip`/`gripR` = distance along it of each hand."""
    PALM, close = closed(J); M = {}; g = lambda k, d=(0, 0, 0): p.get(k, d); X = A(1, 0, 0)
    M["hips"] = T(*g("move")) @ turn(J["hips"], g("hips")); M["spine"] = M["hips"] @ turn(J["spine"], g("spine")); M["chest"] = M["spine"] @ turn(J["chest"], g("chest")); M["chest2"] = M["chest"] @ turn(J["chest2"], g("chest2")); M["neck"] = M["chest2"] @ turn(J["neck"], g("neck")); M["head"] = M["neck"] @ turn(J["head"], g("head"))
    s0, sd = np.asarray(g("shaft", ((0, 0, 0), X))[0], float), unit(A(*g("shaft", ((0, 0, 0), X))[1]))
    for r, s in (("R", -1), ("", 1)):   # the right hand carries the weapon, so it comes first and the left follows where the weapon really is
        a, e0, w0 = J["sho" + r], J["elb" + r], J["wri" + r]; L1, L2 = np.linalg.norm(e0 - a), np.linalg.norm(w0 - e0); M["clav" + r] = M["chest2"] @ turn(J["clav" + r], g("shrug" + r)); a1 = xf(M["clav" + r], a); q = unit(np.cross(e0 - a, X)); pole = A(*g("elbow" + r, (-.5, s * .7, -.7)))
        tgt = s0 + sd * p["grip" + r] if "grip" + r in p else None; hold = float(g("hold" + r, 1. if tgt is not None else 0.)); free = A(*g("hand" + r, tuple(w0)))
        def arm(w, sw):
            ax = unit(w - a1); po = Rotation.from_rotvec(ax * math.radians(sw)).apply(pole - ax * (pole @ ax)); e, w1 = ik(a1, w, L1, L2, po); n = unit(np.cross(e - a1, w1 - e)); return e, w1, seg(a, e0, a1, e, q, n), seg(e0, w0, e, w1, q, n)
        base = np.array(g("wrist" + r, (0, 0, 0)), float)
        if tgt is None or hold <= 0: _, w1, M["arm" + r], F = arm(free, 0.); H = F @ wrist(w0, s, *base)
        else: H = grip(p, r, s, arm, w0, tgt, sd, hold, free, base, PALM); _, _, M["arm" + r], F = arm(xf(H, w0), p["_" + r][3])
        M["fore" + r], M["hand" + r] = F, H
        if r == "R" and tgt is not None: rod = unit(H[:3, :3] @ rod_(s, p["_R"][4])); c = xf(H, w0 + A(0, s * PALM[0], -PALM[1])); s0, sd = c - rod * p["gripR"], rod; p["shaft_"] = (s0, sd, -(H[:3, :3] @ A(0, s, 0)))
        curl = g("curl" + r, (62, 84, 58)); 
        b = hold if tgt is not None else 0.; b = clip01((b - .55) / .40); b = b * b * (3 - 2 * b); sl = p["_" + r][4] if tgt is not None and hold > 0 else 14
        for i, fn in enumerate(FING[1:]):
            P = M["hand" + r]; bend = (np.array(curl, float) + i * 6) * (1 - b) + close(fn, sl) * b
            for k in (1, 2, 3): P = P @ turn(J[f"{fn}{k}{r}"], (-s * bend[k - 1], 0, 0)); M[f"{fn}{k}{r}"] = P
        P = M["hand" + r]; t = close("Thumb", sl)   # round the weapon and beside the first finger, or loose beside the hand
        for k, on, off in ((1, t[:3], (-6, 20, 2)), (2, (0, 0, t[3]), (0, 0, 13)), (3, (0, 0, t[4]), (0, 0, 17))): P = P @ turn(J[f"Thumb{k}{r}"], (np.array(on) * b + np.array(off) * (1 - b)) * [s, 1, s] * g("thumb" + r, 1.)); M[f"Thumb{k}{r}"] = P
        h, k0, f0, t0 = J["hip" + r], J["kne" + r], J["ank" + r], J["toe" + r]; h1 = xf(M["hips"], h); pole = A(*g("knee" + r, (1, s * .1, 0)))
        k1, f1 = ik(h1, A(*g("foot" + r, tuple(f0))), np.linalg.norm(k0 - h), np.linalg.norm(f0 - k0), pole); q = A(0, -1, 0); sd2 = unit(np.cross(unit(f1 - h1), pole)); 
        M["thigh" + r] = seg(h, k0, h1, k1, unit(np.cross(k0 - h, X)), sd2); M["shin" + r] = seg(k0, f0, k1, f1, unit(np.cross(f0 - k0, X)), sd2)
        yaw, pitch, bend = g("step" + r, (0, 0, 0)); M["foot" + r] = T(*f1) @ R("z", yaw) @ R("y", pitch) @ T(*-f0); M["toe" + r] = M["foot" + r] @ turn(t0, (0, bend, 0))
    return M
def skin_mat(M, bones): return np.stack([M[b][:3] for b in bones])
def skinned(v, W, M, bones, n=None):
    K = np.einsum("ij,jkl->ikl", W, skin_mat(M, bones)); q = np.einsum("ikl,il->ik", K[..., :3], v) + K[..., 3]
    return q if n is None else (q, unit(np.einsum("ikl,il->ik", K[..., :3], n)))
