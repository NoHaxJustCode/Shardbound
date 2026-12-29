# ---- shared by both heroes: face pictures, close-fitting clothes, hanging cloth, clumps of hair
t0 = time.time(); X = lambda p, i: p[..., i]; clip = np.clip
# ---- skin and face, from the professional base
hsv = lambda im, f: (lambda a: (a.__setitem__((..., slice(0, 3)), f(a[..., :3])), a)[1])(pix(im))
def retone(rgb_, k=(1.0, .985, .97)): return np.clip(rgb_ * k, 0, 1)
def disk(sh, c, rx, ry): y, x = np.mgrid[0:sh[0], 0:sh[1]].astype(float); return clip((1 - np.hypot((x / sh[1] - c[0]) / rx, (y / sh[0] - c[1]) / ry)) * min(rx * sh[1], ry * sh[0]) + .5, 0, 1)[..., None]
def crisp(a, k=.5): return clip((cv2.GaussianBlur(a, (0, 0), .8) - k) * 5 + .5, 0, 1)
def shade_map(m, sh, fn):
    """Paint a crisp shadow into the skin picture: fn(points on the surface) > 0 is in shade."""
    from scipy.interpolate import LinearNDInterpolator
    u = np.concatenate(m["uv"]); i = np.concatenate(m["f"]); u, k = np.unique(u.round(5), axis=0, return_index=True); y, x = np.mgrid[0:sh[0]:2, 0:sh[1]:2]; p = LinearNDInterpolator(u, m["v"][i[k]])(np.c_[(x.ravel() + .5) / sh[1], 1 - (y.ravel() + .5) / sh[0]]); g = np.nan_to_num(fn(p), nan=-1.).reshape(x.shape).astype(np.float32); return clip(cv2.resize(g, (sh[1], sh[0]), interpolation=cv2.INTER_LINEAR) / .0006 + .5, 0, 1)[..., None]
for k, m in B.m.items():
    tex = m["img"]; low = k.lower(); v = m["v"].copy(); sub = 2; a = pix(tex); sh = a.shape[:2]
    if "extra" in low: continue
    if "iris" in low:
        a[..., :3] = hexc(IRIS[0])
        for x in (.25, .75):
            for c_, dy, rx, ry in ((IRIS[1], .02, .093, .222), (IRIS[2], -.06, .085, .150), (IRIS[3], .125, .060, .095), (IRIS[4], -.02, .046, .115)): q = disk(sh, (x, .505 + dy), rx, ry); a[..., :3] = a[..., :3] * (1 - q) + hexc(c_) * q
        a[..., 3] = crisp(a[..., 3]); tex = image("iris", a)
    elif "highlight" in low: a[..., :3] = 1; a[..., 3] = crisp(a[..., 3]); tex = image("hl", a)
    elif "brow" in low: a[..., :3] = hexc(C_BR); a[..., 3] = crisp(cv2.dilate(a[..., 3], np.ones((9, 5))), .14); tex = image("brow", a); v[:, 2] -= .003 * (WHO == "mira") + (.10 if WHO == "mira" else MOOD[2]) * (.030 - np.abs(v[:, 1]))
    elif "eyeline" in low or "lash" in low: a[..., :3] = hexc("#1b171d"); a[..., 3] = crisp(cv2.dilate(a[..., 3], np.ones((7, 3))) if "line" in low else a[..., 3], .35); tex = image(k, a)
    elif "mouth" in low: a[..., :3] = np.where(a[..., :1] > .85, a[..., :3], a[..., :3] * .8); a[: sh[0] // 2, : sh[1] // 2, :3] = hexc("#e9ddd8"); tex = image("mouth", a); v[:, 0] -= .005
    elif "white" in low: a[..., :3] = hexc("#f3eee8"); a[..., 3] = 1; tex = image("white", a)
    elif "face_00" in low:   # flat skin; only the nose, mouth and lids stay drawn, with the fringe's shadow over the brow
        g = a[..., :3].mean(-1); d = clip((g / cv2.GaussianBlur(g, (0, 0), 14) - .90) / .08, 0, 1); yy, xx = np.mgrid[0:sh[0], 0:sh[1]] / sh[0]; d = np.where((np.abs(xx - .5) < .09) & (yy > .60) & (yy < .80), d, 1.)[..., None]
        H_ = lambda p: (p - J["head"]) / HEAD + J["head"]; fr = lambda p: (lambda q: np.where(X(q, 0) > .02, X(q, 2) - (1.5145 + FZ - .010 * np.abs(((X(q, 1) * 38 + .3) % 1) * 2 - 1) - .30 * clip(np.abs(X(q, 1)) - .040, 0, .1)), X(q, 2) - 1.38 - FZ))(H_(p))
        FM, FD, FA = m, d, a; paint = lambda q: np.dstack([(hexc(C_SK) * (1 - q) + hexc(C_SS) * q) * FD + hexc("#8d4a48") * (1 - FD), FA[..., 3:]]).clip(0, 1); tex = image(k, paint(shade_map(m, sh, fr)))
    elif "skin" in low: q = shade_map(m, sh, lambda p: np.where(np.abs(X(p, 1)) < .10, np.minimum(X(p, 2) - NECK - .10 * X(p, 1), .05), -1.)); a[..., :3] = hexc(C_SK) * (1 - q) + hexc(C_SS) * q; tex = image(k, a)
    skin = "skin" in low or "mouth" in low
    mt = material(k, "#ffffff", .6 if skin else .35, img=tex, alpha=not skin, vary=0, dirt=.35 if skin else 0, spec=.18 if skin else .5)
    W = np.array([[w.get(b, 0) for b in BN] for w in m["w"]]); W /= W.sum(1, keepdims=True)
    if "Face_00" in k or "Body" in k: v = v
    put("skin_" + k[11:20], v, m["f"], mt, W=W, uv=m["uv"]); o = PIECES[-1]; FACE_O = o if "face_00" in low else globals().get("FACE_O"); o["face"] = bool(m["shapes"])
    if m["shapes"]:
        D = {nm.split("Fcl_")[-1]: q - m["v"] for nm, q in zip(B.keys, m["shapes"])}
        if WHO == "cael":   # his everyday face is calm with a slight smile (the owner's choice); the stern one is a shape for fights
            rest = .45 * D["MTH_Fun"] + .15 * D["BRW_Sorrow"]; v = v + rest; o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); D["ALL_Serious"] = .45 * D["BRW_Angry"] + .25 * D["EYE_Angry"] - rest
        o.shape_key_add(name="Basis")
        for nm, d in D.items():
            if np.abs(d).max() > 1e-5: k_ = o.shape_key_add(name=nm, from_mix=False); k_.data.foreach_set("co", (v + d).astype(np.float32).ravel()); k_.value = 0
# ---- close-fitting pieces, grown outward from the skin
def worn(name, fn, lo, hi, mat, res=.004, blur=2.2, bone=None, only=None):
    v, f, n = B.shell(fn, lo, hi, res, blur); print(name, len(v), round(time.time() - t0), flush=True); o = put(name, v, f, mat, bone=bone, W=None if bone else B.weigh(v, only=only)); m = o.modifiers.new("smooth", "SMOOTH"); m.factor = .5; m.iterations = 5; return o
def fold(p, axis, amp, freq, s=0.): a = X(p, axis); b = X(p, (axis + 1) % 3); c = X(p, (axis + 2) % 3); w = np.sin(a * freq + 2.2 * np.sin(b * 31 + s) + 1.6 * np.sin(c * 27 + 2 * s)); return amp * np.abs(w) ** .6 * np.sign(w)
SM = lambda a, b, k: -smin_(-a, -b, k)
def smin_(a, b, k): h = np.maximum(k - abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def front(y, z, out, sgn=1):   # a point on the body front
    x = np.linspace(.30, -.05, 700) * sgn; q = np.c_[x, np.full(700, y), np.full(700, z)]; d, i = B.tree.query(q); k = np.argmax(((q - B.sp[i]) * B.sn[i]).sum(1) < out); return q[k], B.sn[i[k]]
WAIST = lambda P: B.weigh(np.array([P]), only=TB).repeat(1, 0)
def trinket(name, m, P, n, mat, upv=(0, 0, 1), sub=0):
    Mx = frame(P, n, upv); v = xf(Mx, m[0]); W = B.weigh(np.array([P]), only=TB).repeat(len(v), 0); put(name, v, m[1], mat, W=W, sub=sub)
def disc(r, h, k=24): return tr(R("y", 90), lathe([(0, -.004), (r, -.004), (r, h * .4), (r * .82, h), (r * .60, h * .75), (0, h * .75)], k))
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
def lock(P, w, d, N, kind=1, m=22, n=12, peak=.34, root=.55, tip=.85, tail=None):
    """One clump: a ridged blade of hair that swells from the root and ends in a sharp point."""
    P = catmull([A(*p) for p in P], m); t = np.linspace(0, 1, m); W = w * np.where(t < peak, root + (1 - root) * np.sin(np.pi / 2 * t / peak), np.clip((1 - t) / (1 - peak), 0, 1) ** tip) + .0002
    tg = unit(np.gradient(P, axis=0)); N_ = np.broadcast_to(N(P) if callable(N) else N, P.shape); X_ = unit(np.cross(tg, N_)); Y_ = np.cross(X_, tg); a = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(a), np.sin(a); sh = np.where(sa > 0, sa ** 1.25, -.35 * np.abs(sa)); k = sum(len(x) for x in HV)
    HV.append((P[:, None] + X_[:, None] * (W[:, None] * ca)[..., None] + Y_[:, None] * ((W * d / w)[:, None] * sh)[..., None]).reshape(-1, 3)); HF.extend(tuple(i + k for i in q[::-1]) for q in grid_faces(m, n)); HU.append(np.c_[np.tile((kind + .5 + .46 * ca) / 3, m), np.repeat(1 - t, n)]); HT.append(np.repeat(np.full(m, -1.) if tail is None else tail * t, n))
nrm = lambda P: unit((P - HC) / HR ** 2)
def on(az, el, k=1.): a, e = math.radians(az), math.radians(el); return HC + HR * k * A(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
def arc(p, q, lift=1.03, k=6):   # path over the skull
    a, b = (p - HC) / HR, (q - HC) / HR; return [HC + HR * unit(a * (1 - t) + b * t) * (np.linalg.norm(a) * (1 - t) + np.linalg.norm(b) * t) * (1 + (lift - 1) * math.sin(math.pi * t)) for t in np.linspace(0, 1, k)]
