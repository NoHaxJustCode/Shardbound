"""Mira's skeleton (Unreal mannequin bone names, plus hanging bones for cape, tunic and ponytail) and her movements. Metres here, centimetres on export. She faces +X, left is +Y."""
import bpy, numpy as np, math
from mathutils import Matrix
from scipy.interpolate import PchipInterpolator
from base import *
FPS, S1, S2, sin, cos, pi = 30, 1.07, 107., math.sin, math.cos, math.pi
APOSE = {}
for r, s in (("", 1), ("R", -1)): APOSE.update({"elbow" + r: (-1, 0, 0), "curl" + r: (6, 8, 6), "thumb" + r: .25})
class Skeleton:
    scale = S1
    def __init__(s, J, chains):
        s.J, s.chains = J, chains; ap = dict(APOSE); [ap.__setitem__("hand" + r, tuple(J["sho" + r] + A(0, y * .768, -.640) * .992 * (np.linalg.norm(J["elb" + r] - J["sho" + r]) + np.linalg.norm(J["wri" + r] - J["elb" + r])))) for r, y in (("", 1), ("R", -1))]; R0 = solve(J, ap); s.R0 = {k: (R0[k] if k.rstrip("R")[:3] in ("arm", "for", "han", "Thu", "Ind", "Mid", "Rin", "Lit") else np.eye(4)) for k in R0}; at = lambda b, p: xf(s.R0[b], p); m = lambda a, b, t: a * (1 - t) + b * t
        B = s.B = []; add = lambda n, p, k, h, t: B.append((n, p, k, np.asarray(h, float), np.asarray(t, float))); hips, sp, ch, c2, nk, hd = (J[k] for k in ("hips", "spine", "chest", "chest2", "neck", "head")); up = A(0, 0, .1)
        add("root", None, "root", A(0, 0, 0), up); add("pelvis", "root", "hips", hips, sp); add("spine_01", "pelvis", "spine", sp, m(sp, ch, .5)); add("spine_02", "spine_01", "spine", m(sp, ch, .5), ch); add("spine_03", "spine_02", "chest", ch, m(ch, c2, .5)); add("spine_04", "spine_03", "chest", m(ch, c2, .5), c2); add("spine_05", "spine_04", "chest2", c2, nk); add("neck_01", "spine_05", "neck", nk, m(nk, hd, .5)); add("neck_02", "neck_01", "neck", m(nk, hd, .5), hd); add("head", "neck_02", "head", hd, hd + up)
        for r, l in (("", "_l"), ("R", "_r")):
            a, e, w = at("arm" + r, J["sho" + r]), at("arm" + r, J["elb" + r]), at("fore" + r, J["wri" + r]); H = "hand" + r; F = {f: [at(f"{f}{i}{r}", J[f"{f}{i}{r}"]) for i in (1, 2, 3)] for f in FING}
            add("clavicle" + l, "spine_05", "clav" + r, J["clav" + r], a); add("upperarm" + l, "clavicle" + l, "arm" + r, a, e); add("lowerarm" + l, "upperarm" + l, "fore" + r, e, w); add("hand" + l, "lowerarm" + l, H, w, F["Middle"][0])
            for i, t in ((1, .33), (2, .66)): add(f"upperarm_twist_0{i}" + l, "upperarm" + l, "arm" + r, m(a, e, t), m(a, e, t + .2)); add(f"lowerarm_twist_0{i}" + l, "lowerarm" + l, "twist" + r if i == 1 else "fore" + r, m(e, w, 1 - t), m(e, w, 1.2 - t))
            for f, u in zip(FING, ("thumb", "index", "middle", "ring", "pinky")):
                q = F[f] + [2 * F[f][2] - F[f][1]]; p = "hand" + l
                if f != "Thumb": add(f"{u}_metacarpal" + l, p, H, m(w, q[0], .3), q[0]); p = f"{u}_metacarpal" + l
                for i in range(3): add(f"{u}_0{i + 1}" + l, p, f"{f}{i + 1}{r}", q[i], q[i + 1]); p = f"{u}_0{i + 1}" + l
            h, k, n, t = J["hip" + r], J["kne" + r], J["ank" + r], J["toe" + r]; add("thigh" + l, "pelvis", "thigh" + r, h, k); add("calf" + l, "thigh" + l, "shin" + r, k, n); add("foot" + l, "calf" + l, "foot" + r, n, t); add("ball" + l, "foot" + l, "toe" + r, t, t + A(.07, 0, 0))
            for i, t in ((1, .33), (2, .66)): add(f"thigh_twist_0{i}" + l, "thigh" + l, "thigh" + r, m(h, k, t), m(h, k, t + .2)); add(f"calf_twist_0{i}" + l, "calf" + l, "shin" + r, m(k, n, t), m(k, n, t + .2))
        wr = at("handR", J["wriR"]); PALM = closed(J)[0]; s.grip0 = xf(s.R0["handR"], J["wriR"] + A(0, -PALM[0], -PALM[1])); add("weapon_r", "hand_r", "weapon", s.grip0, s.grip0 + A(.1, 0, 0))
        add("ik_foot_root", "root", "root", A(0, 0, 0), up); add("ik_hand_root", "root", "root", A(0, 0, 0), up); add("ik_hand_gun", "ik_hand_root", "handR", wr, wr + up)
        for r, l in (("", "_l"), ("R", "_r")): n = J["ank" + r]; w = at("hand" + r, J["wri" + r]); add("ik_foot" + l, "ik_foot_root", "foot" + r, n, n + up); add("ik_hand" + l, "ik_hand_gun", "hand" + r, w, w + up)
        by = {b[2]: b[0] for b in reversed(B) if not b[0].startswith("ik_") and "twist" not in b[0] and "metacarpal" not in b[0]}
        for n, (p, j) in chains.items():
            q = by[p]
            for i in range(len(j) - 1): add(f"{n}_{i + 1}", q, f"{n}_{i + 1}", j[i], j[i + 1]); q = f"{n}_{i + 1}"
        s.name = {b[2]: b[0] for b in reversed(B) if not b[0].startswith("ik_")}; s.name.update(chest="spine_03", spine="spine_01", neck="neck_01", twist="lowerarm_twist_01_l", twistR="lowerarm_twist_01_r")
        for r, l in (("", "_l"), ("R", "_r")): s.name.update({"arm" + r: "upperarm" + l, "fore" + r: "lowerarm" + l, "hand" + r: "hand" + l, "thigh" + r: "thigh" + l, "shin" + r: "calf" + l})
    def dress(s, o):
        """Pose a mesh into the rest pose, rename its weights to bones, share the forearm with its twist bone."""
        me = o.data; g = [x.name for x in o.vertex_groups]; W = np.zeros((len(me.vertices), len(g) + 2)); v = np.array([x.co for x in me.vertices])
        for i, x in enumerate(me.vertices):
            for e in x.groups: W[i, e.group] = e.weight
        g += ["twist", "twistR"]; bad = [i for i, n in enumerate(g) if n not in s.name]; W[:, bad] = 0; W /= W.sum(1, keepdims=True) + 1e-9
        for r in ("", "R"):
            if "fore" + r in g: a, b = s.J["elb" + r], s.J["wri" + r]; t = ((v - a) @ (b - a)) / ((b - a) @ (b - a)); t = np.clip((t - .25) / .6, 0, 1); i = g.index("fore" + r); W[:, g.index("twist" + r)] += W[:, i] * t; W[:, i] *= 1 - t
        top = np.sort(W, 1)[:, -min(8, W.shape[1])][:, None]; W = np.where((W >= top) & (W > .004), W, 0); W /= W.sum(1, keepdims=True) + 1e-9
        if me.shape_keys is None:
            K = np.stack([(s.R0["fore" + n[5:]] if n.startswith("twist") else s.R0.get(n, np.eye(4)))[:3] for n in g]); K = np.einsum("ij,jkl->ikl", W, K); v = np.einsum("ikl,il->ik", K[..., :3], v) + K[..., 3]; me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.transform(Matrix.Scale(S2, 4), shape_keys=True); me.update(); [o.vertex_groups.remove(q) for q in list(o.vertex_groups)]
        for i, n in enumerate(g):
            r = np.round(W[:, i], 3)
            if r.max() > 0:
                q = o.vertex_groups.get(s.name[n]) or o.vertex_groups.new(name=s.name[n]); [q.add(np.nonzero(r == x)[0].tolist(), float(x), "ADD") for x in np.unique(r[r > 0])]
    def build(s):
        a = bpy.data.armatures.new("Mira"); o = bpy.data.objects.new("Armature", a); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
        for n, p, k, h, t in s.B:
            b = a.edit_bones.new(n); b.head, b.tail = h * S2, t * S2; b.align_roll((0, 0, 1) if abs(unit(t - h)[2]) < .8 else (1, 0, 0)); b.use_connect = False
            if p: b.parent = a.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT"); return o
    def deform(s, p):
        """Movement of each internal bone from the rest pose."""
        M = solve(s.J, p); D = {k: M[k] @ np.linalg.inv(s.R0[k]) for k in M}; D["root"] = np.eye(4)
        for r in ("", "R"):
            e, w = (xf(s.R0["fore" + r], s.J[q + r]) for q in ("elb", "wri")); ax = unit(w - e); q = Rotation.from_matrix((np.linalg.inv(D["fore" + r]) @ D["hand" + r])[:3, :3]).as_quat(); an = 2 * math.atan2(q[:3] @ ax, q[3]); an = (an + pi) % (2 * pi) - pi; X_ = np.eye(4); X_[:3, :3] = Rotation.from_rotvec(ax * an * .6).as_matrix(); D["twist" + r] = D["fore" + r] @ T(*e) @ X_ @ T(*-e)
        o, d, up = p["shaft_"]; D["weapon"] = frame(o, d, up) @ np.linalg.inv(frame(s.grip0, A(1, 0, 0))); return D
    def frames(s, pose, n, loop):
        """Every frame, each hand starting from where it was the frame before, so wrists never jump."""
        out = []; last = {}
        for k in (range(-6, n) if loop else range(n + 1)):
            p = pose((k % n) / n if loop else k / n); p.update(last); q = s.deform(p); last = {x: p[x] for x in ("_R", "_") if x in p}
            if k >= 0: out.append(q); s.log.append((k, {x: v.copy() for x, v in last.items()}))
        return out
    log = []
    def bake(s, fn):
        n, loop, speed, pose = fn(); F = s.frames(pose, n, loop); N = len(F); sub = 6; dt = 1 / FPS / sub; J = s.J; st = {}
        caps = [("thigh", "hip", "kne", .105), ("thighR", "hipR", "kneR", .105), ("shin", "kne", "ank", .085), ("shinR", "kneR", "ankR", .085), ("hips", "hips", "chest2", .125)]
        def near(P, a, b): t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]; q = P - a - (b - a) * t; return q, np.linalg.norm(q, axis=1)
        group = {}; [group.setdefault(c[:-1] if c[:5] in ("capeL", "capeR") else c, []).append(c) for c in s.chains]   # a coat tail's strands move together, everything else alone
        for cs in group.values():
            S = []
            for c in cs:
                par, j = s.chains[c]; k, drag, far = ((14., 1.9, .62) if len(cs) == 1 else (30., 1.6, .50)) if c[:4] == "cape" else (45., 1.4, .30) if c[:5] == "scarf" else (34., 1.8, .50) if c[:4] == "tail" else (70., 1.0, .42)
                P = xf(F[0][par], j); S.append(dict(c=c, par=par, j=j, k=k, drag=drag, far=far, L=np.linalg.norm(np.diff(j, axis=0), axis=1), P=P, V=P.copy(), out=[], lim=[np.minimum(R_, near(j, J[a], J[b])[1] * .98) for _, a, b, R_ in caps]))
            order = (list(range(N)) * 4 if loop else [0] * 45 + list(range(N))); prev = F[0]
            for i in order:
                for u in range(1, sub + 1):
                    for w in S:
                        j, P, V, L = w["j"], w["P"], w["V"], w["L"]; goal = xf(prev[w["par"]], j) * (1 - u / sub) + xf(F[i][w["par"]], j) * (u / sub); vel = (P - V) / dt; soft = np.linspace(1.4, .7, len(j))[:, None]
                        ac = w["k"] * soft * (goal - P) + w["drag"] * (A(-speed, 0, 0) - vel) - 4.5 * vel; V, P = P.copy(), P + (P - V) * .999 + ac * dt * dt; P[0] = goal[0]; y = P - goal; l = np.linalg.norm(y, axis=1); m_ = w["far"] * np.r_[0, np.cumsum(L)] + 1e-6; w["P"], w["V"], w["goal"] = goal + y * np.minimum(1, m_ / (l + 1e-9))[:, None], V, goal
                    for _ in range(3):
                        for w, x in zip(S, S[1:]):   # neighbours neither tear apart nor bunch up
                            d = x["P"] - w["P"]; l = np.linalg.norm(d, axis=1); r = np.linalg.norm(x["j"] - w["j"], axis=1); e = (d / (l[:, None] + 1e-9)) * (l - np.clip(l, .8 * r, 1.12 * r))[:, None] * .5; e[0] = 0; w["P"] = w["P"] + e; x["P"] = x["P"] - e
                        for w in S:
                            P, L = w["P"], w["L"]
                            for q, (b, h, e, R_) in enumerate(caps):
                                y, l = near(P, xf(F[i][b], J[h]), xf(F[i][b], J[e]) if b != "hips" else xf(F[i]["chest2"], J[e])); hit = l < w["lim"][q]; hit[0] = False; P[hit] += y[hit] / (l[hit, None] + 1e-6) * (w["lim"][q][hit] - l[hit])[:, None]
                            for q in range(len(L)): d = P[q + 1] - P[q]; P[q + 1] = P[q] + d / (np.linalg.norm(d) + 1e-9) * L[q]
                prev = F[i]; [w["out"].append(w["P"].copy()) for w in S]
            for w in S:
                c, par, j, L = w["c"], w["par"], w["j"], w["L"]
                for i, P in enumerate(w["out"][-N:]):
                    D = F[i][par].copy()
                    for q in range(len(L)):
                        a = D[:3, :3] @ unit(j[q + 1] - j[q]); b = unit(P[q + 1] - P[q]); x = np.cross(a, b); si = np.linalg.norm(x); R_ = Rotation.from_rotvec(x / (si + 1e-9) * math.atan2(si, a @ b)).as_matrix() if si > 1e-6 else np.eye(3); D = D.copy(); D[:3, :3] = R_ @ D[:3, :3]; D[:3, 3] = P[q] - D[:3, :3] @ j[q]; F[i][f"{c}_{q + 1}"] = D
        return F + ([F[0]] if loop else [])
    def key(s, arm, F, name):
        arm.animation_data_clear(); act = bpy.data.actions.new("A_" + name); arm.animation_data_create().action = act; R = {b.name: np.array(b.matrix_local) for b in arm.data.bones}; Z, Zi = np.diag([S2, S2, S2, 1.]), np.diag([1 / S2] * 3 + [1.]); t = np.arange(len(F), dtype=float)
        for n, p, k, *_ in s.B:
            rel = np.linalg.inv(R[p]) @ R[n] if p else R[n]; pk = next((b[2] for b in s.B if b[0] == p), None); L = []
            for f in F: P = Z @ f[k] @ Zi @ R[n]; Q = Z @ f[pk] @ Zi @ R[p] if p else np.eye(4); L.append(np.linalg.inv(rel) @ np.linalg.inv(Q) @ P)
            L = np.array(L); q = Rotation.from_matrix(L[:, :3, :3]).as_quat()[:, [3, 0, 1, 2]]
            for i in range(1, len(q)): q[i] *= 1 if q[i] @ q[i - 1] >= 0 else -1
            for path, V in (("rotation_quaternion", q), ("location", L[:, :3, 3])):
                for c in range(V.shape[1]): fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].{path}', index=c); fc.keyframe_points.add(len(t)); fc.keyframe_points.foreach_set("co", np.c_[t, V[:, c]].ravel()); [setattr(kp, "interpolation", "LINEAR") for kp in fc.keyframe_points]; fc.update()
# ------------------------------------------------------------------ movement
def foot(x, y, lift, th, yaw=0., ank=.137):
    """Ankle and foot angles for a foot over ground point x: th > 0 rolls over the ball, th < 0 stands on the heel."""
    an = A(0, 0, ank); pv = A(.128, 0, .02) if th > 0 else A(-.045, 0, .0); q = pv + (R("y", th)[:3, :3] @ (an - pv)); q = R("z", yaw)[:3, :3] @ q; return tuple(A(x, y, lift) + q), (yaw, th, -.75 * th if th > 0 else 0)
ss = lambda t: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, t)))
STAND = dict(wrist=(16, 9, -6), aimR=1., aim=.45, move=(0, 0, -.022), hips=(0, 0, -10), spine=(0, 0, 3), chest=(0, -1, 3), chest2=(0, 1, 2), neck=(0, 2, 2), head=(0, -3, 4), shrug=(0, 0, 0), shrugR=(0, 0, 0), shaft=((.11, -.31, .845), (.02, -.15, 1)), roll=(0, 1, 0), gripR=.19, holdR=1., elbowR=(-.8, -.6, -.5), grip=.34, hold=0., hand=(.055, .235, .895), elbow=(-1, .45, 0), curl=(22, 30, 20), curlR=(62, 84, 58), thumb=.5, thumbR=1., foot=(.055, .115, .137), footR=(-.05, -.105, .137), step=(12, 0, 0), stepR=(-24, 0, 0), knee=(1, .22, 0), kneeR=(1, -.42, 0))
def idle():
    def pose(t):
        a = 2 * pi * t; b, c = sin(a), sin(a - .9); p = dict(STAND); p.update(move=(.004 * sin(a), .010 * cos(a), -.022 - .004 * b), chest=(0, -1 - 1.3 * b, 3), chest2=(0, 1 - 1.0 * c, 2), neck=(0, 2 + .8 * c, 2), head=(.8 * cos(a), -3 + 1.2 * c, 4 + 1.5 * sin(a + .6)), shrug=(1.5 * b, 0, 0), shrugR=(-1.0 * b, 0, 0), wrist=(16 + 3 * sin(a - 1.8), 9 + 3 * sin(a - 1.4), -6 + 1.5 * sin(a - 1.1)), curl=(22 + 2 * c, 30 + 3 * sin(a - 1.7), 20 + 2 * sin(a - 2)), hand=(.055 + .004 * c, .235 + .004 * b, .895 + .006 * b), shaft=((.11, -.31, .845), (.02 + .006 * c, -.15, 1))); return p
    return 90, True, .25, pose
def gait(p, half, stance, h, heel, toe, y, kick=0., ank=.137):
    p %= 1
    if p < stance: u = p / stance; th = -heel * (1 - ss(u / .22)) + toe * ss((u - .58) / .42); return foot(half * (1 - 2 * u), y, 0, th, 0., ank)
    u = (p - stance) / (1 - stance); th = toe * (1 + kick * sin(pi * min(1, u * 1.6))) * (1 - ss(u / .72)) - heel * ss((u - .6) / .4); return foot(-half + 2 * half * (.5 - .5 * cos(pi * u)), y, h * sin(pi * u ** .8), th, 0., ank)
def walk():
    n, half, stance = 28, .33, .60
    def pose(t):
        p = dict(STAND); a = 2 * pi * t; L, R_ = gait(t, half, stance, .055, 17, 34, .062), gait(t + .5, half, stance, .055, 17, 34, -.062); s = cos(a - .25)
        p.update(move=(0, .016 * sin(a - .2), -.052 - .013 * cos(2 * a - .5)), hips=(1.8 * sin(a), 2, -6 * s), spine=(-1.2 * sin(a), 1, 4 * s), chest=(-.6 * sin(a), 1, 5 * s), chest2=(0, 1, 3 * s), neck=(0, -1, -3 * s), head=(0, -3, -3 * s), foot=L[0], step=L[1], footR=R_[0], stepR=R_[1], knee=(1, .08, 0), kneeR=(1, -.08, 0), hand=(.03 - .21 * s, .225 + .012 * s, .905 + .035 * s * s), elbow=(-1, .3, -.1), wrist=(20 - 9 * cos(a - .7), 9 - 6 * sin(a - .8), -6 - 9 * sin(a - .55)), curl=(26 - 5 * sin(a - .9), 36 - 7 * sin(a - 1.1), 24 - 5 * sin(a - 1.3)), shaft=((.13 + .055 * s, -.29, .90 + .010 * cos(2 * a)), (.14 + .05 * s, -.14, 1)), gripR=.12); return p
    return n, True, 2 * half / (stance * n / FPS), pose
def run():
    n, half, stance = 20, .43, .34
    def pose(t):
        p = dict(STAND); a = 2 * pi * t; L, R_ = gait(t, half, stance, .23, 8, 48, .050, .35), gait(t + .5, half, stance, .23, 8, 48, -.050, .35); s = cos(a - .3)
        p.update(move=(.02, .010 * sin(a - .2), -.075 - .030 * cos(2 * a - 1.0)), hips=(2.5 * sin(a), 10, -9 * s), spine=(-1.5 * sin(a), 5, 7 * s), chest=(-1 * sin(a), 5, 8 * s), chest2=(0, 2, 4 * s), neck=(0, -7, -5 * s), head=(0, -13, -5 * s), foot=L[0], step=L[1], footR=R_[0], stepR=R_[1], knee=(1, .06, 0), kneeR=(1, -.06, 0), hand=(.16 - .20 * s, .20 - .03 * s, 1.05 - .10 * s), elbow=(-1, .55, -.35), wrist=(-4 + 10 * s, 8 - 6 * sin(a - .8), -4 - 8 * sin(a - .6)), curl=(55, 75, 45), thumb=.8, shaft=((-.03 + .09 * s, -.30, .90 + .02 * cos(2 * a - 1)), (1, .04, -.10 - .05 * s)), roll=(0, 0, 1), gripR=.0, elbowR=(-1, -.55, .1)); return p
    return n, True, 2 * half / (stance * n / FPS), pose
def keyed(K, base):
    """A one-off movement through key poses [(frame, pose)], all with the same entries as `base`."""
    q = list(base); flat = lambda p: np.concatenate([np.ravel(np.array(p[k], float)) for k in q]); shp = {k: np.shape(np.array(base[k])) for k in q}; f_ = PchipInterpolator([k[0] for k in K], np.array([flat(k[1]) for k in K])); n = K[-1][0]
    def pose(t):
        v = f_(t * n); p = {}; i = 0
        for k in q: c = int(np.prod(shp[k])) if shp[k] else 1; p[k] = v[i:i + c].reshape(shp[k]) if shp[k] else float(v[i]); i += c
        p["shaft"] = (tuple(p["shaft"][0]), tuple(p["shaft"][1])); return p
    return n, False, 0., pose
def lance():
    """Q: draw back, drive the lance forward with the whole body, recover. The hit lands on frame 12."""
    back = dict(STAND, move=(-.13, -.02, -.13), hips=(0, 3, -48), spine=(0, 2, -8), chest=(0, 2, -10), chest2=(0, 0, -4), neck=(0, 0, 28), head=(0, -3, 32), shaft=((-.20, -.13, 1.10), (1, .12, -.06)), roll=(0, 0, 1), gripR=-.24, grip=.30, hold=1., curl=(62, 84, 58), thumb=1., elbowR=(-.8, -.6, .35), elbow=(.1, .7, -.8), foot=(.16, .12, .137), footR=(-.36, -.14, .137), step=(4, 0, 0), stepR=(-52, 0, 0), knee=(1, .1, 0), kneeR=(1, -.8, 0))
    f, st = foot(-.46, -.14, 0, 30, -30); hit = dict(back, move=(.17, .02, -.20), hips=(0, 9, 8), spine=(0, 5, 9), chest=(0, 3, 12), chest2=(0, 0, 6), neck=(0, -12, -14), head=(0, -20, -18), shaft=((.40, -.155, .965), (1, .11, .02)), gripR=-.24, grip=.09, elbowR=(-.5, -.8, -.3), elbow=(.1, .8, -.6), foot=(.52, .10, .137), step=(0, 0, 0), footR=f, stepR=st, kneeR=(1, -.5, 0))
    lift = dict(back, move=(-.04, 0, -.13), hips=(0, 5, -30), foot=(.34, .11, .20), step=(2, -14, 0), shaft=((-.02, -.17, 1.03), (1, .11, -.02))); over = dict(hit, move=(.185, .02, -.205), shaft=((.43, -.150, .960), (1, .11, .015))); mid = dict(back, move=(-.01, 0, -.09), hips=(0, 2, -22), neck=(0, 1, 10), head=(0, -3, 14), foot=(.16, .12, .165), hold=.75, shaft=((.05, -.22, 1.02), (.8, .03, .62)), gripR=-.02)
    ready = dict(STAND, move=(-.03, 0, -.06), hold=.6, hips=(0, 1, -24), shaft=((.05, -.24, .98), (.55, 0, .84)), gripR=.02, footR=(-.2, -.12, .18), stepR=(-36, 8, 0)); K = [(0, STAND), (3, ready), (7, back), (8.5, back), (10.5, lift), (12, hit), (13, over), (18, hit), (24, mid), (32, STAND)]
    return keyed(K, STAND)
# ---- Cael: sword low in the right hand, the gauntlet hand loose, weight on the back leg
CSTAND = dict(STAND, aimR=.6, move=(0, 0, -.030), hips=(0, 0, -16), spine=(0, 1, 5), chest=(0, 0, 5), chest2=(0, 2, 4), neck=(0, 2, 1), head=(0, -2, 3), shaft=((.10, -.33, .870), (.62, -.30, -.72)), roll=(.72, 0, .62), gripR=0., elbowR=(-1, -.45, .1), curlR=(62, 84, 58), hand=(.02, .330, .900), elbow=(-1, .55, 0), curl=(26, 34, 22), foot=(.10, .125, .121), footR=(-.09, -.115, .121), step=(10, 0, 0), stepR=(-34, 0, 0))
def cael_idle():
    def pose(t):
        a = 2 * pi * t; b, c = sin(a), sin(a - .9); p = dict(CSTAND); p.update(move=(.004 * sin(a), .008 * cos(a), -.030 - .004 * b), chest=(0, -1.2 * b, 5), chest2=(0, 2 - 1.0 * c, 4), neck=(0, 2 + .8 * c, 1), head=(.8 * cos(a), -2 + 1.0 * c, 3 + 1.5 * sin(a + .6)), wrist=(20 + 3 * sin(a - 1.8), 10 + 3 * sin(a - 1.4), -6 + 1.5 * sin(a - 1.1)), curl=(26 + 2 * c, 34 + 3 * sin(a - 1.7), 22 + 2 * sin(a - 2)), hand=(.02 + .004 * c, .330 + .004 * b, .900 + .006 * b), shaft=((.10, -.33, .870 + .004 * b), (.62, -.30, -.72))); return p
    return 90, True, .25, pose
def cael_walk():
    n, half, stance = 30, .36, .60
    def pose(t):
        p = dict(CSTAND); a = 2 * pi * t; L, R_ = gait(t, half, stance, .055, 17, 34, .072, 0., .121), gait(t + .5, half, stance, .055, 17, 34, -.072, 0., .121); s = cos(a - .25)
        p.update(move=(0, .014 * sin(a - .2), -.056 - .013 * cos(2 * a - .5)), hips=(1.5 * sin(a), 2, -6 * s), spine=(-1 * sin(a), 2, 4 * s), chest=(-.5 * sin(a), 1, 6 * s), chest2=(0, 2, 3 * s), neck=(0, 0, -4 * s), head=(0, -4, -3 * s), foot=L[0], step=L[1], footR=R_[0], stepR=R_[1], knee=(1, .10, 0), kneeR=(1, -.10, 0), hand=(.03 - .22 * s, .315 + .010 * s, .915 + .035 * s * s), elbow=(-1, .4, -.1), wrist=(20 - 9 * cos(a - .7), 9 - 6 * sin(a - .8), -6 - 9 * sin(a - .55)), curl=(26 - 5 * sin(a - .9), 34 - 7 * sin(a - 1.1), 22 - 5 * sin(a - 1.3)), shaft=((.07 + .12 * s, -.335, .885 + .015 * s * s), (.62 + .12 * s, -.26, -.72 + .10 * s))); return p
    return n, True, 2 * half / (stance * n / FPS), pose
def cael_run():
    n, half, stance = 20, .46, .34
    def pose(t):
        p = dict(CSTAND); a = 2 * pi * t; L, R_ = gait(t, half, stance, .24, 8, 48, .055, .35, .121), gait(t + .5, half, stance, .24, 8, 48, -.055, .35, .121); s = cos(a - .3)
        p.update(move=(.03, .010 * sin(a - .2), -.085 - .030 * cos(2 * a - 1.0)), hips=(2.5 * sin(a), 12, -9 * s), spine=(-1.5 * sin(a), 6, 6 * s), chest=(-1 * sin(a), 6, 7 * s), chest2=(0, 3, 4 * s), neck=(0, -9, -4 * s), head=(0, -15, -4 * s), foot=L[0], step=L[1], footR=R_[0], stepR=R_[1], knee=(1, .08, 0), kneeR=(1, -.08, 0), hand=(.17 - .22 * s, .27 - .03 * s, 1.10 - .10 * s), elbow=(-1, .55, -.35), wrist=(-4 + 10 * s, 8 - 6 * sin(a - .8), -4 - 8 * sin(a - .6)), curl=(55, 75, 45), thumb=.8, shaft=((-.20 + .13 * s, -.37, .93 + .03 * s * s + .015 * cos(2 * a - 1)), (-.62 + .10 * s, -.42, -.62)), elbowR=(-1, -.35, .1)); return p
    return n, True, 2 * half / (stance * n / FPS), pose
def slash():
    """Basic attack: wind up over the right shoulder, step in and cut down across the body to the left. The hit lands on frame 11."""
    ft = lambda *a: foot(*a, ank=.121); f, st = ft(-.40, -.14, 0, 32, -28); G = .121
    up = dict(CSTAND, move=(-.07, -.03, -.09), hips=(0, -2, -28), spine=(0, -2, -13), chest=(0, -4, -17), chest2=(0, -2, -6), neck=(0, 3, 24), head=(0, 0, 30), shaft=((-.10, -.36, 1.50), (-.62, .10, .78)), roll=(-.78, 0, -.62), elbowR=(-.3, -1, -.1), hand=(.34, .20, 1.22), wrist=(35, -22, -4), elbow=(.1, .9, -.5), curl=(12, 18, 12), foot=(.14, .13, G), footR=(-.30, -.15, G), step=(6, 0, 0), stepR=(-50, 0, 0), knee=(1, .1, 0), kneeR=(1, -.75, 0))
    lift = dict(up, move=(.01, -.01, -.10), hips=(0, 3, -22), foot=(.32, .12, G + .07), step=(2, -14, 0), shaft=((.02, -.36, 1.56), (-.40, .0, .92)))
    cut = dict(up, move=(.13, .02, -.16), hips=(0, 8, 4), spine=(0, 6, 6), chest=(0, 6, 8), chest2=(0, 3, 4), neck=(0, -8, -6), head=(0, -14, -10), shaft=((.46, -.12, 1.28), (.90, .10, .42)), roll=(-.42, -.3, .85), elbowR=(-.4, -.8, -.5), hand=(.02, .40, 1.10), wrist=(26, 16, -10), curl=(30, 40, 26), elbow=(-.9, .6, .1), foot=(.46, .11, G), step=(0, 0, 0), footR=f, stepR=st, kneeR=(1, -.5, 0))
    hit = dict(cut, move=(.16, .03, -.19), hips=(0, 10, 9), spine=(0, 8, 13), chest=(0, 7, 16), chest2=(0, 3, 6), neck=(0, -10, -16), head=(0, -15, -20), shaft=((.44, .14, .98), (.72, .62, -.30)), roll=(.1, -.5, .8), hand=(-.12, .42, 1.02), wrist=(20, -12, -8), curl=(20, 28, 18))
    end = dict(hit, move=(.17, .03, -.195), hips=(0, 10, 13), shaft=((.32, .24, .88), (.18, .90, -.40)), roll=(.6, -.2, .6), hand=(-.18, .40, 1.00), wrist=(18, 8, -4), curl=(26, 34, 22))
    mid = dict(CSTAND, move=(.05, 0, -.10), hips=(0, 4, 0), foot=(.28, .12, G + .03), shaft=((.32, -.12, .90), (.75, .20, -.62)), roll=(.6, -.1, .72), footR=(-.26, -.13, G + .02), stepR=(-32, 14, 0), kneeR=(1, -.5, 0))
    return keyed([(0, CSTAND), (6, up), (7.5, up), (9, lift), (10.2, cut), (11.2, hit), (13, end), (17, end), (23, mid), (30, CSTAND)], CSTAND)
ANIMS = dict(mira={"Idle": idle, "Walk": walk, "Run": run, "Lance_Attack": lance}, cael={"Idle": cael_idle, "Walk": cael_walk, "Run": cael_run, "Slash_Attack": slash})
