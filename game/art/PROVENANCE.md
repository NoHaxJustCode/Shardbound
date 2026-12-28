# Art provenance

All pictures here are original work made for this project by Claude (Anthropic) on 2026-12-28. Status: **provisional playtest art**, not approved final designs or canon.

| File | Shows | How it was made |
|---|---|---|
| `lancer.webp`, `blade.webp` | The two prototype kits, 16 frames each (4 rest, 8 run, 4 strike) | 3D models written as code in `tools/art3d/fighters.py`, drawn by `sprites.py` |
| `sentinel.webp` | The stone guardian, 16 frames (4 rest, 8 walk, 2 wind-up, 2 slam) | `tools/art3d/guardian.py`, drawn by `sprites.py` |
| `floor.webp` | Arena floor, with no obstacles in it | `tools/art3d/env.py` (`floor`) |
| `ruins.webp` | Outer walls and the ruins beyond them, clear in the middle | `tools/art3d/env.py` (`surround`) |
| `pillar.webp`, `ledge.webp`, `rock.webp`, `house.webp`, `hall.webp` | Obstacles, one picture each, because some are removed between zones | `tools/art3d/env.py` |
| `moth.svg` | The pet | Hand-written vector shapes |

The models are rendered with Blender 5.3 (the `bpy` package) and turned into painted, inked pictures by `tools/art3d/paint.py`. Rebuild with `tools/art3d/build.sh`.

- No third-party models, textures, brushes or pictures were used, no AI image generator, and nothing was traced.
- The owner supplied a concept picture on 2026-12-28 as a guide to mood, palette and layout. None of its pixels are used.
