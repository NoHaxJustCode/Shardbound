"""Soft open-world scenery: grass, round trees, boulders, far ridges. Copied from tools/art3d/direction/botw/wild.py
(branch claude/project-thread-44b2p2) so the cinematics match the owner's chosen look; loaded by land.py."""


LEAP = dict(lu=(.3, .9, .35), ll=(.6, .6, .5), ru=(-.3, -.8, .5), rl=(-.2, -.6, .8), lt=(.85, .1, -.35), lc=(-.35, 0, -.9), rt=(-.55, -.1, -.8), rc=(-.95, 0, -.15))
VICTORY = dict(ru=(.1, -.55, .8), rl=(.1, -.1, 1), lu=(.1, .8, -.45), ll=(.7, -.1, .5), lt=(.05, .2, -1), rt=(-.05, -.2, -1))
WAVE = dict(lu=(.15, .85, .45), ll=(.1, 0, 1), ru=(.1, -.5, -.85), rl=(.5, -.2, -.5), lt=(0, .2, -1), rt=(0, -.2, -1))
CAST = dict(lu=(.85, .45, .05), ll=(1, -.05, .2), ru=(-.1, -.85, -.45), rl=(.55, -.55, .15), lt=(.3, .35, -.88), lc=(.0, .1, -1), rt=(-.4, -.3, -.86), rc=(-.2, -.1, -.97))
GUARD = dict(ru=(.55, -.45, -.6), rl=(.75, .45, .25), lu=(.6, .35, -.45), ll=(.55, -.55, .3), lt=(.45, .4, -.8), lc=(-.05, .1, -1), rt=(-.45, -.35, -.82), rc=(-.25, -.1, -.96))
KNEEL = dict(lt=(.95, .12, -.12), lc=(.02, 0, -1), rt=(.05, -.1, -1), rc=(-1, 0, -.04), lu=(.45, .2, -.85), ll=(.8, -.3, -.3), ru=(.35, -.25, -.9), rl=(.85, .05, -.3))
SIT = dict(lt=(.95, .28, .05), lc=(.15, .06, -1), rt=(.95, -.28, .05), rc=(.3, -.06, -.95), lu=(.25, .3, -.92), ll=(.85, -.25, -.1), ru=(.25, -.3, -.92), rl=(.85, .25, -.1))
PLUNGE = dict(ru=(.35, -.25, .9), rl=(.55, .15, .8), lu=(.35, .3, .88), ll=(.55, -.35, .75), lt=(.75, .15, -.6), lc=(-.75, 0, -.65), rt=(-.25, -.1, -.96), rc=(-.9, 0, -.4))
DASH = dict(lt=(.8, .1, -.55), lc=(.05, 0, -1), rt=(-.65, -.1, -.72), rc=(-.95, 0, -.3), ru=(-.55, -.55, -.6), rl=(-.8, -.35, -.45), lu=(.5, .45, -.55), ll=(.95, -.1, .1))


def H(x, y):
    """gentle land: flat round the action, rolling further off"""
    far = smooth01((math.hypot(x, y) - 5) / 30)
    return far * (3.2 * mnoise.noise((x * .045, y * .045, .3)) + 1.2 * mnoise.noise((x * .13, y * .13, 2.1))) + .05 * mnoise.noise((x * .6, y * .6, 5))


def smooth01(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def vcol(name, V, F, per_vertex, mid, normals=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    me.materials.append(aov_mat(mid, attr=True))
    idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", idx)
    col = np.concatenate([lin(np.clip(np.float32(per_vertex), 0, 1)), np.ones((len(V), 1), np.float32)], 1)[idx]
    at = me.color_attributes.new("c", "FLOAT_COLOR", "CORNER"); at.data.foreach_set("color", col.astype(np.float32).ravel())
    for p in me.polygons: p.use_smooth = True
    if normals is not None: me.normals_split_custom_set_from_vertices(normals)
    return o


def land(drop=None, paths=()):
    """one big sheet of ground, fine near the middle and coarse far away"""
    rings = [0] + list(np.cumsum([.35 * 1.055 ** i for i in range(105)]))
    seg = 300; V, C, F = [], [], []
    for r in rings:
        for j in range(seg):
            a = j / seg * math.tau; x, y = r * math.cos(a), r * math.sin(a)
            z = H(x, y) - (drop(x, y) if drop else 0)
            t = mnoise.noise((x * .22, y * .22, 7)); g = mix3("6f9a3c", "a3b84a", smooth01(t + .5))
            if any(abs(y - fy(x)) < w + .25 * mnoise.noise((x, y, 1)) for fy, w in paths): g = hexc("c9ab77")
            if drop and drop(x, y) > .8 and x > -7: g = hexc("8f8676") if mnoise.noise((x * .9, y * .9, z * 2)) > 0 else hexc("a59a86")
            V.append((x, y, z)); C.append(g)
    for i in range(len(rings) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            F.append((a, a + seg, b + seg, b))
    vcol("land", V, F, C, 10)


def mix3(a, b, t):
    return hexc(a) * (1 - t) + hexc(b) * t


def grass(cx, cy, radius, n, hmin=.09, hmax=.26, keep=None, drop=None, tall=()):
    """clumps of thin curved blades, dark at the root and bright at the tip, lit like the ground under them"""
    V, F, C, Nn = [], [], [], []
    rng = random.Random(int(cx * 13 + cy * 7 + n))
    for k in range(n):
        r = radius * rng.random() ** .62; a = rng.random() * math.tau
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if keep and not keep(x, y): continue
        if drop and drop(x, y) > .05: continue
        z = H(x, y); t = smooth01(mnoise.noise((x * .22, y * .22, 7)) + .5)
        base = mix3("5c8733", "8fa83f", t); tip = mix3("a9c654", "e0d86a", t) * rng.uniform(.92, 1.08)
        big = hmin + (hmax - hmin) * max(0, mnoise.noise((x * .5, y * .5, 9)) + .55)
        for _ in range(4):
            bx, by = x + rng.uniform(-.06, .06), y + rng.uniform(-.06, .06)
            h = big * rng.uniform(.6, 1.25); d = rng.random() * math.tau; lx, ly = math.cos(d), math.sin(d)
            w = .007 + .008 * rng.random() + r * .0006; bend = h * rng.uniform(.2, .55)
            n0 = len(V)
            V += [(bx - ly * w, by + lx * w, z), (bx + ly * w, by - lx * w, z),
                  (bx + lx * bend * .35 + ly * w * .6, by + ly * bend * .35 - lx * w * .6, z + h * .6),
                  (bx + lx * bend * .35 - ly * w * .6, by + ly * bend * .35 + lx * w * .6, z + h * .6),
                  (bx + lx * bend, by + ly * bend, z + h)]
            F += [(n0, n0 + 1, n0 + 2, n0 + 3), (n0 + 3, n0 + 2, n0 + 4)]
            mid = (base + tip) / 2
            C += [base, base, mid, mid, tip]; Nn += [(0, 0, 1)] * 5
    if not V: return None
    o = vcol("grass", V, F, C, 10, Nn); o.visible_shadow = False
    return o


def flowers(cx, cy, radius, n, drop=None):
    V, F, C = [], [], []
    for k in range(n):
        if k % 9 == 0:
            r = radius * random.random() ** .7; a = random.random() * math.tau
            gx, gy = cx + r * math.cos(a), cy + r * math.sin(a); col = hexc(random.choice(("fff4d8", "ffd44a", "8fb8ff", "f49ac0")))
        x, y = gx + random.gauss(0, .22), gy + random.gauss(0, .22)
        if drop and drop(x, y) > .05: continue
        z = H(x, y) + random.uniform(.1, .2); s = .022; n0 = len(V)
        V += [(x + s * math.cos(i / 5 * math.tau), y + s * math.sin(i / 5 * math.tau), z) for i in range(5)] + [(x, y, z + .012)]
        C += [col] * 5 + [hexc("ffcc33")]
        F += [(n0 + i, n0 + (i + 1) % 5, n0 + 5) for i in range(5)]
    if not V: return None
    o = vcol("flowers", V, F, C, 10, [(0, 0, 1)] * len(V)); o.visible_shadow = False


def leaves(centres, col_low, col_high, n, size, name="leaf"):
    """soft round foliage: many small leaves, all shaded as if part of one ball"""
    V, F, C, Nn = [], [], [], []
    for cx, cy, cz, rad in centres:
        for _ in range(int(n * rad * rad)):
            d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
            p = Vector((cx, cy, cz)) + Vector((d.x, d.y, d.z * .75)) * rad * random.uniform(.82, 1.08)
            u = d.orthogonal().normalized(); v = d.cross(u); s = size * random.uniform(.7, 1.3); n0 = len(V)
            V += [tuple(p + u * s), tuple(p + v * s * .55), tuple(p - u * s), tuple(p - v * s * .55)]
            F.append((n0, n0 + 1, n0 + 2, n0 + 3))
            c_ = mix3(col_low, col_high, smooth01(d.z * .6 + .5 + random.uniform(-.15, .15)))
            C += [c_] * 4; Nn += [tuple(d)] * 4
    o = vcol(name, V, F, C, 11, Nn); o.visible_shadow = True
    return o


def tube_path(points, radii, col, sides=9):
    V, F = [], []
    for (p, r) in zip(points, radii):
        for i in range(sides):
            a = i / sides * math.tau
            V.append((p[0] + r * math.cos(a), p[1] + r * math.sin(a), p[2]))
    for k in range(len(points) - 1):
        for i in range(sides):
            a, b = k * sides + i, k * sides + (i + 1) % sides
            F.append((a, b, b + sides, a + sides))
    vcol("wood", V, F, [hexc(col) * random.uniform(.9, 1.1) for _ in V], 9)


def tree(x, y, h=5, leaf=("3f6f2c", "a8c24a"), dense=260):
    z = H(x, y) - .1; lean = random.uniform(-.25, .25)
    top = (x + lean, y + lean, z + h * .55)
    tube_path([(x, y, z), (x + lean * .3, y, z + h * .25), top], [h * .07, h * .045, h * .03], "7a5a3c")
    cs = []
    for dx, dy, dz, r in ((0, 0, .3, .26), (.22, .08, .14, .19), (-.2, -.12, .12, .2), (.02, -.2, .2, .16), (-.08, .2, .24, .17)):
        cs.append((top[0] + dx * h, top[1] + dy * h, top[2] + dz * h * .7, r * h))
        tube_path([top, (top[0] + dx * h * .8, top[1] + dy * h * .8, top[2] + dz * h * .6)], [h * .02, h * .008], "7a5a3c", 6)
    leaves(cs, *leaf, dense / (h * h) * 9, h * .028)


def boulder(at, r, col="9a988c", moss=True, squash=.7):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    seed = random.random() * 50
    for v in bm.verts:
        k = 1 + .34 * mnoise.noise(tuple(v.co / r * 1.3 + Vector((seed, 0, 0)))) + .1 * mnoise.noise(tuple(v.co / r * 4))
        v.co *= k; v.co.z *= squash
    V = [tuple(Vector(at) + v.co) for v in bm.verts]; F = [[v.index for v in f.verts] for f in bm.faces]
    bm.normal_update(); C = []
    for v in bm.verts:
        c_ = hexc(col) * (1 + .12 * mnoise.noise(tuple(v.co * 3)))
        if moss and v.normal.z > .55 + .25 * mnoise.noise(tuple(v.co * 2)): c_ = hexc("7f9a43")
        C.append(c_)
    bm.free(); vcol("boulder", V, F, C, 9)


def ridge(dist, height, col, seed, a0=100, a1=260, sharp=1.0):
    """a far mountain range: a wall with a ragged crest, hazed by distance in the finishing pass"""
    V, F, C = [], [], []
    N = 220
    for i in range(N + 1):
        a = math.radians(a0 + (a1 - a0) * i / N)
        h = height * (.45 + .9 * abs(mnoise.noise((i * .045, seed, 0))) * sharp + .16 * mnoise.noise((i * .2, seed, 3)))
        x, y = dist * math.cos(a), dist * math.sin(a)
        V += [(x * 1.06, y * 1.06, -30), (x, y, h * .55), (x * 1.03, y * 1.03, h)]
        C += [hexc(col) * .9, hexc(col), mix3(col, "ffffff", .22 if h > height * .8 else 0)]
    for i in range(N):
        a = i * 3
        F += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    vcol("ridge", V, F, C, 9)


def spire(x, y, h):
    """the landmark: a lone stone watchtower with a glowing cap"""
    z = H(x, y) - 1
    tube_path([(x, y, z), (x, y, z + h * .5), (x, y, z + h * .82), (x, y, z + h * .84), (x, y, z + h * .9)],
              [h * .09, h * .055, h * .045, h * .09, h * .02], "b9ad92", 14)
    make("cap", [(x + .1 * h * math.cos(i), y + .1 * h * math.sin(i), z + h * .9) for i in (0, 1.57, 3.14, 4.71)] + [(x, y, z + h * 1.04)],
         [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], aov_mat(8, col=hexc("7fe8ff")))


def arch_ruin(x, y, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    for side in (-1, 1):
        for k in range(7 if side < 0 else 4):
            boulder((x - sa * side * 2.2 + random.uniform(-.08, .08), y + ca * side * 2.2, H(x, y) + .35 + k * .62), .48, "b3ab98", k > 4 or (side > 0 and k > 2), .8)
    for k in range(3):
        boulder((x - sa * (-2.2 + k * .75), y + ca * (-2.2 + k * .75), H(x, y) + 4.55 + k * .16), .45, "b3ab98", True, .75)


# ---------------- the four pictures
def w_close():
    a = hero("mira", at=(0, 0, H(0, 0)), yaw=-22, pose=None, clip="Idle", frame=10, head=-3, face={"ALL_Fun": .7})
    land(); grass(0, 0, 9, 9000); grass(-12, 0, 16, 7000, .2, .45); flowers(-1, 0, 7, 700)
    tree(-11, -5.5, 6); tree(-16, 4.5, 7); tree(-27, -2, 8)
    boulder((-4.5, 2.4, .2), .8); ridge(150, 30, "7f9ab8", 3)
    spire(-70, 12, 26)
    return a


def w_fight():
    a = hero("cael", at=(1.6, -1.7, H(1.6, -1.7)), yaw=150, pose=GUARD, lean=14, weapon=(.55, .3, .78), face={"ALL_Serious": 1})
    hero("mira", at=(1.9, 1.9, H(1.9, 1.9)), yaw=212, pose=DASH, lean=18, weapon=(.93, -.1, .33), face={"ALL_Angry": .5})
    guardian((-2.6, .1, H(-2.6, .1)), -4, "Slam", 15)
    land(); grass(0, 0, 11, 13000, .08, .22); grass(-14, 0, 16, 6000, .2, .4)
    for _ in range(26):
        x, y = random.uniform(-3.6, -.6), random.uniform(-2.6, 2.6)
        boulder((x, y, H(x, y) + random.uniform(0, 1.1) ** 2), random.uniform(.05, .17), "a8a292", False)
    arch_ruin(-9, -5.5, .25); arch_ruin(-13, 5.5, -.2)
    for x, y, h in ((-17, -10, 6), (-22, 9, 8), (-28, -1, 7), (-8, 10, 5)): tree(x, y, h)
    ridge(150, 28, "8a8fb4", 8)
    return a


def w_town():
    a = hero("mira", at=(.4, -.55, H(.4, -.55)), yaw=168, clip="Walk", frame=8, weapon=(.2, .15, .97))
    hero("cael", at=(-.7, .75, H(-.7, .75)), yaw=194, clip="Walk", frame=22)
    lane = (lambda x: .1 * math.sin(x * .3), 1.7)
    land(paths=(lane,))
    off = lambda x, y: abs(y - lane[0](x)) > 1.75
    grass(0, 0, 12, 11000, .07, .2, keep=off); flowers(-3, 0, 10, 900)
    for n, x, y, yaw in (("Backdrop_House_A", -13, -6.2, 68), ("Backdrop_House_B", -22, -1.5, 90), ("Backdrop_House_A", -14, 6.5, 112),
                         ("Backdrop_House_B", -5.5, -8.4, 12), ("Backdrop_House_A", -6.5, 8.6, 168)):
        prop(n, x, y, yaw, z=H(x, y) - .1)
    for n, x, y, yaw in (("Stall", -6, -4.3, 35), ("Barrel", -4.6, 3.8, 0), ("Crate", -4, 4.5, 20), ("Barrel", -5.4, 4.3, 0), ("Lamp", -5, -2.7, 0),
                         ("Goat", -8, 2.7, 200)):
        prop(n, x, y, yaw, z=H(x, y))
    tree(-9, 3.9, 5); tree(-31, 10, 8); tree(-34, -12, 9); tree(-4, -6.2, 4.5); tree(-42, 1, 8)
    leaves([(x, y, .25, .38) for x, y in ((-3, -3.6), (-3.6, -3.9), (-7.5, -5.4), (-2.6, 4.3), (-9, 5.6), (-10.5, -4.6))], "3f6f2c", "9cbb48", 500, .06, "bush")
    ridge(150, 34, "7f9ab8", 5); spire(-75, -9, 30)
    return a


def w_vista():
    """looking out from a cliff edge over the valley"""
    edge = lambda x, y: 0 if x > -2.6 + .7 * mnoise.noise((y * .5, 0, 0)) else min(14.0, (-2.6 + .7 * mnoise.noise((y * .5, 0, 0)) - x) * 5.5) * (1 - .0 * x)
    valley = lambda x, y: edge(x, y) * (1 if x > -60 else max(.4, 1 + (x + 60) / 90))
    a = hero("mira", at=(-1.55, -.55, H(-1.55, -.55)), yaw=188, clip="Idle", frame=1, weapon=(.05, -.08, 1))
    hero("cael", at=(-1.3, .75, H(-1.3, .75)), yaw=172, clip="Idle", frame=40)
    land(drop=valley)
    grass(0, 0, 8, 9000, .1, .3, drop=valley); flowers(-.5, 0, 4, 300, drop=valley)
    for x, y, r in ((-2.9, -3.4, .9), (-2.7, 3.2, .6), (-3.3, 4.1, 1.1), (-3.6, -4.8, 1.3)): boulder((x, y, -.1), r)
    # woods and rocks down in the valley
    rng = random.Random(9)
    for _ in range(170):
        x = -rng.uniform(16, 120); y = rng.uniform(-70, 70)
        if abs(y - 8 * math.sin(x * .06)) < 6: continue
        z = H(x, y) - valley(x, y); s = rng.uniform(1.2, 2.4)
        tube_path([(x, y, z), (x, y, z + s)], [s * .14, s * .1], "6f5238", 6)
        leaves([(x, y, z + s * 1.7, s)], "33632f", "86ab45", 90, s * .14, "far")
    V, C = [], []
    for i in range(90):     # a river winding away
        x = -12 - i * 1.7; y = 8 * math.sin(x * .06); wid = 2.2
        for s in (-1, 1):
            V.append((x, y + s * wid, H(x, y) - valley(x, y) + .55)); C.append(hexc("6fc4d8"))
    vcol("river", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(89)], C, 9)
    leaves([(-.9, -2.9, .2, .42), (-1.5, 2.8, .2, .34)], "3f6f2c", "9cbb48", 600, .05, "bush")
    tree(-.9, 5.2, 4.6)
    spire(-95, -3, 27)
    ridge(190, 17, "6f8fb0", 1); ridge(260, 36, "8fa9cc", 4, sharp=1.5)
    return a


SKY = [(0, "3d7fce"), (.45, "8fc2ea"), (.68, "dcecec"), (1, "f4ecd2")]


def S(build, cam, look, lens, sun=(.5, -.6, .62)):
    return dict(build=build, cam=cam, look=look, lens=lens, sun=sun, sunsoft=1)


SHOTS = {
    31: S(w_close, (1.75, -.12, 1.62), (0, .12, 1.45), 46, sun=(.55, -.6, .58)),
    32: S(w_fight, (8.2, -.3, 3.1), (-1.2, 0, 1.45), 40),
    33: S(w_town, (4.6, -.8, 2.35), (-2.5, .1, 1.25), 30, sun=(.35, .65, .66)),
    34: S(w_vista, (3.2, -.9, 2.3), (-6, .5, 1.15), 27, sun=(.3, .6, .7)),
}
