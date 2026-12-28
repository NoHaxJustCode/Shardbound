"""Real 3D files (glTF binary, metres, Y up) that Godot and Unreal both import, with the paint baked into textures.

    python export.py <out_dir> guardian|pillar|ledge|arch|wall|floor|banner|crystal
"""
import os, sys, math
import numpy as np, bpy
from mathutils import Vector
import kit as K, arena, guardian


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def apply_modifiers(objs):
    for o in objs:
        select([o])
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)


def bake(objs, name, size=2048, samples=12):
    """One shared colour atlas for these objects; their painted materials become a single textured one."""
    s = bpy.context.scene
    select(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, margin_method="ADD")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    img = bpy.data.images.new(name, size, size, alpha=False)
    mats = {m for o in objs for m in o.data.materials}
    for m in mats:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img
        m.node_tree.nodes.active = t
    s.cycles.samples = samples
    s.render.bake.margin = 8
    select(objs)
    # The colour fed to each surface, without sun or shadow: the engine lights it.
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    out = bpy.data.materials.new(name); out.use_nodes = True
    n = out.node_tree; b = n.nodes["Principled BSDF"]
    t = n.nodes.new("ShaderNodeTexImage"); t.image = img
    n.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    img.pack()
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(out)


def simple(obj, color, rough=0.4, emit=0.0):
    """A flat material for glowing and metal bits, which a baked atlas would only blur."""
    m = bpy.data.materials.new(obj.name + "_mat"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = K.srgb(color); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = K.srgb(color); b.inputs["Emission Strength"].default_value = emit
    obj.data.materials.clear(); obj.data.materials.append(m)


def save(path, animate=False):
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=True,
                              export_animations=animate, export_animation_mode="NLA_TRACKS", export_lights=False, export_cameras=False)


def golem(path):
    g = guardian.Golem()
    guardian.YAW = 0.0  # it faces -Y here (forward in glTF is +Z); the engine turns it
    g.pose()
    parts = list(g.p.values())
    apply_modifiers(parts)
    glow = [o for o in parts if o.name.startswith(("spike", "core", "eye"))]
    bake([o for o in parts if o not in glow], "guardian_stone")
    for o in glow:
        simple(o, "#ffd45a" if o.name.startswith("eye") else "#f5a12a", emit=3.0 if o.name.startswith("eye") else 0.9)
    poses = guardian.frames()
    clips = {"idle": ([0, 1, 2, 3, 0], 12), "walk": ([4, 5, 6, 7, 8, 9, 10, 11, 4], 4), "slam": ([0, 12, 13, 13, 14, 15, 0], 6)}
    for o in parts:
        o.rotation_mode = "QUATERNION"
        o.animation_data_create()
    for clip, (order, step) in clips.items():
        last = {}
        for i, index in enumerate(order):
            g.pose(**poses[index])
            for o in parts:
                loc, rot, _ = o.matrix_world.decompose()
                if o.name in last:
                    rot.make_compatible(last[o.name])
                last[o.name] = rot.copy()
                if i == 0:
                    act = bpy.data.actions.new(f"{clip}_{o.name}")
                    o.animation_data.action = act
                o.location, o.rotation_quaternion = loc, rot
                o.keyframe_insert("location", frame=1 + i * step)
                o.keyframe_insert("rotation_quaternion", frame=1 + i * step)
        for o in parts:  # one track per clip, so each becomes a named animation
            act = o.animation_data.action
            track = o.animation_data.nla_tracks.new(); track.name = clip
            track.strips.new(clip, 1, act).name = clip
            o.animation_data.action = None
    save(path, True)


def piece(name, path):
    M = arena.mats()
    S, T, iv = K.Soup(), K.Soup(), arena.Ivy()
    if name in ("pillar", "ledge"):
        arena.obstacle(M, name)
    elif name == "arch":
        for x in (-1.8, 1.8):
            arena.column(S, T, x, 0, 3.2, 1.0, False)
        arena.arch(S, T, (-1.65, 0), (1.65, 0), 4.0)
        iv.hang((-1.9, -.4), (1.9, -.4), 5.7, (0, -1, 0), 1.5, 24)
    elif name == "wall":
        arena.course_wall(S, (-2, 0), (2, 0), 1.0, .55, .35)
        iv.hang((-1.8, -.3), (1.8, -.3), .9, (0, -1, 0), .8, 14)
    elif name == "floor":  # the ringed centrepiece and the flagstones round it, 8 x 8 m
        arena.RING = (0.0, 0.0)
        for i, (r0, r1, k) in enumerate(((0, 1.02, 1), (1.02, 1.85, 11), (1.85, 2.62, 17), (2.62, 3.55, 23))):
            cuts = np.linspace(0, 2 * math.pi, max(k, 2) + 1) + .2
            for a0, a1 in zip(cuts, cuts[1:]):
                arena.slab(S, arena.sector(r0, r1, a0, a1), 0.0, .008, .003)
    elif name == "banner":
        arena.banner(M, 0, 0, 3.0, .95, 2.35)
    elif name == "crystal":
        K.block(T, (0, 0, .25), (1.2, 1.2, .5), None, .07); arena.crystals(M, 0, 0, .46, 1.3)
    S.build("blocks", M["floor" if name == "floor" else "wall"], .018); T.build("trim", M["trim"], .02); iv.build("ivy", M["ivy"])
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    apply_modifiers([o for o in meshes if o.modifiers])
    flat = {"ivy": "#5c8a33", "petal": "#fffbe8", "cloth": "#94313c", "gold": "#d9a441", "crystal": "#38d3d6", "wood": "#6b4630"}
    stone = []
    for o in meshes:
        kind = o.data.materials[0].name.split(".")[0]
        if kind in flat:
            simple(o, flat[kind], emit=0.7 if kind == "crystal" else 0.0)
        else:
            stone.append(o)
    if stone:
        bake(stone, name + "_stone")
    save(path)


if __name__ == "__main__":
    out, what = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    K.reset()
    golem(f"{out}/guardian.glb") if what == "guardian" else piece(what, f"{out}/{what}.glb")
    print("DONE", what, os.path.getsize(f"{out}/{what}.glb"))
