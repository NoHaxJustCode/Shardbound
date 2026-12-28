# ---- hair: a few large, sharp clumps over a smooth cap, tied in a high ponytail
r_ = np.random.default_rng(7); HC, HR = A(-.010, 0, 1.512), A(.103, .101, .108); HS = lambda p: J["head"] + (np.asarray(p) - J["head"]) * (.86 / .90)
C_HA, C_HD, C_HL = "#3b9294", "#2b6c74", "#8fd0c6"
def hair_image():
    """Three strips side by side: fringe with a jagged shine, plain, and ponytail with a long streak. Roots at the top."""
    h, w = 1024, 768; im = np.ones((h, w, 3)) * hexc(C_HA); q = np.zeros((h * 2, w * 2), np.uint8); W = w * 2 // 3; Hh = h * 2; pts = lambda k, L: cv2.fillPoly(q, [np.int32([((k + x) * W, y * Hh) for x, y in L])], 255)
    pts(0, [(.12, .27), (.30, .235), (.42, .26), (.58, .23), (.74, .265), (.90, .25), (.86, .30), (.76, .36), (.70, .31), (.60, .42), (.50, .32), (.40, .345), (.30, .31), (.22, .37)])
    pts(2, [(.50, .10), (.66, .16), (.62, .34), (.55, .50), (.52, .32), (.44, .40), (.40, .20)])
    a = cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA)[..., None] / 255.; im = im * (1 - a) + hexc(C_HL) * a; return image("hair", im)
HAIR = material("hair", "#ffffff", .42, img=hair_image()); HV, HF, HU, HT = [], [], [], []
def lock(P, w, d, N, kind=1, m=22, n=12, peak=.34, root=.55, tip=.85, tail=None):
    """One clump: a ridged blade of hair that swells from the root and ends in a sharp point."""
    P = catmull([A(*p) for p in P], m); t = np.linspace(0, 1, m); W = w * np.where(t < peak, root + (1 - root) * np.sin(np.pi / 2 * t / peak), np.clip((1 - t) / (1 - peak), 0, 1) ** tip) + .0002
    tg = unit(np.gradient(P, axis=0)); N_ = np.broadcast_to(N(P) if callable(N) else N, P.shape); X_ = unit(np.cross(tg, N_)); Y_ = np.cross(X_, tg); a = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(a), np.sin(a); sh = np.where(sa > 0, sa ** 1.25, -.35 * np.abs(sa)); k = sum(len(x) for x in HV)
    HV.append((P[:, None] + X_[:, None] * (W[:, None] * ca)[..., None] + Y_[:, None] * ((W * d / w)[:, None] * sh)[..., None]).reshape(-1, 3)); HF.extend(tuple(i + k for i in q[::-1]) for q in grid_faces(m, n)); HU.append(np.c_[np.tile((kind + .5 + .46 * ca) / 3, m), np.repeat(1 - t, n)]); HT.append(np.repeat(np.full(m, -1.) if tail is None else tail * t, n))
nrm = lambda P: unit((P - HC) / HR ** 2)
def on(az, el, k=1.): a, e = math.radians(az), math.radians(el); return HC + HR * k * A(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
def arc(p, q, lift=1.03, k=6):   # path over the skull
    a, b = (p - HC) / HR, (q - HC) / HR; return [HC + HR * unit(a * (1 - t) + b * t) * (np.linalg.norm(a) * (1 - t) + np.linalg.norm(b) * t) * (1 + (lift - 1) * math.sin(math.pi * t)) for t in np.linspace(0, 1, k)]
TAIL = on(180, 46, 1.05)
v, f = sphere(1, n=48, m=36); v = HC + v * HR * 1.035; keep = lambda q: (HC[2] + .42 * HR[2] < v[list(q)][:, 2].mean()) or (v[list(q)][:, 0].mean() < -.022 and v[list(q)][:, 2].mean() > HC[2] - .66 * HR[2]); put("scalp", HS(v), [q for q in f if keep(q)], material("scalp", C_HA), bone="head", uv=np.tile([.5, .5], (len(v), 1)))
for az, el, w in ((180, -46, .026), (148, -44, .028), (-148, -44, .028), (118, -30, .030), (-118, -30, .030), (92, -6, .030), (-92, -6, .030), (66, 24, .028), (-66, 24, .028), (40, 46, .026), (-40, 46, .026), (12, 58, .024), (-14, 58, .024)):
    lock(arc(on(az, el, 1.0), TAIL, 1.075), w, .011, nrm, kind=1, peak=.40, root=.35, tip=.55)
# fringe, parted over the left eye and swept to the right
def bang(az, zt, w, sx, out=.045, az0=None, kind=0):
    a = on(24 + (az - 24) * .22 if az0 is None else az0, 70, 1.06); b = on(24 + (az - 24) * .70, 47, 1.17); c = on(az, 20, 1.15 + out); d = A(c[0] + .004, c[1] * 1.04 + sx * .45, c[2] * .45 + zt * .55); lock([a, b, c, d, A(d[0] - .010, d[1] + sx * .75, zt)], w, w * .42, nrm, kind=kind, peak=.42, root=.6, tip=.9)
for az, zt, w, sx in ((-52, 1.440, .0200, -.004), (-31, 1.468, .0215, -.012), (-9, 1.476, .0215, -.016), (12, 1.490, .0170, -.012), (36, 1.474, .0190, .010), (55, 1.446, .0185, .006)): bang(az, zt, w, sx)
bang(1, 1.462, .0075, -.022, .075); bang(30, 1.484, .0065, .014, .07)
for s in (-1, 1):   # one long lock and one short before each ear
    for az, L, w, o, fl in ((72, 1.330, .0150, 1.10, .020), (86, 1.392, .0130, 1.12, -.012)):
        a, b, c = on(s * (az - 22), 62, 1.05), on(s * (az - 4), 32, 1.13), on(s * az, 0, o); lock([a, b, c, A(c[0] + .010, c[1] * .97, (L + c[2]) / 2), A(c[0] + fl, c[1] * (.90 if fl > 0 else 1.08), L)], w, w * .5, nrm, kind=0 if fl > 0 else 1, m=26, peak=.45, tip=.9)
# ponytail: big layered blades, each flicking out at its own height
tb = [TAIL, TAIL + A(-.050, 0, .034), TAIL + A(-.108, 0, .012), TAIL + A(-.150, 0, -.070), TAIL + A(-.166, 0, -.180), TAIL + A(-.168, 0, -.300), TAIL + A(-.182, 0, -.430)]; TB_ = catmull(tb, 40); tt = unit(np.gradient(TB_, axis=0))
for an, L, off, w, fl, kd in ((90, 1.0, .016, .056, .010, 2), (150, .93, .026, .046, .050, 2), (30, .88, .026, .046, .055, 2), (200, .80, .030, .040, .055, 1), (-20, .74, .030, .040, .060, 1), (122, .66, .038, .036, .050, 2), (55, .56, .038, .034, .050, 1), (270, .84, .012, .046, .004, 1)):
    n_ = int(40 * L); t = np.linspace(0, 1, n_)[:, None]; a = math.radians(an); X_ = unit(np.cross(tt[:n_], A(0, 0, 1))); Y_ = np.cross(X_, tt[:n_]); o_ = X_ * math.cos(a) + Y_ * math.sin(a); P = TB_[:n_] + o_ * (off * np.sin(np.pi * np.clip(t * .75 + .06, 0, 1)) + fl * .55 * t ** 2.2)
    lock(P[np.linspace(0, n_ - 1, 8).astype(int)], w, w * .42, o_[n_ // 3], kind=kd, m=30, n=12, peak=.36, root=.30, tip=.85, tail=L)
v, f = HS(np.concatenate(HV)), HF; ht = np.concatenate(HT); sg = 6; k_ = clip(ht * sg - .5, 0, sg - 1); W = {"head": (ht < 0) * 1.}; W.update({f"tail0_{i + 1}": (ht >= 0) * clip(1 - np.abs(k_ - i), 0, 1) for i in range(sg)}); CH["tail0"] = ("head", HS(np.array([TB_[int(round(i / sg * 39))] for i in range(sg + 1)]))); put("hair", v, f, HAIR, W=W, uv=np.concatenate(HU))
mt = frame(HS(TAIL) + A(-.020, 0, .012), unit(A(-.050, 0, .030)))
q = tr(mt @ R("y", 90), torus(.0205, .0085, n=40, k=10)); put("tie", q[0], q[1], INKC, bone="head"); q = tr(mt @ T(.009) @ R("y", 90), torus(.0215, .0035, n=40, k=8)); put("tie", q[0], q[1], GOLD, bone="head")
for s in (-1, 1): e = HS(A(-.012, s * .0915, 1.446)); q = tr(T(*e), sphere(.0045, .0045, .013, n=6, m=5)); put("drop", q[0], q[1], GEM, bone="head")
print("hair", len(HF), round(time.time() - t0))
