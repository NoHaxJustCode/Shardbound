"""Shared pieces for building the prototype art as 3D models and rendering its paint passes with Blender (bpy)."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ELEVATION = math.radians(50)
SIN, COS = math.sin(ELEVATION), math.cos(ELEVATION)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    layer = scene.view_layers[0]
    layer.use_pass_normal = True
    layer.use_pass_z = True
    for name, kind in (("alb", "COLOR"), ("ident", "VALUE"), ("glow", "COLOR"), ("soft", "VALUE"), ("cover", "VALUE")):
        aov = layer.aovs.add()
        aov.name, aov.type = name, kind
    scene.view_settings.view_transform = "Raw"
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .74, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .55
    return scene


def sun(angle=(-0.55, 0.5, -1.0), strength=3.2, size=.03):
    """Light direction in world space; the sun stands to the upper left like the reference mood."""
    data = bpy.data.lights.new("sun", "SUN")
    data.energy, data.angle, data.color = strength, size, (1, .95, .84)
    ob = bpy.data.objects.new("sun", data)
    ob.rotation_euler = Vector(angle).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera(cx, cy, width, height, scale, elevation=ELEVATION):
    """Orthographic view. (cx, cy) is the screen point, in game pixels with y up, at the picture's centre."""
    up, back = math.sin(elevation), math.cos(elevation)
    data = bpy.data.cameras.new("cam")
    data.type = "ORTHO"
    data.ortho_scale = max(width, height)
    data.clip_end = 20000
    ob = bpy.data.objects.new("cam", data)
    ob.rotation_euler = (math.pi / 2 - elevation, 0, 0)
    # The ground point that falls on the picture's centre, then back along the view direction.
    ground = Vector((cx, cy / up, 0))
    ob.location = ground + Vector((0, -back, up)) * 5000
    scene = bpy.context.scene
    scene.collection.objects.link(ob)
    scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = round(width * scale), round(height * scale)
    scene.render.resolution_percentage = 100


def render(path, samples=48):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.film_transparent = True
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "MULTI_LAYER_IMAGE"
    settings.file_format = "OPEN_EXR_MULTILAYER"
    settings.color_depth = "16"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# --- materials: light is measured on plain white; the painted colour travels separately -------------------------

def material(name, build, soft=0.0):
    """build(nodes, links, colour_attribute_socket) returns (albedo socket, glow socket or None)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    diffuse = n.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs[0].default_value = (.8, .8, .8, 1)
    l.new(diffuse.outputs[0], out.inputs[0])
    col = n.new("ShaderNodeAttribute")
    col.attribute_name = "col"
    ident = n.new("ShaderNodeAttribute")
    ident.attribute_name = "ident"
    albedo, glow = build(n, l, col.outputs["Color"])
    for aov, socket, slot in (("alb", albedo, 0), ("ident", ident.outputs["Fac"], 1), ("glow", glow, 0)):
        node = n.new("ShaderNodeOutputAOV")
        node.aov_name = aov
        if socket is not None:
            l.new(socket, node.inputs[slot])
        else:
            node.inputs[0].default_value = (0, 0, 0, 1)
    node = n.new("ShaderNodeOutputAOV")
    node.aov_name = "soft"
    node.inputs[1].default_value = soft
    node = n.new("ShaderNodeOutputAOV")
    node.aov_name = "cover"
    node.inputs[1].default_value = 1
    return mat


def noise(n, scale, detail=5, rough=.6, distortion=0.0):
    coords = n.new("ShaderNodeNewGeometry")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = rough
    tex.inputs["Distortion"].default_value = distortion
    n.id_data.links.new(coords.outputs["Position"], tex.inputs["Vector"])
    return tex.outputs[0]


def ramp(n, socket, stops):
    node = n.new("ShaderNodeValToRGB")
    n.id_data.links.new(socket, node.inputs[0])
    el = node.color_ramp.elements
    while len(el) < len(stops):
        el.new(.5)
    for e, (pos, c) in zip(el, stops):
        e.position, e.color = pos, (*c, 1)
    return node.outputs[0]


def mix(n, fac, a, b, mode="MIX"):
    node = n.new("ShaderNodeMix")
    node.data_type, node.blend_type = "RGBA", mode
    links = n.id_data.links
    for index, value in ((0, fac), (6, a), (7, b)):
        if isinstance(value, bpy.types.NodeSocket):
            links.new(value, node.inputs[index])
        elif index == 0:
            node.inputs[0].default_value = value
        else:
            node.inputs[index].default_value = (*value, 1)
    return node.outputs[2]


def maths(n, op, a, b=0.0, clamp=False):
    node = n.new("ShaderNodeMath")
    node.operation, node.use_clamp = op, clamp
    for i, value in enumerate((a, b)):
        if isinstance(value, bpy.types.NodeSocket):
            n.id_data.links.new(value, node.inputs[i])
        else:
            node.inputs[i].default_value = value
    return node.outputs[0]


def catcher(width=1800, depth=1800, z=0.0):
    """Shows only the shadows that fall on the floor."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z))
    ob = bpy.context.object
    ob.scale = (width, depth, 1)
    ob.is_shadow_catcher = True
    return ob


def rgb(code):
    """sRGB hex to linear."""
    out = []
    for i in (1, 3, 5):
        c = int(code[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return tuple(out)


def stone_material(moss=.5, scale=1.0, cracks=.016):
    def build(n, l, col):
        # Broad washes, then grain, then dark weathering streaks, then moss on what faces the sky.
        wash = ramp(n, noise(n, .02 * scale, 3), [(.3, (.62, .62, .72)), (.55, (1, 1, 1)), (.75, (1.22, 1.16, 1.0))])
        grain = ramp(n, noise(n, .16 * scale, 8, .72), [(.32, (.66, .66, .7)), (.5, (1, 1, 1)), (.68, (1.2, 1.2, 1.16))])
        stain = ramp(n, noise(n, .055 * scale, 6, .7, 1.5), [(.36, (.5, .52, .55)), (.46, (1, 1, 1))])
        c = mix(n, 1, col, wash, "MULTIPLY")
        c = mix(n, 1, c, grain, "MULTIPLY")
        c = mix(n, .75, c, stain, "MULTIPLY")
        geo = n.new("ShaderNodeNewGeometry")
        point = ramp(n, geo.outputs["Pointiness"], [(.44, (.45, .45, .5)), (.5, (1, 1, 1)), (.56, (1.5, 1.46, 1.36))])
        c = mix(n, .9, c, point, "MULTIPLY")
        coords = n.new("ShaderNodeNewGeometry")
        cell = n.new("ShaderNodeTexVoronoi")
        cell.feature = "DISTANCE_TO_EDGE"
        cell.inputs["Scale"].default_value = cracks * scale
        bend = n.new("ShaderNodeVectorMath")
        bend.operation = "ADD"
        l.new(coords.outputs["Position"], bend.inputs[0])
        wobble = n.new("ShaderNodeVectorMath")
        wobble.operation = "SCALE"
        wobble.inputs[3].default_value = 14
        tex = n.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = .06
        l.new(coords.outputs["Position"], tex.inputs["Vector"])
        l.new(tex.outputs[1], wobble.inputs[0])
        l.new(wobble.outputs[0], bend.inputs[1])
        l.new(bend.outputs[0], cell.inputs["Vector"])
        line = maths(n, "LESS_THAN", cell.outputs[0], .010)
        some = maths(n, "MULTIPLY", line, maths(n, "GREATER_THAN", noise(n, .03 * scale, 2), .56))
        c = mix(n, some, c, mix(n, 1, c, (.42, .42, .48), "MULTIPLY"))
        split = n.new("ShaderNodeSeparateXYZ")
        l.new(geo.outputs["Normal"], split.inputs[0])
        up = maths(n, "MULTIPLY", maths(n, "SUBTRACT", split.outputs[2], .25, True), 1.3)
        patch = maths(n, "MULTIPLY", up, noise(n, .035 * scale, 7, .75))
        mask = maths(n, "GREATER_THAN", patch, 1.0 - moss * .98 if moss else 9)
        green = ramp(n, noise(n, .2 * scale, 6, .8), [(.3, rgb("#4a6330")), (.5, rgb("#6f8b3e")), (.7, rgb("#a3b85a"))])
        return mix(n, mask, c, green), None
    return material("stone", build)


def flat_material(name="flat", grain=.25, scale=.3, soft=0.0, lamp=0.0):
    def build(n, l, col):
        g = ramp(n, noise(n, scale, 5, .7), [(.3, (.72, .72, .8)), (.5, (1, 1, 1)), (.7, (1.18, 1.15, 1.05))])
        c = mix(n, grain * 2, col, g, "MULTIPLY")
        return c, mix(n, 1, c, (lamp,) * 3, "MULTIPLY") if lamp else None
    return material(name, build, soft)


def crystal_material(name="crystal", strength=.55):
    def build(n, l, col):
        g = ramp(n, noise(n, .12, 3), [(.35, (.7, .8, .9)), (.6, (1.2, 1.15, 1.1))])
        c = mix(n, 1, col, g, "MULTIPLY")
        return c, mix(n, 1, c, (strength,) * 3, "MULTIPLY")
    return material(name, build)


# --- geometry ----------------------------------------------------------------------------------------------------

class Heap:
    """Collects many small pieces into one mesh, with a colour and an outline id for each."""

    def __init__(self, seed=0):
        self.v, self.f, self.col, self.ident = [], [], [], []
        self.r = random.Random(seed)
        self.count = 0

    def add(self, verts, faces, colour, ident=None):
        base = len(self.v)
        self.v.extend(tuple(v) for v in verts)
        self.f.extend(tuple(i + base for i in face) for face in faces)
        if ident is None:
            ident = self.r.random()
        self.col.extend([colour] * len(verts))
        self.ident.extend([ident] * len(verts))

    def add_bmesh(self, bm, colour, ident=None):
        bm.verts.index_update()
        self.add([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], colour, ident)
        bm.free()

    def build(self, name, mat, smooth=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        c = mesh.attributes.new("col", "FLOAT_COLOR", "POINT")
        c.data.foreach_set("color", np.c_[np.array(self.col, np.float32), np.ones(len(self.col), np.float32)].ravel())
        i = mesh.attributes.new("ident", "FLOAT", "POINT")
        i.data.foreach_set("value", np.array(self.ident, np.float32))
        mesh.polygons.foreach_set("use_smooth", np.full(len(mesh.polygons), smooth))
        mesh.materials.append(mat)
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def tint(r, colour, amount=.12):
    k = 1 + r.uniform(-amount, amount)
    w = r.uniform(-amount, amount) * .35
    return tuple(max(0, c * k * (1 + s * w)) for c, s in zip(colour, (1, .2, -1)))


def chisel(r, points, bevel, dissolve=.18):
    """A chiselled stone: the hull of jittered points, flattened facets, worn edges."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    out = bmesh.ops.convex_hull(bm, input=bm.verts)
    loose = [e for e in out["geom_interior"] + out["geom_unused"] if isinstance(e, bmesh.types.BMVert) and e.is_valid]
    if loose:
        bmesh.ops.delete(bm, geom=list(set(loose)), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=dissolve, verts=bm.verts, edges=bm.edges)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=.6, affect="EDGES", clamp_overlap=True)
    return bm


def block(r, size, rough=.1, bevel=1.4):
    """A roughly rectangular ashlar with chipped corners, centred on the origin."""
    x, y, z = (s / 2 for s in size)
    m = min(size)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                chip = m * rough * r.uniform(.3, 2.2) * (2.2 if r.random() < .16 else 1)
                corner = [sx * x, sy * y, sz * z]
                for axis in range(3):
                    p = corner[:]
                    p[axis] -= (sx, sy, sz)[axis] * chip * r.uniform(.6, 1.6)
                    pts.append([q + r.uniform(-1, 1) * m * rough * .25 for q in p])
    return chisel(r, pts, bevel)


def boulder(r, size, points=26, bevel=1.6, squash=.55):
    """An irregular many-faced rock filling the given size."""
    pts = []
    for _ in range(points):
        v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        v = Vector([math.copysign(abs(c) ** squash, c) for c in v])
        k = r.uniform(.84, 1.0)
        pts.append([v[i] * size[i] / 2 * k for i in range(3)])
    return chisel(r, pts, bevel, .3)


def place(bm, at, rot=(0, 0, 0)):
    from mathutils import Euler
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Euler(rot).to_matrix().to_4x4(), verts=bm.verts)
    return bm


def crystal(r, height, radius):
    sides, verts = 6, []
    for z, k in ((0, .72), (height * .66, 1.0)):
        for i in range(sides):
            a = math.tau * i / sides + .3
            verts.append((math.cos(a) * radius * k * r.uniform(.9, 1.1), math.sin(a) * radius * k, z * r.uniform(.94, 1.06)))
    verts.append((radius * .15, 0, height))
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    faces += [(sides + i, sides + (i + 1) % sides, 2 * sides) for i in range(sides)]
    return verts, faces


LEAF = [(0, 0, 0), (.42, .3, .1), (.5, .62, .06), (.22, .8, .1), (0, 1.12, -.05), (-.22, .8, .1), (-.5, .62, .06), (-.42, .3, .1), (0, .5, -.04)]
LEAF_FACES = [(8, 0, 1, 2), (8, 2, 3, 4), (8, 4, 5, 6), (8, 6, 7, 0)]
GREENS = [rgb(c) for c in ("#3f6a35", "#52803c", "#6b9742", "#86ad4d", "#a7c25f", "#365c3a")]


def leaf(heap, at, normal, size, colour, ident=None):
    r = heap.r
    n = (Vector(normal) + Vector((r.gauss(0, .35), r.gauss(0, .35), r.gauss(0, .35)))).normalized()
    rot = n.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(r.uniform(0, math.tau), 3, "Z")
    at = Vector(at)
    heap.add([at + rot @ (Vector(p) * size) for p in LEAF], LEAF_FACES, colour, ident)


def bush(heap, at, radius, leaves, size=9, greens=GREENS):
    r = heap.r
    at = Vector(at)
    lobes = [(at + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, .7))) * radius * .7, radius * r.uniform(.45, .75)) for _ in range(6)]
    for _ in range(leaves):
        c, rad = r.choice(lobes)
        v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.35, 1))).normalized()
        p = c + v * rad * r.uniform(.8, 1.05)
        light = min(1, max(0, .5 + .5 * v.z + r.uniform(-.25, .25)))
        g = greens[min(len(greens) - 1, int(light * (len(greens) - 1)))]
        leaf(heap, p, v + Vector((0, 0, .5)), size * r.uniform(.7, 1.3), tint(r, g, .15), .3 + r.random() * .04)


def grass(heap, x, y, height=13, blades=9, spread=8, z=0):
    r = heap.r
    for _ in range(blades):
        bx, by = x + r.gauss(0, spread), y + r.gauss(0, spread)
        a = r.uniform(0, math.tau)
        h, w = height * r.uniform(.5, 1.25), r.uniform(1.1, 2.1)
        lean = Vector((math.cos(a), math.sin(a), 0)) * h * r.uniform(.15, .7)
        side = Vector((-math.sin(a), math.cos(a), 0)) * w
        b = Vector((bx, by, z))
        m = b + lean * .4 + Vector((0, 0, h * .6))
        t = b + lean + Vector((0, 0, h))
        heap.add([b - side, b + side, m + side * .7, m - side * .7, t], [(0, 1, 2, 3), (3, 2, 4)],
                 tint(r, r.choice(GREENS[1:5]), .2), .5 + r.random() * .03)
