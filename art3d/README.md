# 3D world art (work in progress, look not approved)

Original models built in code with Blender 5.0 (`bpy==5.0.1`, Python 3.11; also needs numpy, scipy, shapely, opencv-python-headless, OpenEXR, pillow).

## What is here
- `models/*.glb`: guardian (clips `idle`, `walk`, `slam`), arch, wall, ledge, pillar, floor centrepiece, banner, crystal. Metres, glTF Y up.
- `previews/town-corner-draft.png`: draft Blender render of the opening town corner (960x540, 16 samples). Not yet shown to or approved by the owner.
- Source: `tools/art3d/world/` (`kit.py` materials and render, `arena.py`, `guardian.py`, `town.py`, `export.py`).

## Rebuild
Stone scans are CC0 from [Poly Haven](https://polyhaven.com) and are not in the repo. Download the 2k JPG `diff` and `nor_gl` maps of
`rock_boulder_dry` and `seaside_rock` into a folder as `<name>_diff.jpg` and `<name>_nor_gl.jpg`, then:

    export WORLD_TEX=<folder>
    python tools/art3d/world/export.py art3d/models guardian      # or pillar|ledge|arch|wall|floor|banner|crystal
    python tools/art3d/world/town.py out.exr 1920 40              # add any 5th argument for evening
    python tools/art3d/world/finish.py out.exr out.png            # add any 3rd argument for evening

## Taking it into Unreal
Import the `.glb` files through Unreal's glTF (Interchange) importer, which converts metres to centimetres.

**Untested: none of these has been opened in Unreal or Godot.** Known gaps:
- Only colour is baked. No normal, roughness or occlusion maps, so relief and the ink outline must be done in the engine.
- Foliage, cloth, metal, crystal and glow parts use flat colour materials. The banner lost its cloth weave.
- The guardian is 43 separate meshes with keyframed movement, not a skinned skeleton. Check how the importer treats it; merging into a skeletal mesh is likely needed.
- No collision meshes or LODs. Scale, naming and format rules are in `docs/technical/unreal-delivery.md`; these files were not checked against them.
- The town scene (house, stall, goat, tree, lamps) renders in Blender but is not exported yet.

## Next
1. Owner judges the town-corner look. 2. Export town pieces. 3. Import test in Unreal. 4. Build town to `docs/unreal/town.md` sizes.
