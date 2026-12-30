"""Hero reveal shots for the choice screen, one per preview hero: the approved models standing on a clifftop in the
open-world look. WHO=cael|mira python heroes.py <out_dir> [--still]
0-1.5 s close pass up the hero, 1.5-3 s the weapon swing from the front, then a held choice pose."""
import sys, os, math, random
import bpy
from mathutils import Vector, Matrix, noise as mnoise
import kit, land
from kit import ROOT, FPS, camera, aim, ease, mix, fbx, empty

WHO = os.environ.get("WHO", "cael"); SECONDS = 6; NM = WHO.capitalize()
ATTACK = {"cael": "Slash_Attack", "mira": "Lance_Attack"}[WHO]; ARM = {"cael": "Sword", "mira": "Spear"}[WHO]
SRC = f"{ROOT}/art-source/characters/{WHO}/"
SUN = {"cael": (-.65, -.5, .45), "mira": (-.45, -.55, .62)}[WHO]

def skin(part):
    """The character's own flat colour. who marks the figure, face keeps faces evenly lit."""
    m = bpy.data.materials.new(part); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N, K = t.nodes, t.links
    o = N.new("ShaderNodeOutputMaterial"); i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(f"{SRC}T_{NM}_{part}_D.png", check_existing=True)
    e = N.new("ShaderNodeEmission"); K.new(i.outputs[0], e.inputs[0]); last = e.outputs[0]
    if part == "Eyes":
        x = N.new("ShaderNodeMixShader"); r = N.new("ShaderNodeBsdfTransparent"); K.new(i.outputs[1], x.inputs[0]); K.new(r.outputs[0], x.inputs[1]); K.new(last, x.inputs[2]); last = x.outputs[0]
    K.new(last, o.inputs[0])
    for name, v in (("who", 1), ("face", 1 if part in ("Face", "Eyes") else 0)):
        a = N.new("ShaderNodeOutputAOV"); a.aov_name = name; a.inputs["Value"].default_value = v
    return m

def hero():
    O = fbx(SRC + f"SK_{NM}.fbx"); arm = next(o for o in O if o.type == "ARMATURE")
    clip = next(o for o in fbx(SRC + f"A_{NM}_{ATTACK}.fbx") if o.type == "ARMATURE")
    for b in arm.pose.bones:
        if b.name in clip.pose.bones: c = b.constraints.new("COPY_TRANSFORMS"); c.target, c.subtarget = clip, b.name
    hold = empty()
    for o in (arm, clip): o.parent = hold
    weapon = next(o for o in fbx(SRC + f"SM_{NM}_{ARM}.fbx") if o.type == "MESH")
    made = {}
    for o in [o for o in O if o.type == "MESH"] + [weapon]:
        for k in (o.data.shape_keys.key_blocks if o.data.shape_keys else ()): k.value = 0.
        for i, m in enumerate(o.data.materials):
            part = m.name.split(".")[0].split("_")[-1]
            if part not in made: made[part] = skin(part)
            o.data.materials[i] = made[part]
    bpy.context.view_layer.update()
    return arm, clip, hold, weapon

def clifftop():
    """A grassy headland above a wooded valley."""
    L = land.W_; land.tree_protos()
    edge = lambda x, y: y - (4.6 + 1.2 * mnoise.noise((x * .3, 0, 2)))
    def H(x, y):
        e = edge(x, y)
        if e <= 0: return -.02
        return -.02 - min(4.2, e * 1.4) + land.smooth01((y - 25) / 40) * 4 * mnoise.noise((x * .04, y * .04, 1))
    L["H"] = H
    land.terrain(260, H, fine=.9)
    on_top = lambda x, y: edge(x, y) < .1
    L["grass"](0, 0, 9, 9000, .06, .17, keep=on_top); L["grass"](0, 1, 16, 5000, .14, .34, keep=lambda x, y: on_top(x, y) and abs(x) > 1.6)
    L["flowers"](-2.6, 1.6, 2.2, 160); L["flowers"](3.0, 2.4, 2.4, 160); L["flowers"](0, -1.5, 3, 90)
    for x, y, r in ((-4.6, 3.6, .8), (5.0, 3.0, .6), (3.9, 4.3, 1.0), (-2.9, 4.5, .45), (-7, 1.5, 1.1)): L["boulder"]((x, y, -.1), r)
    L["leaves"]([(x, y, .25, .45) for x, y in ((-5.4, 2.2), (-6.2, 3.4), (5.8, 1.8), (6.6, 3.6))], "3f6f2c", "9cbb48", 600, .07, "bush")
    land.tree(-9.5, 2.5, -.2, 1.15, 0, 1.0); land.tree(10.5, 1.0, -.2, 1.25, 2, 4.0)
    for x, y, s_, k, r in ((-4.9, 4.1, .55, 1, 2.0), (6.3, 4.4, .62, 3, 5.0), (8.6, 3.2, .8, 1, .5), (-8.0, 4.4, .75, 2, 3.0)): land.tree(x, y, -.15, s_, k, r)
    for x, y in ((-3.6, 3.4), (-4.2, 4.3), (4.4, 3.5), (3.2, 4.4), (7.4, 3.0), (-6.9, 3.0)):
        L["leaves"]([(x, y, .12, .3)], "3f6f2c", "a6c24e", 700, .05, "bush"); L["flowers"](x, y - .5, .7, 45)
    for k, (x, y, r) in enumerate(((-9, 30, .6), (-2.5, 36, 1.9), (-13, 40, .2), (3.5, 44, 4.4), (10, 33, 2.5), (13, 46, 3.4), (-20, 52, 1.1), (-5, 54, 2.8))):    # a hamlet below
        kit.stamp("SM_Backdrop_House_" + "AB"[k % 2], (x, y, H(x, y) - .2), r, .5, ink=0)
    for x, y, s_, k in ((-6.5, 13, .6, 0), (6.8, 14, .7, 2), (2.6, 22, .55, 1), (-3.4, 24, .7, 3), (11, 19, .8, 0)): land.tree(x, y, H(x, y) - .2, s_, k, x)
    L["vcol"]("river", [(14 * math.sin(y * .05) + q, y, H(14 * math.sin(y * .05) + q, y) + .08) for y in range(14, 150, 2) for q in (-2.0, 2.0)],
              [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(67)], [land.hexc("6fc4d8")] * 136, 9)
    rng = random.Random(9)
    for _ in range(420):
        x, y = rng.uniform(-90, 90), rng.uniform(13, 150)
        if abs(x - 14 * math.sin(y * .05)) < 5: continue
        land.tree(x, y, H(x, y) - .2, rng.uniform(.55, 1.2), rng.randrange(4), rng.uniform(0, 6))
    L["ridge"](200, 9, "6f8fb0", 1, 0, 180); L["ridge"](270, 24, "8fa9cc", 4, 0, 180, 1.5)
    L["spire"]({"cael": -34, "mira": -52}[WHO], 120, 30)

if __name__ == "__main__":
    out = sys.argv[1]; still = "--still" in sys.argv; land.reset(); clifftop()
    arm, clip, hold, weapon = hero(); sc = bpy.context.scene
    scale = weapon.matrix_world.to_scale().x
    start, end = (int(v) for v in clip.animation_data.action.frame_range)
    cam = camera(60); n = SECONDS * FPS
    a, b = int(os.environ.get("FIRST", 0)), int(os.environ.get("LAST", n))
    for f in ([int(n * .1), int(n * .36), n - 1] if still else range(a, b)):
        t = f / FPS
        x = start + min(max((t - 1.6) / 1.2, 0), 1) * (end - start)     # in-between frames too, so 30 fps is smooth
        sc.frame_set(int(x), subframe=x - int(x))
        if t < 1.5:
            k = ease(t / 1.5); hold.rotation_euler.z = math.radians(-60)
            aim(cam, mix((-.5, -2.6, .35), (.3, -2.8, 1.65), k), mix((0, 0, .45), (0, 0, 1.55), k), 52)
        else:
            k = ease((t - 1.5) / 2.2); hold.rotation_euler.z = math.radians(-45 - 25 * k)
            # the figure stands right of centre; the left third is left clear for the name and kit
            aim(cam, mix((-.45, -6.0, 1.25), (-.7, -5.5, 1.55), k), mix((-.55, 0, .98), (-.72, 0, .95), k), 49)
        bpy.context.view_layer.update()
        loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose()
        weapon.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
        bpy.context.view_layer.update()
        land.render(f"{out}/{WHO}_{f:04d}", SUN)
    print("DONE", WHO, flush=True)
