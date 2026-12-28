import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from rig import *
HS = .41; HC = A(.018, 0, 1.588); H = T(*HC) @ S(HS)
SKIN, IVORY, TEAL, DTEAL, GOLD, LEATHER, STEEL, SLATE = "#f9d9c0", "#efe6d3", "#3f9f97", "#27606b", "#d3a04a", "#8a5f45", "#d9f0ee", "#4a4a55"
HAIR, CRY = "#8fd9d0", "#74f3ea"
c255 = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def paint_face(iris, deep, lash, brow, female=True):
    p = Paint(1024, c255(SKIN)); c = c255
    for s in (-1, 1):
        X = lambda P: np.array([(s * x, y) for x, y in P])
        cx, cy, rx, ry = (.40, -.17, .215, .215) if female else (.39, -.15, .205, .155)
        p.poly(ell(s * .60, -.47, .17, .07), c("#ff9a8c"), .38, blur=.02)
        W = X([(cx - rx, cy - .06), (cx - rx * .86, cy + ry * .55), (cx - rx * .25, cy + ry * .98), (cx + rx * .5, cy + ry * 1.02), (cx + rx * 1.08, cy + ry * .72), (cx + rx * .86, cy - ry * .35), (cx + rx * .35, cy - ry * .88), (cx - rx * .45, cy - ry * .82)])
        W = catmull(np.vstack([W, W[:1]]), 60); p.poly(W, c("#fffdfa"))
        p.poly(np.array([(s * (cx - .4), cy + ry * .55), (s * (cx + .4), cy + ry * .75), (s * (cx + .4), cy + ry * 1.4), (s * (cx - .4), cy + ry * 1.4)]), c("#b9c3dc"), .8, clip=W)
        ix = s * (cx - .012); rr = .150 if female else .125
        p.poly(ell(ix, cy + .01, rr, ry * 1.0), c(deep), clip=W); p.poly(ell(ix, cy - ry * .30, rr * .84, ry * .60), c(iris), clip=W)
        p.poly(ell(ix, cy + .0, rr * .42, ry * .46), c(deep) * .4, clip=W); p.poly(ell(ix - .05, cy + ry * .42, .048, ry * .24), c("#ffffff"), clip=W); p.poly(ell(ix + .055, cy - ry * .5, .026, ry * .12), c("#eafffb"), clip=W)
        p.curve(X([(cx - rx * 1.05, cy + ry * .22), (cx - rx * .5, cy + ry * .92), (cx + rx * .4, cy + ry * 1.12), (cx + rx * 1.12, cy + ry * .80), (cx + rx * 1.55, cy + ry * .98)]), [.02, .07, .095, .085, .006], c(lash))
        if female: p.curve(X([(cx + rx * 1.0, cy + ry * .55), (cx + rx * 1.40, cy + ry * .58)]), [.05, .004], c(lash))
        p.curve(X([(cx - rx * .55, cy + ry * 1.33), (cx + rx * .4, cy + ry * 1.46), (cx + rx * 1.05, cy + ry * 1.25)]), [.004, .016, .004], c("#c98274"))
        p.curve(X([(cx - rx * .1, cy - ry * .95), (cx + rx * .7, cy - ry * .72)]), [.006, .022], c(lash), .8)
        b = cy + ry + .17
        p.curve(X([(cx - rx * 1.05, b - .06), (cx - rx * .1, b + .015), (cx + rx * 1.35, b + .055)]), [.045, .05, .008] if female else [.07, .075, .012], c(brow))
    p.curve([(.005, -.385), (.035, -.43), (.0, -.445)], [.008, .022, .008], c("#cf7d6c"))
    p.curve([(-.10, -.625), (-.02, -.64), (.03, -.637), (.105, -.612)], [.008, .024, .024, .008], c("#8e3f45")); p.curve([(-.04, -.70), (.04, -.70)], [.004, .014], c("#e39a8a"), .8)
    return p
def head_mesh(part):
    v, f = sphere(.31, .285, .32, n=72, m=48, fn=anime)
    nose = np.exp(-(((v[:, 1]) / .026) ** 2 + ((v[:, 2] + .125) / .045) ** 2)) * (v[:, 0] > .1); v = v + np.c_[nose * .026, 0 * nose, 0 * nose]
    n = vnormals(v, f)
    # Rounder normals on the face give one clean shadow edge instead of blotches.
    soft = unit(v * [1, .75, .55] + [.12, 0, .03]); k = np.clip((v[:, 0] - .02) / .12, 0, 1)[:, None]; n = unit(n * (1 - .85 * k) + soft * .85 * k)
    uv = np.c_[(v[:, 1] + .33) / .66, (v[:, 2] + .33) / .66]
    F = [q for q in f if v[list(q)][:, 0].mean() > -.0]; B = [q for q in f if v[list(q)][:, 0].mean() <= -.0]
    part.add((v, F, n), "#ffffff", "head", "face", uv, H); part.add((v, B, n), SKIN, "head", "skin", None, H)
    for s in (-1, 1): part.add(sphere(.05, .026, .078, n=14, m=10), SKIN, "head", "skin", None, H @ T(-.03, s * .272, -.05) @ R("z", s * 18))
def strand(part, P, w, d=.4, hint=None, m=20, n=10, wt="head", col=HAIR, M=H):
    P = np.asarray(P, float); h = P.mean(0) if hint is None else np.asarray(hint, float); w = np.asarray(w, float)
    if len(w) != len(P): w = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)
    v, f = sweep(P, w, w * d, n=n, m=m, hint=h, cap="none")
    part.add((v, f), col, wt, "hair", np.c_[np.tile(np.linspace(0, 1, n), m), np.repeat(np.linspace(0, 1, m), n)], M)
def hair(part):
    v, f = sphere(.31 * 1.09, .285 * 1.10, .32 * 1.09, n=60, m=40, fn=anime)
    keep = lambda p: p[2] > .12 if p[0] > .10 else (p[2] > -.10 if p[0] > -.05 else p[2] > -.20)
    part.add((v, [q for q in f if keep(v[list(q)].mean(0))], vnormals(v, f)), HAIR, "head", "hair", np.zeros((len(v), 2)), H @ T(-.012, 0, .012))
    # Fringe swept to one side, long pieces framing the face.
    for y0, y1, z1, w, x1 in ((.05, .150, .045, .070, .305), (.02, .060, .015, .060, .335), (-.01, -.030, -.005, .052, .34), (-.05, -.120, .03, .064, .32), (.10, .235, -.02, .066, .235), (-.10, -.225, -.01, .066, .24), (-.07, -.185, .06, .05, .29)):
        strand(part, [(.06, y0 * .5, .350), (.235, y0 + .15 * y1, .275), (.325 - .4 * abs(y1), (y0 + y1) * .58, .14), (x1, y1, z1)], [.045, w, w * .78, .002])
    for s in (-1, 1):
        strand(part, [(.06, s * .22, .22), (.165, s * .300, .05), (.175, s * .315, -.18), (.150, s * .275, -.40), (.185, s * .245, -.60)], [.045, .055, .050, .032, .002], hint=(.4, s, 0), m=26)
        strand(part, [(.0, s * .25, .18), (.06, s * .325, .0), (.03, s * .325, -.18), (.06, s * .30, -.36)], [.05, .058, .042, .002], hint=(0, s, 0))
        strand(part, [(-.12, s * .24, .12), (-.10, s * .31, -.08), (-.13, s * .28, -.26), (-.10, s * .27, -.40)], [.05, .06, .045, .002], hint=(-.3, s, 0))
    # Combed strands over the crown, all running to the tie.
    for a in np.linspace(-1.25, 1.25, 9):
        q0 = A(.245 * math.cos(a * .75), .285 * math.sin(a), .20 - .05 * abs(a)); q2 = A(-.27, .03 * a, .185); q1 = (q0 + q2) / 2; q1 = q1 / np.linalg.norm(q1 / A(.31, .285, .32)) * 1.10
        qa = (q0 + q1) / 2; qa = qa / np.linalg.norm(qa / A(.31, .285, .32)) * 1.10; qb = (q1 + q2) / 2; qb = qb / np.linalg.norm(qb / A(.31, .285, .32)) * 1.09
        strand(part, [q0, qa, q1, qb, q2], [.050, .066, .066, .050, .03], .28, m=22)
    # Tie and ponytail: six thick locks that split at the tips.
    tb = J["tail0"]; k = HS
    part.add(sweep([tb + A(.015, 0, -.016), tb + A(-.022, 0, .014)], [.034, .034], n=18, m=6), GOLD, "head", "metal"); 
    tw = ["tail0", "tail1", "tail2"]
    I = np.eye(4)
    # Each lock leaves the tie thin, swells, then curls to a point of its own.
    for k, (dy, dz, L, w, c) in enumerate(((0, .01, 1.15, .078, .02), (.045, -.01, 1.0, .064, -.02), (-.045, -.01, 1.05, .064, .035), (.01, -.05, .88, .056, -.03), (-.015, .050, .95, .056, .05), (-.07, -.035, .74, .042, -.02), (.070, .03, .78, .042, .03), (.02, .075, .66, .034, .07))):
        a, b, d, e = J["tail0"], J["tail1"], J["tail2"], J["tail3"]
        q = [a + A(.012, dy * .25, 0), (a + b) / 2 + A(0, dy * .7, .040 + dz * .6), b + A(0, dy * 1.0, dz), (b + d) / 2 + A(-.02 - c * .4, dy * 1.3, dz * 1.2 + .02), d + A(-c, dy * 1.4, dz * .8), d + (e - d) * L * .55 + A(-.03 - c * 1.2, dy * 1.7, 0), d + (e - d) * L * 1.05 + A(.02 + c * 1.6, dy * 1.7, c * .3)]
        strand(part, q, [.022, w * .85, w * 1.1, w * 1.05, w * .85, w * .50, .001], .55, hint=(.3, .25, 1), m=40, n=12, wt=tw, M=I)
def outfit(fig):
    body, wear, cloak = Part("body"), Part("armour"), Part("cloak")
    # Skin only where it shows: neck, upper arms.
    body.add(solid(lambda p: smax(smin(fig.neck(p), fig.torso(p), .035), 1.30 - p[..., 2], .01), (-.2, -.2, 1.27), (.2, .2, 1.56)), SKIN, ["chest", "neck", "head"], "skin")
    for r in ("", "R"):
        s = 1 if r == "" else -1; a, e, w, hp, k, f = (J[x + r] for x in ("sho", "elb", "wri", "hip", "kne", "ank"))
        box_ = lambda P, m=.13: (np.min(P, 0) - m, np.max(P, 0) + m)
        lo, hi = box_([a, e, w]); body.add(solid(lambda p: fig.arm(p, r), lo, hi, .006), SKIN, ["arm" + r, "fore" + r], "skin")
        lb, hb = ["arm" + r, "fore" + r], ["fore" + r]
        # Cap sleeve, teal under-sleeve, long glove with a gold rim.
        wear.add(solid(lambda p: smax(fig.arm(p, r) - .017, along(p, a, e) * .2 - .062, .012), lo - .02, hi, .006), IVORY, ["chest", "arm" + r])
        wear.add(solid(lambda p: smax(fig.arm(p, r) - .022, abs(along(p, a, e) - .30) * .2 - .010, .006), lo, hi, .005), GOLD, ["arm" + r], "metal")
        wear.add(solid(lambda p: smax(fig.arm(p, r) - .010 - .012 * np.clip(1 - along(p, e, w) * 2.6, 0, 1), .24 * (.14 - along(p, e, w)), .008), lo, hi, .006), DTEAL, hb)
        wear.add(solid(lambda p: smax(fig.arm(p, r) - .0265, abs(along(p, e, w) - .17) * .24 - .010, .006), lo, hi, .005), GOLD, hb, "metal")
        wear.add(solid(lambda p: smax(smax(fig.arm(p, r) - .020, abs(along(p, e, w) - .60) * .24 - .062, .008), -((p - (e + w) / 2) @ unit(np.cross(w - e, A(1, 0, 0)) * s)) - .004, .006), lo, hi, .005), IVORY, hb, "metal")
        # Leggings, tall boots with ivory greaves and knee guards.
        lo, hi = box_([hp + A(0, 0, .06), k, f]); hi[1 if s > 0 else 0] += 0
        wear.add(solid(lambda p: smax(fig.leg(p, r) - .003, p[..., 2] - .93, .01), lo, hi), SLATE, ["hips", "thigh" + r, "shin" + r])
        bt = lambda p: smin(smax(fig.leg(p, r) - .008 - .014 * np.clip((p[..., 2] - .30) / .13, 0, 1), p[..., 2] - .435, .008), fig.foot(p, r) - .008, .02)
        lo2, hi2 = A(-.16, s * HP - .15, -.03), A(.27, s * HP + .15, .50)
        wear.add(solid(lambda p: smax(bt(p), .012 - p[..., 2], .006), lo2, hi2, .006), LEATHER, ["shin" + r, "foot" + r])
        for z0 in (.125, .185): wear.add(solid(lambda p: smax(bt(p) - .007, abs(p[..., 2] - z0 + .25 * p[..., 0]) - .011, .005), lo2, hi2, .005), "#4f2d2a", "shin" + r) 
        wear.add(solid(lambda p: smax(fig.foot(p, r) - .015, abs(p[..., 2] - .006) - .014, .006), lo2, hi2, .006), "#4a2c2a", "foot" + r)
        wear.add(solid(lambda p: smax(bt(p) - .009, abs(p[..., 2] - .425) - .014, .008), lo2, hi2, .006), GOLD, "shin" + r, "metal")
        wear.add(solid(lambda p: smax(smax(bt(p) - .011, abs(p[..., 2] - .310) - .085, .01), .006 - p[..., 0] + .35 * abs(p[..., 1] - s * (HP + .014)), .008), lo2, hi2, .006), IVORY, "shin" + r, "metal")
        wear.add(tr(T(*(k + A(.050, 0, .0))) @ R("y", 6), sphere(.026, .046, .056, n=20, m=14)), IVORY, {"shin" + r: np.full(20 * 13 + 2, .5), "thigh" + r: np.full(20 * 13 + 2, .5)}, "metal")
    tor = lambda p: fig.torso(p); lo, hi = A(-.24, -.26, .82), A(.24, .26, 1.45)
    wear.add(solid(lambda p: smax(smax(tor(p) - .012, abs(p[..., 1]) - .160, .015), smax(.90 - p[..., 2], p[..., 2] - 1.375 + .25 * np.maximum(p[..., 0], 0), .01), .01), lo, hi), IVORY, ["hips", "spine", "chest"])
    # Fitted teal bodice, belt, gem.
    wear.add(solid(lambda p: smax(tor(p) - .017, smax(p[..., 2] - 1.175 - .35 * abs(p[..., 1]) + .25 * np.maximum(-p[..., 0], 0), 1.02 - p[..., 2], .008), .008), lo, hi, .006), TEAL, ["hips", "spine", "chest"])
    wear.add(solid(lambda p: smax(tor(p) - .021, abs(p[..., 2] - 1.175 - .35 * abs(p[..., 1]) + .25 * np.maximum(-p[..., 0], 0)) - .007, .006), lo, hi, .005), GOLD, ["spine", "chest"], "metal")
    wear.add(solid(lambda p: smax(tor(p) - .025, abs(p[..., 2] - 1.005 - .12 * p[..., 1]) - .020, .008), lo, hi, .006), LEATHER, ["hips", "spine"])
    wear.add(tr(T(.112, -.0, 1.005) @ R("y", 90), lathe([(.0, -.004), (.034, -.004), (.034, .012), (.022, .018), (.0, .019)], n=6)), GOLD, "hips", "metal"); wear.add(tr(T(.128, 0, 1.005), sphere(.010, .015, .021, n=6, m=5)), CRY, "hips", "glow")
    # Skirt panels with folds: front and back ivory, sides teal, gold hem bands.
    def panel(a0, a1, L, flare, col, z0=1.0, out=0, hem=GOLD, drop=0, nf=2.5):
        an = np.radians(np.linspace(a0, a1, 9)); G = []
        for t in np.linspace(0, 1, 6):
            row = []
            for j, q in enumerate(an):
                u = j / 8; fold = .016 * t * math.cos(u * nf * 2 * math.pi); rx, ry = .095 + out + flare * t ** .8 + fold, .118 + out + flare * t ** .8 + fold
                row.append((rx * math.cos(q) - .004, ry * math.sin(q), z0 - (L - drop * abs(2 * u - 1) ** 1.5) * t))
            G.append(row)
        G = np.array(G); legs = ["hips", "thigh", "thighR"]
        def w(v):
            t = np.clip((z0 - .03 - v[:, 2]) / .20, 0, 1) * .92; l = np.clip(.5 + v[:, 1] / .14, 0, 1); return {"hips": 1 - t, "thigh": t * l, "thighR": t * (1 - l)}
        m = thick(G, .010, 26, 34); wear.add(m, col, w(m[0]))
        q = catmull(G[:, 0], 40); Q = np.stack([catmull(G[:, j], 40) for j in range(9)], 1)
        m = thick(Q[-6:], .017, 8, 34); wear.add(m, hem, w(m[0]))
    panel(38, 142, .27, .13, TEAL, out=.012, hem=IVORY); panel(-142, -38, .27, .13, TEAL, out=.012, hem=IVORY)
    panel(-47, 47, .36, .12, IVORY, out=.020, hem=TEAL, drop=.10); panel(133, 227, .40, .12, IVORY, out=.020, hem=TEAL, drop=.10)
    # Left shoulder guard: two ivory plates with a gold edge.
    a, e = J["sho"], J["elb"]; ax = unit(e - a)
    for i, (off, rr) in enumerate(((.0, .073), (.052, .066))):
        ctr = a + ax * off + A(0, .012, .010); up = unit(np.cross(ax, A(1, 0, 0))) ; up = up * np.sign(up[2])
        sh = lambda p, g=0: smax(smax(np.linalg.norm((p - ctr) * [1, 1.05, 1.05], axis=-1) - rr - g, -(np.linalg.norm((p - ctr) * [1, 1.05, 1.05], axis=-1) - rr + .010), .004), -((p - ctr) @ unit(up * .9 - ax * .35)) + .012, .006)
        wear.add(solid(sh, ctr - .12, ctr + .12, .005), IVORY, {"arm": np.full(1, 1.)} if 0 else "arm", "metal")
        wear.add(solid(lambda p: smax(sh(p, .004), abs((p - ctr) @ unit(up * .9 - ax * .35) - .020) - .008, .004), ctr - .12, ctr + .12, .005), GOLD, "arm", "metal")
    # Cape: gathered at the collar, falling in folds, ivory band with teal hem.
    G = []
    for t in np.linspace(0, 1, 8):
        row = []
        for j, q in enumerate(np.linspace(-1.5, 1.5, 13)):
            fold = .030 * t ** .7 * math.cos(j * 2.1 + .6); w_ = .170 + .26 * t ** .8
            row.append((-.030 - (.060 + .15 * t ** .9 + fold) * math.cos(q * .85), w_ * math.sin(q * .98), 1.395 - .035 * (1 - math.cos(q)) - .80 * t + .05 * t * math.cos(j * 2.1)))
        G.append(row)
    G = np.array(G)
    def cw(v):
        z = np.clip((1.36 - v[:, 2]) / .70, 0, 1) * 3; w = [np.clip(1 - z * 1.6, 0, 1)]; rest = 1 - w[0]; b = [np.clip(1 - abs(z - c), 0, 1) for c in (.6, 1.5, 2.5)]; b[2] = np.where(z > 2.5, 1, b[2]); s_ = sum(b) + 1e-6
        return dict(chest=w[0], cape0=rest * b[0] / s_, cape1=rest * b[1] / s_, cape2=rest * b[2] / s_)
    m = thick(G, .012, 44, 60); cloak.add(m, TEAL, cw(m[0]))
    Q = np.stack([catmull(G[:, j], 60) for j in range(13)], 1)
    for a0, b0, c in ((49, 55, IVORY), (57, 60, GOLD)): m = thick(Q[a0:b0], .030, 6, 60); cloak.add(m, c, cw(m[0]))
    # A split-shard badge sewn low on the cape.
    Qf = np.stack([catmull(Q[i], 61) for i in range(60)])
    for u0, u1, v0, v1 in ((26, 30, 26, 44), (31, 35, 30, 46)):
        g = np.array([[Qf[int(v0 + (v1 - v0) * i / 5), int((u0 + u1) / 2 + (j - 1) * (u1 - u0) / 2 * (1 - abs(i / 2.5 - 1) ** 1.3))] for j in range(3)] for i in range(6)]); m = thick(g, .026, 14, 6); cloak.add(m, IVORY, cw(m[0]))
    # Rolled collar with a gem clasp.
    th = np.linspace(0, 2 * math.pi, 15)[:-1]; ring = np.array([(-.018 + .092 * math.cos(q), .112 * math.sin(q), 1.392 - .038 * math.cos(q) + .010 * math.cos(3 * q)) for q in np.r_[th, th[:2]]])
    cloak.add(sweep(ring, [.034] * 16, [.028] * 16, n=14, m=64, cap="none"), TEAL, "chest"); ring2 = ring * [.93, .93, 1] + A(0, 0, .024); cloak.add(sweep(ring2, [.022] * 16, [.018] * 16, n=12, m=64, cap="none"), IVORY, "chest")
    cloak.add(tr(T(.098, 0, 1.345) @ R("y", 75), lathe([(.0, -.008), (.030, -.008), (.030, .008), (.018, .014), (.0, .014)], n=6)), GOLD, "chest", "metal"); cloak.add(tr(T(.112, 0, 1.349), sphere(.010, .014, .020, n=6, m=5)), CRY, "chest", "glow")
    return body, wear, cloak
def spear(glaive=False):
    p = Part("weapon"); Q = GRIP["R"] @ T(0, 0, .058); b = "handR"; ad = lambda m, c, k="cloth": p.add(m, c, b, k, None, Q)
    ad(sweep([(-.62, 0, 0), (1.12, 0, 0)], [.0125, .0125], n=12, m=6), LEATHER); ad(sweep([(-.70, 0, 0), (-.655, 0, 0), (-.60, 0, 0)], [.004, .022, .015], n=10, m=8), GOLD, "metal")
    for x in (-.16, .16, .72): ad(sweep([(x, 0, 0), (x + .11, 0, 0)], [.0165, .0165], n=12, m=4), IVORY)
    for x in (.12, .70, 1.04): ad(sweep([(x, 0, 0), (x + .03, 0, 0)], [.021, .021], n=12, m=4), GOLD, "metal")
    ad(tr(T(1.11, 0, 0), sphere(.030, .024, .030, n=14, m=10)), GOLD, "metal"); ad(tr(T(1.17, -.0, 0), sphere(.026, .020, .017, n=8, m=6)), CRY, "glow")
    def fl(m): v, f = m; V = np.array([v[i] for q in f for i in q]); k = 0; F = []
    if glaive:
        e = np.array([(1.10, -.02), (1.16, -.055), (1.30, -.085), (1.46, -.060), (1.60, .015), (1.67, .085), (1.52, .060), (1.34, .040), (1.26, .075), (1.22, .030), (1.10, .02)]); c = e.mean(0) * [1, .3]
        V = np.vstack([np.c_[e[:, 0], 0 * e[:, 0], e[:, 1]], np.c_[c[0] + (e[:, 0] - c[0]) * .86, np.full(len(e), .013), e[:, 1] * .55], np.c_[c[0] + (e[:, 0] - c[0]) * .86, np.full(len(e), -.013), e[:, 1] * .55]]); k = len(e)
        F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [((i + 1) % k, i, 2 * k + i, 2 * k + (i + 1) % k) for i in range(k)] + [tuple(range(k, 2 * k)), tuple(range(3 * k - 1, 2 * k - 1, -1))]
        ad((V, F), STEEL, "blade")
        return p
    ad(blade([(1.13, .018, .012), (1.20, .062, .016), (1.31, .042, .014), (1.52, .001, .001)]), STEEL, "blade")
    for s in (-1, 1): ad(sweep([(1.10, 0, s * .02), (1.15, 0, s * .075), (1.24, 0, s * .100), (1.31, 0, s * .085)], [.014, .017, .013, .001], [.010] * 3 + [.001], n=8, m=16, hint=(0, 1, 0)), GOLD, "metal")
    # Ribbon tied under the head.
    for s, L in ((1, .30), (-1, .22)): m = thick(np.array([[(1.06 - .02 * i, s * .01 + (.012 + .06 * i / 5) * math.sin(i * 1.1) + j * .004, -.02 - L * i / 5 + 0) if 0 else (1.06 - L * i / 5, .02 * math.sin(i * 1.3) * s, -.018 - .028 * i / 5 * (1 + s * .6) - j * .022) for j in range(2)] for i in range(6)]), .005, 24, 4); ad(m, TEAL)
    return p
GUARD = dict(move=(-.02, 0, -.25), hips=(0, 4, -30), spine=(0, 5, 6), chest=(0, 7, -8), neck=(0, -8, 0), head=(-4, -10, -6), shaft=(1, .12, .24),
             handR=(-.14, -.17, .74), hand=(.34, -.10, .855), elbowR=(-.9, -.6, .1), elbow=(.1, .7, -.9), foot=(.42, .15, .085), footR=(-.54, -.14, .11), step=(-4, 0), stepR=(-48, 14), knee=(1, .10, 0), kneeR=(1, -.60, 0),
             tail0=(0, 2, -4), tail1=(6, 8, 4), tail2=(4, 30, 0), cape0=(0, 30, 0), cape1=(0, 14, 0), cape2=(-4, -18, 0))
def build(out, pose_=GUARD, gear=0):
    if gear: globals().update(IVORY="#5d6781", TEAL="#b8404c", DTEAL="#3a3f55", GOLD="#d5dcea", LEATHER="#3d3440", SLATE="#7a6a66", CRY="#ffb347")
    reset(); arm = armature(); fig = Figure(True)
    body, wear, cloak = outfit(fig); head_mesh(body); hr = Part("hair"); hair(hr)
    for r in ("", "R"): hand(body, r, SKIN, DTEAL)
    w = spear(bool(gear))
    if gear: cloak.m = cloak.m[-4:]
    parts = [body, wear, cloak, hr, w]
    mats = {k: bpy.data.materials.new(k) for k in ("skin", "cloth", "metal", "hair", "glow", "blade", "face")}
    img = paint_face("#5fe6d6", "#0f6f80", "#24303f", "#2f8d8f").image("lancer_face"); m = mats["face"]; m.use_nodes = True; t = m.node_tree; n = t.nodes.new("ShaderNodeTexImage"); n.image = img
    t.links.new(n.outputs[0], [q for q in t.nodes if q.type == "BSDF_PRINCIPLED"][0].inputs["Base Color"])
    ao = occlusion([q for p in parts[:4] for q in p.m]); print("verts", sum(len(q[0]) for p in parts for q in p.m), flush=True)
    for p in parts: p.build(arm, mats, ao if p is not w else None)
    pose(arm, pose_, 1); bpy.context.scene.frame_start = bpy.context.scene.frame_end = 1
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_animations=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_apply=False)
if __name__ == "__main__":
    import time; t = time.time(); build(sys.argv[1], gear=len(sys.argv) > 2); print("done", round(time.time() - t), "s")
