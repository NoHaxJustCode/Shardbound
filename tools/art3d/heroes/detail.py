"""Painted detail for both heroes: borders, braid, motifs, seams and quilting on the clothes, and the finer drawing in the faces.
Everything is crisp flat colour laid out by position on the body (metres, rest pose). There is no grain, noise or scratching.
`cloth_picture` paints the hanging cloth, `paint_piece` paints one worn piece, `iris_picture` and `face_layers` draw the face."""
import numpy as np, math, cv2
clip = np.clip; hexc = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)])
AA = .0004
S = lambda d, aa=None: clip(.5 - d / (aa or AA), 0, 1)                      # inside where d < 0
band = lambda v, c, w: S(np.abs(v - c) - w / 2)
tri = lambda u, p: np.abs(((u / p) % 1) * 2 - 1)
wrap = lambda u, p: (u / p + .5) % 1 * p - p / 2
gem = lambda u, v, a, b: S((np.abs(u) / a + np.abs(v) / b - 1) * min(a, b) * .8)   # a diamond
gems = lambda u, v, p, a, b: gem(wrap(u, p), v, a, b)
star = lambda u, v, a, b: S(((np.abs(u) / a) ** .62 + (np.abs(v) / b) ** .62 - 1) * min(a, b) * .5)   # four long points
stitch = lambda u, v, c, w=.0010, p=.006: band(v, c, w) * (((u / p) % 1) < .62)
def over(c, col, m): m = np.asarray(m)[..., None]; return c * (1 - m) + (hexc(col) if isinstance(col, str) else col) * m
def lattice(u, v, p, t): k = math.sqrt(.5); a = (u + v) * k; b = (u - v) * k; return np.maximum(S(np.abs(wrap(a, p)) - t / 2), S(np.abs(wrap(b, p)) - t / 2))
def dots(u, v, p, r): k = math.sqrt(.5); a = wrap((u + v) * k + p / 2, p); b = wrap((u - v) * k + p / 2, p); return S(np.maximum(np.abs(a), np.abs(b)) - r)
def braid(c, u, v, c0, amp, p, col, dark, t=.0016):
    """Two cords wound round each other along u, at v = c0, passing over and under."""
    q = 2 * math.pi * u / p; s = np.sqrt(1 + (amp * 2 * math.pi / p * np.cos(q)) ** 2); d = [np.abs(v - c0 - k * amp * np.sin(q)) / s for k in (1, -1)]; top = (np.cos(q) > 0)
    for first in (True, False):
        for k in (0, 1):
            m = (top == (k == 1)) if first else (top == (k == 0)); c = over(c, dark, S(d[k] - t / 2 - .0008) * m); c = over(c, col, S(d[k] - t / 2) * m)
    return c
mix = lambda a, b, k: hexc(a) * (1 - k) + hexc(b) * k
def shards(u, v, s):
    """The game's sign, two broken halves of one crystal; v points down."""
    out = 0
    for P in ([(0, -1.25), (.42, -.15), (.10, .55), (-.02, -.2)], [(-.10, -.95), (-.10, .05), (.02, 1.2), (-.45, -.05)]):
        P = np.array(P) * s; d = np.full(np.shape(u), 1e9); ins = np.zeros(np.shape(u), bool)
        for i in range(4):
            a, b = P[i], P[(i + 1) % 4]; e = b - a; w0, w1 = u - a[0], v - a[1]; t = clip((w0 * e[0] + w1 * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(w0 - e[0] * t, w1 - e[1] * t)); y = (a[1] > v) != (b[1] > v); ins ^= y & (u < (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        out = np.maximum(out, S(np.where(ins, -d, d)))
    return out
# ------------------------------------------------------------------ hanging cloth
def cloth_picture(W, H, px, base, trim, gold, *, edge=.010, cord=None, side=True, hem=.016, row=.0, corner=0., lat=0., pleat=0., emblem=None, bars=0., inner=None):
    """One sheet, W x H metres. A trimmed edge, a cord inside it, a row of diamonds over the hem, stars in the corners."""
    h, w = int(H * px), int(W * px); v, u = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (u + .5) / px, (v + .5) / px; c = np.ones((h, w, 3)) * hexc(base); s = np.minimum(u, W - u) if side else np.full_like(u, 9.); b = H - v; deep = "#0f1016" if sum(hexc(base)) < 1 else "#163c40" if base in ("#e6dcc8", "#2f7b7e") else "#7c3514"
    if inner: c = over(c, inner, S(.5 * W - s) * 0 + S(np.maximum(.24 * W - s, .10 * H - b)))
    if pleat: c = over(c, mix(base, "#1a1418", .16), band(wrap(u - W / 2, pleat), 0, .0016))
    if lat: m = S(np.maximum(.030 - s, .034 - b)); c = over(c, mix(base, gold, .60), gems(wrap(u - W / 2 + lat / 2 * (np.floor(b / (lat * .7)) % 2), lat), wrap(b, lat * .7), 9., .0026, .0042) * m)
    if bars: m = S(.075 - b); c = over(c, gold, gems(b, u - W / 2, bars, .0125, .0062) * m); c = over(c, base, gems(b, u - W / 2, bars, .0062, .0031) * m); c = over(c, gold, gems(b + bars / 2, u - W / 2, bars, .0030, .0030) * m)
    e = np.minimum(s - edge, b - hem); c = over(c, trim, S(e)); c = over(c, gold, band(e, .0, .0022))
    if cord:
        o, a, p = cord; c = over(c, deep, S(np.abs(e - o) - a - .0032)); c = over(c, gold, band(np.abs(e - o), a + .0038, .0013)); near = (s - edge) < (b - hem); near_b = ~near; cu = braid(c, v, s - edge, o, a, p, gold, "#0d0e13"); ch = braid(c, u, b - hem, o, a, p, gold, "#0d0e13"); c = np.where((near & (np.abs(e - o) < a + .003))[..., None], cu, np.where((near_b & (np.abs(e - o) < a + .003))[..., None], ch, c))
    if row: n = max(1, round((W - .05) / .034)); y = b - row; c = over(c, gold, gems(u - W / 2, y, .034, .0050, .0110) * S(.030 - s)); c = over(c, gold, gems(u - W / 2 - .017, y, .034, .0022, .0040) * S(.030 - s))
    if corner:
        for x in (-1, 1): q = u - W / 2 - x * (W / 2 - corner * 1.25 - .012); z = b - corner * 1.5 - hem; c = over(c, gold, star(q, z, corner * .62, corner)); c = over(c, base, gem(q, z, corner * .10, corner * .17)); [c := over(c, gold, gem(q - i * corner * .42, z - j * corner * .42, corner * .11, corner * .11)) for i in (-1, 1) for j in (-1, 1)]
    if emblem:
        x, y, z, col = emblem; q, r = u - x * W, v - y * H; ring = np.hypot(q, r); c = over(c, gold, band(np.abs(q) / (z * .95) + np.abs(r) / (z * 1.75), 1., .0024 / z)); c = over(c, gold, band(np.abs(q) / (z * .95) + np.abs(r) / (z * 1.75), 1.10, .0010 / z)); c = over(c, col, shards(q, r, z))
        for i, j in ((0, -1.95), (0, 1.95), (-1.18, 0), (1.18, 0)): c = over(c, gold, star(q - i * z, r - j * z, z * .16, z * .22))
    return c
# ------------------------------------------------------------------ worn pieces
def pocket(c, u, v, w, h, col, dark):   # a flap pocket, u and v from its middle
    f = np.maximum(np.abs(u) - w, np.abs(v) - h - .20 * (w - np.abs(u))); c = over(c, dark, S(np.abs(f) - .0010)); c = over(c, col, S(np.abs(f + .0042) - .0006)); return over(c, col, gem(u, v + h * .35, .0036, .0050))
def true(fn, P, N):
    """fn(P) turned into real distance along the surface, so a border keeps its width where the cloth turns flat over a shoulder."""
    e = 1e-4; v = fn(P); g = np.stack([(fn(P + e * np.eye(3)[i]) - v) / e for i in range(3)], 1); g = g - N * (g * N).sum(1, keepdims=True); return v / clip(np.linalg.norm(g, axis=1), .12, 3)
def paint_piece(who, J, name, P, N, base):
    """Colour at points P (n, 3) with normals N of one worn piece whose flat colour is `base`."""
    r = "R" if name.endswith("R") else ""; k = name[:-1] if r else name; s = -1 if r else 1; x, y, z = P.T; c = np.ones((len(P), 3)) * hexc(base); ay = y * s; f = x > 0; G = "#c49a4a"; DK = "#12131a"; f_ = globals().get(f"{who}_{k}")
    return c if f_ is None else f_(dict(J=J, P=P, N=N, r=r, s=s, x=x, y=y, z=z, ay=ay, f=f, base=base), c)
G, DK = "#c49a4a", "#12131a"; IV, TE, INK, LE, CH = "#e6dcc8", "#2f7b7e", "#27333f", "#4b3a38", "#2d2e37"
def arm(q): J, r = q["J"], q["r"]; a, w = J["sho" + r], J["wri" + r]; return np.arctan2(q["x"] - .5 * (a[0] + w[0]), q["z"] - .5 * (a[2] + w[2]))   # angle round the arm, zero on top
def leg(q):
    J, r, s = q["J"], q["r"], q["s"]; q["s"] = s; g = lambda i: np.interp(q["z"], [J["ank" + r][2], J["kne" + r][2], J["hip" + r][2]], [J["ank" + r][i], J["kne" + r][i], J["hip" + r][i]]); return g(0), g(1)
# ---- Mira
def mira_tunic(q, c):
    y, z, f = q["y"], q["z"], q["f"]; a = np.abs(y); sm = a - .046 - .16 * np.abs(z - 1.19); lt = mix(IV, "#8a7458", .26)
    u = np.arctan2(y, q["x"] + .01) * .118; fl = S(np.abs(q["N"][:, 2]) - .75, .1); c = over(c, lt, lattice(u, z, .019, .0010) * S(.012 - sm) * fl); c = over(c, lt, dots(u, z, .019, .0017) * S(.012 - sm) * fl)
    c = over(c, TE, band(sm, .004, .0075)); c = over(c, G, band(np.abs(sm - .004), .0050, .0012)); c = over(c, G, gems(z, sm - .004, .013, .0036, .0021)); c = over(c, G, gems(z - .006, a - .021, .024, .0055, .0034) * f); c = over(c, lt, band(a, .0115, .0010) * f); c = over(c, lt, band(a, .0305, .0010) * f)
    v = z - (1.120 - .30 * a * np.where(f, 1, .3)); c = over(c, TE, S(np.abs(v - .013) - .0085)); c = over(c, G, band(np.abs(v - .013), .0085, .0013)); return braid(c, np.where(f, y, y), v, .013, .0040, .024, G, "#163c40")
def mira_corset(q, c):
    y, z, f = q["y"], q["z"], q["f"]; a = np.abs(y); v = z - (1.120 - .30 * a * np.where(f, 1, .3)); L = "#40566a"
    m = S(.034 - a) * S(v + .024) * S(.984 - z); y_ = y; y = np.arctan2(y, q["x"]) * .115; c = over(c, mix(INK, TE, .45), lattice(y, z, .015, .0011) * m); c = over(c, mix(INK, G, .60), dots(y, z, .015, .0015) * m); a_ = np.abs(y); y = y_
    for b in (.034, .070, .106, .142, .178): a = np.where(b > .04, a_, np.abs(y)); c = over(c, DK, band(a, b, .0046) * S(v + .020)); c = over(c, G, band(a, b, .0014) * S(v + .020))
    a = np.abs(y); p = S(a - .0165) * S(v + .012) * f; c = over(c, TE, p); c = over(c, G, band(a, .0165, .0016) * S(v + .012)); t = tri(z, .034) * .0125; w = tri(z + .017, .034) * .0125; c = over(c, "#efe4cc", np.maximum(S(np.abs(np.abs(y) - t) - .0011), 0) * p); c = over(c, G, gems(z, a - .0125, .034, .003, .003) * p)
    c = over(c, DK, S(np.abs(v + .0145) - .0062) * S(.018 - a)); c = np.where((a > .018)[:, None], braid(c, y, v, -.0145, .0032, .020, G, DK, .0014), c); return over(c, L, band(z, .984, .0012))
def mira_under(q, c):
    a = arm(q) * .040; ay = q["ay"]; L = "#444756"; c = over(c, L, lattice(a, ay, .016, .0010)); c = over(c, mix(CH, TE, .8), dots(a, ay, .016, .0014)); m = S(np.abs(ay - .345) - .010); return c
def mira_sleeve(q, c):
    s, z, ay = q["s"], q["z"], q["ay"]; h = ay - (.192 if s < 0 else .160) - .45 * (z - 1.300); a = arm(q) * .055; lt = mix(IV, "#8a7458", .30); c = over(c, lt, band(wrap(a, .015), 0, .0012) * S(h + .034)); c = over(c, TE, S(np.abs(h + .0200) - .0085)); c = over(c, G, band(np.abs(h + .0200), .0085, .0013)); return braid(c, a, h, -.0200, .0040, .024, G, "#163c40")
def mira_bracer(q, c):
    x, ay = q["x"], q["ay"]; v = -(.372 - ay - .6 * clip(x, -.03, .04)); a = arm(q); u = a * .036; L = "#7d6050"; c = over(c, "#2b2024", S(np.abs(v - .017) - .0075)); c = over(c, G, band(np.abs(v - .017), .0078, .0011)); c = braid(c, u, v, .017, .0036, .0226, G, "#1a1216", .0014)
    m = S(.029 - v) * S(ay - .500); c = over(c, L, band(np.abs(u), .020, .0014) * m); c = over(c, L, stitch(ay, np.abs(u), .0225) * m)
    for b in (.448, .482): c = over(c, "#2b2024", band(ay, b, .0085) * S(.0215 - np.abs(u))); c = over(c, G, gems(np.abs(u) - .030, ay - b, 9., .0028, .0028))
    w = ay - .452; c = over(c, G, star(u, w, .011, .034)); c = over(c, TE, gem(u, w, .0036, .0075)); return over(c, "#74d3c4", gem(u - .0004, w + .0012, .0014, .003))
def mira_glove(q, c):
    x, ay, z = q["x"], q["ay"], q["z"]; J = q["J"]; w = abs(J["wri" + q["r"]][1]); xx = x - J["wri" + q["r"]][0]; top = z > J["wri" + q["r"]][2] - .002; L = "#7d6050"; c = over(c, "#2b2024", band(ay, w + .060, .0030) * top); c = over(c, L, stitch(xx, ay, w + .056, .0009, .005) * top); c = over(c, "#2b2024", band(wrap(xx + .0085, .017), 0, .0011) * S(w + .062 - ay) * top); c = over(c, G, gem(xx + .002, ay - w - .034, .0105, .0150) * top); return over(c, TE, gem(xx + .002, ay - w - .034, .0070, .0105) * top)
def mira_belt(q, c): v = q["z"] - .962 - .10 * q["y"]; u = np.arctan2(q["y"], q["x"]) * .13; c = over(c, "#8a6a55", stitch(u, np.abs(v), .0098, .0010, .007)); c = over(c, G, gems(u + .016, v, .032, .0060, .0062)); return over(c, "#2b2024", gems(u + .016, v, .032, .0026, .0028))
def mira_belt2(q, c): v = q["z"] - .982 + .36 * q["y"]; u = np.arctan2(q["y"], q["x"]) * .13; return over(c, G, gems(u, v, .018, .0030, .0030))
def mira_leggings(q, c):
    x, y, z, ay, s_ = q["x"], q["y"], q["z"], q["ay"], np.where(q["y"] >= 0, 1, -1); J = q["J"]; g = lambda i, r: np.interp(z, [J["ank" + r][2], J["kne" + r][2], J["hip" + r][2]], [J["ank" + r][i], J["kne" + r][i], J["hip" + r][i]]); cx, cy = g(0, ""), g(1, ""); d = np.abs(y) - cy; out = S(-d + .01); a = np.arctan2(x - cx, d); u = a * .065; L = "#474a5a"
    c = over(c, L, band(np.abs(u - .075), .012, .0012)); c = over(c, L, band(u, -.085, .0012)); v = x - cx; w = np.abs(v + .004); m = out * S(.50 - z); c = over(c, TE, S(w - .0085) * m); c = over(c, G, band(w, .0100, .0015) * m); c = over(c, G, gems(z, v + .004, .026, .0095, .0045) * m)
    t = z - .640 - .10 * v; m = S(np.abs(t) - .016); c = over(c, "#17181f", m); c = over(c, TE, band(np.abs(t), .0175, .0035)); c = over(c, G, band(np.abs(t), .0145, .0013)); return np.where((np.abs(t) < .013)[:, None], braid(c, u, t, 0, .0066, .034, G, DK, .0020), c)
def mira_boot(q, c):
    x, z = q["x"], q["z"]; hy = q["J"]["ank" + q["r"]][1]; y = q["y"] - hy; v = z - .470 - .9 * clip(x + .02, -.05, .06); u = np.arctan2(y, x + .01) * .052; L = "#3f5468"; up = S(.165 - z); c = over(c, TE, S(np.abs(v + .021) - .0080) * up); c = over(c, G, band(np.abs(v + .021), .0082, .0012) * up); c = np.where((z > .3)[:, None], braid(c, u, v, -.021, .0038, .0250, G, "#163c40"), c)
    m = S(.180 - z) * S(v + .036); c = over(c, L, lattice(u, z, .022, .0012) * m * (x < .035)); c = over(c, G, dots(u, z, .022, .0017) * m * (x < .035)); t = x - .100 - .25 * (z - .03); lo = S(z - .125); c = over(c, mix(INK, TE, .55), S(-t) * lo); c = over(c, G, band(t, 0, .0024) * lo); c = over(c, L, band(t, -.0075, .0012) * lo); h = -.004 - x - .15 * z; c = over(c, L, band(h, .0, .0014) * lo); c = over(c, G, gems(x - .045, z - .062, 9., .008, .011) * lo); return over(c, L, stitch(x, z, .026, .0011, .008) * lo)
def mira_greave(q, c):
    z, s = q["z"], q["s"]; g = np.abs(q["y"] - q["J"]["ank" + q["r"]][1] - .010 * s); D = "#6f7a86"; e = np.maximum(np.maximum(z - .520 + 2.2 * g, .215 - z + 3.2 * g) / 2.6, g - .034); c = over(c, D, band(e, -.0062, .0013)); c = over(c, G, band(e, -.0030, .0020)); c = over(c, G, star(g, z - .400, .013, .050)); c = over(c, TE, gem(g, z - .400, .0050, .0135)); return over(c, G, gem(g, z - .318, .0045, .0110))
def mira_mantle(q, c):
    y, z, f = q["y"], q["z"], q["f"]; a = np.abs(y); v = true(lambda p: p[:, 2] - (1.262 + .62 * np.abs(p[:, 1]) - .9 * clip(np.abs(p[:, 1]) - .085, 0, .2)), q["P"], q["N"]); L = mix(INK, TE, .5); y = np.arctan2(y, q["x"] + .01) * .135 / 1.18; flat = c * 1.; c = over(c, L, band(v, .0520, .0013)); c = over(c, G, band(v, .0550, .0009)); c = over(c, TE, S(np.abs(v - .0175) - .0080)); c = over(c, G, band(np.abs(v - .0175), .0082, .0013)); c = braid(c, y * 1.18, v, .0175, .0038, .024, G, "#163c40"); c = over(c, G, gems(y * 1.18 + .009, v - .0385, .018, .0036, .0058))
    flat = over(flat, TE, band(v, .0175, .0160)); flat = over(flat, G, band(np.abs(v - .0175), .0082, .0013)); k = clip((np.abs(q["N"][:, 2]) - .88) / .02, 0, 1)[:, None]; return c * (1 - k) + flat * k   # plain where the cloth lies flat on the shoulders
def mira_collar(q, c): u = np.arctan2(q["y"], q["x"] + .022) * .085; v = q["z"] - 1.345; c = over(c, mix(INK, TE, .6), lattice(u, v, .013, .0010) * S(.052 - v) * 0); c = over(c, G, gems(u, v - .036, .024, .0052, .0100)); c = over(c, TE, gems(u, v - .036, .024, .0022, .0046)); c = over(c, G, gems(u + .012, v - .036, .024, .0020, .0020)); return over(c, TE, band(v, .0545, .0022))
def mira_pauld(i):
    def fn(q, c):
        off = (.050, .026, 0)[i]; n = np.array([0, -.42, .9]); n = n / np.linalg.norm(n); c0 = q["J"]["sho"] + np.array([0, .035 + off, .012 - .16 * off]); v = (np.c_[q["x"], q["y"], q["z"]] - c0) @ n - .006; u = np.arctan2(q["x"] - c0[0], q["y"] - c0[1]) * .066; c = over(c, "#6f7a86", band(v, .0165, .0014)); c = over(c, G, gems(u, v - .0105, .020, .0050, .0032)); return over(c, G, band(v, .0195, .0010))
    return fn
mira_pauld0, mira_pauld1, mira_pauld2 = (mira_pauld(i) for i in range(3))
def mira_pouch(q, c): return c
def mira_frill(q, c):
    x, y, z = q["x"], q["y"], q["z"]; t = clip((.952 - z) / .080, 0, 1); rr = .025 + .034 * t; an = np.degrees(np.arctan2(y / (.140 + rr), (x - .004) / (.100 + rr))) % 360; w = ((an - 36) / 288 * 38) % 1; c = over(c, mix(IV, "#8a7458", .42), S((np.abs(w - .9) - .10) * .024)); return over(c, TE, band(z + .012 * np.cos(np.radians(an) * 2) * t, .952 - .080 * .80, .0036))
# ---- Cael
OR, CI, CL, CC, SI = "#c4642c", "#2f2b38", "#5a4034", "#26242c", "#9aa0aa"
def cael_gap(q): x, y, z = q["x"], q["y"], q["z"]; l = .052 + .36 * clip(z - 1.20, 0, .3) + .25 * clip(1.16 - z, 0, .2); r = -.030 - .42 * clip(z - 1.20, 0, .3) - .35 * clip(1.16 - z, 0, .2); return np.where(x > -.02, np.maximum(y - l, r - y), .2)
def cael_coat(q, c):
    x, y, z, f = q["x"], q["y"], q["z"], q["f"]; a = np.abs(y); g = cael_gap(q) / 1.05; L = "#4a4458"; c = over(c, "#1b1822", S(np.abs(g - .0225) - .0078) * f); c = over(c, G, band(np.abs(g - .0225), .0080, .0012) * f); c = np.where((f & (np.abs(g - .0225) < .0075))[:, None], braid(c, z, g, .0225, .0038, .024, G, DK), c)
    sd = S(.118 - a) * S(1.085 - z) * S(z - 1.30); c = over(c, L, lattice(x, z, .018, .0011) * sd); c = over(c, mix(CI, OR, .75), dots(x, z, .018, .0016) * sd); c = over(c, OR, band(a, .117, .0018) * S(z - 1.33))
    yk = z - 1.372 + .25 * np.maximum(a - .05, 0); c = over(c, OR, band(yk, 0, .0024) * S(.036 - g)); c = over(c, G, gems(y, yk + .009, .017, .0030, .0046) * S(.040 - g)); b = ~f; c = over(c, OR, band(np.abs(y), .020, .0020) * b * S(yk)); c = over(c, L, band(y, 0, .0014) * b * S(yk)); c = over(c, G, gems(z, y, .030, .0090, .0055) * b * S(yk + .02))
    lap = q["y"] - .112; return pocket(c, lap, z - 1.165, .021, .015, G, "#17151d") if f.any() else c
def cael_corset(q, c):
    y, z, f = q["y"], q["z"], q["f"]; a = np.abs(y); v = z - (1.262 + .95 * a); L = "#7f5c47"; m = S(.013 - a) * S(v + .024); u = np.arctan2(y, q["x"]) * .13; c = over(c, L, lattice(u, z, .017, .0011) * m); c = over(c, G, dots(u, z, .017, .0016) * m); c = over(c, "#3a2822", band(a, .0115, .0012)); c = over(c, L, stitch(y * 1.4, v / 1.38, -.0105, .0011, .006)); return c
def cael_tunic(q, c):
    y, z = q["y"], q["z"]; lt = mix(IV, "#8a7458", .34); a = np.abs(y); c = over(c, lt, band(wrap(y, .0105), 0, .0011) * S(.006 - a)); c = over(c, IV, S(a - .0065)); c = over(c, OR, band(a, .0065, .0016)); return over(c, G, gems(z, y, .024, .0032, .0032))
def cael_sleeve(q, c):
    J, r, s, ay, z = q["J"], q["r"], q["s"], q["ay"], q["z"]; sz = J["sho" + r][2]; wy, ey = abs(J["wri" + r][1]), abs(J["elb" + r][1]); end = wy - .035 if s < 0 else ey + .010; h = ay - end - .25 * (z - sz); w = .030 if s < 0 else .013; a = arm(q); u = a * .058; o = -(w * 1.9 + .017); L = "#4a4458"
    c = over(c, "#1b1822", S(np.abs(h - o) - .0085)); c = over(c, OR, band(np.abs(h - o), .0095, .0024)); c = braid(c, u, h, o, .0042, .026, G, DK); m = S(h - o + .016) * S(.150 - ay); c = over(c, OR, band(np.abs(u), .0110, .0018) * m); c = over(c, G, gems(ay, u, .032, .0095, .0058) * m); c = over(c, CI, gems(ay, u, .032, .0040, .0024) * m); c = over(c, L, band(np.abs(u), .0150, .0011) * m)
    if s < 0: e = np.hypot((np.abs(np.abs(a) - 2.2) * .058), 0); d = np.maximum(np.abs(ay - ey) - .034, np.abs(a - 2.6) * .055 - .024); c = over(c, CL, S(d) * (z < sz)); c = over(c, "#8a6a55", stitch(ay, d, -.0035, .0011, .006) * (z < sz))
    return c
def cael_cuff(q, c):
    J, r, s = q["J"], q["r"], q["s"]; sz = J["sho" + r][2]; wy, ey = abs(J["wri" + r][1]), abs(J["elb" + r][1]); end = wy - .035 if s < 0 else ey + .010; h = q["ay"] - end - .25 * (q["z"] - sz); u = arm(q) * .058
    if s > 0: return over(c, G, gems(u, h + .012, .018, .0045, .0050))
    c = over(c, "#8f431b", band(h, -.0060, .0016)); c = over(c, G, band(h, -.0090, .0014)); c = over(c, CI, gems(u, h + .030, .024, .0078, .0125)); return over(c, G, gems(u, h + .030, .024, .0036, .0062))
def cael_leggings(q, c):
    x, y, z = q["x"], q["y"], q["z"]; J = q["J"]; g = lambda i: np.interp(z, [J["ank"][2], J["kne"][2], J["hip"][2]], [J["ank"][i], J["kne"][i], J["hip"][i]]); cx, cy = g(0), g(1); d = np.abs(y) - cy; v = x - cx; a = np.arctan2(v, d); u = a * .072; L = "#413e4c"; lg = S(z - .955)
    c = over(c, L, band(u, .085, .0013) * lg); c = over(c, L, band(u, -.095, .0013) * lg); m = S(-d + .012) * lg; w = np.abs(v + .002); c = over(c, OR, S(w - .0080) * m); c = over(c, G, band(w, .0098, .0015) * m); c = over(c, CC, gems(z, v + .002, .026, .0085, .0042) * m)
    kz = J["kne"][2]; w = np.abs(u - .113); e = np.maximum(w - .034 + .10 * np.abs(z - kz), np.maximum(z - kz - .060 + .9 * w, kz - z - .075 + 1.3 * w) / 1.4); m = S(e) * (v > 0); c = over(c, "#33303c", m); c = over(c, L, lattice(u, z, .017, .0012) * m); c = over(c, OR, dots(u, z, .017, .0017) * m); c = over(c, OR, band(e, 0, .0026) * (v > -.01)); c = over(c, G, band(e, .0036, .0010) * (v > -.01))
    t = z - .700 - .10 * v; r = y < 0; c = over(c, "#15141b", S(np.abs(t) - .015) * r); c = over(c, OR, band(np.abs(t), .0165, .0034) * r); return np.where(((np.abs(t) < .0145) & r)[:, None], braid(c, u, t, 0, .0066, .036, G, DK, .0020), c)
def cael_boot(q, c):
    x, z = q["x"], q["z"]; hy = q["J"]["ank" + q["r"]][1]; y = q["y"] - hy; ang = np.arctan2(y, x + .01); u = ang * .055; L = "#7f5c47"; D = "#3a2822"; m = S(.110 - z) * S(z - .385); f = S(np.abs(u) - .0135) * (x > 0); c = over(c, D, f * m); c = over(c, G, band(np.abs(u), .0145, .0016) * m * (x > 0)); t = tri(z, .036) * .0115; c = over(c, OR, S(np.abs(np.abs(u) - t) - .0012) * f * m); c = over(c, G, gems(z, np.abs(u) - .0190, .018, .0024, .0024) * m * (x > 0))
    c = over(c, L, stitch(z, np.abs(ang) - 1.9, 0, .018, .007) * m); lo = S(z - .115); q_ = x - .098 - .25 * (z - .03); c = over(c, "#442e26", S(-q_) * lo); c = over(c, G, band(q_, 0, .0022) * lo); c = over(c, L, stitch(y, q_, -.0065, .0012, .006) * lo); h = -.004 - x - .15 * z; c = over(c, "#442e26", S(-h) * lo); c = over(c, G, band(h, 0, .0018) * lo); return over(c, L, stitch(x, z, .028, .0011, .008) * lo)
def cael_gaunt(q, c):
    J = q["J"]; ay, z = q["ay"], q["z"]; sz = J["sho"][2]; wy, ey = abs(J["wri"][1]), abs(J["elb"][1]); v = -(ey + .050 - ay - .9 * clip(z - sz + .01, -.05, .05)); u = arm(q) * .044; e1 = wy - .012 - ay; D = "#626874"; c = over(c, D, band(v, .0165, .0016)); c = over(c, G, gems(u, v - .0108, .019, .0050, .0032)); c = over(c, D, band(e1, .0165, .0016)); c = over(c, G, gems(u, e1 - .0108, .019, .0050, .0032)); m = S(.0165 - v) * S(.0165 - e1); c = over(c, D, band(np.abs(u), .026, .0014) * m); c = over(c, OR, band(np.abs(u), .031, .0026) * m); return over(c, D, band(np.abs(u), .036, .0014) * m)
def cael_handplate(q, c): J = q["J"]; ay = q["ay"] - abs(J["wri"][1]); x = q["x"] - .028; e = np.maximum(ay - .085 + .6 * np.abs(x), .004 - ay); c = over(c, "#626874", band(e, -.0085, .0014)); return over(c, G, band(e, -.0050, .0020))
def cael_glove(q, c):
    J, r, s = q["J"], q["r"], q["s"]; w = abs(J["wri" + r][1]); ay = q["ay"]; xx = q["x"] - J["wri" + r][0]; top = q["z"] > J["wri" + r][2] - .002
    if s > 0: return over(c, "#454250", band(wrap(xx + .0095, .019), 0, .0012) * S(w + .070 - ay) * top)
    c = over(c, "#3a2822", band(ay, w + .066, .0032) * top); c = over(c, "#8a6a55", stitch(xx, ay, w + .0615, .0010, .005) * top); c = over(c, "#3a2822", band(wrap(xx + .0095, .019), 0, .0012) * S(w + .068 - ay) * top); c = over(c, G, gem(xx + .002, ay - w - .036, .0125, .0175) * top); return over(c, OR, gem(xx + .002, ay - w - .036, .0082, .0120) * top)
def strapline(u, v, c, h, p, col="#8a6a55"): c = over(c, col, stitch(u, np.abs(v), h, .0011, .007)); c = over(c, G, gems(u, v, p, .0052, .0052)); return over(c, "#3a2822", gems(u, v, p, .0022, .0022))
def cael_belt(q, c): return strapline(np.arctan2(q["y"], q["x"]) * .15 + .018, q["z"] - 1.030 - .08 * q["y"], c, .0125, .036)
def cael_belt2(q, c): return over(c, G, gems(np.arctan2(q["y"], q["x"]) * .15, q["z"] - 1.000 + .40 * q["y"], .020, .0034, .0034))
def cael_strap(q, c): v = (q["z"] - 1.24) * .62 + q["y"] * .785; u = (q["z"] - 1.24) * .785 - q["y"] * .62; c = over(c, "#8a6a55", stitch(u, np.abs(v), .0095, .0011, .007)); return over(c, G, gems(u, v, .034, .0062, .0046))
def cael_collar(q, c): a = np.arctan2(q["y"], q["x"] + .016); u = a * .105; v = q["z"] - 1.432 + .045 * np.maximum(0, np.cos(a)); h = .072 + .022 * np.sin(a) + .018 * np.maximum(0, np.cos(a)); w = v - h * .52; c = over(c, G, gems(u, w, .030, .0075, .0135)); c = over(c, OR, gems(u, w, .030, .0045, .0085)); c = over(c, G, gems(u + .015, w, .030, .0026, .0026)); return over(c, G, band(v, h * .84, .0016))
def cael_wrap(q, c): a = np.arctan2(q["y"], q["x"] + .016); u = a * .085 + .45 * (q["z"] - 1.45); c = over(c, "#a34f20", band(wrap(u, .034), 0, .0036)); return over(c, G, band(np.abs(wrap(u, .034)), .0034, .0010))
def cael_epaul(q, c): x, ay = q["x"], q["ay"]; e = ay - .176; c = over(c, G, band(np.abs(x - .004), .0225, .0016)); return over(c, G, gems(ay, x - .004, .024, .0095, .0065))
def cael_book(q, c): return c
# ------------------------------------------------------------------ faces
def iris_picture(a, col):
    """Dark rim, two rings, fine rays, a bright lower half, a lid shadow and a small second glint. Two eyes side by side."""
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; al = a[..., 3].copy(); out = np.ones((h, w, 3)) * hexc(col[0]); aa = .02
    for cx in (.25, .75):
        dx, dy = ((xx + .5) / w - cx) / .098, ((yy + .5) / h - .515) / .235; r = np.hypot(dx, dy); t = np.arctan2(dy, dx); g = clip((dy + .75) / 1.5, 0, 1)[..., None]; e = np.ones((h, w, 3)) * hexc(col[0]); q = lambda d: S(d, aa)
        body = hexc(col[2]) * (1 - g) + hexc(col[1]) * g; body = over(body, col[3], q(np.maximum(np.hypot(dx / .80, (dy - .30) / .62) - 1, r - .84)) * .85)
        ray = (.5 + .5 * np.cos(t * 26)) ** 3 * clip((r - .40) / .1, 0, 1) * clip((.84 - r) / .05, 0, 1); body = over(body, mix(col[3], "#ffffff", .35), ray * clip(dy * 1.6 + .55, 0, 1) * .55); body = over(body, col[2], ray * clip(-dy * 1.6 + .3, 0, 1) * .5 * 0 + band(r / 1., .60, .030) * 0); body = over(body, col[2], S(np.abs(r - .58) - .022, aa) * .75)
        e = over(e, body, q(r - .87)); e = over(e, col[4], q(np.hypot(dx / .37, (dy + .02) / .40) - 1)); e = over(e, col[2], q(np.maximum(np.hypot(dx / .30, (dy + .02) / .33) - 1, .10 - dy)) * .8); e = over(e, mix(col[0], "#000000", .15), q(np.maximum(dy + .50 + .12 * dx * dx, r - 1.1)) * .75); e = over(e, "#ffffff", q(np.hypot((dx - .36) / .13, (dy - .46) / .12) - 1) * .95); e = over(e, mix(col[3], "#ffffff", .6), q(np.hypot((dx + .30) / .07, (dy - .58) / .06) - 1) * .9)
        out = np.where((np.abs((xx + .5) / w - cx) < .25)[..., None], e, out)
    return np.dstack([out, al])
def face_layers(c, P, who, eye, mouth, nose):
    """Eyelid crease, lower lid, a little warmth in cheeks and nose, tinted lips. c: picture, P: position of each texel."""
    x, y, z = np.moveaxis(P, -1, 0); a = np.abs(y); f = x > .02; ec, hw, zt, zb = eye; m = who == "mira"; line = "#a8655c" if m else "#94584a"; warm = "#e0857a" if m else "#d28066"; aa = .0005; t = (a - ec) / hw
    soft = np.exp(-(((a - ec - .012) / .017) ** 2 + ((z - zb + .0155) / .0085) ** 2)); c = over(c, warm, soft * (.32 if m else .11) * f); c = over(c, warm, np.exp(-((a / .009) ** 2 + ((z - nose - .001) / .008) ** 2)) * (.20 if m else .16) * f)
    k = zt + (.0030 if m else .0026) - .0052 * (t - .10) ** 2 - .0010 * t; wd = .0005 * clip(1.15 - np.abs(t - .05) * .95, 0, 1); c = over(c, line, S(np.abs(z - k) - wd, aa) * (np.abs(t - .05) < 1.1) * f)
    k = zb - .0016 + .0045 * (t - .15) ** 2; wd = .00035 * clip(1 - np.abs(t - .25) * 1.2, 0, 1); c = over(c, line, S(np.abs(z - k) - wd, aa) * (.75 if m else .40) * (np.abs(t - .25) < .8) * f)
    mz, mw = mouth; u = a / mw; up = .0040 * (1 - u ** 2) - .0011 * np.exp(-(a / .0022) ** 2); lo = .0066 * (1 - u ** 2.4); lip = "#d07f78" if m else "#c08a74"; q = f & (u < 1); c = over(c, lip, S(np.maximum(z - mz - up, mz - z), aa) * q * (.62 if m else .38)); c = over(c, lip, S(np.maximum(mz - z - lo, z - mz), aa) * q * (.48 if m else .24)); c = over(c, "#fbe6da", S((np.hypot((y + .0010) / (mw * .30), (z - mz + .0034) / .0010) - 1) * .001, aa) * f * (.75 if m else .30))
    c = over(c, "#a86a60", S((np.hypot(y / (mw * .34), (z - mz + .0092) / .0007) - 1) * .0007, aa) * f * .45); return over(c, "#fff3ea", S((np.hypot((y - .0008) / .0016, (z - nose - .0030) / .0026) - 1) * .0016, aa) * f * .70)
def brow_strands(c, base):
    h, w = c.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; s = np.sign(xx - w / 2); m = band(wrap((xx * .8 + s * yy * 1.6) / w, .020), 0, .0045) ; return over(c, mix(base, "#ffffff", .16), clip(m, 0, 1))
