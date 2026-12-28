t0 = time.time(); X = lambda p, i: p[..., i]
# ---- skin and face, from the professional base
hsv = lambda im, f: (lambda a: (a.__setitem__((..., slice(0, 3)), f(a[..., :3])), a)[1])(pix(im))
def retone(rgb_, k=(1.0, .985, .97)): return np.clip(rgb_ * k, 0, 1)
for k, m in B.m.items():
    tex = m["img"]; low = k.lower(); v = m["v"].copy(); sub = 2
    if "iris" in low:   # repaint the iris: deep teal rim, bright lower light
        a = pix(tex); l = a[..., :3].max(-1); warm = np.clip((a[..., 0] - a[..., 2]) * 1.6, 0, 1); new = np.stack([.07 + .12 * l, .17 + .32 * l, .20 + .32 * l], -1); new = new * (1 - warm[..., None]) + np.array([.50, .78, .70]) * warm[..., None]; a[..., :3] = np.clip(new, 0, 1); tex = image("iris", a)
    elif "highlight" in low: a = pix(tex); a[..., :3] = 1; tex = image("hl", a)
    elif "brow" in low: a = pix(tex); a[..., :3] = np.array([.27, .33, .31]); a[..., 3] = np.clip(a[..., 3] * 1.9, 0, 1); tex = image("brow", a)
    elif "eyeline" in low or "lash" in low: a = pix(tex); a[..., :3] = a[..., :3] * .3 + np.array([.09, .06, .09]) * .7; tex = image(k, a)
    elif "extra" in low: continue
    if "brow" in low: v[:, 2] -= .003 + .06 * (.030 - np.abs(v[:, 1])) * 1.2
    if "skin" in low: a = pix(tex); l = a[..., :3].mean(-1, keepdims=True); a[..., :3] = np.clip((l + (a[..., :3] - l) * .92) * [.955, .925, .895], 0, 1); tex = image(k, a)
    skin = "skin" in low or "mouth" in low
    mt = material(k, "#ffffff", .6 if skin else .35, img=tex, alpha=not skin, vary=0, dirt=.35 if skin else 0, spec=.18 if skin else .5)
    if "highlight" in low or "iris" in low:
        b = [n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]; i = [n for n in mt.node_tree.nodes if n.type == "TEX_IMAGE"][0]; mt.node_tree.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .9 if "high" in low else .35
    W = np.array([[w.get(b, 0) for b in BN] for w in m["w"]]); W /= W.sum(1, keepdims=True)
    if "Face_00" in k or "Body" in k: v = v
    put("skin_" + k[11:20], v, m["f"], mt, W=W, uv=m["uv"]); o = PIECES[-1]; o["face"] = bool(m["shapes"])
    if m["shapes"]:
        o.shape_key_add(name="Basis")
        for nm, q in zip(B.keys, m["shapes"]):
            d = q - m["v"]
            if np.abs(d).max() > 1e-5: k_ = o.shape_key_add(name=nm.split("Fcl_")[-1], from_mix=False); k_.data.foreach_set("co", (v + d).astype(np.float32).ravel()); k_.value = 0
# ---- close-fitting pieces, grown outward from the skin
def worn(name, fn, lo, hi, mat, res=.004, blur=1.2, bone=None, only=None):
    v, f, n = B.shell(fn, lo, hi, res, blur); print(name, len(v), round(time.time() - t0), flush=True); o = put(name, v, f, mat, bone=bone, W=None if bone else B.weigh(v, only=only)); return o
def fold(p, axis, amp, freq, s=0.): a = X(p, axis); b = X(p, (axis + 1) % 3); c = X(p, (axis + 2) % 3); w = np.sin(a * freq + 2.2 * np.sin(b * 31 + s) + 1.6 * np.sin(c * 27 + 2 * s)); return amp * np.abs(w) ** .6 * np.sign(w)
SM = lambda a, b, k: -smin_(-a, -b, k)
def smin_(a, b, k): h = np.maximum(k - abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
clip = np.clip; TL, TH = A(-.17, -.20, .80), A(.20, .20, 1.42)
worn("leggings", lambda p, d: SM(d - .004 - .0016 * np.exp(-((X(p, 2) - .55) / .06) ** 2) * (1 + np.sin(X(p, 2) * 210 + 3 * np.sin(X(p, 1) * 60))), X(p, 2) - .985, .006), A(-.16, -.19, .36), A(.17, .19, 1.0), CHAR, only=["hips", "thigh", "thighR", "shin", "shinR"])
neckline = lambda p: X(p, 2) - (1.335 + .30 * clip(np.abs(X(p, 1)) - .045, 0, .1) - .55 * clip(X(p, 0) - .01, 0, .2))
TB = ["hips", "spine", "chest", "arm", "armR"]
worn("tunic", lambda p, d: SM(SM(SM(d - .010 - fold(p, 1, .0022, 60) * clip((1.20 - X(p, 2)) / .1, 0, 1), np.abs(X(p, 1)) - .128, .010), neckline(p), .006), .94 - X(p, 2), .004), TL, TH, IVORY, only=TB)
worn("neckband", lambda p, d: SM(SM(d - .0135, np.abs(neckline(p) + .008) - .0075, .004), np.abs(X(p, 1)) - .118, .006), TL, TH, TEAL, .003, only=TB)
top = lambda p: X(p, 2) - (1.135 + .22 * np.abs(X(p, 1)) - .06 * clip(X(p, 0) * 9, -1, 1))
worn("corset", lambda p, d: SM(d - .0165 + .003 * np.exp(-(X(p, 1) / .004) ** 2) * (X(p, 0) > 0) + .0015 * np.exp(-((np.abs(X(p, 1)) - .055) / .003) ** 2), SM(top(p), .965 - X(p, 2), .005), .006), TL, TH, LEATHER, .003, only=TB)
worn("corsetrim", lambda p, d: SM(d - .0200, np.abs(top(p) + .005) - .0055, .004), TL, TH, GOLD, .003, only=TB)
for i in range(4): z = 1.005 + i * .030; worn(f"lace{i}", lambda p, d: SM(SM(d - .0205, np.abs(np.abs(X(p, 2) - z) - .55 * np.abs(X(p, 1)) + .004) - .0022, .002), np.abs(X(p, 1)) - .017, .002), A(.03, -.03, z - .03), A(.20, .03, z + .03), IVORY, .002, only=TB)
belt = lambda p, k=.16: X(p, 2) - .962 - k * X(p, 1)
worn("belt", lambda p, d: SM(d - .023, np.abs(belt(p)) - .0155, .005), TL, TH, DARKL, .003, only=TB); worn("belt2", lambda p, d: SM(d - .027, np.abs(belt(p, -.34) + .018) - .0085, .004), TL, TH, LEATHER, .003, only=TB)
strap = lambda p: (X(p, 2) - 1.20) * .72 - X(p, 1) * .69 * np.where(X(p, 0) > 0, 1, -1) * -1
worn("strap", lambda p, d: SM(SM(d - .0165 - .004 * clip((X(p, 2) - 1.0) * 5, 0, 1), np.abs(strap(p)) - .012, .004), SM(.985 - X(p, 2), np.abs(X(p, 1)) - .125, .004), .004), TL, TH, DARKL, .003, only=TB)
def front(y, z, out, sgn=1):   # a point on the body front
    x = np.linspace(.30, -.05, 700) * sgn; q = np.c_[x, np.full(700, y), np.full(700, z)]; d, i = B.tree.query(q); k = np.argmax(((q - B.sp[i]) * B.sn[i]).sum(1) < out); return q[k], B.sn[i[k]]
WAIST = lambda P: B.weigh(np.array([P]), only=TB).repeat(1, 0)
def trinket(name, m, P, n, mat, upv=(0, 0, 1), sub=0):
    Mx = frame(P, n, upv); v = xf(Mx, m[0]); W = B.weigh(np.array([P]), only=TB).repeat(len(v), 0); put(name, v, m[1], mat, W=W, sub=sub)
P, n = front(.0, .962, .025); trinket("buckle", torus(.021, .0045, n=6, k=8), P, n, GOLD, sub=1); bpy.context.view_layer.update()
def disc(r, h, k=24): return tr(R("y", 90), lathe([(0, -.004), (r, -.004), (r, h * .4), (r * .82, h), (r * .60, h * .75), (0, h * .75)], k))
P, n = front(.0, .962, .024); trinket("buckle2", disc(.023, .010, 6), P, n, GOLD); trinket("gem1", tr(T(.010), sphere(.007, .009, .013, n=6, m=5)), P, n, GEM)
for y, z in ((.060, .978), (-.060, .944), (.075, .985)): P, n = front(y, z, .024); trinket("stud", disc(.0065, .006, 10), P, n, GOLD)
# Pouch and a rolled cloth on the right hip, a small bag on the left.
def pouch(y, z, s, mat):
    P = A(-.005, y, z); n = unit(A(.35, np.sign(y), 0)); bx = lambda a, b, c, r: (lambda q: (q[0], q[1]))(sphere(1, 1, 1, n=20, m=14, fn=lambda v: np.sign(v) * np.abs(v) ** r * [a, b, c]))
    trinket("pouch", bx(.024 * s, .034 * s, .036 * s, .45), P + n * .160, n, mat); trinket("flap", tr(T(.004 * s, 0, .012 * s), bx(.026 * s, .037 * s, .026 * s, .45)), P + n * .160, n, DARKL if mat is LEATHER else LEATHER); trinket("pin", tr(T(.029 * s, 0, -.006 * s), disc(.006, .006, 10)), P + n * .160, n, GOLD)
pouch(-.02, .925, 1.0, LEATHER); pouch(.02, .935, .85, DARKL)
for r, s in (("", 1), ("R", -1)):
    ay = lambda p: X(p, 1) * s; lohi = lambda y0, y1, z0=1.20, z1=1.40, x0=-.09, x1=.10: (A(x0, min(y0 * s, y1 * s), z0), A(x1, max(y0 * s, y1 * s), z1)); ON = ["arm" + r, "fore" + r, "hand" + r, "chest"]
    # Ivory cap sleeve with wrinkles and a teal cuff; leather bracer over a cloth wrap.
    lo, hi = lohi(.07, .24); fl = lambda p: .010 + .055 * clip(ay(p) - .115, 0, .1) + fold(p, 1, .0022, 95, s)
    worn("sleeve" + r, lambda p, d: SM(d - fl(p), SM(ay(p) - .196 - .15 * (X(p, 2) - 1.30), .098 - ay(p), .006), .005), lo, hi, IVORY, .003, only=ON)
    worn("cuff" + r, lambda p, d: SM(d - fl(p) - .003, np.abs(ay(p) - .190 - .15 * (X(p, 2) - 1.30)) - .0065, .003), lo, hi, TEAL, .003, only=ON)
    lo, hi = lohi(.33, .60, 1.24, 1.36)
    worn("wrap" + r, lambda p, d: SM(d - .006 - .0016 * np.sin((ay(p) + .25 * X(p, 0)) * 330), SM(ay(p) - .553, .345 - ay(p), .004), .003), lo, hi, IVORY, .003, only=ON)
    worn("bracer" + r, lambda p, d: SM(d - .0115 - .06 * clip(.40 - ay(p), 0, .05), SM(ay(p) - .515, .368 - ay(p) - .35 * clip(X(p, 0), -.02, .05), .004), .004), lo, hi, LEATHER, .003, only=ON)
    for y, w_, mt in ((.374, .0055, GOLD), (.511, .0045, GOLD), (.425, .006, DARKL), (.470, .006, DARKL)): worn("ring" + r, lambda p, d: SM(d - .0145 - .06 * clip(.40 - ay(p), 0, .05), np.abs(ay(p) - y + (.35 * clip(X(p, 0), -.02, .05) if y < .38 else 0)) - w_, .003), lo, hi, mt, .003, only=ON)
    worn("glove" + r, lambda p, d: SM(d - .0035, SM(ay(p) - .612, .535 - ay(p), .003), .003), A(-.07, min(.52 * s, .64 * s), 1.23), A(.12, max(.52 * s, .64 * s), 1.36), DARKL, .0025, .8, only=ON + [f"{f}{i}{r}" for f in FING for i in (1, 2)])
    # Boots: soft leather shaft with creases, straps, a stitched seam, steel shin and knee guards.
    hy = J["ank" + r][1]; lo, hi = A(-.16, hy - .11, -.02), A(.22, hy + .11, .56); LN = ["thigh" + r, "shin" + r, "foot" + r, "toe" + r]
    zz = lambda p: X(p, 2); worn0 = worn
    def leg(name, fn, *a, **k): return worn0(name, lambda p, d: SM(fn(p, d), .003 - ay(p), .002), *a, **k)
    def boot_f(p, d): 
        k_ = clip((X(p, 0) - .085) / .02, 0, 1); d = np.maximum(d, -.03) * (1 - k_) + .06 * k_; t = clip((zz(p) - .36) / .10, 0, 1); shoe = np.maximum(np.linalg.norm((p - A(.035, hy + .004 * s, .052)) / A(.150, .047, .058), axis=-1) * .05 - .05, -.05)
        return smin_(d - .009 - .012 * t - .0026 * np.exp(-((zz(p) - .17) / .05) ** 2) * (1 + np.sin(zz(p) * 260 + 2.5 * np.sin(np.arctan2(X(p, 1) - hy, X(p, 0) + .02) * 2))), shoe, .025)
    leg("boot" + r, lambda p, d: SM(SM(boot_f(p, d), zz(p) - .455 + .25 * clip(-X(p, 0), -.05, .1), .005), .010 - zz(p), .006), lo, hi, LEATHER, only=LN)
    leg("sole" + r, lambda p, d: SM(boot_f(p, d) - .005, np.abs(zz(p) - .008) - .011, .004), lo, hi, DARKL, .003, only=LN)
    leg("bootcuff" + r, lambda p, d: SM(boot_f(p, d) - .006, np.abs(zz(p) - .440 + .25 * clip(-X(p, 0), -.05, .1)) - .016, .006), lo, hi, DARKL, .003, only=LN); leg("bootrim" + r, lambda p, d: SM(boot_f(p, d) - .009, np.abs(zz(p) - .455 + .25 * clip(-X(p, 0), -.05, .1)) - .0045, .003), lo, hi, GOLD, .003, only=LN)
    for z in (.135, .235, .335): leg("bstrap" + r, lambda p, d: SM(boot_f(p, d) - .0045, np.abs(zz(p) - z - .22 * X(p, 0)) - .0085, .003), lo, hi, DARKL, .003, only=LN)
    leg("greave" + r, lambda p, d: SM(boot_f(p, d) - .0085 - .008 * np.exp(-((X(p, 1) - hy - .01 * s) / .008) ** 2), SM(np.abs(zz(p) - .315) - .085 + 1.1 * np.abs(X(p, 1) - hy - .01 * s) * .5, .012 - X(p, 0), .006), .005), lo, hi, STEEL, .003, only=LN)
    k0 = J["kne" + r] + A(.0, 0, 0); lo2, hi2 = k0 - A(.05, .09, .10), k0 + A(.12, .09, .10); LK = ["thigh" + r, "shin" + r]
    leg("knee" + r, lambda p, d: SM(d - .016 - .010 * np.exp(-((X(p, 1) - k0[1]) ** 2 + (zz(p) - k0[2]) ** 2) / .0012), SM(np.sqrt((X(p, 1) - k0[1]) ** 2 / .75 + (zz(p) - k0[2]) ** 2 / 1.3) - .044, .004 - X(p, 0), .004), .004), lo2, hi2, STEEL, .003, only=LK)
    leg("kneerim" + r, lambda p, d: SM(d - .018, SM(np.abs(np.sqrt((X(p, 1) - k0[1]) ** 2 / .75 + (zz(p) - k0[2]) ** 2 / 1.3) - .044) - .0042, .004 - X(p, 0), .003), .003), lo2, hi2, GOLD, .003, only=LK); leg("kneestrap" + r, lambda p, d: SM(d - .0085, np.abs(zz(p) - k0[2] + .002) - .009, .003), lo2 - A(.05, 0, 0), hi2, DARKL, .003, only=LK)
# Layered pauldron on the left shoulder.
sc_ = J["sho"] + A(0, .035, .012)
for i, (off, rad) in enumerate(((.050, .058), (.026, .066), (.0, .074))):
    c0 = sc_ + A(0, off, -.010 * i * 0 - .16 * off); dome = lambda p, g=0: np.linalg.norm((p - c0) * [.95, 1.12, 1.], axis=-1) - rad - g; cut = lambda p: -((p - c0) @ unit(A(0, -.42, .9))) + .006
    worn(f"pauld{i}", lambda p, d: SM(SM(dome(p), -(dome(p) + .007), .002), cut(p), .003), sc_ - .12, sc_ + .13, STEEL, .003, .1, bone="arm"); worn(f"pauldrim{i}", lambda p, d: SM(SM(dome(p, .003), -(dome(p) + .008), .002), np.abs(cut(p) + .006) - .0055, .002), sc_ - .12, sc_ + .13, GOLD, .003, .1, bone="arm")
print("worn", round(time.time() - t0)); 
# ---- free cloth: tunic tails, side panels, cape, hood
I_IV = cloth_image("tails", 900, 1300, C_IV, C_TE, C_TH, (.5, .60, .17, C_TE), hem=.13, wear=.5); I_TE = cloth_image("sides", 1100, 800, C_TE, C_IV, C_TH, None, hem=.17); I_CA = cloth_image("cape", 2400, 2000, C_TE, C_IV, C_TH, (.5, .56, .13, C_IV), hem=.12, wear=.35)
def panel(name, a0, a1, L, flare, img, out, nu=44, nv=36, rise=0, wide=.128):
    an = np.radians(np.linspace(a0, a1, 7)); G = [[(.004 + (.100 + out + flare * t) * math.cos(q), (wide + (.022 * t if wide > .13 else 0) + out + flare * t) * math.sin(q), .968 + rise * abs(math.sin(q)) - L * t) for q in an] for t in np.linspace(0, 1, 7)]
    o = cloth(name, G, img, nu, nv, lambda v: {}); pin = np.zeros(nu * nv); pin[:nv] = 1; pin[nv:2 * nv] = .8; pin[2 * nv:5 * nv] = .3; return (o, pin, 4., (name, "hips", nu, nv, 2, 3))
def chains(o, pin, stiff, how):
    """Hanging bones for a settled sheet: `cols` chains of `segs` joints, with smooth weights between them."""
    name, parent, nu, nv, cols, segs = how; P = np.array([q.co for q in o.data.vertices]).reshape(nu, nv, 3); t, u = np.linspace(0, 1, nu), np.linspace(0, 1, nv); uc = (np.arange(cols) + .5) / cols; hat = lambda x, n: np.stack([clip(1 - np.abs(clip(x, 0, n - 1) - i), 0, 1) for i in range(n)], -1)
    a, b = hat(t * segs - .5, segs), hat(u * cols - .5, cols)
    for c in range(cols):
        j = [P[int(round(k / segs * (nu - 1))), int(round(uc[c] * (nv - 1)))] for k in range(segs + 1)]; CH[f"{name}{c}"] = (parent, np.array(j))
        for k in range(segs): vgroup(o, f"{name}{c}_{k + 1}", (a[:, None, k] * b[None, :, c]).ravel())
SH = [panel("side", 44, 136, .25, .075, I_TE, .012, wide=.146), panel("sideR", -136, -44, .25, .075, I_TE, .012, wide=.146), panel("front", -38, 38, .42, .055, I_IV, .020, 40, 28), panel("back", 142, 218, .46, .07, I_IV, .020, 40, 28)]
G = []
for t in np.linspace(0, 1, 9): G.append([(-.052 - (.040 + .13 * t) * math.cos(q * .8) - .03 * t + .012 * t * math.sin(6.5 * q + .6), (.120 + .13 * t) * math.sin(q), 1.372 - .030 * (1 - math.cos(q)) - .78 * t) for q in np.linspace(-1.45, 1.45, 25)])
CW = lambda v: {"chest2": np.ones(len(v))}
cp = cloth("cape", G, I_CA, 56, 60, lambda v: {}); pin = np.zeros(56 * 60); pin[:60] = 1; pin[60:120] = .6; SH.append((cp, pin, .8, ("cape", "chest2", 56, 60, 3, 5)))
prox = worn("proxy", lambda p, d: d - np.interp(X(p, 2), [0, .44, .50, .92, .98, 1.1, 1.5], [.024, .024, .012, .012, .026, .022, .020]), A(-.17, -.30, -.02), A(.22, .30, 1.42), CHAR, .010, 1.0); PIECES.pop(); t1 = time.time()
simulate([q[:3] for q in SH], [prox], 32); [chains(*q) for q in SH]; bpy.data.objects.remove(prox); print("cloth", round(time.time() - t1), flush=True)
for o in [q[0] for q in SH]:
    for k, v in (("t", None),): s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .005; s.offset = 0
    s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
# Hood lying on the shoulders: a rolled, wrinkled collar that drops at the back.
th = np.linspace(0, 2 * math.pi, 97)[:-1]; V = []; K = 26
for q in th:
    c = A(-.030 + .082 * math.cos(q), .098 * math.sin(q), 1.352 - .030 * math.cos(q) + .012 * math.cos(2 * q)); o_ = A(math.cos(q), math.sin(q), 0); back = clip(-math.cos(q), 0, 1) ** 1.5
    for a in np.linspace(0, 2 * math.pi, K, endpoint=False):
        rx, rz = .027 + .030 * back, .031 + .012 * back; w = 1 + .12 * math.sin(5 * q + 3 * a) + .07 * math.sin(11 * q - 2 * a); V.append(c + o_ * (rx * w * math.cos(a) + .026 * back) + A(0, 0, rz * w * math.sin(a) - .030 * back - .010 * math.cos(a)))
V = np.array(V); F = [(i * K + j, ((i + 1) % 96) * K + j, ((i + 1) % 96) * K + (j + 1) % K, i * K + (j + 1) % K) for i in range(96) for j in range(K)]; put("hood", V, F, TEAL, W=CW(V), sub=1)
P = A(.066, 0, 1.316); cz = unit(A(.9, 0, .45)); v = xf(frame(P, cz), disc(.021, .012, 6)[0]); put("clasp", v, disc(.021, .012, 6)[1], GOLD, W=CW(v)); g = tr(T(.012), sphere(.007, .009, .013, n=6, m=5)); v = xf(frame(P, cz), g[0]); put("gem2", v, g[1], GEM, W=CW(v))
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
