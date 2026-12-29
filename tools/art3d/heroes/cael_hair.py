# ---- Cael's hair: short, dark and messy; three layers of big sharp clumps falling from the crown
HS = lambda p: J["head"] + (np.asarray(p) - J["head"]) * (HEAD / .90); HC, HR = J["head"] + A(-.004, 0, .088), A(.103, .098, .111); C_HA, C_HL = "#332d3b", "#6d6480"
def hair_image():
    h, w = 1024, 768; q = np.zeros((h * 2, w * 2), np.uint8); W = w * 2 // 3; pts = lambda k, L: cv2.fillPoly(q, [np.int32([((k + x) * W, y * h * 2) for x, y in L])], 255)
    pts(0, [(.14, .30), (.32, .265), (.46, .285), (.62, .26), (.80, .29), (.88, .28), (.82, .34), (.70, .33), (.60, .42), (.50, .34), (.36, .37), (.26, .335)]); a = cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA)[..., None] / 255.; return image("hair", np.ones((h, w, 3)) * hexc(C_HA) * (1 - a) + hexc(C_HL) * a)
HAIR = material("hair", "#ffffff", .42, img=hair_image()); HV, HF, HU, HT = [], [], [], []
v, f = sphere(1, n=48, m=36); v = HC + v * HR * 1.035; keep = lambda q: (HC[2] + .45 * HR[2] < v[list(q)][:, 2].mean()) or (v[list(q)][:, 0].mean() < -.022 and v[list(q)][:, 2].mean() > HC[2] - .60 * HR[2]); put("scalp", HS(v), [q for q in f if keep(q)], material("scalp", C_HA), bone="head", uv=np.tile([.5, .5], (len(v), 1)))
r_ = np.random.default_rng(11); CR = (168, 74)   # the crown
def fall(az, e0, e1, w, out, turn=0., kind=1, kick=.0):
    """From near the crown down over the skull; the tip stands off by `out` and leans sideways by `turn` degrees."""
    a = on(CR[0] + (az - CR[0]) * .35, CR[1], 1.04) if e0 > 70 else on(az - turn * .4, e0, 1.02); q = on(az, e1 + (min(e0, 70) - e1) * .55, 1.10); m_ = on(az + turn * .35, e1 + (min(e0, 70) - e1) * .22, 1.10 + out * .45); t = on(az + turn, e1, 1.04 + out) + A(0, 0, kick); lock([a, q, m_, t], w, w * .46, nrm, kind=kind, peak=.44, root=.55, tip=.85)
for i, az in enumerate(np.linspace(112, 248, 7)): fall(az, 10, -62 - 7 * (i % 2), .023, .06 + .10 * (i % 2), (8, -10, 6, -8, 9, -7, 10)[i])   # nape, close to the neck
for i, (az, e, o, t) in enumerate(((80, -14, .16, -14), (101, -30, .30, 10), (124, -20, .42, -14), (148, -36, .34, 12), (172, -22, .46, -12), (196, -38, .32, 14), (219, -20, .44, -10), (241, -32, .34, 12), (262, -24, .24, -10), (280, -14, .16, 12))): fall(az, 46, e, .027, o, t)   # middle, tips standing off
for i, (az, e, o, t) in enumerate(((60, 14, .22, -16), (92, 4, .16, 12), (122, 12, .40, 14), (152, 24, .52, 16), (184, 10, .38, -16), (214, 26, .50, 18), (244, 6, .30, -14), (272, 4, .16, -12), (302, 14, .22, -12))): fall(az, 78, e, .031, o, t, kind=0, kick=.012 * (i in (3, 5)))   # top, the longest spikes
EY = J["head"][2] + .046   # height of the eyes
def bang(az, up, w, sx, out=.05, kind=0):
    a = on(-20 + (az + 20) * .25, 74, 1.05); b = on(-20 + (az + 20) * .72, 46, 1.19); c = on(az, 21, 1.17 + out); d = A(c[0] + .004, c[1] * 1.03 + sx * .5, c[2] * .42 + (EY + up) * .58); lock([a, b, c, d, A(d[0] - .008, d[1] + sx * .8, EY + up)], w, w * .44, nrm, kind=kind, peak=.42, root=.6, tip=.85)
for az, up, w, sx in ((-56, -.022, .0205, .006), (-36, .012, .0190, .012), (-16, .020, .0165, .014), (4, -.012, .0215, .022), (26, .016, .0200, .012), (46, .000, .0205, -.004), (62, -.030, .0180, -.006)): bang(az, up, w, sx)
bang(-4, .004, .0080, -.014, .08); bang(36, -.006, .0070, .012, .08)
for s in (-1, 1): c = on(s * 80, 4, 1.10); lock([on(s * 66, 54, 1.06), on(s * 78, 30, 1.13), c, A(c[0] + .012, c[1] * .985, J["head"][2] + .020), A(c[0] + .022, c[1] * .93, J["head"][2] - .006 - .012 * (s > 0))], .0150, .0065, nrm, peak=.45, tip=.9)
v, f = HS(np.concatenate(HV)), HF; put("hair", v, f, HAIR, bone="head", uv=np.concatenate(HU)); print("hair", len(HF), round(time.time() - t0))
