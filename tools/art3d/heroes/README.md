# Hero models: Mira, the Lancer (version 5)

**Status: unfinished, and the owner has not approved the look.** This is the first version whose face and body hold up close. Pictures: [face](pictures/lancer-v5-face.png), [full figure](pictures/lancer-v5-full.png).

## Build

Python 3.13 with `bpy` 5.3.1, numpy, scipy, scikit-image, opencv-python and OpenEXR. No GPU needed.

```
python mira.py                 # about 1 minute; writes build/mira.blend and build/pose.npz
python render.py face full     # about 3 minutes; also accepts body. SPP=samples, PX=size
```

`source/mira-v5.blend` is that same result, to open directly in Blender.

| File | What it does |
|---|---|
| `kit.py` | Small mesh toolkit |
| `base.py` | Loads the base body, its skeleton weights and distance field; pose solver with two-handed weapon grip |
| `wear.py` | Clothes grown outward from the skin, armour, belts, boots, simulated cape and tunic panels, spear |
| `hair.py` | Hair locks laid over the skull, ponytail |
| `mira.py` | Pose, materials, embroidery textures, cloth simulation; runs the files above |
| `render.py` | Cycles light passes, then two-tone light, violet shade and brown ink lines |

## Base models and licence

`source/HairSample_Female.glb` (Mira) and `source/HairSample_Male.glb` (meant for Cael, the Blade; not used yet) are pixiv's VRoid Studio sample models. They are the original `.vrm` files, renamed.

- Licence: **CC0**, commercial use allowed. It is stated inside each file and on pixiv's [help page](https://vroid.pixiv.help/hc/en-us/articles/4402614652569).
- Downloaded 2026-12-28 from the `vroid` folder of `github.com/madjin/vrm-samples`.
- Used from them: skin, face, eyes, body, skeleton weights. Their hair and clothes are discarded. Outfit, hair, spear and all other textures are original.
- They carry a humanoid skeleton and 41 face shapes (expressions, blinks, mouth), which suits cutscenes and Unreal.

## What the owner rejected, and why

| Version | Verdict |
|---|---|
| Two flat vector sets | Far less detailed than the concept picture |
| Code-built 3D models rendered to sprites (PR 20, still in the Godot game) | "absolutely disgusting" |
| Hand-sculpted Lancer (last in commit 164e8c9) | "so low res, no texture shadow etc. Face is also messed up and not anatomically correct" |

So: never sculpt faces or bodies from scratch, and check the face close up before showing anything. The owner chose "Blender only" (no image generator). Asset sites they sent are for learning, not for models to put in the game. itch.io, opengameart.org and devassets.com could not be opened from the cloud machine, so that study is not done.

## Rules for the look

- Direction: the owner's concept picture (painted anime, clean outlines). It is a guide only; never use its pixels or copy its characters.
- Sun (-0.42, 0.80, 0.42), Y up and Z towards the camera; warm light, blue-violet shade. Camera about 40 degrees above the ground. Agreed with the world art work.
- Thin warm brown outline (about #2A2230), heavier on the silhouette than inside.
- From the game camera the face must show: head tipped up, fringe above the eyes.
- Weapon and armour must visibly change the character. Keep them as separate pieces on one skeleton.

## Known faults in version 5

- Boots: broken bits at the toe tips, worst on the back foot. Leggings poke out in spikes at the boot cuffs.
- Hands: a thumb of the glove sticks out; the grip needs checking close up.
- Tunic front crumples at the hem, right side panel bunches up. Cape is mostly hidden behind her.
- Stray line on the chest left of the strap. Hair is cut roughly around the ears.
- `mira.py` bakes the pose into the meshes, so the `.blend` has **no skeleton, no face shapes and no animation**.

## Next steps

1. Fix the faults above, then show the owner the face close up and the full figure beside their picture. Get a yes before making anyone else.
2. Export the rest pose for Unreal: keep the skeleton, weights and 41 face shapes, bake the materials to textures, reduce triangles (hair alone is about 81,000 faces). Settle skeleton, scale and file format with the Unreal work first.
3. Animations for Mira and Cael: idle, walk, run, Q, W, E, R, hit, fall, talk, plus gestures for cutscenes.
4. Cael from the male base, then gear sets.
