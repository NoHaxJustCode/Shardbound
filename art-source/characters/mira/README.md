# Mira, the Lancer: files for Unreal

**The owner approved this look ("perfect", 2026-12-28).** Checked by loading these FBX files back into Blender; this version has not been imported into Unreal yet. Pictures: [the look](../../../tools/art3d/heroes/pictures/mira-look.jpg), [moves](../../../tools/art3d/heroes/pictures/mira-moves.jpg), [expressions](../../../tools/art3d/heroes/pictures/mira-expressions.png). The owner has not judged the animations.
**Update 2026-12-30.** The owner asked for more detail in outfits and faces and for natural wrists, on this approved look; they have not judged the result yet. Pictures: [full](../../../tools/art3d/heroes/pictures/detail-full.jpg), [outfits close](../../../tools/art3d/heroes/pictures/detail-close.jpg), [faces](../../../tools/art3d/heroes/pictures/detail-faces.jpg). File names, material names, bones, morph targets, clip lengths, speeds and hit times are the same as before, so **reimport every file in this folder over the old ones** (mesh, weapon, animations and textures together: the texture layout changed). `Cloth_D` and `Gear_D` are now 4096 pixels, `Face_D` 2048 and `Eyes_D` 4096 x 2048; keep them at full size, with mipmaps, because the trim is painted in them. Checked in Blender only.


| File | What it is |
|---|---|
| `SK_Mira.fbx` | Head, hair and outfit on one skeleton, about 130,000 triangles. Three meshes: import combined, or separately if outfits will be swapped |
| `SM_Mira_Spear.fbx` | Spear, 10,000 triangles. Attach to bone `weapon_r` with no offset |
| `A_Mira_Idle.fbx` | 3 s loop, spear upright in the right hand |
| `A_Mira_Walk.fbx` | 0.93 s loop, matches 1.26 m/s |
| `A_Mira_Run.fbx` | 0.67 s loop, matches 4.06 m/s |
| `A_Mira_Lance_Attack.fbx` | 1.07 s, plays once from and back to idle. The hit lands at 0.40 s, the pose holds until 0.60 s |
| `T_Mira_*` | `_D` flat colour (sRGB). `_ORM` occlusion, roughness, metal (turn sRGB off), only for Gear and Spear. **There are no normal maps any more, on purpose** |

## Importing
- 1 unit = 1 cm, 171 cm tall, faces +X, pivot between the feet. All animations are 30 fps and stay in place (no root motion).
- Import `SK_Mira.fbx` first with **morph targets on**, then the animations onto its skeleton.
- Materials `M_Mira_Face`, `Eyes`, `Body`, `Hair`, `Cloth`, `Gear`, `Spear` match the texture names. `Eyes` needs its alpha (masked or translucent). Delete the old `_N` textures and materials when re-importing.
- Bones use the UE5 mannequin's names and order, with extra ones: `weapon_r`, and hanging chains `cape0-2`, `front`, `back`, `side`, `sideR`, `tail0`. Bone directions and the rest pose are not identical to the mannequin, so **retarget** shared animations rather than assigning them directly.
- Cape, tunic and ponytail movement is baked into the animations. Physics on those chains can replace it.
- Expressions: 39 morph targets. `ALL_*` whole face, `BRW_*` brows, `EYE_*` eyes (`EYE_Close` blinks), `MTH_A I U E O` for speech.

- Import settings that matter: **normals = import normals** (the tunic's are bent on purpose, so no islands of shade appear on her chest) and **vertex colours = replace** (they carry the line thickness).

## The look: what the shader must do

`tools/art3d/heroes/cel.py` draws this look in Blender and is the reference. The recipe below is written for Unreal but **has not been built or tested there**.

**1. Flat colour, one hard shadow.** Unlit material, so no other light, reflection or normal map touches it.

- `sun` = direction **towards** the sun. The `SkyAtmosphereLightDirection` node gives it if the sun is marked as an atmosphere light. Check the sign.
- `shade = dot(VertexNormalWS, sun) < edge`. A hard step, no gradient.
- Result: `D` where lit. In shade, `D * tint`, or for skin `min(D, tint)`, because the fringe and neck shadows are already painted into the skin picture and must not darken twice.

| Material | edge | shade tint (sRGB) |
|---|---|---|
| Face | -0.12 | `#c98f88`, min |
| Body | 0.05 | `#c98f88`, min |
| Hair | 0.02 | `#7d86a8`, multiply |
| Cloth | -0.06 | `#8f88ab`, multiply |
| Gear, Spear | 0.10 | `#857fa3`, multiply |
| Eyes | none | always flat, masked by alpha |

- Steel glint, Gear and Spear only: where `ORM.b > 0.5` and `ORM.g < 0.275` and `dot(N, normalize(toCamera + sun)) > 0.955`, multiply by (1.9, 1.85, 1.75).
- Standing in a building's shadow: an unlit material does not receive shadows. Trace from her chest to the sun and fade a parameter that moves every `edge` up to 1, so all of her goes into shade.
- Exposure and tone mapping still change unlit colours. Adjust one brightness parameter until `#e6dcc8` (tunic) reads as that on screen.

**2. Outlines.** A second copy of the mesh, pushed out along its normals, showing only its back faces.

- Unlit, masked, two sided, colour `#15131a`. Set it as the **overlay material** on the mesh and on the spear.
- World position offset = `VertexNormalWS * thickness * VertexColor.r`. Red is 0 on eyes and mouth, 0.7 on the face, and fades out at the hair tips.
- Opacity mask = 1 on back faces only (`TwoSidedSign` below 0).
- Thickness in the approved pictures: 0.11 cm with the face filling the screen, 0.4 to 0.5 cm for the whole body at 3.5 to 4 m. Scale it with camera distance, about `0.12 cm per metre`, between 0.1 and 0.8 cm.
- The silhouette is about 1.5 pixels heavier than the lines inside. Optional: a post-process edge on her custom depth stencil.

**3. The town's ink pass must skip her.** `M_InkOutline` would add a second set of lines. Give her a custom depth stencil value and leave those pixels alone. No paper grain on her either.

**4. Shadow on the ground.** Keep her casting a normal sharp shadow; it is what ties her to the street.

## Licence
Face, skin and body shape start from pixiv's VRoid sample model HairSample_Female, **CC0** (details in [tools/art3d/heroes](../../../tools/art3d/heroes/README.md)). Outfit, hair, spear, textures and animations are original, made in Blender for this project.
