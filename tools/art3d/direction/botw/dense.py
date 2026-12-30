"""The fuller open land: a handful of meshes placed thousands of times (so the engine can instance them)."""
import json
exec(open(f"{T}/wild.py").read())
RND = random.Random(12)
PROTO, PLACE = {}, {}


def proto(name, build):
    """run build() at the origin and keep what it made as one reusable mesh"""
    before = set(sc.collection.objects); build(); new = [o for o in sc.collection.objects if o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for o in new: o.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    shadow = new[-1].visible_shadow
    if len(new) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    PROTO[name] = (o.data, shadow); PLACE[name] = []
    bpy.data.objects.remove(o)


def put(name, x, y, z, yaw=0.0, scale=1.0, sz=1.0):
    data, shadow = PROTO[name]
    o = bpy.data.objects.new(name, data); sc.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler.z = yaw; o.scale = (scale, scale, scale * sz); o.visible_shadow = shadow
    PLACE[name].append([round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1), round(-math.degrees(yaw), 1), round(scale, 3), round(scale * sz, 3)])


def flat_mesh(name, V, F, C, mid, normals=None, shadow=True):
    o = vcol(name, V, F, C, mid, normals); o.visible_shadow = shadow; return o


# ---- protos
def tuft(blades, spread, h, base, tip, wid):
    V, F, C, Nn = [], [], [], []
    for _ in range(blades):
        r = spread * math.sqrt(RND.random()); a = RND.random() * math.tau; bx, by = r * math.cos(a), r * math.sin(a)
        hh = h * RND.uniform(.55, 1.3); d = RND.random() * math.tau; lx, ly = math.cos(d), math.sin(d); w = wid * RND.uniform(.7, 1.3); bend = hh * RND.uniform(.2, .6)
        n = len(V); mid = (hexc(base) + hexc(tip)) / 2
        V += [(bx - ly * w, by + lx * w, -.02), (bx + ly * w, by - lx * w, -.02), (bx + lx * bend * .35 + ly * w * .65, by + ly * bend * .35 - lx * w * .65, hh * .6),
              (bx + lx * bend * .35 - ly * w * .65, by + ly * bend * .35 + lx * w * .65, hh * .6), (bx + lx * bend, by + ly * bend, hh)]
        F += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4)]
        C += [hexc(base), hexc(base), mid, mid, hexc(tip) * RND.uniform(.9, 1.1)]; Nn += [(0, 0, 1)] * 5
    flat_mesh("t", V, F, C, 10, Nn, False)


def flower_patch(col):
    def f():
        tuft(30, .45, .14, "5c8733", "a9c654", .007)
        V, F, C = [], [], []
        for _ in range(38):
            x, y, z, s = RND.gauss(0, .2), RND.gauss(0, .2), RND.uniform(.1, .24), RND.uniform(.018, .03); n = len(V)
            V += [(x + s * math.cos(i / 6 * math.tau), y + s * math.sin(i / 6 * math.tau), z + (.006 if i % 2 else 0)) for i in range(6)] + [(x, y, z + .014)]
            C += [hexc(col)] * 6 + [hexc("ffc21f")]; F += [(n + i, n + (i + 1) % 6, n + 6) for i in range(6)]
        flat_mesh("fl", V, F, C, 10, [(0, 0, 1)] * len(V), False)
    return f


def pine_tree(lo, hi):
    def f():
        tube_path([(0, 0, 0), (0, 0, 2.2), (0, 0, 5.2)], [.2, .13, .02], "6f5238", 8)
        V, F, C, Nn = [], [], [], []
        for k in range(1500):
            t = RND.random() ** .85; z = .9 + t * 4.3; rad = (1 - t) * 1.55 + .1
            rad *= .72 + .28 * ((t * 7) % 1 < .55); a = RND.random() * math.tau; rr = rad * RND.uniform(.55, 1)
            p = Vector((rr * math.cos(a), rr * math.sin(a), z)); out = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-out.y, out.x, 0)) * .09; tip = out * .24 + Vector((0, 0, -.11)); n = len(V)
            V += [tuple(p - side), tuple(p + tip), tuple(p + side), tuple(p + Vector((0, 0, .1)))]
            F.append((n, n + 1, n + 2, n + 3)); c_ = mix3(lo, hi, smooth01(t * .5 + RND.random() * .6))
            C += [c_] * 4; Nn += [tuple((out + Vector((0, 0, .8))).normalized())] * 4
        flat_mesh("pn", V, F, C, 11, Nn)
    return f


def broad_tree(leaf, h):
    def f():
        random.seed(int(h * 100) + len(PROTO)); top = (random.uniform(-.2, .2), random.uniform(-.2, .2), h * .52)
        tube_path([(0, 0, -.1), (top[0] * .4, 0, h * .26), top], [h * .065, h * .042, h * .03], "7a5a3c", 10)
        cs = []
        for dx, dy, dz, r in ((0, 0, .32, .23), (.22, .08, .17, .17), (-.21, -.12, .14, .18), (.03, -.21, .23, .15), (-.09, .21, .26, .16), (.14, .16, .33, .13), (-.15, .02, .36, .13)):
            c_ = (top[0] + dx * h, top[1] + dy * h, top[2] + dz * h * .75, r * h); cs.append(c_)
            tube_path([top, (top[0] + dx * h * .8, top[1] + dy * h * .8, top[2] + dz * h * .65)], [h * .018, h * .007], "7a5a3c", 6)
        leaves(cs, *leaf, 2300 / sum(c[3] ** 2 for c in cs), h * .019)
    return f


def rock_p(col, seed, sq):
    def f():
        random.seed(seed); boulder((0, 0, 0), 1.0, col, True, sq)
    return f


def crag(seed):
    """a tall layered rock with a grassy head"""
    def f():
        random.seed(seed); seg, rings = 96, 64; V, F, C = [], [], []
        for k in range(rings + 1):
            t = k / rings
            for i in range(seg):
                a = i / seg * math.tau
                r = (1 - .38 * t) * (1 + .3 * mnoise.noise((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, t * 2.5))) * (1 + .045 * math.sin(t * 34 + 3 * mnoise.noise((a, t * 3, seed)))) * (1 + .1 * mnoise.noise((math.cos(a) * 6, math.sin(a) * 6, t * 7 + seed)))
                if k == rings: r *= .75
                V.append((r * math.cos(a), r * math.sin(a), t * 2.6 + .08 * mnoise.noise((a * 3, t * 9, seed))))
                band = mnoise.noise((0, 0, t * 9 + seed))
                C.append(hexc("7c9a40") if k >= rings - 1 else mix3("9b8f7a", "c4b291", smooth01(band + .5)))
        for k in range(rings):
            for i in range(seg):
                a, b = k * seg + i, k * seg + (i + 1) % seg; F.append((a, b, b + seg, a + seg))
        n = len(V); V.append((0, 0, 2.75)); C.append(hexc("8fad45"))
        F += [(rings * seg + i, rings * seg + (i + 1) % seg, n) for i in range(seg)]
        o = vcol("crag", V, F, C, 9)
        for p in o.data.polygons: p.use_smooth = True
    return f


def bird():
    V = [(0, 0, 0), (-.1, .55, .16), (-.22, .18, .02), (-.1, -.55, .16), (-.22, -.18, .02), (.18, 0, 0), (-.34, 0, 0)]
    flat_mesh("bd", V, [(5, 1, 2), (5, 4, 3), (5, 2, 6), (5, 6, 4)], [hexc("f2f2ee")] * 7, 9, None, False)


def mountains(dist, height, col, snow, seed, a0=95, a1=265):
    V, F, C = [], [], []; N, M = 420, 16
    for i in range(N + 1):
        a = math.radians(a0 + (a1 - a0) * i / N)
        crest = height * (.34 + 1.05 * abs(mnoise.noise((i * .02, seed, 0))) + .22 * mnoise.noise((i * .085, seed, 3)) + .07 * mnoise.noise((i * .33, seed, 6)))
        for k in range(M + 1):
            t = k / M; d = dist * (1.12 - .12 * math.sin(t * math.pi / 2)) + 9 * mnoise.noise((i * .06, t * 5, seed))
            z = -30 + (crest + 30) * t ** 1.25
            V.append((d * math.cos(a), d * math.sin(a), z))
            gully = mnoise.noise((i * .11, t * 3, seed + 2))
            c_ = hexc(col) * (1 + .18 * gully)
            if snow and z > height * .68 + 4 * mnoise.noise((i * .12, t * 8, 1)): c_ = hexc("eef4fb")
            elif t < .55 + .12 * mnoise.noise((i * .07, t * 4, seed)): c_ = hexc(col) * .8 + hexc("3f6a45") * .25
            C.append(c_)
    for i in range(N):
        for k in range(M):
            a = i * (M + 1) + k; F.append((a, a + M + 1, a + M + 2, a + 1))
    vcol("mount", V, F, C, 9)


def w_dense():
    def cl(x): return -2.6 + .7 * mnoise.noise((x * .5, 0, 0))
    edge = lambda x, y: 0 if x > cl(y) else min(14.0, (cl(y) - x) * 5.5)
    valley = lambda x, y: edge(x, y) * (1 if x > -60 else max(.4, 1 + (x + 60) / 90))
    Z = lambda x, y: H(x, y) - valley(x, y)
    river = lambda x: 8 * math.sin(x * .06)
    road = lambda x: -17 + 6 * math.sin(x * .045 + 1)
    a = hero("mira", at=(-1.55, -.55, H(-1.55, -.55)), yaw=188, clip="Idle", frame=1, weapon=(.05, -.08, 1))
    hero("cael", at=(-1.3, .75, H(-1.3, .75)), yaw=172, clip="Idle", frame=40)

    # ground: mottled greens, a dirt road through the valley, sandy river banks, rock on the cliff face
    rings = [0] + list(np.cumsum([.3 * 1.04 ** i for i in range(150)])); seg = 420; V, C, F = [], [], []
    for r in rings:
        for j in range(seg):
            ang = j / seg * math.tau; x, y = r * math.cos(ang), r * math.sin(ang); d = valley(x, y)
            t = mnoise.noise((x * .11, y * .11, 7)) + .45 * mnoise.noise((x * .47, y * .47, 2))
            g = mix3("5f8c34", "a9b84c", smooth01(t + .5))
            if mnoise.noise((x * .06, y * .06, 11)) > .28: g = g * .6 + hexc("c9b65a") * .4
            if d > 6 and abs(y - river(x)) < 4.6: g = hexc("d8c796")
            if d > 6 and abs(y - road(x)) < 1.3 + .4 * mnoise.noise((x, y, 4)): g = hexc("c6a671")
            if d > .7 and x > -7: g = mix3("7f776a", "b3a68d", smooth01(mnoise.noise((y * .8, d * 1.7, 0)) * 1.5 + .5))
            V.append((x, y, H(x, y) - d)); C.append(g)
    for i in range(len(rings) - 1):
        for j in range(seg):
            p, q = i * seg + j, i * seg + (j + 1) % seg; F.append((p, p + seg, q + seg, q))
    vcol("land", V, F, C, 10)

    for i, (base, tip) in enumerate((("5c8733", "bcd25e"), ("547d30", "a4c24c"), ("6d8c34", "dfd468"))):
        proto(f"grass{i}", lambda: tuft(170, .42, .22, base, tip, .008))
        proto(f"tuft{i}", lambda: tuft(34, .7, .5, base, tip, .05))
    for i, col in enumerate(("fff6e0", "ffd23a", "86a8ff", "f58fbc", "e8564a")):
        proto(f"flower{i}", flower_patch(col))
    for i, (leaf, h) in enumerate(((("356a2a", "a6c648"), 5.2), (("4a7c2c", "c3cc4e"), 4.4), (("2e5e33", "7cab46"), 6.2), (("a8622a", "e9b23e"), 4.6), (("b46a86", "f6bccb"), 4.0))):
        proto(f"tree{i}", broad_tree(leaf, h))
    proto("pine0", pine_tree("24492f", "6f9a4a")); proto("pine1", pine_tree("2b5644", "7faa62"))
    proto("bush0", lambda: leaves([(0, 0, .28, .42), (.34, .16, .2, .3), (-.3, -.12, .18, .32)], "356a2a", "a6c648", 900, .055, "bs"))
    proto("bush1", lambda: leaves([(0, 0, .24, .36), (-.28, .2, .18, .26)], "4a7c2c", "cfc04a", 900, .05, "bs"))
    for i, (col, sq) in enumerate((("9a988c", .7), ("a89d86", .52), ("8b8d93", .95))): proto(f"rock{i}", rock_p(col, 20 + i, sq))
    for i in range(3): proto(f"crag{i}", crag(i * 3 + 1))
    proto("bird", bird)
    bx0 = -27; by0 = river(bx0)

    # cliff top
    n = 0
    for _ in range(2600):
        x, y = RND.uniform(-3.4, 7), RND.uniform(-9, 9)
        if valley(x, y) > .1 or (abs(y - .1) < .0): continue
        put(f"grass{int(RND.random() * 3)}", x, y, H(x, y), RND.random() * 6.3, RND.uniform(.7, 1.25)); n += 1
    for _ in range(150):
        x, y = RND.uniform(-3, 4), RND.uniform(-7, 7)
        if valley(x, y) > .1 or (-2 < x < 1 and abs(y) < 1.1 and RND.random() < .7): continue
        put(f"flower{int(mnoise.noise((x * .5, y * .5, 3)) * 4 + 2.5) % 5}", x, y, H(x, y), RND.random() * 6.3, RND.uniform(.7, 1.1))
    for x, y, s, k in ((-2.9, -3.4, .9, 0), (-2.7, 3.2, .55, 2), (-3.3, 4.1, 1.1, 1), (-3.6, -4.8, 1.3, 0), (-2.4, -5.6, .5, 2), (-2.2, 2.5, .28, 1), (-2.5, -2.2, .22, 2), (-4.2, 5.8, 1.7, 2)):
        put(f"rock{k}", x, y, H(x, y) - .12, x * 3, s)
    for x, y, s in ((-1.2, -3.0, 1.0), (-1.9, 2.7, .8), (-.4, -4.2, 1.2), (.2, 4.3, 1.3), (-2.4, -3.9, .9), (-2.3, 4.9, 1.1), (1.4, -4.6, 1.1), (2.0, 4.8, 1.0)):
        put(f"bush{int(RND.random() * 2)}", x, y, H(x, y) - .06, RND.random() * 6, s)
    put("tree0", -1.4, 5.6, H(-1.4, 5.6), 1.0, .95); put("tree4", -1.0, -6.4, H(-1.0, -6.4), 2.0, 1.0)

    # valley: woods in groups, meadow tufts, bushes, rocks
    village = (-46, -21)
    def clear(x, y, m=1.0):
        return math.hypot(x + 25, y - river(-25)) > 9 * m and abs(y - river(x)) > 5 * m and abs(y - road(x)) > 2.4 * m and math.hypot(x - village[0], y - village[1]) > 11 * m
    for _ in range(9000):
        x, y = -RND.uniform(8, 150), RND.uniform(-95, 95)
        if not clear(x, y): continue
        w = mnoise.noise((x * .05, y * .05, 21)) + .35 * mnoise.noise((x * .17, y * .17, 8))
        if w > .13:
            pine = mnoise.noise((x * .028, y * .028, 40)) > .08
            kind = f"pine{int(RND.random() * 2)}" if pine else f"tree{(3 if RND.random() < .06 else int(RND.random() * 3))}"
            if RND.random() < .012: kind = "tree4"
            put(kind, x, y, Z(x, y) - .1, RND.random() * 6.3, RND.uniform(.55, 1.15))
        elif RND.random() < .12:
            put(f"bush{int(RND.random() * 2)}", x, y, Z(x, y), RND.random() * 6.3, RND.uniform(.8, 2.2))
    for _ in range(7000):
        x, y = -RND.uniform(5, 75), RND.uniform(-55, 55)
        if abs(y - river(x)) < 4.8 or abs(y - road(x)) < 1.7: continue
        put(f"tuft{int(RND.random() * 3)}", x, y, Z(x, y), RND.random() * 6.3, RND.uniform(.8, 1.6))
    for _ in range(520):
        x, y = -RND.uniform(6, 60), RND.uniform(-45, 45)
        if clear(x, y, .9) and mnoise.noise((x * .14, y * .14, 33)) > .12:
            put(f"flower{int(mnoise.noise((x * .06, y * .06, 50)) * 5 + 2.5) % 5}", x, y, Z(x, y), RND.random() * 6.3, RND.uniform(2.0, 3.4))
    for _ in range(420):
        x, y = -RND.uniform(6, 130), RND.uniform(-80, 80)
        s = RND.uniform(.25, 1.0) ** 2 * 2.2 + .2
        if abs(y - road(x)) > 2.5: put(f"rock{int(RND.random() * 3)}", x, y, Z(x, y) - s * .2, RND.random() * 6.3, s)
    for i in range(70):    # stones along the water
        x = -12 - RND.uniform(0, 120); y = river(x) + RND.choice((-1, 1)) * RND.uniform(2.6, 3.8)
        put(f"rock{int(RND.random() * 3)}", x, y, Z(x, y), RND.random() * 6, RND.uniform(.2, .7))
    for x, y, s, sz in ((-100, 42, 6, 1.35), (-112, 56, 4, 1.1), (-70, 52, 3, .9), (-118, -55, 8, 1.6), (-138, -36, 5, 1.2), (-150, 75, 9, 1.4), (-52, 46, 2.6, .9), (-120, 24, 3, 1.5)):
        put(f"crag{int(RND.random() * 3)}", x, y, Z(x, y) - 1.5, RND.random() * 6, s, sz)
        for _ in range(7):
            px, py = x + RND.uniform(-s, s) * .55, y + RND.uniform(-s, s) * .55
            put(f"pine{int(RND.random() * 2)}", px, py, Z(x, y) - 1.5 + 2.6 * s * sz - .2, RND.random() * 6, RND.uniform(.35, .6))

    # river, with pale edges
    V, C = [], []
    for i in range(330):
        x = -10 - i * .55; y = river(x); w = 2.4 + .7 * mnoise.noise((x * .09, 0, 0))
        for s, c_ in ((-1, "d9f4f2"), (-.78, "58b4d2"), (.78, "6fc4da"), (1, "d9f4f2")):
            V.append((x, y + s * w, Z(x, y) + .5)); C.append(hexc(c_))
    vcol("river", V, [(4 * i + k, 4 * i + k + 1, 4 * i + k + 5, 4 * i + k + 4) for i in range(329) for k in range(3)], C, 9)
    # arched stone bridge where the eye follows the water
    bx = -25; by = river(bx); bz = Z(bx, by) + .4
    for i in range(-9, 10):
        u = i / 9; z = bz + 2.3 * (1 - u * u)
        box(bx - 1.2, bx + 1.2, by + i * .55 - .29, by + i * .55 + .29, z - .35, z, "bfb49c")
        for s in (-1.2, 1.0): box(bx + s, bx + s + .2, by + i * .55 - .29, by + i * .55 + .29, z, z + .55, "a99e88")
    for u in (-5.0, -1.7, 1.7, 5.0): box(bx - .9, bx + .9, by + u - .45, by + u + .45, bz - 1.5, bz + 1.0, "a99e88")
    # village
    for name, dx, dy, yaw in (("Backdrop_House_A", -3, -3, 70), ("Backdrop_House_B", 3, -6, 40), ("Backdrop_House_A", -7, 3, 110), ("Backdrop_House_B", 4, 4, 150),
                              ("Backdrop_House_A", -2, 8, 20), ("Backdrop_House_B", -10, -5, 90), ("Backdrop_House_A", 9, -1, 100), ("Stall", 1, 0, 30)):
        x, y = village[0] + dx, village[1] + dy
        prop(name, x, y, yaw, z=Z(x, y) - .1); PLACE.setdefault("town:" + name, []).append([x * 100, -y * 100, (Z(x, y) - .1) * 100, -yaw, 1, 1])
    # ruined ring of pillars on the near valley floor
    for i in range(9):
        t = i / 9 * math.tau; x, y = -30 + 6 * math.cos(t), 17 + 6 * math.sin(t); z = Z(x, y)
        hh = RND.choice((1.2, 2.2, 3.8, 4.2))
        tube_path([(x, y, z), (x, y, z + .4), (x, y, z + .4), (x, y, z + hh)], [.8, .8, .55, .5], "c9c0a8", 12)
        if hh > 3: box(x - .75, x + .75, y - .75, y + .75, z + hh, z + hh + .45, "c9c0a8")
    # the watchtower on its crag, crystals floating round it
    tx, ty = -95, -3; put("crag0", tx, ty, Z(tx, ty) - 2, .5, 7, .8); spire(tx, ty, 27)
    for i in range(7):
        t = i / 7 * math.tau; x, y, z = tx + 6 * math.cos(t), ty + 6 * math.sin(t), Z(tx, ty) + 22 + 2.5 * math.sin(t * 2)
        make("shard", [(x, y, z - 1.1), (x + .45, y, z), (x, y + .45, z), (x - .45, y, z), (x, y - .45, z), (x, y, z + 1.1)],
             [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)], aov_mat(8, col=hexc("8ff0ff")))
    for i in range(16):
        x, y = -RND.uniform(24, 55), RND.gauss(12, 7); put("bird", x, y, RND.uniform(-1, 3.5), RND.uniform(-.4, .4) + 1.4, RND.uniform(.6, 1.0))
    mountains(195, 19, "6d8fae", False, 1.3); mountains(245, 36, "839fc4", True, 4.7); mountains(320, 62, "9db4d6", True, 9.1)
    json.dump(PLACE, open(f"{T}/out/placement.json", "w"), separators=(",", ":"))
    tri = {k: sum(len(p.vertices) - 2 for p in d.polygons) for k, (d, s) in PROTO.items()}
    print("INSTANCES", sum(len(v) for v in PLACE.values()), "TRIS", sum(tri[k] * len(v) for k, v in PLACE.items() if k in tri))
    return a


SHOTS = {35: S(w_dense, (3.2, -.9, 2.3), (-6, .5, 1.15), 27, sun=(.3, .6, .7))}
