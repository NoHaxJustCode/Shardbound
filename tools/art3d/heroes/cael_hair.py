# ---- Cael's hair: short and dark, built from overlapping clumps that follow one direction of flow. STYLE picks the cut.
STYLE = os.environ.get("STYLE", "4"); HS = lambda p: J["head"] + (np.asarray(p) - J["head"]) * (HEAD / .90); HC, HR = J["head"] + A(-.004, 0, .088), A(.103, .098, .111); C_HA, C_HL, C_HD = "#3d374a", "#6a6183", "#2b2635"
def hair_image():   # left third: a streak of light along the clump; middle: plain; right: a short one
    h, w = 1024, 768; q = np.zeros((h * 2, w * 2)); W = w * 2 // 3; x = (np.arange(W) + .5) / W
    for k, y0, y1, th in ((0, .20, .52, .070), (2, .26, .44, .05)):   # a gloss streak along the clump, pointed at both ends
        y = (np.arange(h * 2) + .5)[:, None] / (h * 2); u = clip((y - y0) / (y1 - y0), 0, 1); half = th * np.sin(np.pi * u) ** .8; q[:, k * W:(k + 1) * W] = (np.abs(x[None] - .64 + .10 * (u - .5)) < half) * (half > .004)
    y = (np.arange(h * 2) + .5)[:, None] / (h * 2); e = np.tile(((x[None] < .20 * np.sin(np.pi * clip(y * 1.05, 0, 1)) ** .6) | (np.abs(x[None] - .56 - .10 * y) < .022 * np.sin(np.pi * clip((y - .42) / .5, 0, 1)))).astype(float), (1, 3))   # the dark side of each clump and one strand line, so its form reads in any light
    a, e = (cv2.resize(k, (w, h), interpolation=cv2.INTER_AREA)[..., None] for k in (q, e)); p = (np.ones((h, w, 3)) * hexc(C_HA) * (1 - e) + hexc(C_HD) * e) * (1 - a) + hexc(C_HL) * a; p[:16, -16:] = hexc("#c8642a"); return image("hair", p)   # the corner colours the hair tie
HAIR = material("hair", "#ffffff", .42, img=hair_image()); HV, HF, HU, HT = [], [], [], []; r_ = np.random.default_rng(5); NP = 1.15 if STYLE == "4" else .72   # how fast the hair narrows towards the neck
nrm = lambda P: unit((P - HC) / HR ** 2)
def ball(az, el): a, e = math.radians(az), math.radians(el); return A(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
def skull(u, k):   # direction on the head -> point; below the ears hair hangs down instead of curling in under the skull
    u = unit(u); h = max(1e-6, math.hypot(u[0], u[1])); g = h ** (NP if u[2] < 0 else 1.) / h; return HC + HR * A(u[0] * g * k, u[1] * g * k, u[2] * (k if u[2] > 0 else 1.))
def clump(S, E, w, lift=.10, out=.05, bend=0., kick=(0, 0, 0), kind=None, band=44, base=1.03, thick=.55, ridge=0., peak=.40, root=.60, tip=1.0, m=24, n=12, kids=1, fly=0., up=0.):
    """One tapering clump from S to E (turn, height in degrees). lift = height of the arch, out = how far the tip stands off, bend = sideways curve, kick = tip offset in metres, band = height of the light on it."""
    if kids and w > .022:   # a thinner strand riding on top, so tips split and no two clumps match
        g = r_.choice((-1, 1)); clump((S[0] + g * 3, S[1]), (E[0] + g * r_.uniform(5, 9), E[1] - r_.uniform(1, 7)), w * r_.uniform(.36, .5), lift + .015, out + .03, bend, kick, 1, band, base, thick, 0., peak, root, tip, m, 8, 0, fly, up * 1.15)
    a, b = ball(*S), ball(*E); om = math.acos(clip(a @ b, -1, 1)); side = unit(np.cross(a, b)); Q = []
    for t in np.linspace(0, 1, 8):
        u = (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om) + side * bend * math.sin(math.pi * t); Q.append(skull(u, base + lift * math.sin(math.pi * t ** .62) + out * t * t) + A(*kick) * t ** 3)
    if fly:   # past the middle the lock leaves the head in a straight line and lifts by `up` metres, instead of hugging the skull
        d = unit(Q[4] - Q[3]); o_ = nrm(Q[4]); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[4:], axis=0), axis=1))]
        for i in range(5, 8): x = L_[i - 4] / L_[-1]; Q[i] = Q[i] * (1 - fly) + (Q[4] + d * L_[i - 4] + o_ * up * x * x) * fly
    P = catmull(Q, m); t = np.linspace(0, 1, m); W = w * np.where(t < peak, root + (1 - root) * np.sin(np.pi / 2 * t / peak), clip((1 - t) / (1 - peak), 0, 1) ** tip * (1 + .25 * np.sin(np.pi * clip((t - peak) / (1 - peak), 0, 1)))) + .0002
    tg = unit(np.gradient(P, axis=0)); X_ = unit(np.cross(tg, nrm(P))); Y_ = np.cross(X_, tg); an = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(an), np.sin(an); sh = np.where(sa > 0, sa ** 1.7, -.30 * np.abs(sa)); cx = np.sign(ca) * np.abs(ca) ** 1.25 + ridge * np.maximum(sa, 0) ** 2 * (1 - np.abs(ca)); k = sum(len(x) for x in HV)
    HV.append((P[:, None] + X_[:, None] * (W[:, None] * cx)[..., None] + Y_[:, None] * (W[:, None] * thick * sh)[..., None]).reshape(-1, 3)); HF.extend(tuple(i + k for i in q[::-1]) for q in grid_faces(m, n))
    e = np.degrees(np.arcsin(clip((P[:, 2] - HC[2]) / (np.linalg.norm((P - HC) / HR, axis=1) * HR[2]), -1, 1))); hit = np.nonzero((e[:-1] >= band) & (e[1:] < band))[0]; th = clip(t[hit[0]], .12, .8) if len(hit) else .34; kd = kind if kind is not None else (0 if len(hit) else 1); y = np.where(t < th, t * .34 / th, .34 + (t - th) * .66 / (1 - th)); HU.append(np.c_[np.tile((kd + .5 + .46 * ca) / 3, m), np.repeat(1 - y, n)])
def cap(line, k=1.035):   # the dark layer underneath, down to the hairline: line(turn) = its lowest height in degrees
    v, f = sphere(1, n=72, m=48); az = np.degrees(np.arctan2(v[:, 1], v[:, 0])); el = np.degrees(np.arcsin(clip(v[:, 2], -1, 1))); lo = line(np.abs(az)); p = np.array([skull(ball(a, max(e, l)), k) for a, e, l in zip(az, el, lo)]); put("scalp", HS(p), [q for q in f if max(el[i] - lo[i] for i in q) > 0], material("scalp", C_HD), bone="head", uv=np.tile([.5, .5], (len(v), 1)))
BK = lambda a: float(clip((52 - abs(a - 180)) / 26, 0, 1))   # 1 at the back of the head, 0 at the sides: only the back may stand off
SHORT = lambda a: np.interp(a, [0, 40, 60, 74, 84, 100, 125, 180], [34, 32, 14, 0, -4, -20, -42, -46])
def sides(back=1.):   # cropped close over the ears and down the nape, combed backwards
    for s in (-1, 1):
        for a0, h0, a1, h1, w in ((64, 22, 78, -24, .014), (74, 30, 96, -16, .018), (86, 34, 112, -24, .021), (100, 32, 126, -38, .023)): clump((s * a0, h0), (s * a1, h1), w, .035, .00, 0, kind=1, thick=.4, base=1.03)
    for az, e in ((128, -50), (146, -58), (164, -54), (182, -62), (200, -55), (217, -59), (234, -50)): clump((az, 10), (180 + (az - 180) * .88, e), .021, .03, -.01, 0, kind=1, thick=.4)
if STYLE == "1":     # side parting, long fringe swept across, cropped sides
    cap(SHORT); sides(); P0 = (30, 58)
    for az, e, w, o, b in ((104, -8, .024, .06, .06), (126, -20, .028, .10, .08), (150, -16, .030, .12, .07), (174, -26, .030, .12, .03), (198, -18, .030, .14, -.05), (222, -26, .028, .12, -.08), (246, -12, .026, .08, -.08), (264, -4, .022, .05, -.04)): clump((180 + (az - 180) * .8, 48), (az, e), w, .07, o, b, kind=1)
    for az, e, w, o, b, kd in ((112, 24, .028, .16, .14, 1), (138, 12, .034, .28, .14, None), (166, 24, .034, .32, .10, None), (194, 8, .035, .30, -.12, 1), (222, 20, .033, .28, -.16, None), (248, 10, .028, .16, -.14, 1)): clump((165 + (az - 165) * .25, 72), (az, e), w, .17, o, b, kind=kd)
    for (s, h), (az, e), w, l, o, b, kd in (((44, 60), (62, 2), .022, .08, .03, .06, 1), ((50, 64), (84, 8), .028, .11, .04, .10, 1), ((56, 70), (104, 26), .028, .13, .06, .10, 1)): clump((s, h), (az, e), w, l, o, b, kind=kd)
    for (s, h), (az, e), w, l, o, b, kd in (((100, 80), (-112, 22), .034, .22, .14, .02, 1), ((50, 78), (-92, 8), .034, .28, .14, .08, None), ((36, 68), (-74, -4), .034, .32, .18, .12, 1), ((30, 60), (-54, -10), .032, .34, .16, .16, None), ((28, 52), (-34, -9), .029, .33, .12, .19, 1), ((29, 46), (-13, -2), .024, .29, .09, .18, 1)): clump((s, h), (az, e), w, l, o, b, band=40, kind=kd, peak=.46)
    clump((27, 44), (6, 6), .012, .24, .10, .16, kind=1); clump((34, 50), (46, 12), .017, .14, .06, -.10, kind=1)
elif STYLE == "2":   # tousled: everything pushed forward and up from the crown, tips flicking out
    cap(SHORT); sides(); C = (185, 66)
    for az, e, w, b, o in ((98, 0, .024, .12, .16), (120, -16, .028, -.12, .24), (144, -6, .030, .14, .32), (168, -24, .030, -.10, .26), (192, -8, .032, .14, .34), (216, -22, .030, .12, .26), (240, -6, .028, -.14, .28), (262, 2, .024, -.10, .16)): clump((180 + (az - 180) * .8, 46), (az + b * 50, e), w, .08, o, b, (0, 0, .006), kind=1)
    for az, e, w, b, o, k, kd in ((92, 24, .030, .18, .28, .010, 1), (118, 32, .032, -.18, .42, .016, None), (146, 20, .034, .18, .46, .014, 1), (174, 32, .034, -.16, .50, .020, None), (202, 18, .034, .18, .46, .014, 1), (232, 32, .032, -.18, .44, .018, None), (262, 22, .030, -.16, .28, .010, 1)): clump((C[0] + (az - C[0]) * .35, C[1]), (az + b * 40, e), w, .14, o, b, (0, 0, k), kind=kd, band=54)
    for (s, h), (az, e), w, l, o, b, kd in (((64, 66), (76, 4), .026, .08, .10, -.12, 1), ((44, 70), (60, -8), .028, .13, .12, .16, 1), ((-54, 66), (-72, -2), .026, .08, .10, .12, 1), ((-44, 70), (-62, -10), .030, .14, .12, -.18, None), ((24, 72), (38, -4), .030, .21, .10, -.18, 1), ((-24, 74), (-40, -14), .030, .22, .10, .18, 1), ((8, 74), (16, -9), .030, .24, .09, .10, None), ((-4, 72), (-18, -3), .031, .24, .10, -.10, None), ((2, 70), (-1, 5), .026, .20, .08, .05, 1)): clump((s, h), (az, e), w, l, o, b, band=40, kind=kd)
    clump((2, 66), (-2, -19), .012, .25, .08, -.14, kind=1)
    for s, h, az, e, w, b, k in ((60, 80, 128, 50, .034, .10, .026), (-20, 84, 176, 40, .036, -.08, .034), (-70, 80, 226, 50, .034, -.10, .028), (30, 80, 84, 42, .030, -.10, .018), (-50, 78, -84, 42, .031, .10, .020), (150, 84, 20, 56, .028, .10, .020), (200, 84, -34, 54, .028, -.10, .024)): clump((s, h), (az, e), w, .17, .26, b, (0, 0, k), base=1.05, kind=0 if s in (-20, 60) else 1, band=60)
elif STYLE == "4":   # the owner's choice, a mix of 1 and 2: side parting and swept fringe, loose tips behind. The real skull is .85 to .90 of the guide ball, so everything starts close to it.
    cap(SHORT, .925); K = dict(base=.93, kids=0)
    for az, e, w, b in ((128, -44, .022, .02), (150, -56, .026, .03), (174, -62, .028, .02), (198, -57, .027, -.03), (222, -47, .023, -.02)): clump((az, 12), (180 + (az - 180) * .82, e), w, .06, .02, b, kind=1, **K)   # nape, close to the neck
    for s in (-1, 1):
        for a0, h0, a1, h1, w in ((62, 24, 77, -26, .015), (72, 36, 98, -18, .022), (90, 38, 124, -30, .026)): clump((s * a0, h0), (s * a1, h1), w, .035, .0, -.03 * s, kind=1, **K)   # sides, combed back over the ears
    for az, a1, e, w, b, u in ((108, 114, -24, .026, -.05, .024), (136, 126, -20, .032, -.10, .030), (164, 174, -12, .034, .12, .036), (194, 184, -26, .033, -.08, .024), (220, 234, -16, .032, .12, .034), (250, 244, -24, .026, .05, .024)): clump((az, 40), (a1, e), w, .02 + .04 * BK(a1), .04 * BK(a1), b, kind=1, fly=.75 * BK(a1), up=u * .55 * BK(a1), root=.45, peak=.5, tip=.8, base=.93)   # middle
    for az, a1, e, w, b, u, kd in ((62, 94, -4, .029, .10, .030, 1), (98, 122, -10, .032, .10, .050, None), (136, 150, 12, .036, -.16, .058, 1), (160, 172, -2, .029, -.12, .044, 1), (196, 200, -10, .029, .14, .050, None), (222, 210, 12, .036, -.16, .060, 1), (262, 238, -10, .032, -.10, .052, None), (296, 264, -4, .029, -.10, .032, 1)): clump((az, 76), (a1, e), w, .03 + .08 * BK(a1), .06 * BK(a1), b, kind=kd, fly=.85 * BK(a1), up=u * .52 * BK(a1), root=.32, peak=.60, tip=.75, base=.93)   # top, the loose tips that break the outline
    for (s, h), (az, e), w, l, o, b in (((40, 58), (60, -10), .023, .11, .04, -.12), ((46, 64), (80, -8), .026, .06, .01, .10)): clump((s, h), (az, e), w, l, o, b, kind=1, **K)   # short side of the parting
    for (s, h), (az, e), w, l, o, b, kd in (((44, 76), (-100, -2), .029, .08, .0, .04, 1), ((40, 70), (-80, -14), .032, .12, .02, .10, None), ((34, 62), (-56, -4), .033, .29, .18, .18, 1), ((31, 54), (-38, -17), .031, .29, .14, .15, None), ((29, 48), (-17, -6), .027, .28, .13, .22, 1)): clump((s, h), (az, e), w, l, o, b, band=42, kind=kd, peak=.46, fly=.35, up=.010, **K)   # fringe, swept across
    clump((28, 45), (3, 0), .015, .24, .13, .18, kind=1, **K); clump((33, 52), (-60, -9), .011, .31, .20, .20, kind=1, **K); clump((36, 50), (40, 12), .014, .20, .12, -.12, kind=1, **K)
    for s, h, az, e, w, b, u in ((10, 70, 156, 40, .032, .16, .050), (-40, 68, 200, 30, .034, -.18, .058), (60, 74, 172, 34, .026, -.06, .046), (-70, 70, 184, 24, .027, .08, .040)): clump((s, h), (az, e), w * .78, .15, .06, b, kind=1, fly=.9, up=u * .62, root=.3, peak=.58, tip=.75, **K)   # short tufts over the crown
else:                # swept back off the forehead, longer at the back and tied low, two loose strands
    line = lambda a: np.interp(a, [0, 30, 48, 62, 80, 100, 125, 180], [33, 34, 36, 8, -8, -20, -38, -42]); cap(line)
    for az, e, w in ((104, -26, .024), (126, -34, .028), (150, -36, .030), (180, -38, .032), (210, -36, .030), (234, -34, .028), (256, -26, .024)): clump((az, 20), (180 + (az - 180) * .45, e), w, .05, .00, 0, kind=1)
    for s in (-1, 1):
        for a0, h0, a1, h1, w, l, b in ((78, -4, 152, -30, .017, .03, .02), (72, 6, 150, -22, .020, .04, .03), (67, 16, 148, -13, .023, .06, .05), (60, 26, 146, -3, .026, .10, .07), (48, 36, 144, 8, .028, .17, .08)): clump((s * a0, h0), (s * a1, h1), w, l, .05, b * s, kind=1, root=.5, peak=.5)
    for a0, a1, h1, w, l in ((36, 150, 26, .034, .25), (-34, -152, 24, .034, .25), (18, 166, 14, .036, .30), (-16, -168, 12, .036, .31), (1, 178, 6, .034, .34)): clump((a0, 38), (a1, h1), w, l, .12, .03 * np.sign(a0), band=62, kind=None if a0 in (36, -16, 1) else 1, root=.55, peak=.46)
    for az, e, w, b in ((130, -2, .026, .12), (155, -12, .030, .10), (183, -4, .030, -.10), (208, -12, .030, -.12), (232, 0, .026, -.12)): clump((180 + (az - 180) * .7, 40), (az, e), w, .14, .20, b, kind=1)
    k0 = skull(ball(180, -34), 1.16)
    for y, z, x, w in ((-.030, -.105, -.052, .017), (.028, -.110, -.058, .017), (0, -.135, -.050, .020), (.012, -.085, -.078, .013), (-.014, -.092, -.074, .013)): lock([k0 + A(.012, 0, .006), k0 + A(-.022, y * .5, .004), k0 + A(x, y, z * .45), k0 + A(x * .9, y * 1.2, z)], w, w * .6, A(-1, 0, .1), kind=1, peak=.40, root=.45, tip=.8); HT.clear()
    v, f = sweep([k0 + A(-.012, 0, .007), k0 + A(-.027, 0, .001)], [.0205, .0190], n=16)[:2]; put("hairtie", HS(v), f, HAIR, bone="head", uv=np.tile([.995, .995], (len(v), 1)))
    clump((20, 42), (34, 4), .010, .17, .08, .12, kind=1); clump((-2, 44), (-30, -14), .020, .20, .09, -.14, kind=1); clump((-8, 42), (-42, -28), .012, .19, .08, -.18, kind=1); clump((4, 44), (-10, 2), .010, .20, .08, -.12, kind=1)
    for s in (-1, 1): clump((s * 74, 8), (s * 74, -36), .011, .05, .02, 0, kind=1)
v, f = HS(np.concatenate(HV)), HF; put("hair", v, f, HAIR, bone="head", uv=np.concatenate(HU)); print("hair", len(HF), round(time.time() - t0))
# ---- the shadow the hair throws on the face, painted into the skin picture
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromPolygons([tuple(q) for q in v], [tuple(q) for q in f]); ray = Vector((.80, -.22, .56)).normalized()
def under(p): g = np.full(len(p), -1.); ok = np.nonzero(np.isfinite(p[:, 0]) & (p[:, 2] > J["head"][2] - .02))[0]; g[ok] = [1. if tree.ray_cast(Vector(p[i]) + ray * .003, ray, .16)[0] is not None else -1. for i in ok]; return g
q = shade_map(FM, FA.shape[:2], under)[..., 0].astype(np.float32); s_ = FA.shape[0] / 1024; q = clip((cv2.GaussianBlur(q, (0, 0), 5 * s_) - .5) * 4 / s_ + .5, 0, 1)[..., None]
next(n for n in FACE_O.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image = image("face_shadow", paint(q)); print("shadow", round(time.time() - t0))
