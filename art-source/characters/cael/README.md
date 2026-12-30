# Cael, the Blade: files for Unreal

**The owner approved this look ("yes its good", 2026-12-29).** Checked by loading these FBX files back into Blender; not imported into Unreal yet. Pictures: [the look](../../../tools/art3d/heroes/pictures/cael-look.jpg), [moves](../../../tools/art3d/heroes/pictures/cael-moves.jpg), [expressions](../../../tools/art3d/heroes/pictures/cael-expressions.png). The owner has not judged the animations.
**Update 2026-12-30.** The owner asked for more detail in outfits and faces and for natural wrists, on this approved look; they have not judged the result yet. Pictures: [full](../../../tools/art3d/heroes/pictures/detail-full.jpg), [outfits close](../../../tools/art3d/heroes/pictures/detail-close.jpg), [faces](../../../tools/art3d/heroes/pictures/detail-faces.jpg). File names, material names, bones, morph targets, clip lengths, speeds and hit times are the same as before, so **reimport every file in this folder over the old ones** (mesh, weapon, animations and textures together: the texture layout changed). `Cloth_D` and `Gear_D` are now 4096 pixels, `Face_D` 2048 and `Eyes_D` 4096 x 2048; keep them at full size, with mipmaps, because the trim is painted in them. Checked in Blender only.


| File | What it is |
|---|---|
| `SK_Cael.fbx` | Head, hair and outfit on one skeleton, about 138,000 triangles. Three meshes: import combined, or separately if outfits will be swapped |
| `SM_Cael_Sword.fbx` | Sword, 2,400 triangles. Attach to bone `weapon_r` with no offset |
| `A_Cael_Idle.fbx` | 3 s loop, sword low in the right hand |
| `A_Cael_Walk.fbx` | 1.0 s loop, matches 1.28 m/s |
| `A_Cael_Run.fbx` | 0.67 s loop, matches 4.34 m/s |
| `A_Cael_Slash_Attack.fbx` | 1.0 s, plays once from and back to idle. One cut from over the right shoulder down to the left. The hit lands at 0.37 s, the pose holds until 0.57 s |
| `T_Cael_*` | `_D` flat colour (sRGB). `_ORM` occlusion, roughness, metal (turn sRGB off), only for Gear and Sword. No normal maps, on purpose |

## Importing

Everything in [Mira's notes](../mira/README.md) applies: units, facing, import settings, shader, outlines, ink pass and ground shadow. The shade edges and tints are the same too. What differs:

- **Sword instead of Spear.** The material is `M_Cael_Sword` and uses the same row of the shade table as `Spear`, including the steel glint. `unreal/Scripts/import_characters.py` looks for the part name `Spear` in two places (`SHADE` and the `_ORM` glint), so both need `Sword` as well.
- **His own skeleton.** Same mannequin bone names, but he is about 181 cm (188 cm with hair), so his proportions differ. The hanging chains are `capeL0-2`, `capeR0-2` (the coat's two tails) and `scarf0`. He has none of Mira's `cape`, `front`, `back`, `side` or `tail` chains. Import `SK_Cael` with a new skeleton, and his animations onto that.
- **40 morph targets**, Mira's 39 plus **`ALL_Serious`**. His resting face is calm with a slight smile (the owner's choice). Set `ALL_Serious` to 1 in fights and heavy scenes.
- **The hair's shadow on his face is painted for this haircut.** A new haircut needs a new `T_Cael_Face_D`.

## Licence

Face, skin and body shape start from pixiv's VRoid sample model HairSample_Male, **CC0** (details in [tools/art3d/heroes](../../../tools/art3d/heroes/README.md)). Outfit, hair, sword, textures and animations are original, made in Blender for this project.
