# Delivering work into the Unreal project

Last updated: 2026-12-28. PROPOSED: not yet tried in the engine.

## Who edits what
- **The machine with the editor** is the only writer of `unreal/Content/` (`.uasset`, `.umap`), one task at a time. These files cannot be merged.
- **Everyone else** delivers source files into `art-source/`, plus a short note in the same folder on what each is, how it was made and its license. The editor machine imports them.
- C++ and config in `unreal/Source` and `unreal/Config` are text and go through normal branches. Say so if it was not compiled.

## Seen from eye level
The camera is third-person, close behind the hero (D044). Art is seen up close and from the side, not only from above:
- Finish every visible face: undersides of eaves and beams, ceilings, the backs of props.
- Characters are mostly seen from behind, so the back, hair and weapon carry the look. Faces need detail for cutscenes.
- Doors at least 1.2 m wide and 2.4 m high, ceilings at least 3 m, so the camera fits indoors.
- The world needs a horizon: something to see beyond the playable edge.

## Folders
```
art-source/characters/<name>/   model, textures, animations, note
art-source/environment/<set>/
art-source/audio/{voice,sfx,music}/
unreal/Content/Shardbound/{Characters,Environment,Effects,Cinematics,Audio,UI,Maps}/
```

## Formats and scale
- Models and animations: FBX, one animation per file. Textures: PNG, power-of-two sizes. Audio: 48 kHz 16-bit WAV.
- 1 unit = 1 cm, Z up, characters face +X, pivot between the feet. A human adult is about 175 cm. Apply all transforms before export.
- Humanoid skeleton: match the bone names and hierarchy of Unreal's UE5 mannequin (`SK_Mannequin`), so animations can be shared. One skeleton for all humanoids unless a body truly differs.
- Poly and texture budgets: not set yet. Look: stylised anime, original designs only (D032).

## Names
`SM_` static mesh, `SK_` skeletal mesh, `A_` animation, `T_` texture (`_D` colour, `_N` normal), `M_`/`MI_` material, `NS_` effect, `LS_` cutscene, `S_` sound. Example: `A_Mira_Dodge`.

## Large files
Proposed: Git LFS for `.uasset`, `.umap`, `.fbx`, `.png` and `.wav` under `unreal/` and `art-source/`. GitHub's free plan includes 10 GiB of LFS storage and 10 GiB of bandwidth a month, and bills beyond that if a payment method allows it ([billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)). **Ask the owner before enabling it**, and suggest a $0 budget for LFS. Commit no large binaries until then.
