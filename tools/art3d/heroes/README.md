# Hero models (work in progress, awaiting the owner's approval of the look)

`python lancer.py out.glb` (Python with `bpy`, numpy, scipy, scikit-image, opencv) builds the Lancer as a rigged Blender model; add `1` for the second gear set.
`rig.py` holds the shared skeleton, body, poses and garment tools. Each hero is separate pieces on one skeleton: `body`, `hair`, `armour`, `cloak`, `weapon`.
Garments are the body's own shape pushed outward, so they fit any body made with `rig.py`.
`preview/` renders a model in Godot with the cel shader (`toon.gdshader`) and ink outline (`ink.gdshader`).
All models, textures and code are original; no downloaded assets and no AI model or image generator.
