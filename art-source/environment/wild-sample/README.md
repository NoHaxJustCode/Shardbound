# Open-land look sample (Unreal screenshot and speed test)

Owner, 2026-12-30: the Zelda BotW / TotK look (direction only, nothing copied) is approved; the first Unreal shot was
"too barren and empty / lowres". `target.png` is the fuller Blender mock-up to match. Still not part of the game.

- `SM_Wild_P_<name>.fbx`: one mesh each, **place as instances** (HierarchicalInstancedStaticMesh).
  `placement.json`: `name -> [[x, y, z, yaw, scale, scale_z], ...]`, Unreal cm and degrees (x/y scale = scale).
  Keys `town:<mesh>` are the existing town meshes (`art-source/environment/town/SM_<mesh>.fbx`).
- Every other `SM_Wild_*.fbx` is placed once at the origin, as before. Colour is in vertex colours. Normals = import.
  Two-sided: grass, tuft, flower, tree, pine, bush, bird. Emissive cyan: `Cap`, `Shard`.
- No cast shadow: grass, tuft, flower, bird.
- Heroes, camera, sun and colours are as before: Mira (-155, 55, 0) yaw 172; Cael (-130, -75, 0) yaw 188; camera
  (320, 90, 230) to (-600, -50, 115), horizontal FOV 67; sun towards (0.3, -0.6, 0.7); shade #7187a6, lit #fff6de.
- Haze #b6d3ea, from 22 m to 380 m, at most 80 %. Mountains reach 320 m and must not be clipped or fully hidden.
