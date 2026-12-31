"""Builds the loot weapons and mantle pieces and writes them to art-source/gear.

Python 3.13 with bpy 5.3.1:  python make_gear.py [preview.png]

Everything is in centimetres. Weapons lie along +X with the grip at the origin and the blade flat in XZ, like the
approved spear and sword. Mantle pieces sit around the joint they hang on (+X forward, +Z up).
A material is only a colour: M_W_rrggbb is shaded like the heroes, M_G_rrggbb glows. import_characters.py makes them.
"""
import math
import os
import sys

import bpy
import bmesh  # only importable after bpy
from mathutils import Matrix, Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "art-source", "gear")

STEEL, DARK, LEATHER, WOOD, BRONZE, GOLD, BONE = "aab4c4", "3b3f52", "6b4634", "7a5638", "b07a45", "e8b44c", "e6dcc8"
# Glow colours: green, blue, violet, orange, red-rose. They match the rarity colours in ShardboundLoot.h.
GREEN, BLUE, VIOLET, SUN, ROSE, ICE, FIRE, WHITE = "7dff8a", "59c8ff", "c27bff", "ffb33b", "ff4f7b", "d8f6ff", "ff6a2b", "fff6e0"


def material(colour, glow=False):
    name = ("M_G_" if glow else "M_W_") + colour
    if name not in bpy.data.materials:
        made = bpy.data.materials.new(name)
        rgb = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        made.diffuse_color = (*[(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in rgb], 1)
    return bpy.data.materials[name]


class Piece:
    def __init__(self, name):
        self.name, self.parts = name, []

    def add(self, verts, faces, colour, glow=False):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([tuple(v) for v in verts], [], faces)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material(colour, glow))
        part = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(part)
        self.parts.append(part)

    def loft(self, rings, colour, glow=False):
        """Closed skin over rings of equal length; a ring of one point closes an end."""
        verts, faces, starts = [], [], []
        for ring in rings:
            starts.append((len(verts), len(ring)))
            verts += ring
        for (a, na), (b, nb) in zip(starts, starts[1:]):
            n = max(na, nb)
            for i in range(n):
                j = (i + 1) % n
                face = [a + i % na, a + j % na, b + j % nb, b + i % nb]
                faces.append(list(dict.fromkeys(face)))
        for start, count in (starts[0], starts[-1]):
            if count > 2:
                faces.append(list(range(start, start + count)))
        self.add(verts, faces, colour, glow)

    def rod(self, a, b, radius, colour, end=None, sides=8, glow=False):
        a, b = Vector(a), Vector(b)
        way = (b - a).normalized()
        u = way.orthogonal().normalized()
        v = way.cross(u)
        ring = lambda c, r: [c + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * i / sides for i in range(sides))]
        end = radius if end is None else end
        self.loft([ring(a, radius), ring(b, end) if end > 0 else [b]], colour, glow)

    def gem(self, a, b, radius, colour, sides=6, glow=True, waist=0.35):
        a, b = Vector(a), Vector(b)
        way = (b - a).normalized()
        u = way.orthogonal().normalized()
        v = way.cross(u)
        mid = a.lerp(b, waist)
        self.loft([[a], [mid + (u * math.cos(t) + v * math.sin(t)) * radius for t in (2 * math.pi * i / sides for i in range(sides))], [b]], colour, glow)

    def blade(self, spine, colour, thick=1.2, glow=False):
        """A diamond-section blade through (x, centre z, half width) points; the last has no width."""
        rings = []
        for x, z, half in spine:
            if half <= 0:
                rings.append([Vector((x, 0, z))])
            else:
                rings.append([Vector((x, 0, z + half)), Vector((x, thick, z)), Vector((x, 0, z - half)), Vector((x, -thick, z))])
        self.loft(rings, colour, glow)

    def horn(self, points, radius, colour, glow=False, sides=6):
        """A tapering curved spike."""
        points = [Vector(p) for p in points]
        rings = []
        for i, p in enumerate(points[:-1]):
            way = (points[i + 1] - p).normalized()
            u = way.orthogonal().normalized()
            v = way.cross(u)
            r = radius * (1 - i / (len(points) - 1))
            rings.append([p + (u * math.cos(t) + v * math.sin(t)) * r for t in (2 * math.pi * k / sides for k in range(sides))])
        self.loft(rings + [[points[-1]]], colour, glow)

    def ring(self, centre, radius, thick, colour, plane="yz", glow=False, start=0.0, sweep=2 * math.pi, steps=32):
        centre = Vector(centre)
        axes = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}
        u, v = axes[plane[0]], axes[plane[1]]
        w = u.cross(v)
        rings = []
        for i in range(steps + 1):
            t = start + sweep * i / steps
            out = u * math.cos(t) + v * math.sin(t)
            c = centre + out * radius
            rings.append([c + out * thick, c + w * thick, c - out * thick, c - w * thick])
        self.loft(rings, colour, glow)

    def finish(self):
        bpy.ops.object.select_all(action="DESELECT")
        for part in self.parts:
            part.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        if len(self.parts) > 1:
            bpy.ops.object.join()
        made = bpy.context.view_layer.objects.active
        made.name = made.data.name = self.name
        # White vertex colour: the outline material reads its red as the line thickness.
        colours = made.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for item in colours.data:
            item.color = (0.7, 0.7, 0.7, 1.0)
        if not made.data.uv_layers:
            made.data.uv_layers.new(name="UVMap")
        return made


def mirror(points, side):
    return [(x, y * side, z) for x, y, z in points]


# ---- spears: butt at -90, grips at 0 and about 45, head from about 110 to 165
def shaft(p, colour, wrap, butt=-90, neck=112):
    p.rod((butt, 0, 0), (neck, 0, 0), 1.7, colour)
    for x in (-9, -4, 1, 6, 40, 45, 50):
        p.rod((x, 0, 0), (x + 3.5, 0, 0), 2.1, wrap)
    p.rod((butt - 6, 0, 0), (butt + 4, 0, 0), 0.6, STEEL, end=2.4)


def spear_uncommon():
    p = Piece("SM_Gear_Spear_Uncommon")          # Thornreed: a leaf blade and two thorns
    shaft(p, WOOD, LEATHER)
    p.blade([(112, 0, 2), (126, 0, 8), (142, 0, 6), (166, 0, 0)], STEEL)
    for s in (1, -1):
        p.horn([(108, 0, 2 * s), (114, 0, 11 * s), (128, 0, 14 * s), (138, 0, 11 * s)], 2.2, GREEN, True)
    p.gem((106, 0, 0), (120, 0, 0), 3.2, GREEN)
    return p.finish()


def spear_rare():
    p = Piece("SM_Gear_Spear_Rare")              # Tidefang: a trident with a long middle tine
    shaft(p, DARK, BLUE)
    p.rod((110, 0, -14), (110, 0, 14), 2.2, STEEL)
    p.blade([(110, 0, 3), (140, 0, 5), (150, 0, 8), (172, 0, 0)], STEEL)
    for s in (1, -1):
        p.blade([(110, 14 * s, 2.5), (128, 17 * s, 4), (146, 13 * s, 0)], ICE, glow=True)
    p.ring((100, 0, 0), 6, 1.0, BLUE, "yz", True)
    return p.finish()


def spear_epic():
    p = Piece("SM_Gear_Spear_Epic")              # Stormpiercer: a forked bolt with floating shards
    shaft(p, DARK, VIOLET)
    for s in (1, -1):
        p.blade([(108, 4 * s, 3), (124, 11 * s, 4), (134, 5 * s, 3), (150, 10 * s, 3), (178, 2 * s, 0)], DARK, 1.5)
        p.horn([(112, 0, 7 * s), (104, 0, 17 * s), (90, 0, 20 * s)], 2.6, STEEL)
        for i, x in enumerate((118, 138)):
            p.gem((x, 0, 19 * s), (x + 16 - 4 * i, 0, 17 * s), 2.6, VIOLET)
    p.gem((110, 0, 0), (170, 0, 0), 4.0, VIOLET, sides=4)
    return p.finish()


def spear_legendary():
    p = Piece("SM_Gear_Spear_Legendary")         # Dawnlance: a sun ring round a long golden head
    shaft(p, BONE, GOLD)
    p.ring((126, 0, 0), 17, 2.0, GOLD, "zx")
    for i in range(10):
        t = 2 * math.pi * (i + 0.5) / 10
        d = Vector((math.cos(t), 0, math.sin(t)))
        p.gem(Vector((126, 0, 0)) + d * 19, Vector((126, 0, 0)) + d * (33 if i % 2 else 27), 2.4, SUN)
    p.blade([(104, 0, 3), (122, 0, 9), (150, 0, 5), (186, 0, 0)], GOLD, 1.8)
    p.blade([(112, 0, 1), (130, 0, 3), (182, 0, 0)], WHITE, 2.3, True)
    p.gem((-102, 0, 0), (-86, 0, 0), 4.5, SUN)
    return p.finish()


def spear_mythic():
    p = Piece("SM_Gear_Spear_Mythic")            # Heartsplinter: a broken crystal blade held apart by light
    shaft(p, DARK, ROSE, neck=106)
    for s in (1, -1):
        p.horn([(96, 0, 2 * s), (106, 0, 15 * s), (124, 0, 19 * s), (144, 0, 13 * s), (158, 0, 17 * s)], 3.6, DARK)
        p.gem((-30, 0, 7 * s), (-12, 0, 9 * s), 2.0, ROSE)
    for a, b, r in (((108, 0, 0), (134, 0, 1), 7.5), ((137, 0, 2), (160, 0, -2), 6.0), ((163, 0, -1), (196, 0, 0), 4.6)):
        p.gem(a, b, r, ROSE, sides=5)
        p.gem(Vector(a).lerp(Vector(b), 0.15), Vector(a).lerp(Vector(b), 0.85), r * 0.45, WHITE, sides=4)
    p.ring((106, 0, 0), 9, 1.2, ROSE, "yz", True)
    return p.finish()


# ---- swords: pommel at -16, grip at 0, blade from 9 to about 105
def hilt(p, grip, metal, guard=12):
    p.rod((-12, 0, 0), (8, 0, 0), 1.9, grip)
    p.gem((-18, 0, 0), (-9, 0, 0), 3.2, metal, glow=False, waist=0.5)
    p.rod((9, 0, -guard), (9, 0, guard), 2.0, metal)


def sword_uncommon():
    p = Piece("SM_Gear_Sword_Uncommon")          # Greenedge: a broad falchion
    hilt(p, LEATHER, BRONZE)
    p.blade([(10, 0, 5), (60, 1, 7), (84, 3, 11), (108, 9, 0)], STEEL, 1.4)
    p.blade([(14, -1, 1), (70, 0, 1.4), (94, 4, 0)], GREEN, 1.7, True)
    p.gem((5, 0, 0), (15, 0, 0), 3.4, GREEN)
    return p.finish()


def sword_rare():
    p = Piece("SM_Gear_Sword_Rare")              # Tidecleaver: a wave-edged blade
    hilt(p, DARK, STEEL, 9)
    p.blade([(10, 0, 5), (30, 2, 7), (48, -2, 6), (66, 2, 7), (84, -1, 6), (112, 0, 0)], ICE, 1.3)
    p.blade([(12, 0, 2), (60, 0, 1.5), (100, 0, 0)], BLUE, 1.9, True)
    for s in (1, -1):
        p.horn([(9, 0, 8 * s), (14, 0, 15 * s), (27, 0, 16 * s)], 2.6, STEEL)
    return p.finish()


def sword_epic():
    p = Piece("SM_Gear_Sword_Epic")              # Riftblade: split in two round a violet core
    hilt(p, DARK, DARK, 8)
    for s in (1, -1):
        p.blade([(10, 5 * s, 3.5), (58, 6 * s, 4), (76, 8 * s, 5), (114, 2.5 * s, 0)], DARK, 1.6)
        p.horn([(9, 0, 7 * s), (2, 0, 17 * s), (16, 0, 22 * s)], 3.0, STEEL)
    for x in (16, 38, 60, 82):
        p.gem((x, 0, 0), (x + 17, 0, 0), 2.4, VIOLET, sides=4)
    p.ring((9, 0, 0), 5.5, 1.0, VIOLET, "yz", True)
    return p.finish()


def sword_legendary():
    p = Piece("SM_Gear_Sword_Legendary")         # Sunsworn: a golden greatsword with a sunburst guard
    hilt(p, BONE, GOLD, 16)
    p.ring((11, 0, 0), 8, 1.6, GOLD, "zx")
    p.gem((5, 0, 0), (19, 0, 0), 4.2, SUN, waist=0.5)
    for s in (1, -1):
        for i, (dx, dz) in enumerate(((10, 22), (-1, 26), (-9, 19))):
            p.gem((10, 0, 12 * s), (10 + dx, 0, dz * s), 2.4 - 0.3 * i, SUN)
    p.blade([(15, 0, 8), (40, 0, 10), (92, 0, 8), (128, 0, 0)], GOLD, 1.8)
    p.blade([(20, 0, 2.5), (90, 0, 3), (122, 0, 0)], WHITE, 2.3, True)
    return p.finish()


def sword_mythic():
    p = Piece("SM_Gear_Sword_Mythic")            # Worldsplitter: a cleaver of floating shards
    hilt(p, DARK, ROSE, 7)
    for s in (1, -1):
        p.horn([(9, 0, 6 * s), (6, 0, 18 * s), (20, 0, 24 * s), (38, 0, 18 * s)], 3.6, DARK)
    p.blade([(11, 0, 6), (30, -2, 9), (44, -1, 5)], DARK, 2.0)
    for a, b, r in (((40, 0, -2), (70, 0, 3), 10), ((73, 0, 5), (98, 0, -1), 8.5), ((101, 0, 0), (132, 0, 4), 6)):
        p.gem(a, b, r, ROSE, sides=4)
        p.gem(Vector(a).lerp(Vector(b), 0.15), Vector(a).lerp(Vector(b), 0.85), r * 0.4, WHITE, sides=4)
    for x, z in ((48, 15), (68, -13), (92, 13), (112, -9)):
        p.gem((x, 0, z), (x + 9, 0, z + 2), 2.0, ROSE)
    return p.finish()


# ---- mantles: two shoulder pieces and, from Epic, something floating behind the back
def pauldron(name, side, plate, trim, spikes=0, spike_colour=STEEL, glow=False, layers=2):
    p = Piece(name)
    for layer in range(layers):
        radius = 9.5 - layer * 1.6
        rings = []
        for step in range(5):
            a = math.radians(8 + step * 20)
            rings.append([Vector((radius * 1.05 * math.sin(a) * math.cos(t), side * (radius * math.sin(a) * math.sin(t) + 2 + layer * 3.5),
                                  radius * 0.75 * math.cos(a) + 3 - layer * 3.4)) for t in (2 * math.pi * i / 12 for i in range(12))])
        p.loft(rings, plate)
        p.ring((0, side * (2 + layer * 3.5), 3 - layer * 3.4 + radius * 0.75 * math.cos(math.radians(88))), radius * 1.04, 0.9, trim, "xy")
    for i in range(spikes):
        x = (i - (spikes - 1) / 2) * 6
        p.horn(mirror([(x, 4, 8), (x * 1.2, 10, 13 + (spikes > 2) * 2), (x * 1.3, 17, 14 + (spikes > 2) * 5)], side), 2.3, spike_colour, glow)
    return p.finish()


def back_epic():
    p = Piece("SM_Gear_Mantle_Epic_Back")        # three storm shards a side
    for s in (1, -1):
        for i, (y, z, length) in enumerate(((14, 14, 30), (23, 2, 24), (27, -13, 17))):
            p.gem((-20, y * s * 0.75, z - 4), (-24, (y + length * 0.7) * s, z + length * 0.55), 3.4 - 0.5 * i, VIOLET, sides=4, waist=0.3)
    return p.finish()


def back_legendary():
    p = Piece("SM_Gear_Mantle_Legendary_Back")   # a sun wheel behind the shoulders
    centre = Vector((-20, 0, -10))       # low and small enough to leave the head clear from behind
    p.ring(centre, 22, 1.6, GOLD, "yz")
    p.ring(centre, 18, 0.8, SUN, "yz", True)
    for i in range(12):
        t = 2 * math.pi * i / 12
        d = Vector((0, math.cos(t), math.sin(t)))
        p.gem(centre + d * 24, centre + d * (38 if i % 2 == 0 else 32), 2.4, SUN, sides=4)
    return p.finish()


def back_mythic():
    p = Piece("SM_Gear_Mantle_Mythic_Back")      # crystal wings and a halo
    for s in (1, -1):
        p.horn(mirror([(-18, 8, 6), (-24, 24, 28), (-28, 44, 38), (-30, 62, 34)], s), 3.0, DARK)
        for i, (y, z, dy, dz) in enumerate(((20, 22, 16, -36), (32, 33, 24, -42), (44, 38, 32, -38), (56, 36, 34, -24), (62, 34, 34, 2))):
            p.gem((-24 - i, y * s, z), (-28 - i, (y + dy) * s, z + dz), 4.2, ROSE, sides=4, waist=0.25)
            p.gem((-24 - i, y * s, z), (-27 - i, (y + dy * 0.6) * s, z + dz * 0.6), 2.2, WHITE, sides=4, waist=0.3)
    p.ring((-12, 0, 58), 11, 1.1, WHITE, "yz", True)
    return p.finish()


def mantles():
    made = []
    for side, hand in ((1, "L"), (-1, "R")):
        # Blender's +Y is the hero's left.
        made.append(pauldron(f"SM_Gear_Mantle_Uncommon_{hand}", side, LEATHER, BRONZE, layers=1))
        made.append(pauldron(f"SM_Gear_Mantle_Rare_{hand}", side, STEEL, BLUE, 2, ICE, True))
        made.append(pauldron(f"SM_Gear_Mantle_Epic_{hand}", side, DARK, VIOLET, 2, VIOLET, True, 3))
        made.append(pauldron(f"SM_Gear_Mantle_Legendary_{hand}", side, GOLD, BONE, 3, GOLD, False, 3))
        made.append(pauldron(f"SM_Gear_Mantle_Mythic_{hand}", side, DARK, ROSE, 3, ROSE, True, 3))
    return made + [back_epic(), back_legendary(), back_mythic()]


def export(made):
    os.makedirs(OUT, exist_ok=True)
    for obj in made:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj.name + ".fbx"), use_selection=True, object_types={"MESH"},
                                 global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", axis_forward="-Y",
                                 axis_up="Z", bake_space_transform=False, mesh_smooth_type="FACE", add_leaf_bones=False,
                                 path_mode="STRIP", colors_type="SRGB")


def preview(made, path):
    """All weapons in a row each, seen from the flat side; then the mantles."""
    scene = bpy.context.scene
    weapons = [o for o in made if "Spear" in o.name or "Sword" in o.name]
    for i, obj in enumerate(weapons):
        spear = "Spear" in obj.name
        obj.location = ((0 if spear else 320), 0, -(i % 5) * 62)
    order = ("Uncommon", "Rare", "Epic", "Legendary", "Mythic")
    for obj in made:
        if "Mantle" in obj.name:
            row = next(i for i, r in enumerate(order) if r in obj.name)
            obj.location = (540, 0, -row * 62)
            obj.rotation_euler = (0, 0, math.radians(90))
            if obj.name.endswith("_L"):
                obj.location.x -= 14
            if obj.name.endswith("_R"):
                obj.location.x += 14
            if obj.name.endswith("_Back"):
                obj.location.x = 640
                obj.scale = (0.65, 0.65, 0.65)
    camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", 830
    camera.data.clip_end = 20000
    camera.location, camera.rotation_euler = (260, -2000, -124), (math.radians(90), 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Cycles on the processor, so that it also works without a graphics card.
    scene.render.engine, scene.cycles.samples, scene.cycles.device = "CYCLES", 16, "CPU"
    for made_material in bpy.data.materials:
        made_material.use_nodes = True
        tree = made_material.node_tree
        tree.nodes.clear()
        glow = made_material.name.startswith("M_G_")
        shader = tree.nodes.new("ShaderNodeEmission" if glow else "ShaderNodeBsdfDiffuse")
        shader.inputs["Color"].default_value = made_material.diffuse_color
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(shader.outputs[0], output.inputs["Surface"])
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sun.data.energy, sun.rotation_euler = 3.5, (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    back = scene.world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (0.18, 0.2, 0.27, 1), 1.0
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = 2000, 900
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length = 0.01
    made = [build() for build in (spear_uncommon, spear_rare, spear_epic, spear_legendary, spear_mythic,
                                  sword_uncommon, sword_rare, sword_epic, sword_legendary, sword_mythic)] + mantles()
    export(made)
    print(len(made), "meshes,", sum(len(o.data.polygons) for o in made), "faces")
    if len(sys.argv) > 1:
        preview(made, sys.argv[1])
