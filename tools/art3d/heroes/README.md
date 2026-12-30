# Hero models: Mira, the Lancer, and Cael, the Blade

**Status: look approved by the owner ("perfect", 2026-12-28), exported.** Game files, import notes and the shader recipe: [art-source/characters/mira](../../../art-source/characters/mira/README.md). They have not judged the animations. Pictures: [the look](pictures/mira-look.jpg), [moves](pictures/mira-moves.jpg), [expressions](pictures/mira-expressions.png).

## Build

Python 3.13 with `bpy` 5.3.1, numpy, scipy, scikit-image, opencv-python and OpenEXR. No GPU needed; about 4 minutes in all.

```
python hero.py            # builds Mira in the rest pose: build/mira.blend
python game.py model      # light meshes, baked textures, skeleton: build/mira_game.blend
python game.py export     # animations and FBX files into art-source/characters/mira
DST=<files>/ python cel.py turn out.png    # loads the FBX files back in and draws them in the approved look
```

Put `WHO=cael` in front of any of these for Cael. **His look is approved too ("yes its good", 2026-12-29)** and exported: [art-source/characters/cael](../../../art-source/characters/cael/README.md). Pictures: [the look](pictures/cael-look.jpg), [moves](pictures/cael-moves.jpg), [expressions](pictures/cael-expressions.png). `HAIR_ONLY=1` builds just his head, for quick work on hair; `STYLE=1` to `3` are haircuts the owner turned down, `4` is the approved one.

`cel.py` also takes `face`, `front` or `back`, and reads `ANIM`, `FRAME`, `YAWS`, `FACE=ALL_Joy`. `check.py` (older, painted light) reads `VIEW=turn,height,width` (195,10,1.6 is close behind her), `AT=x,y,z`, `PX`, `SPP` and `FACE=ALL_Joy`. `source/mira.blend` is the finished rig, to open directly.

| File | What it does |
|---|---|
| `kit.py` | Small mesh toolkit |
| `base.py` | Loads the base body, its weights, expressions and distance field; pose solver with weapon grip |
| `common.py` | Shared: face pictures, clothes grown from the body, cloth, hair clumps |
| `wear.py`, `hair.py` | Mira: clothes, armour, cloth, spear; hair |
| `cael_wear.py`, `cael_hair.py` | Cael: the same |
| `hero.py` | Flat colours and hems; runs the two above |
| `anim.py` | Skeleton, hanging-cloth movement, and the four animations as poses in code |
| `game.py` | Mesh reduction, texture baking, FBX export |
| `cel.py` | **The approved look**: flat colour, one hard shadow, outlines. The Unreal shader should match it |
| `street/` | Draws the approved street behind her |
| `render.py`, `check.py` | The earlier painted look, kept for quick checks |

## Base models and licence

`source/HairSample_Female.glb` (Mira) and `source/HairSample_Male.glb` (Cael) are pixiv's VRoid Studio sample models. They are the original `.vrm` files, renamed.

- Licence: **CC0**, commercial use allowed. It is stated inside each file and on pixiv's [help page](https://vroid.pixiv.help/hc/en-us/articles/4402614652569).
- Downloaded 2026-12-28 from the `vroid` folder of `github.com/madjin/vrm-samples`.
- Used from them: skin, face, eyes, body, skeleton weights. Their hair and clothes are discarded. Outfit, hair, spear and all other textures are original.
- They carry a humanoid skeleton and 41 face shapes (expressions, blinks, mouth), which suits cutscenes and Unreal.

## What the owner rejected, and why

| Version | Verdict |
|---|---|
| Two flat vector sets | Far less detailed than the concept picture |
| Code-built 3D models rendered to sprites (PR 20, still in the Godot game) | "absolutely disgusting" |
| Lancer with the street's drawn texture on her (commit 5baf365) | "still looks extremely off, the character should be smoothed out a bit and be like how persona 5 character look like" |
| Hand-sculpted Lancer (last in commit 164e8c9) | "so low res, no texture shadow etc. Face is also messed up and not anatomically correct" |

So: never sculpt faces or bodies from scratch, and check the face close up before showing anything. The owner chose "Blender only" (no image generator). Asset sites they sent are for learning, not for models to put in the game. itch.io, opengameart.org and devassets.com could not be opened from the cloud machine, so that study is not done.

## Rules for the look

- Direction: how Persona 5 draws its characters. Smooth flat colour, one hard shadow, big sharp hair clumps, bold clean lines. **No grain, scratches or cloth strokes on characters**; the street has those, and the contrast is wanted. Our own designs, never a copy of its characters.
- Slim adult build, small head, narrow jaw. Few large shapes; dark against light so the figure reads from behind.
- Fringe and neck shadows are painted into the skin. Everything else is shaded by the shader.
- The camera is close behind the hero, so the back view matters most.
- Keep the fringe above the eyes, for cutscenes.
- Hair starts close to the real skull, and its black outline is checked first. A round shell with lines cut into it reads as a helmet: the owner called Cael's first hair "terrible". Keep the sides close to the head.
- Resting faces look friendly; stern is an expression ("face is too serious looking").
- Weapon and armour must visibly change the character. Keep them as separate pieces on one skeleton.

## Known limits

- The shader and outlines exist only in Blender so far; the recipe for Unreal is untested.
- Cloth is baked per animation, so it does not react to turning or wind. Small overlaps can show in fast moves.
- Gear swapping is prepared (separate outfit mesh and spear) but there is only one outfit.
- About 140,000 triangles with the weapon, one level of detail.

## Next steps

1. Import this version into Unreal and build the shader from the recipe.
2. Import Cael into Unreal the same way (his README lists what differs).
3. The rest of both kits (W, E, R), dodge, jump, hit, fall, talk, and gestures for cutscenes.
4. A second outfit and spear for gear changes.

## Painted detail and hands (2026-12-30)
Pictures: [full](pictures/detail-full.jpg), [outfits close](pictures/detail-close.jpg), [faces](pictures/detail-faces.jpg).

- `detail.py` paints borders, cords, quilting, seams and motifs, by position on the body in metres, plus the finer eyes, lids, lips and brows. `cloth_picture` makes the hanging cloth, `<who>_<piece>` functions paint worn pieces during `game.py model`. Flat colour only: no grain, noise or scratches.
- `game.py share()` decides how much of the 4096 picture each piece gets. If trim looks jagged, raise its number in `FINE`.
- Fittings (buttons, pleats, lace, tassels, chains, shoulder board, medal) are at the end of `wear.py` and `cael_wear.py`.
- **Wrists.** `base.py grip()` finds the easiest way to hold the weapon near where a pose asks: at most about 64 degrees of forearm roll, 43 of bend and 24 of sideways lean, starting from the frame before so it never jumps. `aim` in a pose says how strictly the weapon's direction is kept. A free hand uses `wrist=(roll, bend, lean)` and lags behind the arm swing.
- **Grip.** `base.py closed()` works out, from the hand's own bones, where a handle rests in the palm and how each finger and the thumb close round it. The handle's place in the palm sets the bone `weapon_r`, so the skeleton, weapon and animations must be exported and imported together.
- Both heroes wear fingerless gloves. `game.py bare()` keeps only the finger and thumb ends of the skin; until 2026-12-30 it removed all of Cael's fingers.
