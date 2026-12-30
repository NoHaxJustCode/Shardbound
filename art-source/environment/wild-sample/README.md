# Open-land look sample (for one Unreal screenshot)

Owner, 2026-12-30: the look of Zelda BotW / TotK, a direction only; nothing copied. `target.png` is the Blender mock-up to match.
Not part of the game: do not change the default map or `Play.cmd`.

- `SM_Wild_*.fbx`: the land, Z up, metres in Blender (import scale as the town's files), colour in **vertex colours** (no textures).
  Import with vertex colours = replace, normals = import (grass and leaves have bent normals on purpose).
- Grass, flowers, leaves: two-sided. `SM_Wild_Cap` is emissive cyan. `SM_Wild_Far`/`Ridge` sit in heavy blue haze.
- Heroes: `unreal/Scripts/import_characters.py`, idle pose. Mira at (-155, 55, 0) yaw 172; Cael at (-130, -75, 0) yaw 188 (cm).
- Camera at (320, 90, 230) looking at (-600, -50, 115), horizontal FOV 67.
- Sun direction towards the sun (0.3, -0.6, 0.7), warm; shade cool blue (sRGB #7187a6), lit (#fff6de), soft-edged two-tone.
- Sky: deep blue at the top to pale cream at the horizon, a few heaped white clouds. Haze colour #b6d3ea from 18 m to 330 m.
