# Hero models: Mira, the Lancer

**Status: rigged, animated and exported.** Game files and import notes: [art-source/characters/mira](../../../art-source/characters/mira/README.md). The owner liked the direction ("Much better", 2026-12-28); they have not judged the animations yet. Pictures: [moves](pictures/mira-moves.jpg), [expressions](pictures/mira-expressions.png).

## Build

Python 3.13 with `bpy` 5.3.1, numpy, scipy, scikit-image, opencv-python and OpenEXR. No GPU needed; about 4 minutes in all.

```
python mira.py            # builds her in the rest pose: build/mira.blend
python game.py model      # light meshes, baked textures, skeleton: build/game.blend
python game.py export     # animations and FBX files into art-source/characters/mira
python check.py sheet Run 0 5 10    # loads the FBX files back in and draws those frames
```

`check.py` reads `VIEW=turn,height,width` (195,10,1.6 is close behind her), `AT=x,y,z`, `PX`, `SPP` and `FACE=ALL_Joy`. `source/mira.blend` is the finished rig, to open directly.

| File | What it does |
|---|---|
| `kit.py` | Small mesh toolkit |
| `base.py` | Loads the base body, its weights, expressions and distance field; pose solver with weapon grip |
| `wear.py`, `hair.py` | Clothes, armour, simulated cloth, spear; hair |
| `mira.py` | Materials and embroidery; runs the two above |
| `anim.py` | Skeleton, hanging-cloth movement, and the four animations as poses in code |
| `game.py` | Mesh reduction, texture baking, FBX export |
| `render.py`, `check.py` | Painted-anime pictures: two-tone light, violet shade, brown ink |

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
- Sun (-0.42, 0.80, 0.42), Y up and Z towards the camera; warm light, blue-violet shade. Agreed with the world art work. The camera is now third person, close behind the hero (owner, 2026-12-28), so the back view matters most.
- Thin warm brown outline (about #2A2230), heavier on the silhouette than inside.
- Keep the fringe above the eyes, for cutscenes.
- Weapon and armour must visibly change the character. Keep them as separate pieces on one skeleton.

## Known limits

- The painted shading and ink lines in the pictures come from `render.py`. Unreal needs its own toon material and outline to look like them.
- Cloth is baked per animation, so it does not react to turning or wind. Small overlaps can show in fast moves.
- Gear swapping is prepared (separate outfit mesh and spear) but there is only one outfit.
- 133,000 triangles, one level of detail.

## Next steps

1. Import into Unreal, make the toon material, see her from the third-person camera.
2. Cael, the Blade, from the male base with the same scripts.
3. The rest of both kits (W, E, R), dodge, jump, hit, fall, talk, and gestures for cutscenes.
4. A second outfit and spear for gear changes.
