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

## The drawn look (approved by the owner, 2026-12-28)

The textures are now drawn by code (`tools/art3d/world/drawn.py`) in natural colours, and the pieces carry more
lived-in detail (`dress.py`). Names, slots, pivots and placement are unchanged. `ClothRed` is now a muted blue,
because red is kept for danger. Delete `Content/Shardbound/Environment/Town` before the next import.

**Textures alone do not give the look.** The engine also has to add these. None of this has been tried in Unreal.

1. **Ink outlines:** a post-process material, blendable location "before tonemapping", with a Custom node (below).
   Connect SceneTexture nodes for PostProcessInput0, SceneDepth and WorldNormal to unused inputs so they are bound.
2. **One hard shadow with a cool tint, warm light:** a sharp directional light with a warm colour and a cool sky light
   first; a toon step in post-process only if that is too soft. Roughness 1 on the town materials, so nothing shines.
3. **Sky:** the engine's sky and clouds are enough to start; drawn clouds later.

```hlsl
// Inputs: UV (ScreenPosition, ViewportUV), Width = line width in pixels (about 1.2). Output: float3.
float2 px = View.ViewSizeAndInvSize.zw * Width;
float3 col = SceneTextureLookup(UV, 14, false).rgb;              // PostProcessInput0
float d = SceneTextureLookup(UV, 1, false).r;                     // SceneDepth, cm
float3 n = SceneTextureLookup(UV, 8, false).rgb;                  // WorldNormal
float2 o[4] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1) };
float inv = 0, fold = 0;
for (int i = 0; i < 4; i++) {
    float2 q = UV + o[i] * px;
    inv += 1.0 / SceneTextureLookup(q, 1, false).r;
    fold = max(fold, length(SceneTextureLookup(q, 8, false).rgb - n));
}
float edge = max(step(0.006, abs(inv - 4.0 / d) * 100.0), step(0.5, fold) * step(d, 3000.0));
edge *= 1.0 - smoothstep(2500.0, 4500.0, d);                      // lines fade far away
return lerp(col, float3(0.024, 0.016, 0.012), edge * 0.9);
```

### Far houses (suggested; the game does not place them yet)

Without them the square ends in empty sky. Unreal centimetres, `(x, y, yaw)`, A and B alternating: far end
`x = 2700..3000, y = -1650 + 640 i, yaw 90`; both sides `x = -1500 + 700 i, y = +/-2150..2270, yaw 0`; near end
`x = -2300, y = -1600 + 650 i, yaw 90` (i = 0..5). `SM_Backdrop_Hills` at `(200, 0)`. The exact list is in
`tools/art3d/styles/preview.py`.
