# Town corner: source files for Unreal

Original work by Claude, built in code (`tools/art3d/world/unreal.py`, Blender 5.0). Paint is baked from procedural materials using
CC0 stone scans from [Poly Haven](https://polyhaven.com) (`rock_boulder_dry`, `seaside_rock`). Draft look. **Not yet imported into Unreal.**

| File | What | Notes |
|---|---|---|
| `SM_House_Shell` | Walk-in house, 8 x 10 m, door 1.2 x 2.4 m, stairs, window holes, door standing open | Ground storey is 3.5 m (town plan says 3 m) to give a following camera room. `UCX_` collision |
| `SM_House_Interior` | Ceiling beams are in the shell; hearth, table, dresser, shelves, stores, attic bed, desk and toys | Same origin as the shell |
| `SM_House_Roof` | Tiles outside, boards, rafters and tie beams inside | Keep visible indoors now the camera is at eye level |
| `SM_Gate` | Walled-up gate, side walls, banner, crystals, ivy | |
| `SM_Backdrop_House_A`, `_B` | Houses to close the far end of streets | |
| `SM_Backdrop_Hills` | Ground disc and wooded hills to 140 m. Centre it on the town | No collision. Use the engine's sky and clouds |
| `SK_Guardian`, `A_Guardian_{Idle,Walk,Slam}` | Stone guardian, faces +X, one rigid bone per stone | |
| `SM_Stall`, `Barrel`, `Crate`, `Lamp`, `Tree`, `Goat`, `Laundry`, `Paving_4m` | Props and a 4 m paving tile | Goat and laundry do not move yet |

## Importing
- **Delete `Content/Shardbound/Environment/Town` first.** `import_town.py` keeps materials that already exist, so old ones would stay.
- Every material slot `M_<name>` has `T_<name>_D` (and often `_N`, green-down) except `M_LampGlow` and `M_CrystalGlow`, which the script makes emissive.
  The guardian uses `T_Guardian_*`. Textures tile in world units, so keep the textures' wrap mode on.
- **Make `M_Cloth*`, `M_Petal` and `M_Leaf*` two-sided**; the script does this only for leaves.
- If surfaces still look flat, check that normals are connected and add ambient occlusion or Lumen: no lighting is baked into these textures.
- FBX in centimetres, pivot at ground centre. Suggested far houses: past each street end, 15 to 25 m out, gable end or front towards the player.

## Known gaps
No LODs or roughness maps. No ink-outline or toon shader. The attic has no ceiling collision. The previews in `art3d/previews/*eye.png` are Blender renders, not the engine.
