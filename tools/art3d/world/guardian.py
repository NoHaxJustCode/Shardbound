"""The stone guardian as a picture sheet of 16 poses (4 rest, 8 walk, 2 wind-up, 2 slam) plus its shadow sheet.

    python guardian.py <out_dir> [px_per_m] [samples] [frames...]
"""
import os, sys, math
import numpy as np, cv2, bpy, bmesh
from mathutils import Vector, Matrix
import kit as K

WIDE, TALL, DROP = 5.8, 5.2, 0.95   # metres on screen; the feet stand DROP below the middle
YAW = math.radians(-48)            # turned to face left and a little towards the camera


def boulder(name, size, mat, seed, facets=26, bumps=0.06):
    """A broken rock: flat facets from a random hull, then roughened."""
    r = np.random.default_rng(seed)
    d = r.normal(0, 1, (facets, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    d = np.sign(d) * np.abs(d) ** 0.65
    pts, faces = K.hull(d * np.asarray(size) / 2 * r.uniform(0.88, 1.08, (facets, 1)))
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    used = [v for v in bm.verts if v.link_faces]
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me); bm.free()
    return K.finish(me, name, mat, bevel=min(size) * 0.07)


def place(ob, a, b=None, spin=0.0, at=None):
    """Lays a part's long (Z) axis from a to b, in the guardian's own frame."""
    turn = Matrix.Rotation(YAW, 4, "Z")
    a = Vector(a)
    if b is None:
        m = Matrix.Translation(a) @ Matrix.Rotation(spin, 4, "Z")
    else:
        b = Vector(b); d = b - a
        m = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    ob.matrix_world = turn @ m


class Golem:
    def __init__(self):
        stone = K.stone("golem", ("#62606c", "#928e93", "#bdb4ab", "#e6dac3"), moss=1.0, scan="seaside_rock", size=0.8)
        dark = K.stone("golemdark", ("#47444f", "#65616b", "#847e85", "#a7a09a"), moss=0.7, scan="seaside_rock", size=0.9)
        amber = K.crystal("amber", "#b4530d", "#f59a1d", "#ffe69a", 0.6)
        eye = K.plain("eye", "#ffd45a", emit=6.0, noise_amt=0)
        B = lambda n, s, m, seed, f=26: boulder(n, s, m, seed, f)
        self.p = dict(
            chest=B("chest", (1.75, 1.15, 1.15), stone, 1, 34), belly=B("belly", (1.0, .8, .75), dark, 2),
            hips=B("hips", (1.15, .8, .55), stone, 3), back=B("back", (1.45, .8, .8), stone, 4, 30),
            plateL=B("plateL", (.75, .35, .6), stone, 40, 18), plateR=B("plateR", (.75, .35, .6), stone, 41, 18),
            head=B("head", (.62, .66, .55), stone, 5, 22), brow=B("brow", (.66, .3, .2), stone, 6, 16), jaw=B("jaw", (.5, .42, .22), dark, 7, 16),
        )
        for s, k in (("L", 0), ("R", 1)):
            self.p.update({
                "shoulder" + s: B("sh" + s, (.95, .9, .82), stone, 10 + k, 30),
                "knob" + s: B("kn" + s, (.55, .5, .45), stone, 12 + k, 18),
                "upper" + s: B("up" + s, (.5, .5, .72), dark, 14 + k),
                "fore" + s: B("fo" + s, (.78, .74, 1.05), stone, 16 + k, 30),
                "band" + s: B("bd" + s, (.84, .8, .26), stone, 42 + k, 18),
                "fist" + s: B("fi" + s, (.82, .8, .62), stone, 18 + k),
                "finger" + s + "0": B("fa" + s, (.24, .3, .42), stone, 20 + k, 14),
                "finger" + s + "1": B("fb" + s, (.24, .3, .44), stone, 22 + k, 14),
                "finger" + s + "2": B("fc" + s, (.22, .28, .40), stone, 24 + k, 14),
                "thigh" + s: B("th" + s, (.55, .55, .7), dark, 26 + k),
                "shin" + s: B("sn" + s, (.66, .68, .78), stone, 28 + k),
                "knee" + s: B("kc" + s, (.42, .3, .38), stone, 30 + k, 16),
                "foot" + s: B("ft" + s, (.82, 1.0, .36), stone, 32 + k),
            })
            self.p["eye" + s] = self.gem("eye" + s, eye, (.16, .08, .08))
        self.p["core"] = self.gem("core", amber, (.44, .30, .58))
        for i, (h, w) in enumerate(((.95, .30), (.72, .24), (.62, .22), (.5, .2), (.42, .18))):
            self.p[f"spike{i}"] = self.gem(f"spike{i}", amber, (w, w, h), 6)

    def gem(self, name, mat, size, k=4):
        t = np.arange(k) * 2 * math.pi / k; w, d, h = size
        ring = lambda s, z: np.c_[s * w / 2 * np.cos(t), s * d / 2 * np.sin(t), np.full(k, z)]
        v = np.r_[[[0, 0, -h / 2]], ring(.8, -h / 5), ring(1.0, h / 5), [[0, 0, h / 2]]]
        f = [[0, 1 + (j + 1) % k, 1 + j] for j in range(k)] + [[1 + j, 1 + (j + 1) % k, 1 + k + (j + 1) % k, 1 + k + j] for j in range(k)] + [[1 + k + j, 1 + k + (j + 1) % k, 2 * k + 1] for j in range(k)]
        me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
        return K.finish(me, name, mat)

    def pose(self, bob=0.0, lean=0.0, footL=(0, 0, 0), footR=(0, 0, 0), handL=(0, 0, 0), handR=(0, 0, 0)):
        """Offsets from the hunched rest stance. -Y is forward, +X is its left."""
        p = self.p; V = Vector
        lift = V((0, -lean * 0.55, bob - lean * 0.18))
        hips = V((0, .15, 1.05 + bob)); chest = V((0, -.08, 1.90)) + lift
        place(p["hips"], hips); place(p["belly"], (hips + chest) / 2 + V((0, -.02, -.02)))
        place(p["chest"], chest); place(p["back"], chest + V((0, .38, .42)), spin=.15)
        head = chest + V((0, -.74, .62))
        place(p["head"], head); place(p["brow"], head + V((0, -.27, .14))); place(p["jaw"], head + V((0, -.22, -.29)))
        for s, sx, f, h in (("L", 1, footL, handL), ("R", -1, footR, handR)):
            sh = chest + V((sx * 1.05, .02, .30)); hand = V((sx * 1.40, -.55, .42)) + V(h)
            elbow = (sh + hand) / 2 + V((sx * .28, .16, .02))
            place(p["shoulder" + s], sh, spin=sx * .4); place(p["knob" + s], sh + V((sx * .26, .1, .34)), spin=sx)
            place(p["plate" + s], chest + V((sx * .56, -.52, .14)), spin=sx * .35)
            place(p["upper" + s], sh, elbow); place(p["fore" + s], elbow, hand, spin=.5)
            d = (hand - elbow).normalized()
            place(p["band" + s], hand - d * .30, hand - d * .05); place(p["fist" + s], hand + d * .12)
            for i in range(3):
                base = hand + d * .12 + V((sx * (i - 1) * .25, -.34, -.04))
                place(p["finger" + s + str(i)], base + V((0, -.02, .02)), base + V((0, -.16, -.30)))
            hip = hips + V((sx * .42, .05, -.05)); foot = V((sx * .66, .02, .19)) + V(f)
            knee = (hip + foot) / 2 + V((sx * .10, -.30, .04))
            place(p["thigh" + s], hip, knee); place(p["shin" + s], foot + V((0, 0, .02)), knee)
            place(p["knee" + s], knee + V((0, -.24, .06))); place(p["foot" + s], foot + V((0, -.14, 0)), spin=sx * .12)
            place(p["eye" + s], head + V((sx * .15, -.345, .0)), spin=0)
        core = chest + V((0, -.80, -.14))
        place(p["core"], core)
        for i, (x, y, z, rx, ry) in enumerate(((.05, .55, 1.05, -.45, .05), (-.42, .58, .88, -.55, -.5), (.46, .55, .86, -.5, .55), (-.72, .4, .72, -.3, -.85), (.20, .80, .65, -.95, .25))):
            axis = Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ V((0, 0, 1))
            c = chest + V((x, y, z)); h = self.p[f"spike{i}"].dimensions.z
            place(p[f"spike{i}"], c - axis * .4, c + axis * .4)
        return core, head


def frames():
    out = []
    for i in range(4):
        b = .035 * math.sin(i / 4 * 2 * math.pi)
        out.append(dict(bob=b, handL=(0, 0, b * .8), handR=(0, 0, b * .8)))
    for i in range(8):
        a = i / 8 * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        out.append(dict(bob=.07 * abs(c) - .03, footL=(0, -.42 * s, max(0, c) * .28), footR=(0, .42 * s, max(0, -c) * .28),
                        handL=(0, .34 * s, .08 * abs(s)), handR=(0, -.34 * s, .08 * abs(s))))
    out.append(dict(bob=.08, lean=-.25, handL=(-.35, .0, 1.7), handR=(.35, .0, 1.7)))
    out.append(dict(bob=.15, lean=-.45, handL=(-.6, .35, 3.0), handR=(.6, .35, 3.0)))
    out.append(dict(bob=-.28, lean=.55, handL=(-.55, -.85, -.12), handR=(.55, -.85, -.12)))
    out.append(dict(bob=-.20, lean=.42, handL=(-.45, -.75, -.08), handR=(.45, -.75, -.08)))
    return out


def shadow(objs, w, h, ppm):
    """Where the sun is blocked from the ground, plus darkness right under the body."""
    mask = np.zeros((h, w), np.uint8); near = np.zeros((h, w), np.uint8)
    dg = bpy.context.evaluated_depsgraph_get()
    cy = DROP / math.sin(K.ELEV)
    def screen(p):
        u = p[:, 0] * ppm + w / 2
        v = h / 2 - (p[:, 1] - cy) * math.sin(K.ELEV) * ppm
        return np.c_[u, v]
    for ob in objs:
        me = ob.evaluated_get(dg).to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        m = np.array(ob.matrix_world); co = co @ m[:3, :3].T + m[:3, 3]
        t = co[:, 2:3] / K.SUN[2]
        flat = screen(co - K.SUN * t)
        under = screen(co * [1, 1, 0])
        low = co[:, 2].min()
        for poly in me.polygons:
            idx = list(poly.vertices)
            cv2.fillConvexPoly(mask, flat[idx].astype(np.int32), 255, cv2.LINE_AA)
            if low < .5:
                cv2.fillConvexPoly(near, under[idx].astype(np.int32), 255, cv2.LINE_AA)
        ob.evaluated_get(dg).to_mesh_clear()
    a = cv2.GaussianBlur(mask, (0, 0), ppm * .018).astype(np.float32) / 255 * .46
    c = cv2.GaussianBlur(near, (0, 0), ppm * .11).astype(np.float32) / 255 * .42
    a = 1 - (1 - a) * (1 - c)
    out = np.zeros((h, w, 4), np.uint8); out[..., :3] = (0x55, 0x2E, 0x2B); out[..., 3] = (a * 255).astype(np.uint8)
    return out


if __name__ == "__main__":
    out = sys.argv[1]; ppm = float(sys.argv[2]) if len(sys.argv) > 2 else 150; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24
    wanted = [int(a) for a in sys.argv[4:]] or range(16)
    K.reset(); g = Golem(); os.makedirs(out, exist_ok=True)
    glow = bpy.data.lights.new("core", "POINT"); glow.color, glow.energy, glow.shadow_soft_size = (1.0, .55, .12), 14, .25
    lamp = bpy.data.objects.new("core", glow); bpy.context.scene.collection.objects.link(lamp)
    poses = frames()
    for i in wanted:
        core, head = g.pose(**poses[i])
        lamp.location = Matrix.Rotation(YAW, 3, "Z") @ (core + Vector((0, -.45, 0)))
        bpy.context.view_layer.update()
        K.shoot(f"{out}/f{i}.exr", (0, DROP / math.sin(K.ELEV)), WIDE, TALL, ppm, spp, True)
        im = K.develop(f"{out}/f{i}.exr", px=ppm / 120)
        cv2.imwrite(f"{out}/f{i}.png", im)
        cv2.imwrite(f"{out}/s{i}.png", shadow(list(g.p.values()), im.shape[1], im.shape[0], ppm))
    bpy.context.scene.camera = None
