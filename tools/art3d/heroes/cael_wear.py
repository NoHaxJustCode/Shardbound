# ---- Cael's clothes: ivory shirt, dark vest, a long coat with one sleeve, a crystal gauntlet on the other arm
ORANGE = TEAL; CRYST = GEM; TL, TH = A(-.19, -.24, .94), A(.21, .24, 1.50); TB = ["hips", "spine", "chest", "arm", "armR"]; CB = ["chest2", "chest", "spine", "hips", "clav", "clavR"]; CW = lambda v: {"chest2": np.ones(len(v))}
Z = lambda p: X(p, 2)
worn("leggings", lambda p, d: SM(smin_(d - .005, (np.linalg.norm((p - A(.008, 0, .955)) / A(.092, .110, .075), axis=-1) - 1) * .07, .05), Z(p) - 1.045, .006), A(-.18, -.22, .34), A(.19, .22, 1.07), CHAR, blur=3.5, only=["hips", "thigh", "thighR", "shin", "shinR"])
worn("tunic", lambda p, d: SM(d - .006, SM(SM(np.abs(X(p, 1)) - .150, 1.02 - Z(p), .004), Z(p) - 1.452, .004), .004), TL, TH, IVORY, blur=3., only=CB)
vtop = lambda p: Z(p) - (1.262 + .95 * np.abs(X(p, 1)))   # vest: a deep V over the shirt
worn("corset", lambda p, d: SM(SM(d - .0115, np.abs(X(p, 1)) - .150, .004), SM(vtop(p), 1.00 - Z(p), .003), .003), TL, TH, LEATHER, .0035, 3., only=CB)
worn("corsetrim", lambda p, d: SM(SM(d - .0135, np.abs(vtop(p) + .004) - .0046, .002), np.abs(X(p, 1)) - .13, .002), TL, TH, GOLD, .003, 3., only=CB)
worn("placket", lambda p, d: SM(SM(d - .0135, np.abs(X(p, 1)) - .0035, .001), SM(SM(1.05 - Z(p), Z(p) - 1.258, .002), .0 - X(p, 0), .002), .002), TL, TH, GOLD, .003, only=CB)
# coat body: open in front, the right side reaching further across
def gap(p):   # below zero inside the opening
    z = Z(p); l = .052 + .36 * clip(z - 1.20, 0, .3) + .25 * clip(1.16 - z, 0, .2); r_ = -.030 - .42 * clip(z - 1.20, 0, .3) - .35 * clip(1.16 - z, 0, .2); y = X(p, 1); return np.where(X(p, 0) > -.02, np.maximum(y - l, r_ - y), .2)
coat = lambda p, d, k=0.: SM(SM(d - .0205 - k, np.abs(X(p, 1)) - .172, .006), SM(Z(p) - 1.455, 1.030 - Z(p), .003), .003)
worn("coat", lambda p, d: SM(coat(p, d), -gap(p), .003), TL, TH, INKC, .0035, 3., only=CB)
worn("coatrim", lambda p, d: SM(coat(p, d, .0045), np.abs(gap(p) - .006) - .0065, .002), TL, TH, ORANGE, .003, 3., only=CB)
belt = lambda p, k=.08: Z(p) - 1.030 - k * X(p, 1)
worn("belt", lambda p, d: SM(d - .027, np.abs(belt(p)) - .0165, .004), TL, TH, LEATHER, .003, 3., only=CB); worn("belt2", lambda p, d: SM(d - .030, np.abs(belt(p, -.40) + .030) - .0075, .003), TL, TH, LEATHER, .003, 3., only=CB)
strap = lambda p: (Z(p) - 1.24) * .62 + X(p, 1) * .785
worn("strap", lambda p, d: SM(SM(d - .0295, np.abs(strap(p)) - .013, .003), SM(1.03 - Z(p), np.abs(X(p, 1)) - .158, .003), .003), TL, TH, LEATHER, .003, 3., only=CB)
TB = CB; P, n = front(.0, 1.030, .028); trinket("buckle", disc(.027, .009, 4), P, n, GOLD); trinket("gem1", tr(T(.008), sphere(.006, .009, .013, n=6, m=5)), P, n, GEM); P, n = front(-.052, 1.306, .031); trinket("stud", disc(.012, .006, 4), P, n, GOLD)
def rbox(a, b, c, r=.35): return sphere(1, 1, 1, n=28, m=18, fn=lambda v: np.sign(v) * np.abs(v) ** r * [a, b, c])   # his notebook, hanging at the left hip
P = A(.03, .185, .965); n = unit(A(.25, 1, 0)); trinket("book", rbox(.016, .050, .066), P, n, LEATHER); trinket("pages", rbox(.012, .053, .060), P + n * -.0, n, IVORY); trinket("bookband", rbox(.0185, .007, .068), P + unit(np.cross(n, A(0, 0, 1))) * .022, n, ORANGE)
for r, s in (("", 1), ("R", -1)):
    ay = lambda p: X(p, 1) * s; sz = J["sho" + r][2]; wy = abs(J["wri" + r][1]); ey = abs(J["elb" + r][1]); ON = ["arm" + r, "fore" + r, "hand" + r, "chest"]
    tube = lambda p, R_: np.hypot(Z(p) - sz + .006, X(p, 0) - .004) - R_ + .20 * clip(.19 - ay(p), 0, .05); lohi = lambda y0, y1, h=.10: (A(-.10, min(y0 * s, y1 * s), sz - h), A(.13, max(y0 * s, y1 * s), sz + h))
    end = wy - .035 if s < 0 else ey + .010; lo, hi = lohi(.10, end + .05); fl = lambda p: .0145 + .05 * clip(ay(p) - end + .10, 0, .10); hem = lambda p: ay(p) - end - .25 * (Z(p) - sz)
    worn("sleeve" + r, lambda p, d: SM(SM(d - fl(p), tube(p, .088), .003), SM(hem(p), .135 - ay(p), .004), .004), lo, hi, INKC, .0035, 3., only=ON)
    w = .030 if s < 0 else .013; worn("cuff" + r, lambda p, d: SM(d - fl(p) - .0035, np.abs(hem(p) + w * .9) - w, .003), lo, hi, ORANGE, .003, 3., only=ON); worn("ring" + r, lambda p, d: SM(d - fl(p) - .0055, np.abs(hem(p) + w * 1.9) - .0030, .002), lo, hi, GOLD, .003, 3., only=ON)
    lo, hi = A(-.07, min((wy - .07) * s, (wy + .19) * s), sz - .09), A(.14, max((wy - .07) * s, (wy + .19) * s), sz + .06); FI = [f"{f}{i}{r}" for f in FING for i in (1, 2)]
    worn("glove" + r, lambda p, d: SM(d - .0034, SM(wy - .055 - ay(p), ay(p) - wy - .080, .002), .002), lo, hi, LEATHER if s < 0 else CHAR, .0025, 1.2, only=ON + FI)
    if s > 0:   # the gauntlet: smooth dark plates with relic crystals growing out of them
        lo, hi = lohi(ey + .0, wy + .10, .11); worn("under", lambda p, d: SM(d - .0040, np.abs(ay(p) - (ey + .03)) - .06, .002), lo, hi, CHAR, .003, only=ON)
        e0, e1 = ey + .050, wy - .012; edge = lambda p: e0 - ay(p) - .9 * clip(Z(p) - sz + .01, -.05, .05)
        worn("gaunt", lambda p, d: SM(d - .0120 - .16 * clip(e0 + .05 - ay(p), 0, .07), SM(ay(p) - e1, edge(p), .003), .003), lo, hi, STEEL, .003, 2.6, only=ON)
        worn("gauntrim", lambda p, d: SM(d - .0145 - .16 * clip(e0 + .05 - ay(p), 0, .07), np.abs(edge(p) + .005) - .0045, .002), lo, hi, GOLD, .003, 2.6, only=ON); worn("gauntrim", lambda p, d: SM(d - .0145, np.abs(ay(p) - e1 + .004) - .0040, .002), lo, hi, GOLD, .003, 2.6, only=ON)
        worn("handplate", lambda p, d: SM(SM(d - .0085, sz + .006 - Z(p), .002), SM(ay(p) - wy - .085 + .6 * np.abs(X(p, 0) - .028), wy + .004 - ay(p), .002), .002), A(-.05, wy - .02, sz - .06), A(.10, wy + .11, sz + .05), STEEL, .0025, 1.6, only=["hand"])
        for yy, xx, hh, rr, tl in ((ey + .100, -.012, .115, .017, -38), (ey + .145, .010, .090, .014, -30), (ey + .185, -.008, .064, .011, -24), (ey + .125, .032, .062, .011, -34)):
            c_ = crystal(hh, rr); q = tr(T(xx, yy, sz + .012) @ R("x", -tl) @ R("y", (xx - .004) * 500), c_[:2] if len(c_) > 2 else c_); put("crystal", q[0], q[1], CRYST, bone="fore"); PIECES[-1].data.polygons.foreach_set("use_smooth", [False] * len(PIECES[-1].data.polygons))
        q = tr(T(.024, wy + .045, sz + .030), sphere(.012, .018, .010, n=6, m=5)); put("crystal", q[0], q[1], CRYST, bone="hand")
    # boots
    zz, hy, ax = Z, J["ank" + r][1], J["ank" + r][0]; lo, hi = A(-.17, hy - .13, -.02), A(.25, hy + .13, .56); LN = ["thigh" + r, "shin" + r, "foot" + r, "toe" + r]
    def leg(name, fn, *a, **k): return worn(name, lambda p, d: SM(fn(p, d), .003 - ay(p), .002), *a, **k)
    def boot_f(p, d):
        k_ = clip((X(p, 0) - .095) / .02, 0, 1); d = np.maximum(d, -.03) * (1 - k_) + .06 * k_; t = clip((zz(p) - .30) / .14, 0, 1); shoe = np.maximum(np.linalg.norm((p - A(.034, hy + .004 * s, .037)) / np.stack([np.full(p.shape[:-1], .134), .040 - .12 * clip(X(p, 0) - .08, 0, .12), np.full(p.shape[:-1], .040)], -1), axis=-1) * .05 - .05, -.05); return smin_(d - .006 - .007 * t, shoe, .024)
    cuff = lambda p: zz(p) - .420 - .5 * clip(X(p, 0) + .02, -.06, .08)
    leg("boot" + r, lambda p, d: SM(SM(boot_f(p, d), cuff(p), .003), .010 - zz(p), .005), lo, hi, LEATHER, .0035, only=LN); leg("sole" + r, lambda p, d: SM(boot_f(p, d) - .003, np.abs(zz(p) - .007) - .010, .003), lo, hi, CHAR, .003, only=LN)
    leg("bootrim" + r, lambda p, d: SM(boot_f(p, d) - .0035, np.abs(cuff(p) + .010) - .0105, .002), lo, hi, INKC, .003, only=LN); leg("bootline" + r, lambda p, d: SM(boot_f(p, d) - .0045, np.abs(cuff(p) + .023) - .0032, .002), lo, hi, GOLD, .003, only=LN)
    for z0 in (.150, .285): leg("bstrap" + r, lambda p, d: SM(boot_f(p, d) - .0035, np.abs(zz(p) - z0 - .22 * X(p, 0)) - .0085, .002), lo, hi, INKC, .003, only=LN)
print("worn", round(time.time() - t0))
# ---- coat tails (long, split behind, the left one longer), and a scarf with one flying end
I_L = cloth_image("capeL", 1600, 1600, C_INK, C_INK, C_TE, None, hem=.05); I_S = cloth_image("scarf", 400, 1600, C_TE, C_TE, C_GO, None, hem=.05)
def tail(name, a0, a1, L, cols, img, pt):
    nu, nv = 46, 40; an = np.radians(np.linspace(a0, a1, 9)); c_ = lambda t, q: (.004 + (.128 + .10 * t) * math.cos(q), (.166 + .115 * t) * math.sin(q), 1.048 - L * t * (1 + pt((q - an[0]) / (an[-1] - an[0])))); o = cloth(name, [[c_(t, q) for q in an] for t in np.linspace(0, 1, 8)], img, nu, nv, lambda v: {}); pin = np.zeros(nu * nv); pin[:nv] = 1; pin[nv:3 * nv] = .7; pin[3 * nv:6 * nv] = .25; return (o, pin, .8, (name, "hips", nu, nv, cols, 4))
SH = [tail("capeL", 74, 179, .64, 3, I_L, lambda u: -.14 + .30 * abs(u - .15)), tail("capeR", 181, 292, .54, 3, I_L, lambda u: -.14 + .30 * abs(u - .75))]
G = [[A(-.112 - .10 * t - .03 * math.sin(3 * t), .035 + .05 * t + w, 1.452 - .56 * t + .09 * (abs(w) / .035) * t ** 2) for w in np.linspace(-.035 - .012, .035 + .012, 7) * (.7 + .75 * t)] for t in np.linspace(0, 1, 8)]
o = cloth("scarf", G, I_S, 36, 14, lambda v: {}); pin = np.zeros(36 * 14); pin[:14] = 1; pin[14:42] = .5; SH.append((o, pin, 2., ("scarf", "chest2", 36, 14, 1, 5)))
prox = worn("proxy", lambda p, d: d - np.interp(Z(p), [0, .40, .46, .96, 1.04, 1.5], [.022, .022, .012, .014, .026, .028]), A(-.20, -.34, -.02), A(.25, .34, 1.50), CHAR, .010, 1.0); PIECES.pop(); t1 = time.time()
simulate([q[:3] for q in SH], [prox], 32)
from scipy.ndimage import gaussian_filter1d
for o, *_ in SH[:2]:   # iron out the small crumples, keep the big folds
    g = np.array([q.co for q in o.data.vertices]).reshape(46, 40, 3); top = g[0].copy(); g = gaussian_filter1d(g, 3., axis=0, mode="nearest"); g[0] = top; k = gaussian_filter1d(gaussian_filter1d(g, 2.2, axis=1, mode="nearest"), 1.6, axis=0, mode="nearest"); k += (g[:, [0]] - k[:, [0]]) * np.exp(-np.arange(40) / 3.)[None, :, None] + (g[:, [-1]] - k[:, [-1]]) * np.exp(-np.arange(40)[::-1] / 3.)[None, :, None]; k[0] = g[0]; o.data.vertices.foreach_set("co", k.astype(np.float32).ravel()); o.data.update()
[chains(*q) for q in SH]; bpy.data.objects.remove(prox); print("cloth", round(time.time() - t1), flush=True)
for o in [q[0] for q in SH]:
    q = o.modifiers.new("smooth", "SMOOTH"); q.factor = .5; q.iterations = 10 if o.name.startswith("cape") else 3; s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .006; s.offset = 0; c = o.name.startswith("cape"); s.material_offset = int(c)
    if c: m = o.data.materials[0]; o.data.materials[0] = ORANGE; o.data.materials.append(m)   # dark outside, orange lining; s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
# standing collar of the coat, higher on the left, and the scarf's loose wrap inside it
def ring(t, q, a=0.): return A(-.016 + (.088 + .040 * t) * math.cos(q), (.090 + .034 * t) * math.sin(q), 1.432 - .045 * max(0, math.cos(q)) + (.072 + .022 * math.sin(q) + .018 * max(0, math.cos(q))) * t)
an = np.radians(np.linspace(46, 306, 19)); CO = [[ring(t, q) for q in an] for t in np.linspace(0, 1, 5)]; v, f = sheet(CO, 12, 72); put("collar", v, f, INKC, W=CW(v), solid=.006); v, f = sheet([[c + A(0, 0, .007 * (t - .5)) for c in CO[4]] for t in np.linspace(0, 1, 4)], 4, 72); put("collarrim", v, f, ORANGE, W=CW(v), solid=.0085)
th = np.linspace(0, 2 * math.pi, 73)[:-1]; V = []; K = 14
for q in th:
    c = A(-.012 + .070 * math.cos(q), .074 * math.sin(q), 1.452 - .026 * math.cos(q) - .012 * math.sin(q)); o_ = A(math.cos(q), math.sin(q), 0)
    for a in np.linspace(0, 2 * math.pi, K, endpoint=False): k = (1 + .10 * math.cos(2 * q + .6)); V.append(c + o_ * (.021 * k * np.sign(math.cos(a)) * abs(math.cos(a)) ** .8) + A(0, 0, .030 * k * np.sign(math.sin(a)) * abs(math.sin(a)) ** .9))
V = np.array(V); put("wrap", V, [(i * K + j, ((i + 1) % 72) * K + j, ((i + 1) % 72) * K + (j + 1) % K, i * K + (j + 1) % K) for i in range(72) for j in range(K)], ORANGE, W=CW(V), sub=1)
# ---- sword: its own model along +X, the hand at the origin; one straight edge, a line of crystal down the middle
def sp(name, m, mat): put("spear_" + name, m[0], m[1], mat, posed=True, rest=m[0])
sp("grip", sweep([(-.105, 0, 0), (.085, 0, 0)], [.0135, .0145], n=12, m=24), LEATHER); sp("pommel", sweep([(-.150, 0, 0), (-.135, 0, 0), (-.112, 0, 0), (-.10, 0, 0)], [.003, .018, .016, .012], n=6, m=8), GOLD)
for x in (-.04, .02): sp("band", sweep([(x - .004, 0, 0), (x + .004, 0, 0)], [.0165, .0165], n=12, m=4), GOLD)
for s in (-1, 1): sp("guard", sweep([(.095, 0, 0), (.100, 0, s * .040), (.118, 0, s * .080), (.155, 0, s * (.105 if s > 0 else .090))], [.017, .014, .010, .001], [.013, .011, .008, .001], n=8, m=16, hint=(0, 1, 0)), GOLD)
sp("core", tr(T(.112, 0, 0), sphere(.022, .019, .026, n=6, m=6)), GEM)
def edge_blade(st):   # stations: x, back edge, cutting edge, half thickness
    V, F = [], []
    for x, b, e, t in st: m_ = b * .45 + e * .55; V += [(x, 0, b), (x, t, m_), (x, 0, e), (x, -t, m_)]
    for i in range(len(st) - 1): F += [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for j in range(4)]
    return np.array(V, float), F + [(3, 2, 1, 0), tuple(4 * (len(st) - 1) + j for j in range(4))]
sp("blade", edge_blade([(.115, .020, -.022, .009), (.150, .026, -.030, .009), (.62, .024, -.030, .0075), (.80, .024, -.034, .007), (.90, .010, -.026, .005), (1.00, -.022, -.024, .0008)]), STEEL)
sp("inlay", edge_blade([(.150, .0055, -.0095, .0108), (.60, .0035, -.0095, .0092), (.70, -.003, -.005, .0060)]), GEM)
for o in PIECES[-2:]: o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
