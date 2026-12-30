"""Hero reveal shots for the choice screen, one per preview hero: the approved models and looks, nothing new designed.
    WHO=cael|mira python heroes.py <out_dir> [--still]
0-1.5 s close pass up the hero, 1.5-3 s the weapon swing from the front, then a held choice pose."""
import sys, os, math
import bpy
from mathutils import Vector, Matrix
from kit import *
sys.path.insert(0, ROOT + "/tools/art3d/heroes")
argv, sys.argv = sys.argv, ["heroes", "-", "-"]   # cel reads two arguments when it loads
import cel
sys.argv = argv

WHO = os.environ.get("WHO", "cael"); SECONDS = 6
ATTACK = {"cael": "Slash_Attack", "mira": "Lance_Attack"}[WHO]
os.environ["ANIM"] = ATTACK

if __name__ == "__main__":
    out = sys.argv[1]; still = "--still" in sys.argv; reset()
    before = set(bpy.data.objects)
    arm, hold = cel.hero(line=.0022, sun=(-.55, -.62, .56))
    weapon = next(o for o in bpy.data.objects if o not in before and o.type == "MESH" and o.parent == hold)
    scale = weapon.matrix_world.to_scale().x; sc = bpy.context.scene
    clip = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o != arm)
    start, end = (int(v) for v in clip.animation_data.action.frame_range)
    cam = camera(70); n = SECONDS * FPS
    for f in ([int(n * .1), int(n * .36), n - 1] if still else range(n)):
        t = f / FPS
        x = start + min(max((t - 1.6) / 1.2, 0), 1) * (end - start)     # in-between frames too, so 30 fps is smooth
        sc.frame_set(int(x), subframe=x - int(x)); bpy.context.view_layer.update()
        loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose()
        weapon.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
        if t < 1.5:
            k = ease(t / 1.5); hold.rotation_euler.z = math.radians(-60)
            aim(cam, mix((-.5, -2.6, .35), (.3, -2.8, 1.65), k), mix((0, 0, .45), (0, 0, 1.55), k), 60)
        else:
            k = ease((t - 1.5) / 2.2); hold.rotation_euler.z = math.radians(-45 - 25 * k)
            # the figure stands right of centre; the left third is left clear for the name and kit
            aim(cam, mix((-.45, -6.0, .85), (-.7, -5.5, 1.15), k), mix((-.55, 0, .95), (-.72, 0, .93), k), 51)
        render(f"{out}/{WHO}_{f:04d}.png", *((960, 540) if still else (W, H)))
    print("DONE", WHO, flush=True)
