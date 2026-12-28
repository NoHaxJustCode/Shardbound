"""Loads the delivered FBX files back in, as the game would get them, and draws them. `python check.py sheet Walk 0 7 14` or `python check.py film Walk`."""
import sys, glob
from render import *
DST = os.environ.get("DST", HERE + "../../../art-source/characters/mira/")
def load(anim):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=DST + "SK_Mira.fbx", ignore_leaf_bones=False); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); bpy.ops.import_scene.fbx(filepath=DST + "SM_Mira_Spear.fbx"); sp = bpy.data.objects["SM_Mira_Spear"]
    for m in bpy.data.materials:
        k = m.name.split(".")[0].replace("M_Mira_", ""); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(DST + f"T_Mira_{k}_D.png"); t.links.new(n.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .6
        if k == "Eyes": t.links.new(n.outputs[1], b.inputs["Alpha"])
        if os.path.exists(DST + f"T_Mira_{k}_N.png"):
            i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(DST + f"T_Mira_{k}_N.png"); i.image.colorspace_settings.name = "Non-Color"; q = t.nodes.new("ShaderNodeNormalMap"); q.inputs["Strength"].default_value = .8
            s = t.nodes.new("ShaderNodeSeparateColor"); c = t.nodes.new("ShaderNodeCombineColor"); v = t.nodes.new("ShaderNodeInvert"); t.links.new(i.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], v.inputs["Color"]); [t.links.new(a, c.inputs[j]) for j, a in enumerate((s.outputs[0], v.outputs[0], s.outputs[2]))]; t.links.new(c.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"])
    if anim:
        old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=DST + f"A_Mira_{anim}.fbx", ignore_leaf_bones=False); a2 = next(o for o in set(bpy.data.objects) - old if o.type == "ARMATURE"); 
        for b in arm.pose.bones: c = b.constraints.new("COPY_TRANSFORMS"); c.target = a2; c.subtarget = b.name   # an animation file has no mesh, so its own rest pose is meaningless
        arm["film"] = int(a2.animation_data.action.frame_range[1])
        for o in set(bpy.data.objects) - old: o.hide_render = True
    return arm, sp
def place(arm, sp, f):
    from mathutils import Matrix
    sc = bpy.context.scene; sc.frame_set(f + 1); b = arm.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones["weapon_r"]; M = arm.matrix_world @ b.matrix; R = M.to_3x3().normalized().to_4x4(); R.translation = M.translation; sp.matrix_world = R @ Matrix.Diagonal((*sp.matrix_world.to_scale(), 1))   # the spear simply sits on weapon_r
if __name__ == "__main__":
    mode, anim = sys.argv[1:3]; arm, sp = load(None if anim == "Rest" else anim); us = max(v for o in bpy.data.objects if o.type == "MESH" and "Head" in o.name for v in [(o.matrix_world @ Vector(c)).z for c in o.bound_box]) / 1.713
    print("height in scene units", us * 1.713, [(o.name, tuple(round(x, 3) for x in o.scale)) for o in bpy.data.objects][:6]); import render; globals()["DEPTH"] = render.DEPTH = us; sun, cam, G = setup(int(os.environ.get("SPP", 6))); cam.data.clip_end = 5000; G["face"] = G.get("SK_Mira_Head", -1); bpy.context.scene.cycles.ao_bounces_render = 0
    az, el, span = (float(x) for x in os.environ.get("VIEW", "-50,12,2.1").split(",")); c = [float(x) for x in os.environ.get("AT", "0.1,0,0.86").split(",")]; face = os.environ.get("FACE"); [setattr(k, "value", 1.) for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys for k in o.data.shape_keys.key_blocks if face and k.name in face.split(",")]; S_ = int(os.environ.get("PX", 420)); fr = [int(x) for x in sys.argv[3:]]; r = []
    if mode == "film": fr = list(range(0, arm["film"] - (anim != "Lance_Attack"), int(os.environ.get("STEP", 1))))
    for f in fr:
        place(arm, sp, f); cam.data.clip_end = 5000 * us; im = shot(sun, cam, G, az, el, [x * us for x in c], span * us, (S_, S_), f"ck{os.getpid()}", ss=int(os.environ.get("SS", 1))); 
        if mode == "film": os.makedirs(OUT + "film", exist_ok=True); save(OUT + f"film/{os.environ.get("TAG", "")}{anim}_{f:03d}.png", on(im))
        else: r.append(on(im))
    os.remove(OUT + f"ck{os.getpid()}.exr")
    if r: save(OUT + f"check_{anim}.png", np.hstack(r))
