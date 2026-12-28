# Town corner: source files for Unreal

Original work by Claude, built in code (`tools/art3d/world/unreal.py`, Blender 5.0). Paint is baked from procedural materials using
CC0 stone scans from [Poly Haven](https://polyhaven.com) (`rock_boulder_dry`, `seaside_rock`). Draft look. **Not yet imported into Unreal.**

| File | What | Notes |
|---|---|---|
| `SM_House_Shell` | Walk-in house, 8 x 10 m, two 3 m storeys, door 1.2 x 2.4 m, open stairs, real window holes | 39 `UCX_` boxes and a stair ramp |
| `SM_House_Interior` | Kitchen (hearth, table, shelves) and attic (bed, chest, candle) | Same origin as the shell |
| `SM_House_Roof` | Tiled roof, separate so it can be hidden or faded indoors | No collision |
| `SM_Gate` | Walled-up gate, side walls, banner, crystals, ivy | |
| `SK_Guardian`, `A_Guardian_{Idle,Walk,Slam}` | Stone guardian, faces +X, one rigid bone per stone | Own skeleton, 30 fps scene rate |
| `SM_Stall`, `Barrel`, `Crate`, `Lamp`, `Tree`, `Goat`, `Laundry`, `Paving_4m` | Props and a 4 m paving tile | Goat and laundry do not move yet |

## Importing
- FBX in centimetres, pivot at ground centre. The house's front door faces Blender -Y, which should arrive as Unreal +Y: check on import.
- Textures: assign `T_<name>_D` to material `M_<name>`. `T_<name>_N` (where present) is already in Unreal's green-down convention.
- `M_Leaf*` slots are plain colour, two-sided. `M_CrystalGlow`, `M_LampGlow`, `M_Amber` and `M_Eye` should be emissive. Add the lamp lights in the engine.
- Colour textures are 256-colour PNGs to keep the repo small.

## Known gaps
No LODs or roughness maps. The house has no door leaf or interior lights. No ink-outline or toon shader yet. Collision and walking are untested in the engine.
