t0 = time.time(); X = lambda p, i: p[..., i]; clip = np.clip
# ---- skin and face, from the professional base
hsv = lambda im, f: (lambda a: (a.__setitem__((..., slice(0, 3)), f(a[..., :3])), a)[1])(pix(im))
def retone(rgb_, k=(1.0, .985, .97)): return np.clip(rgb_ * k, 0, 1)
def disk(sh, c, rx, ry): y, x = np.mgrid[0:sh[0], 0:sh[1]].astype(float); return clip((1 - np.hypot((x / sh[1] - c[0]) / rx, (y / sh[0] - c[1]) / ry)) * min(rx * sh[1], ry * sh[0]) + .5, 0, 1)[..., None]
def crisp(a, k=.5): return clip((cv2.GaussianBlur(a, (0, 0), .8) - k) * 5 + .5, 0, 1)
C_SK, C_SS = "#f2d2bf", "#c98f88"
def shade_map(m, sh, fn):
    """Paint a crisp shadow into the skin picture: fn(points on the surface) > 0 is in shade."""
    from scipy.interpolate import LinearNDInterpolator
    u = np.concatenate(m["uv"]); i = np.concatenate(m["f"]); u, k = np.unique(u.round(5), axis=0, return_index=True); y, x = np.mgrid[0:sh[0]:2, 0:sh[1]:2]; p = LinearNDInterpolator(u, m["v"][i[k]])(np.c_[(x.ravel() + .5) / sh[1], 1 - (y.ravel() + .5) / sh[0]]); g = np.nan_to_num(fn(p), nan=-1.).reshape(x.shape).astype(np.float32); return clip(cv2.resize(g, (sh[1], sh[0]), interpolation=cv2.INTER_LINEAR) / .0006 + .5, 0, 1)[..., None]
for k, m in B.m.items():
    tex = m["img"]; low = k.lower(); v = m["v"].copy(); sub = 2; a = pix(tex); sh = a.shape[:2]
    if "extra" in low: continue
    if "iris" in low:
        a[..., :3] = hexc("#14323a")
        for x in (.25, .75):
            for c_, dy, rx, ry in (("#24767a", .02, .093, .222), ("#1a4f58", -.06, .085, .150), ("#74d3c4", .125, .060, .095), ("#0d1c22", -.02, .046, .115)): q = disk(sh, (x, .505 + dy), rx, ry); a[..., :3] = a[..., :3] * (1 - q) + hexc(c_) * q
        a[..., 3] = crisp(a[..., 3]); tex = image("iris", a)
    elif "highlight" in low: a[..., :3] = 1; a[..., 3] = crisp(a[..., 3]); tex = image("hl", a)
    elif "brow" in low: a[..., :3] = hexc("#173940"); a[..., 3] = crisp(cv2.dilate(a[..., 3], np.ones((9, 5))), .14); tex = image("brow", a); v[:, 2] -= .003 + .10 * (.030 - np.abs(v[:, 1]))
    elif "eyeline" in low or "lash" in low: a[..., :3] = hexc("#1b171d"); a[..., 3] = crisp(cv2.dilate(a[..., 3], np.ones((7, 3))) if "line" in low else a[..., 3], .35); tex = image(k, a)
    elif "mouth" in low: a[..., :3] = np.where(a[..., :1] > .85, a[..., :3], a[..., :3] * .8); a[: sh[0] // 2, : sh[1] // 2, :3] = hexc("#e9ddd8"); tex = image("mouth", a); v[:, 0] -= .005
    elif "white" in low: a[..., :3] = hexc("#f3eee8"); a[..., 3] = 1; tex = image("white", a)
    elif "face_00" in low:   # flat skin; only the nose, mouth and lids stay drawn, with the fringe's shadow over the brow
        g = a[..., :3].mean(-1); d = clip((g / cv2.GaussianBlur(g, (0, 0), 14) - .90) / .08, 0, 1); yy, xx = np.mgrid[0:sh[0], 0:sh[1]] / sh[0]; d = np.where((np.abs(xx - .5) < .06) & (yy > .60) & (yy < .80), d, 1.)[..., None]
        H_ = lambda p: (p - J["head"]) / .86 + J["head"]; fr = lambda p: (lambda q: np.where(X(q, 0) > .02, X(q, 2) - (1.5145 - .010 * np.abs(((X(q, 1) * 38 + .3) % 1) * 2 - 1) - .30 * clip(np.abs(X(q, 1)) - .040, 0, .1)), X(q, 2) - 1.38))(H_(p))
        q = shade_map(m, sh, fr); c_ = hexc(C_SK) * (1 - q) + hexc(C_SS) * q; a[..., :3] = c_ * d + hexc("#8d4a48") * (1 - d); tex = image(k, clip(a, 0, 1))
    elif "skin" in low: q = shade_map(m, sh, lambda p: np.where(np.abs(X(p, 1)) < .10, np.minimum(X(p, 2) - 1.352 - .10 * X(p, 1), .05), -1.)); a[..., :3] = hexc(C_SK) * (1 - q) + hexc(C_SS) * q; tex = image(k, a)
    skin = "skin" in low or "mouth" in low
    mt = material(k, "#ffffff", .6 if skin else .35, img=tex, alpha=not skin, vary=0, dirt=.35 if skin else 0, spec=.18 if skin else .5)
    W = np.array([[w.get(b, 0) for b in BN] for w in m["w"]]); W /= W.sum(1, keepdims=True)
    if "Face_00" in k or "Body" in k: v = v
    put("skin_" + k[11:20], v, m["f"], mt, W=W, uv=m["uv"]); o = PIECES[-1]; o["face"] = bool(m["shapes"])
    if m["shapes"]:
        o.shape_key_add(name="Basis")
        for nm, q in zip(B.keys, m["shapes"]):
            d = q - m["v"]
            if np.abs(d).max() > 1e-5: k_ = o.shape_key_add(name=nm.split("Fcl_")[-1], from_mix=False); k_.data.foreach_set("co", (v + d).astype(np.float32).ravel()); k_.value = 0
# ---- close-fitting pieces, grown outward from the skin
def worn(name, fn, lo, hi, mat, res=.004, blur=2.2, bone=None, only=None):
    v, f, n = B.shell(fn, lo, hi, res, blur); print(name, len(v), round(time.time() - t0), flush=True); o = put(name, v, f, mat, bone=bone, W=None if bone else B.weigh(v, only=only)); m = o.modifiers.new("smooth", "SMOOTH"); m.factor = .5; m.iterations = 5; return o
def fold(p, axis, amp, freq, s=0.): a = X(p, axis); b = X(p, (axis + 1) % 3); c = X(p, (axis + 2) % 3); w = np.sin(a * freq + 2.2 * np.sin(b * 31 + s) + 1.6 * np.sin(c * 27 + 2 * s)); return amp * np.abs(w) ** .6 * np.sign(w)
SM = lambda a, b, k: -smin_(-a, -b, k)
def smin_(a, b, k): h = np.maximum(k - abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
clip = np.clip; TL, TH = A(-.17, -.20, .80), A(.20, .20, 1.42)
TB = ["hips", "spine", "chest", "arm", "armR"]; TN = TB + ["chest2", "neck"]
worn("leggings", lambda p, d: SM(d - .003, X(p, 2) - .985, .006), A(-.16, -.19, .36), A(.17, .19, 1.0), CHAR, only=["hips", "thigh", "thighR", "shin", "shinR"])
worn("tunic", lambda p, d: SM(SM(d - .007, np.abs(X(p, 1)) - .124, .008), SM(.94 - X(p, 2), X(p, 2) - 1.330, .004), .004), TL, TH, IVORY, blur=3., only=TB); PIECES[-1].modifiers["smooth"].iterations = 30
worn("placket", lambda p, d: SM(SM(d - .0095, np.abs(X(p, 1)) - .0055, .001), SM(SM(1.05 - X(p, 2), X(p, 2) - 1.30, .002), .0 - X(p, 0), .002), .002), TL, TH, TEAL, .003, only=TB)
top = lambda p: X(p, 2) - (1.120 - .30 * np.abs(X(p, 1)) * np.where(X(p, 0) > 0, 1, .3))   # rises to a point in front
worn("corset", lambda p, d: SM(d - .0125, SM(top(p), .955 - X(p, 2), .004), .004), TL, TH, INKC, .003, only=TB)
worn("corsetrim", lambda p, d: SM(d - .0148, np.abs(top(p) + .003) - .0034, .002), TL, TH, GOLD, .003, only=TB)
belt = lambda p, k=.10: X(p, 2) - .962 - k * X(p, 1)
worn("belt", lambda p, d: SM(d - .018, np.abs(belt(p)) - .0135, .004), TL, TH, LEATHER, .003, only=TB); worn("belt2", lambda p, d: SM(d - .021, np.abs(belt(p, -.36) + .020) - .0065, .003), TL, TH, LEATHER, .003, only=TB)
def front(y, z, out, sgn=1):   # a point on the body front
    x = np.linspace(.30, -.05, 700) * sgn; q = np.c_[x, np.full(700, y), np.full(700, z)]; d, i = B.tree.query(q); k = np.argmax(((q - B.sp[i]) * B.sn[i]).sum(1) < out); return q[k], B.sn[i[k]]
WAIST = lambda P: B.weigh(np.array([P]), only=TB).repeat(1, 0)
def trinket(name, m, P, n, mat, upv=(0, 0, 1), sub=0):
    Mx = frame(P, n, upv); v = xf(Mx, m[0]); W = B.weigh(np.array([P]), only=TB).repeat(len(v), 0); put(name, v, m[1], mat, W=W, sub=sub)
def disc(r, h, k=24): return tr(R("y", 90), lathe([(0, -.004), (r, -.004), (r, h * .4), (r * .82, h), (r * .60, h * .75), (0, h * .75)], k))
P, n = front(.0, .962, .019); trinket("buckle2", disc(.024, .009, 4), P, n, GOLD); trinket("gem1", tr(T(.008), sphere(.006, .008, .012, n=6, m=5)), P, n, GEM)
def pouch(y, z, s, mat):
    P = A(-.005, y, z); n = unit(A(.35, np.sign(y), 0)); bx = lambda a, b, c, r: sphere(1, 1, 1, n=20, m=14, fn=lambda v: np.sign(v) * np.abs(v) ** r * [a, b, c])
    trinket("pouch", bx(.020 * s, .030 * s, .034 * s, .45), P + n * .150, n, mat); trinket("flap", tr(T(.003 * s, 0, .012 * s), bx(.022 * s, .032 * s, .024 * s, .45)), P + n * .150, n, INKC); trinket("pin", tr(T(.024 * s, 0, -.006 * s), disc(.005, .005, 4)), P + n * .150, n, GOLD)
for r, s in (("", 1), ("R", -1)):
    ay = lambda p: X(p, 1) * s; lohi = lambda y0, y1, z0=1.20, z1=1.40, x0=-.09, x1=.10: (A(x0, min(y0 * s, y1 * s), z0), A(x1, max(y0 * s, y1 * s), z1)); ON = ["arm" + r, "fore" + r, "hand" + r, "chest"]
    # Short ivory sleeve cut to a point, a long dark undersleeve, one smooth bracer.
    tube = lambda p, R_: np.hypot(X(p, 2) - 1.302, X(p, 0) + .004) - R_ + .25 * clip(.150 - ay(p), 0, .05)   # keeps sleeves on the arm, off the chest
    lo, hi = lohi(.07, .60, 1.20, 1.40); worn("under" + r, lambda p, d: SM(SM(d - .0032, tube(p, .058), .003), SM(ay(p) - .550, .102 - ay(p), .003), .003), lo, hi, CHAR, .0035, only=ON)
    lo, hi = lohi(.07, .26); fl = lambda p: .0075 + .10 * clip(ay(p) - .125, 0, .12); hem = lambda p: ay(p) - (.192 if s < 0 else .160) - .45 * (X(p, 2) - 1.300)
    worn("sleeve" + r, lambda p, d: SM(SM(d - fl(p), tube(p, .070), .003), SM(hem(p), .104 - ay(p), .004), .004), lo, hi, IVORY, .003, 4., only=ON)
    worn("cuff" + r, lambda p, d: SM(SM(d - fl(p) - .002, tube(p, .072), .002), np.abs(hem(p) + .005) - .0042, .002), lo, hi, GOLD, .003, only=ON)
    lo, hi = lohi(.33, .60, 1.24, 1.36); edge = lambda p: .372 - ay(p) - .6 * clip(X(p, 0), -.03, .04)
    worn("bracer" + r, lambda p, d: SM(d - .0090 - .08 * clip(.41 - ay(p), 0, .06), SM(ay(p) - .520, edge(p), .003), .003), lo, hi, LEATHER, .003, only=ON)
    worn("ring" + r, lambda p, d: SM(d - .0110 - .08 * clip(.41 - ay(p), 0, .06), np.abs(edge(p) + .004) - .0034, .002), lo, hi, GOLD, .003, only=ON); worn("ring" + r, lambda p, d: SM(d - .0110, np.abs(ay(p) - .514) - .0034, .002), lo, hi, GOLD, .003, only=ON)
    worn("glove" + r, lambda p, d: SM(d - .0032, SM(ay(p) - .618, .535 - ay(p), .002), .002), A(-.07, min(.52 * s, .64 * s), 1.23), A(.12, max(.52 * s, .64 * s), 1.36), LEATHER, .0025, 1.2, only=ON + [f"{f}{i}{r}" for f in FING for i in (1, 2)])
    # Boots: soft leather shaft with creases, straps, a stitched seam, steel shin and knee guards.
    hy = J["ank" + r][1]; lo, hi = A(-.16, hy - .11, -.02), A(.22, hy + .11, .56); LN = ["thigh" + r, "shin" + r, "foot" + r, "toe" + r]
    zz = lambda p: X(p, 2); worn0 = worn
    def leg(name, fn, *a, **k): return worn0(name, lambda p, d: SM(fn(p, d), .003 - ay(p), .002), *a, **k)
    def boot_f(p, d):
        k_ = clip((X(p, 0) - .085) / .02, 0, 1); d = np.maximum(d, -.03) * (1 - k_) + .06 * k_; t = clip((zz(p) - .34) / .14, 0, 1); shoe = np.maximum(np.linalg.norm((p - A(.034, hy + .003 * s, .036)) / np.stack([np.full(p.shape[:-1], .136), .038 - .10 * clip(X(p, 0) - .06, 0, .12), np.full(p.shape[:-1], .040)], -1), axis=-1) * .05 - .05, -.05); return smin_(d - .006 - .008 * t, shoe, .022)
    cuff = lambda p: zz(p) - .470 - .9 * clip(X(p, 0) + .02, -.05, .06)   # climbs to a point in front of the knee
    leg("boot" + r, lambda p, d: SM(SM(boot_f(p, d), cuff(p), .003), .010 - zz(p), .005), lo, hi + A(0, 0, .06), INKC, .0035, only=LN)
    leg("sole" + r, lambda p, d: SM(boot_f(p, d) - .003, np.abs(zz(p) - .007) - .009, .003), lo, hi, LEATHER, .003, only=LN)
    leg("bootrim" + r, lambda p, d: SM(boot_f(p, d) - .0028, np.abs(cuff(p) + .004) - .0045, .002), lo, hi + A(0, 0, .06), GOLD, .003, only=LN)
    leg("bstrap" + r, lambda p, d: SM(boot_f(p, d) - .003, np.abs(zz(p) - .150 - .30 * X(p, 0)) - .0065, .002), lo, hi, GOLD, .003, only=LN)
    ridge = lambda p: np.abs(X(p, 1) - hy - .010 * s); leg("greave" + r, lambda p, d: SM(boot_f(p, d) - .010 + .25 * ridge(p), SM(np.maximum(zz(p) - .520 + 2.2 * ridge(p), .215 - zz(p) + 3.2 * ridge(p)), ridge(p) - .034, .002), .002), lo, hi + A(.02, 0, .06), STEEL, .003, only=LN)
# Layered pauldron on the left shoulder.
sc_ = J["sho"] + A(0, .035, .012)
for i, (off, rad) in enumerate(((.050, .058), (.026, .066), (.0, .074))):
    c0 = sc_ + A(0, off, -.010 * i * 0 - .16 * off); dome = lambda p, g=0: np.linalg.norm((p - c0) * [.95, 1.12, 1.], axis=-1) - rad - g; cut = lambda p: -((p - c0) @ unit(A(0, -.42, .9))) + .006
    worn(f"pauld{i}", lambda p, d: SM(SM(dome(p), -(dome(p) + .007), .002), cut(p), .003), sc_ - .12, sc_ + .13, STEEL, .003, .1, bone="arm"); worn(f"pauldrim{i}", lambda p, d: SM(SM(dome(p, .003), -(dome(p) + .008), .002), np.abs(cut(p) + .006) - .0055, .002), sc_ - .12, sc_ + .13, GOLD, .003, .1, bone="arm")
print("worn", round(time.time() - t0)); 
# ---- free cloth: tunic tails, side panels, cape, hood
I_IV = cloth_image("tails", 900, 1300, C_IV, C_TE, C_GO, None, hem=.05); I_TE = cloth_image("sides", 1100, 800, C_TE, C_TE, C_GO, None, hem=.09); I_CA = cloth_image("cape", 2400, 2000, C_INK, C_TE, C_GO, (.5, .47, .15, C_IV), hem=.055)
def panel(name, a0, a1, L, flare, img, out, nu=44, nv=36, rise=0, wide=.122, point=lambda u: 0):
    an = np.radians(np.linspace(a0, a1, 7)); G = [[(.004 + (.100 + out + flare * t) * math.cos(q), (wide + (.022 * t if wide > .13 else 0) + out + flare * t) * math.sin(q), .947 + rise * abs(math.sin(q)) - L * t * (1 + point(abs((q - an[3]) / (an[6] - an[3]))))) for q in an] for t in np.linspace(0, 1, 7)]
    o = cloth(name, G, img, nu, nv, lambda v: {}); pin = np.zeros(nu * nv); pin[:nv] = 1; pin[nv:2 * nv] = .8; pin[2 * nv:5 * nv] = .3; return (o, pin, 4., (name, "hips", nu, nv, 2, 3))
def chains(o, pin, stiff, how):
    """Hanging bones for a settled sheet: `cols` chains of `segs` joints, with smooth weights between them."""
    name, parent, nu, nv, cols, segs = how; P = np.array([q.co for q in o.data.vertices]).reshape(nu, nv, 3); t, u = np.linspace(0, 1, nu), np.linspace(0, 1, nv); uc = (np.arange(cols) + .5) / cols; hat = lambda x, n: np.stack([clip(1 - np.abs(clip(x, 0, n - 1) - i), 0, 1) for i in range(n)], -1)
    a, b = hat(t * segs - .5, segs), hat(u * cols - .5, cols)
    for c in range(cols):
        j = [P[int(round(k / segs * (nu - 1))), int(round(uc[c] * (nv - 1)))] for k in range(segs + 1)]; CH[f"{name}{c}"] = (parent, np.array(j))
        for k in range(segs): vgroup(o, f"{name}{c}_{k + 1}", (a[:, None, k] * b[None, :, c]).ravel())
PT = lambda u: .34 * (1 - u) - .10; SW = lambda u: .30 * u - .12
SH = [panel("side", 48, 132, .24, .045, I_TE, .010, wide=.152, point=PT), panel("sideR", -132, -48, .24, .045, I_TE, .010, wide=.152, point=PT), panel("front", -30, 30, .40, .035, I_IV, .016, 40, 28, point=PT), panel("back", 146, 214, .46, .05, I_IV, .016, 40, 28, point=SW)]
G = []
CL = lambda q: .68 + .24 * min(abs(q) / .85, 1) - .26 * max(0, abs(q) - .85)   # swallow tail
for t in np.linspace(0, 1, 9): G.append([(-.052 - (.040 + .13 * t) * math.cos(q * .8) - .03 * t + .010 * t * math.sin(5 * q + .6), (.120 + .13 * t) * math.sin(q), 1.372 - .030 * (1 - math.cos(q)) - CL(q) * t) for q in np.linspace(-1.35, 1.35, 25)])
CW = lambda v: {"chest2": np.ones(len(v))}
cp = cloth("cape", G, I_CA, 56, 60, lambda v: {}); pin = np.zeros(56 * 60); pin[:60] = 1; pin[60:120] = .6; SH.append((cp, pin, .8, ("cape", "chest2", 56, 60, 3, 5)))
prox = worn("proxy", lambda p, d: d - np.interp(X(p, 2), [0, .44, .50, .92, .98, 1.1, 1.5], [.018, .018, .010, .010, .012, .016, .020]), A(-.17, -.30, -.02), A(.22, .30, 1.42), CHAR, .010, 1.0); PIECES.pop(); t1 = time.time()
simulate([q[:3] for q in SH], [prox], 32); [chains(*q) for q in SH]; bpy.data.objects.remove(prox); print("cloth", round(time.time() - t1), flush=True)
for o in [q[0] for q in SH]:
    for k, v in (("t", None),): s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .005; s.offset = 0; o.data.materials.append(TEAL); s.material_offset = int(o is cp)
    if o.name.startswith("side"): q = o.modifiers.new("smooth", "SMOOTH"); q.factor = .5; q.iterations = 14; o.modifiers.move(len(o.modifiers) - 1, 0)
    s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
# Mantle: smooth over both shoulders, pointed front and back, with a sharp standing collar.
vee = lambda p: 1.262 + .62 * np.maximum(np.abs(X(p, 1)) - .0, 0) * np.where(np.abs(X(p, 1)) < .10, 1, 1) - .9 * clip(np.abs(X(p, 1)) - .085, 0, .2) - X(p, 2); MB = ["chest2", "chest", "clav", "clavR", "neck"]
worn("mantle", lambda p, d: SM(SM(smin_(d - .0165, np.linalg.norm(p - A(.022, 0, 1.335), axis=-1) - .040, .02), vee(p), .003), SM(X(p, 2) - 1.366, np.abs(X(p, 1)) - .150, .004), .004), A(-.18, -.20, 1.16), A(.20, .20, 1.44), INKC, .0035, 3., only=MB)
worn("mantlerim", lambda p, d: SM(SM(d - .0185, np.abs(vee(p) + .0045) - .0042, .002), np.abs(X(p, 1)) - .150, .003), A(-.18, -.20, 1.16), A(.20, .20, 1.44), GOLD, .003, 3., only=MB)
CO = [[A(-.022 + (.066 + .030 * t) * math.cos(q), (.064 + .030 * t) * math.sin(q), 1.345 + (.066 + .020 * max(0, math.cos(q)) + .012 * max(0, -math.cos(q))) * t - .030 * max(0, math.cos(q)) * (1 - t)) for q in np.radians(np.linspace(38, 322, 15))] for t in np.linspace(0, 1, 5)]
v, f = sheet(CO, 12, 60); put("collar", v, f, INKC, W=CW(v), solid=.005); v, f = sheet([[c[k] * (1 - t) + CO[3][k] * 0 + (CO[4][k] - c[k]) * 0 + c[k] * t + A(0, 0, .0045 * (t - .5)) for k in range(15)] for c in (CO[4],) for t in np.linspace(0, 1, 4)], 4, 60); put("collarrim", v, f, GOLD, W=CW(v), solid=.0075)
P, n = front(.0, 1.268, .017); P = P + A(0, 0, .0); v = xf(frame(P, n), disc(.020, .010, 4)[0]); put("clasp", v, disc(.020, .010, 4)[1], GOLD, W=CW(v)); g = tr(T(.009), sphere(.007, .008, .012, n=6, m=5)); v = xf(frame(P, n), g[0]); put("gem2", v, g[1], GEM, W=CW(v))
# ---- spear: its own model, lying along +X with the front hand's grip near the origin
Q = np.eye(4)
def sp(name, m, mat, sub=0): v = xf(Q, m[0]); put("spear_" + name, v, m[1], mat, posed=True, rest=m[0], sub=sub)
sp("shaft", sweep([(-.72, 0, 0), (.98, 0, 0)], [.0115, .0115], n=16, m=30), WOOD); sp("butt", lathe([(.0, 0), (.007, .02), (.017, .07), (.013, .10), (.018, .115), (.013, .13)], 14) if 0 else sweep([(-.83, 0, 0), (-.80, 0, 0), (-.755, 0, 0), (-.72, 0, 0), (-.70, 0, 0)], [.002, .010, .019, .013, .015], n=14, m=20), GOLD)
for x0, x1, mt in ((-.25, -.09, DARKL), (.24, .42, DARKL)): v, f = sweep([(x0, 0, 0), (x1, 0, 0)], [.0145, .0145], n=16, m=60); v[:, 1:] *= 1 + .06 * np.sin(v[:, :1] * 420 + np.arctan2(v[:, 2:], v[:, 1:2])); sp("grip", (v, f), mt)
for x in (-.255, -.085, .235, .425, .80, .975): sp("ring", sweep([(x - .006, 0, 0), (x + .006, 0, 0)], [.0185, .0185], n=16, m=5), GOLD)
sp("socket", sweep([(.93, 0, 0), (.99, 0, 0), (1.04, 0, 0), (1.09, 0, 0)], [.015, .022, .030, .016], n=16, m=24), GOLD); sp("gem3", tr(T(1.045, 0, 0), sphere(.017, .034, .013, n=8, m=6)), GEM)
sp("blade", blade([(1.05, .010, .010), (1.10, .034, .013), (1.16, .057, .014), (1.24, .045, .013), (1.42, .018, .009), (1.52, .0008, .0008)]), STEEL)
for o in PIECES[-1:]: o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
for s in (-1, 1):
    sp("wing", sweep([(1.02, 0, s * .012), (1.045, 0, s * .055), (1.10, 0, s * .088), (1.19, 0, s * .078), (1.235, 0, s * .060)], [.013, .016, .013, .008, .001], [.010, .010, .008, .006, .001], n=10, m=26, hint=(0, 1, 0)), GOLD); sp("wing2", sweep([(1.00, 0, s * .015), (.975, 0, s * .045), (.93, 0, s * .062)], [.010, .010, .001], n=8, m=14, hint=(0, 1, 0)), GOLD)
