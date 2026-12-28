# ---- hair: many tapered locks laid over a real skull shape, gathered into a high ponytail
r_ = np.random.default_rng(7); HC, HR = A(-.010, 0, 1.512), A(.103, .101, .108)
def hair_image():
    h, w = 1024, 512; g = np.linspace(0, 1, h)[:, None, None]; c = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    r_.random((2 * h, w)); rl = np.random.default_rng(5); S_ = 2; x = np.arange(w * S_) / S_; im = np.zeros((h, w, 3)); w_ = 0
    # locks of flat tone side by side, an ink line between some of them, a broken band of light near the crown
    ed = np.r_[0, np.cumsum(rl.uniform(16, 52, 40))]; ed = ed[ed < w - 12]; k = np.searchsorted(ed, np.arange(w), side="right") - 1; yy = np.linspace(0, 1, h)[:, None]; way = 5 * np.sin(yy * 9) + 3 * np.sin(yy * 21 + 1); col = np.clip((np.arange(w)[None] + way).astype(int), 0, w - 1); K = k[col]; tone = rl.choice([.80, .92, 1., 1.07], len(ed))[K][..., None]
    im = (c("#6b928c") * (1 - g ** .8) + c("#c2d6c7") * g ** .8) * tone; top = rl.uniform(.20, .27, len(ed))[K]; half = rl.uniform(.03, .07, len(ed))[K]; wd = np.diff(np.r_[ed, w])[K]; fr = np.abs((col - ed[K]) / wd - .5); lit = (fr < .40 * np.sqrt(np.clip(1 - ((yy - top) / half) ** 2, 0, 1))) & (rl.random(len(ed))[K] > .35); im = np.where(lit[..., None], c("#e6efdd"), im)
    im = np.where(((yy < .10) | ((yy > rl.uniform(.45, .6, len(ed))[K]) & (rl.random(len(ed))[K] > .72) & (yy < .85)))[..., None], im * .80, im); ln = np.zeros((h, w), np.uint8)
    for i, e in enumerate(ed[1:]):
        y0, y1 = (0, 1) if i % 3 == 0 else sorted(rl.random(2)); n_ = 60
        for q in range(n_):
            u, v_ = y0 + (y1 - y0) * q / n_, y0 + (y1 - y0) * (q + 1) / n_; X_ = lambda t: e - 5 * math.sin(t * 9) - 3 * math.sin(t * 21 + 1); cv2.line(ln, (int(X_(u) * 16), int(u * h * 16)), (int(X_(v_) * 16), int(v_ * h * 16)), 255, max(1, int(round((4 if i % 3 == 0 else 3) * math.sin(math.pi * (q + .5) / n_)))), cv2.LINE_AA, 4)
    ln = ln[..., None] / 255. * .85; im = im * (1 - ln) + c("#2f3a37") * ln; return image("hair", np.clip(im, 0, 1))
HAIR = material("hair", "#ffffff", .42, img=hair_image(), vary=.05, dirt=.45, spec=.5); HV, HF, HU, HT = [], [], [], []
def lock(P, w, d, N, m=13, n=8, power=.75, tail=None):
    P = catmull(P, m); t = np.linspace(0, 1, m); W = w * (np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** power) ** .8) + .0003; tg = unit(np.gradient(P, axis=0)); N = np.broadcast_to(N(P) if callable(N) else N, P.shape); X_ = unit(np.cross(tg, N)); Y_ = np.cross(X_, tg)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); rg = 1 + .14 * np.cos(3 * a + r_.random() * 6); k = sum(len(x) for x in HV); D = d * W / w
    HV.append((P[:, None] + X_[:, None] * (W[:, None] * np.cos(a))[..., None] + Y_[:, None] * (D[:, None] * np.sin(a) * rg)[..., None]).reshape(-1, 3)); HF.extend(tuple(i + k for i in q[::-1]) for q in grid_faces(m, n)); u0 = r_.random() * .7; HU.append(np.c_[np.tile(u0 + .15 * (np.cos(a) + 1), m), np.repeat(1 - t, n)]); HT.append(np.repeat(np.full(m, -1.) if tail is None else tail * t, n))
nrm = lambda P: unit((P - HC) / HR ** 2)
def on(az, el, k=1.): a, e = math.radians(az), math.radians(el); return HC + HR * k * A(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
def arc(p, q, lift=1.03, k=6):   # path over the skull
    a, b = (p - HC) / HR, (q - HC) / HR; return [HC + HR * unit(a * (1 - t) + b * t) * (np.linalg.norm(a) * (1 - t) + np.linalg.norm(b) * t) * (1 + (lift - 1) * math.sin(math.pi * t)) for t in np.linspace(0, 1, k)]
TAIL = on(180, 48, 1.06)
v, f = sphere(1, n=48, m=36); v = HC + v * HR * 1.0; keep = lambda q: (HC[2] + .40 * HR[2] < v[list(q)][:, 2].mean()) or (v[list(q)][:, 0].mean() < -.030 and v[list(q)][:, 2].mean() > HC[2] - .62 * HR[2]); put("scalp", v, [q for q in f if keep(q)], material("scalp", "#4d6560", .6, vary=0), bone="head")
for i in range(52):   # swept back from the hairline all round
    s = -1 if i % 2 else 1; u = (i // 2 + r_.random() * .6) / 26; az = 14 + 166 * u; el = np.interp(az, [0, 40, 75, 100, 140, 180], [52, 40, 10, -22, -46, -52]); p = on(s * az, el + r_.uniform(-3, 3), 1.02)
    lock(arc(p, TAIL + r_.normal(0, .006, 3), 1.07), .0165, .0065, nrm, power=.6)
for i in range(34): s = -1 if i % 2 else 1; az = r_.uniform(5, 175); el = np.interp(az, [0, 40, 75, 100, 140, 180], [56, 46, 20, -10, -34, -40]); lock(arc(on(s * az, el, 1.05), TAIL, 1.12), .008, .004, nrm, power=.6)
ROOT = on(20, 72, 1.05)
def bang(az, zt, out, w, sx=0., n0=72):
    zt += .013 + .006 * (abs(az) < 26) - .006 * (abs(az) > 38)
    if 1:   # fringe: rises off the parting, falls over the brow
        a = on(az * .55 + 14, n0, 1.05); b = on(az * .85 + 4, 46, 1.13); c = on(az, 18, 1.12 + out); d = A(c[0] - .001 + out * .02, c[1] * 1.03 + sx * .5, (c[2] + zt) / 2); e = A(d[0] - .004 * abs(az) / 30, d[1] + sx, zt); lock([a, b, c, d, e], w, w * .36, nrm, power=.62)
for az, zt, o, w, sx in ((-46, 1.452, .03, .0135, -.004), (-34, 1.468, .04, .0140, -.002), (-23, 1.480, .04, .0130, .003), (-12, 1.489, .05, .0120, .006), (-3, 1.478, .06, .0110, .010), (8, 1.494, .05, .0120, .006), (18, 1.486, .04, .0130, .008), (29, 1.474, .04, .0140, .006), (40, 1.464, .03, .0140, .006), (50, 1.450, .02, .0130, .004), (-28, 1.474, .07, .0060, .001), (2, 1.470, .08, .0050, .004), (24, 1.476, .07, .0060, .010), (45, 1.448, .06, .0055, .010), (-41, 1.446, .06, .0055, -.008)): bang(az, zt, o, w, sx)
for s in (-1, 1):   # long framing locks before the ears
    for az, L, w, o in ((68, 1.375, .0100, 1.08), (76, 1.350, .0095, 1.10), (84, 1.400, .0090, 1.10), (64, 1.415, .0060, 1.12)):
        a, b, c = on(s * (az - 24), 66, 1.05), on(s * (az - 4), 34, 1.12), on(s * az, 2, o); lock([a, b, c, c + A(.004, s * .002, -.055), A(c[0] + .012, c[1] * .93, (L + c[2] - .055) / 2), A(c[0] + .002, c[1] * .99, L)], w, w * .42, nrm, m=16, power=.6)
    for i in range(3): p = on(s * (120 + 16 * i), -42, 1.03); lock([p, p + A(-.006, s * .004, -.022), p + A(-.002, s * .010, -.055 - .01 * i)], .0045, .002, nrm, m=8)
for i in range(18):   # hairline behind the ears and temples, swept up into the tie
    s = -1 if i % 2 else 1; az = 82 + 5.5 * (i // 2); el = np.interp(az, [82, 100, 130], [2, -20, -36]); lock(arc(on(s * az, el, 1.04), TAIL, 1.09), .013, .006, nrm, power=.5)
# ponytail: a thick streaming mass with loose ends
tb = [TAIL, TAIL + A(-.050, 0, .036), TAIL + A(-.110, 0, .018), TAIL + A(-.158, .004, -.060), TAIL + A(-.182, .010, -.165), TAIL + A(-.190, .006, -.285), TAIL + A(-.178, -.004, -.400)]; TB_ = catmull(tb, 40); tt = unit(np.gradient(TB_, axis=0))
for i in range(50):
    a = r_.uniform(0, 6.283); q = math.sqrt(r_.random()) if i > 22 else 1.; L = r_.uniform(.72, 1.) if i > 14 else 1.; n_ = int(40 * L); t = np.linspace(0, L, n_); sp_ = .017 + .046 * np.sin(np.pi * np.clip(t * .85 + .04, 0, 1)) ** .9 + .006 * t ** 3 * r_.random(); tw = a + 1.1 * t + .25 * np.sin(t * 7 + a)
    X_ = unit(np.cross(tt[:n_], A(0, 0, 1))); Y_ = np.cross(X_, tt[:n_]); o_ = X_ * np.cos(tw)[:, None] * .85 + Y_ * np.sin(tw)[:, None]; P = TB_[:n_] + o_ * (sp_ * q)[:, None]; ax = o_[n_ // 3]
    lock(P[:: max(1, n_ // 9)], r_.uniform(.015, .023) if i < 44 else .008, .0075, ax, m=17, n=8, power=.55, tail=L)
v, f = np.concatenate(HV), HF; ht = np.concatenate(HT); sg = 6; k_ = clip(ht * sg - .5, 0, sg - 1); W = {"head": (ht < 0) * 1.}; W.update({f"tail0_{i + 1}": (ht >= 0) * clip(1 - np.abs(k_ - i), 0, 1) for i in range(sg)}); CH["tail0"] = ("head", np.array([TB_[int(round(i / sg * 39))] for i in range(sg + 1)])); put("hair", v, f, HAIR, W=W, uv=np.concatenate(HU))

mt = frame(TAIL + A(-.016, 0, .010), unit(A(-.050, 0, .030))); 
for x, r0, m_ in ((-.010, .0255, GOLD), (.0, .0265, IVORY), (.010, .0255, GOLD)): q = tr(mt @ T(x) @ R("y", 90), torus(r0 - .004, .0065, n=40, k=10)); put("tie", q[0], q[1], m_, bone="head")
for s in (-1, 1):   # ribbon ends and a small ear drop
    b = TAIL + A(-.02, s * .022, .012); G = [[b + A(-.05 * t - .06 * t * t, s * (.03 * t + .012 * j), -.03 * t - .16 * t * t + .012 * j + .008 * math.sin(6 * t)) for j in (-1, 0, 1)] for t in np.linspace(0, 1, 6)]; v, f = sheet(G, 24, 8); put("ribbon", v, f, IVORY, bone="head", solid=.002, sub=1)
    e = A(-.012, s * .0915, 1.450); q = tr(T(*e), sphere(.0045, .0045, .011, n=6, m=5)); put("drop", q[0], q[1], GEM, bone="head")
print("hair", len(HF), round(time.time() - t0))
