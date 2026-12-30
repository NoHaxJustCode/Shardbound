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

from quality import HERO_SECONDS, sample_frames
WHO = os.environ.get("WHO", "cael"); SECONDS = HERO_SECONDS
ATTACK = {"cael": "Slash_Attack", "mira": "Lance_Attack"}[WHO]
os.environ["ANIM"] = ATTACK

if __name__ == "__main__":
    out = sys.argv[1]; still = "--still" in sys.argv; sample = "--sample" in sys.argv
    if still and sample: raise ValueError("Choose --still or --sample")
    reset()
    if still: out = os.path.join(out, "preview")
    if sample: out = os.path.join(out, "quality-check")
    os.makedirs(out, exist_ok=True)
    before = set(bpy.data.objects)
    arm, hold = cel.hero(line=.0028, sun=(-.55, -.62, .56))
    weapon = next(o for o in bpy.data.objects if o not in before and o.type == "MESH" and o.parent == hold)
    scale = weapon.matrix_world.to_scale().x; sc = bpy.context.scene
    clip = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o != arm)
    start, end = (float(v) for v in clip.animation_data.action.frame_range)
    cam = camera(70); n = SECONDS * FPS
    for f in ([int(n * .1), int(n * .36), n - 1] if still else sample_frames(WHO) if sample else range(n)):
        t = f / FPS
        pose_frame = start + min(max((t - 1.6) / 1.2, 0), 1) * (end - start)
        frame = math.floor(pose_frame)
        sc.frame_set(frame, subframe=pose_frame - frame); bpy.context.view_layer.update()
        if t < 1.5:
            k = ease(t / 1.5); hold.rotation_euler.z = math.radians(-60)
            aim(cam, mix((-.5, -2.6, .35), (.3, -2.8, 1.65), k), mix((0, 0, .45), (0, 0, 1.55), k), 60)
        else:
            k = ease((t - 1.5) / 2.2); hold.rotation_euler.z = math.radians(-45 - 25 * k)
            # the figure stands right of centre; the left third is left clear for the name and kit
            aim(cam, mix((-.45, -6.0, .85), (-.7, -5.5, 1.15), k), mix((-.55, 0, .95), (-.72, 0, .93), k), 51)
        # Resolve the pose after the presentation root rotates, not one frame behind.
        bpy.context.view_layer.update()
        loc, q, _ = (arm.matrix_world @ arm.pose.bones["weapon_r"].matrix).decompose()
        weapon.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
        render(f"{out}/{WHO}_{f:04d}.png", *((640, 360) if still else (W, H)), samples=6 if still else SAMPLES)
    print("DONE", WHO, flush=True)
