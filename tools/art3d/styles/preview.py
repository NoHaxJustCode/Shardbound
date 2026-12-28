"""The exported town pieces, placed as unreal/Source/Shardbound/ShardboundTown.cpp places them, drawn with only what
the engine would add: flat textures, one hard shadow, ink outlines and a drawn sky.
    python preview.py <fbx_dir> <out_dir> [view ...]
"""
import sys, os, math
import numpy as np, bpy, cv2
from mathutils import Matrix, Vector

src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
MIRA = os.environ.get("MIRA", "/tmp/mira")
# (mesh, Unreal x, y in cm, Unreal yaw)
PLACED = [("Paving_4m", x * 400, y * 400, 0) for x in range(-4, 6) for y in range(-4, 5)] + [
    ("House_Shell", 1300, -700, 90), ("House_Interior", 1300, -700, 90), ("House_Roof", 1300, -700, 90), ("Gate", 2000, 500, 90),
    ("Stall", 300, 800, 0), ("Barrel", 700, -250, 0), ("Crate", 680, -170, 20), ("Tree", 1200, 1300, 0), ("Goat", 900, 200, 200),
    ("Lamp", 750, -550, 180)]
# Houses closing the edges and the hills beyond. Not yet placed by the C++: these lines are the suggestion.
BACKDROP = ([("Backdrop_House_" + "AB"[i % 2], 2700 + 150 * (i % 3), -1650 + 640 * i, 90) for i in range(6)]
            + [("Backdrop_House_" + "AB"[(i + s) % 2], -1500 + 700 * i, side * (2150 + 120 * ((i + s) % 2)), 0) for s, side in enumerate((-1, 1)) for i in range(6)]
            + [("Backdrop_House_" + "AB"[i % 2], -2300, -1600 + 650 * i, 90) for i in range(6)] + [("Backdrop_Hills", 200, 0, 0)])
PLACED += BACKDROP
# name: camera, target, lens, hero position and heading (Blender metres: Unreal y is flipped)
VIEWS = {"1-arriving": ((.2, .9, 2.5), (8, 1.2, 1.7), 24, (3.6, .2), 0),
         "2-house-door": ((4.6, 6.0, 2.3), (11, 7.0, 1.9), 24, (7.6, 6.5), 0),
         "3-inside": ((9.6, 7.9, 1.9), (13.6, 6.2, 1.2), 20, (11.2, 7.0), -15)}
ROLE = dict(sky=0, world=1, leaf=2, hero=3, glow=4)
W, H = 3200, 1800


def aovs(mat, role, texture=None, alpha=False, colour=(.5, .5, .5)):
    n = mat.node_tree; n.nodes.clear()
    o = n.nodes.new("ShaderNodeOutputMaterial"); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*colour, 1); last = e.outputs[0]
    if texture:
        t = n.nodes.new("ShaderNodeTexImage"); t.image = texture; n.links.new(t.outputs[0], e.inputs[0])
        if alpha:
            mix = n.nodes.new("ShaderNodeMixShader"); tr = n.nodes.new("ShaderNodeBsdfTransparent")
            n.links.new(t.outputs["Alpha"], mix.inputs[0]); n.links.new(tr.outputs[0], mix.inputs[1]); n.links.new(last, mix.inputs[2]); last = mix.outputs[0]
    n.links.new(last, o.inputs[0])
    g = n.nodes.new("ShaderNodeNewGeometry")
    a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "role"; a.inputs["Value"].default_value = ROLE[role]
    for name, sock in (("pos", "Position"), ("nrm", "True Normal")):
        a = n.nodes.new("ShaderNodeOutputAOV"); a.aov_name = name; n.links.new(g.outputs[sock], a.inputs["Color"])


def srgb_lin(c): return tuple((v / 255) ** 2.2 for v in c)


bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
images = {}
def image(name):
    path = f"{src}/{name}.png"
    if os.path.exists(path) and name not in images: images[name] = bpy.data.images.load(path)
    return images.get(name)

GLOW = {"M_LampGlow": (255, 200, 110), "M_CrystalGlow": (110, 215, 205), "M_Amber": (245, 165, 45), "M_Eye": (255, 212, 90)}
templates, materials = {}, {}
for name in sorted({p[0] for p in PLACED}):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{src}/SM_{name}.fbx")
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("UCX_")]: bpy.data.objects.remove(o)
    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            slot = m.name.split(".")[0]
            if slot not in materials:
                made = bpy.data.materials.new("p" + slot); made.use_nodes = True
                if slot in GLOW: aovs(made, "glow", colour=srgb_lin(GLOW[slot]))
                else:
                    tex = image("T_" + slot[2:] + "_D")
                    if tex is None and "moss" not in slot: raise SystemExit(f"no texture for slot {slot}")
                    aovs(made, "leaf" if "Leaf" in slot else "world", tex or image("T_Grass_D"))
                materials[slot] = made
            o.data.materials[i] = materials[slot]
    templates[name] = [(o.data, o.matrix_world.copy()) for o in meshes]
    for o in meshes: bpy.data.objects.remove(o)
for name, x, y, yaw in PLACED:
    place = Matrix.Translation((x / 100, -y / 100, 0)) @ Matrix.Rotation(math.radians(-yaw), 4, "Z")
    for data, local in templates[name]:
        o = bpy.data.objects.new(name, data); sc.collection.objects.link(o); o.matrix_world = place @ local

# The Lancer, for scale. Her idle clip has its own rest pose, so her bones copy the clip's skeleton.
def load_fbx(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]
hero = load_fbx(f"{MIRA}/SK_Mira.fbx"); arm = next(o for o in hero if o.type == "ARMATURE")
clip = next(o for o in load_fbx(f"{MIRA}/A_Mira_Idle.fbx") if o.type == "ARMATURE")
for pb in arm.pose.bones:
    if pb.name in clip.pose.bones:
        c = pb.constraints.new("COPY_TRANSFORMS"); c.target, c.subtarget = clip, pb.name
sc.frame_set(1)
holder = bpy.data.objects.new("holder", None); sc.collection.objects.link(holder)
for o in (arm, clip):
    while o.parent: o = o.parent
    o.parent = holder
bpy.context.view_layer.update()
spear = [o for o in load_fbx(f"{MIRA}/SM_Mira_Spear.fbx") if o.type == "MESH"]
for o in spear:
    scale = o.matrix_world.to_scale().x
    loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose()
    o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    o.parent = holder
done = {}
for o in [o for o in hero if o.type == "MESH"] + spear:
    for i, m in enumerate(o.data.materials):
        slot = m.name.split(".")[0][2:]
        if slot not in done:
            made = bpy.data.materials.new("h" + slot); made.use_nodes = True
            aovs(made, "hero", bpy.data.images.load(f"{MIRA}/T_{slot}_D.png"), slot.endswith("Eyes")); done[slot] = made
        o.data.materials[i] = done[slot]

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True
cam = bpy.data.cameras.new("c"); cam.sensor_width = 36; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .45
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 3.0; sun.angle = math.radians(.3)
so = bpy.data.objects.new("s", sun); sc.collection.objects.link(so)
so.rotation_euler = Vector((-.6, -.45, .66)).to_track_quat("Z", "Y").to_euler()
vl = sc.view_layers[0]; vl.use_pass_z = True
for name, t in (("role", "VALUE"), ("pos", "COLOR"), ("nrm", "COLOR")):
    a = vl.aovs.add(); a.name, a.type = name, t
white = bpy.data.materials.new("white"); white.use_nodes = True
n = white.node_tree; n.nodes.clear(); o_ = n.nodes.new("ShaderNodeOutputMaterial"); d_ = n.nodes.new("ShaderNodeBsdfDiffuse")
d_.inputs[0].default_value = (.8, .8, .8, 1); n.links.new(d_.outputs[0], o_.inputs[0])


def render(path, w, h, samples, denoise, filt, override):
    r, c = sc.render, sc.cycles
    r.resolution_x, r.resolution_y, c.filter_width = w, h, filt
    c.samples, c.use_adaptive_sampling, c.use_denoising, c.denoiser = samples, False, denoise, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces = 3, 2; vl.material_override = override
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "32"
    r.filepath = path; bpy.ops.render.render(write_still=True)


views = sys.argv[3:] or list(VIEWS)
for name in views:
    pos, look, lens, at, heading = VIEWS[name]
    holder.location = (*at, 0); holder.rotation_euler.z = math.radians(heading)
    cam.lens = lens; co.location = pos; co.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    # indoors the sun cannot reach, so lamps stand in for the hearth and lanterns
    lamps = []
    if name == "3-inside":
        for p, e in (((11.5, 7.0, 2.6), 90), ((13.6, 8.8, 1.2), 25), ((9.6, 6.5, 2.4), 40)):
            L = bpy.data.lights.new("p", "POINT"); L.energy = e; L.shadow_soft_size = .1
            lo = bpy.data.objects.new("p", L); lo.location = p; sc.collection.objects.link(lo); lamps.append(lo)
    render(f"/tmp/preview_{name}_id.exr", W, H, 1, False, .01, None)
    render(f"/tmp/preview_{name}_light.exr", W // 2, H // 2, 24, True, 1.5, white)
    for lo in lamps: bpy.data.objects.remove(lo)
