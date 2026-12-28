# Mira, the Lancer: files for Unreal

Checked by loading these FBX files back into Blender. **Not yet imported into Unreal.** Pictures: [moves](../../../tools/art3d/heroes/pictures/mira-moves.jpg), [expressions](../../../tools/art3d/heroes/pictures/mira-expressions.png). The owner said "Much better" about the previous still; these animations have not been judged yet.

| File | What it is |
|---|---|
| `SK_Mira.fbx` | Head, hair and outfit on one skeleton, about 133,000 triangles. Three meshes: import combined, or separately if outfits will be swapped |
| `SM_Mira_Spear.fbx` | Spear, 9,000 triangles. Attach to bone `weapon_r` with no offset |
| `A_Mira_Idle.fbx` | 3 s loop, spear upright in the right hand |
| `A_Mira_Walk.fbx` | 0.93 s loop, matches 1.26 m/s |
| `A_Mira_Run.fbx` | 0.67 s loop, matches 4.06 m/s |
| `A_Mira_Lance_Attack.fbx` | 1.07 s, plays once from and back to idle. The hit lands at 0.40 s, the pose holds until 0.60 s |
| `T_Mira_*` | `_D` colour (sRGB), `_N` normal (DirectX, green down), `_ORM` occlusion, roughness, metal (turn sRGB off) |

## Importing
- 1 unit = 1 cm, 171 cm tall, faces +X, pivot between the feet. All animations are 30 fps and stay in place (no root motion).
- Import `SK_Mira.fbx` first with **morph targets on**, then the animations onto its skeleton.
- Materials `M_Mira_Face`, `Eyes`, `Body`, `Hair`, `Cloth`, `Gear`, `Spear` match the texture names. `Eyes` needs its alpha (masked or translucent). `Hair` and `Face` have colour only.
- Bones use the UE5 mannequin's names and order, with extra ones: `weapon_r`, and hanging chains `cape0-2`, `front`, `back`, `side`, `sideR`, `tail0`. Bone directions and the rest pose are not identical to the mannequin, so **retarget** shared animations rather than assigning them directly.
- Cape, tunic and ponytail movement is baked into the animations. Physics on those chains can replace it.
- Expressions: 40 morph targets. `ALL_*` whole face, `BRW_*` brows, `EYE_*` eyes (`EYE_Close` blinks), `MTH_A I U E O` for speech.

## Licence
Face, skin and body shape start from pixiv's VRoid sample model HairSample_Female, **CC0** (details in [tools/art3d/heroes](../../../tools/art3d/heroes/README.md)). Outfit, hair, spear, textures and animations are original, made in Blender for this project.
