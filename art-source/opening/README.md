# Opening: animatic, narrator plan, hero reveals, village props

**Status: draft for the owner's review. PROPOSED, not approved canon** (UE-NAR-01, D045). Nothing here has been imported into or checked in Unreal.

## Rebuild

Python 3.13 with `bpy` 5.3.1, numpy, pillow and opencv-python, plus ffmpeg. CPU only, about five hours for everything at 1080p (about 9 s a frame); renders need about 20 GB of scratch space.
From the repository root; `FRAMES` and `OUT` are any folders outside it (renders are not committed).

```
python tools/art3d/opening/prologue.py $FRAMES
WHO=cael python tools/art3d/opening/heroes.py $FRAMES
WHO=mira python tools/art3d/opening/heroes.py $FRAMES
python tools/art3d/opening/finish.py $FRAMES $OUT      # opening-animatic.mp4, hero-*.mp4, captions .srt, storyboard
python tools/art3d/opening/finish.py $FRAMES $OUT --heroes   # hero reveals only
python tools/art3d/opening/props.py art-source/environment/village $OUT/village-props.png
```

`--still` on `prologue.py` and `heroes.py` renders a few small frames to check a change.

## Storyboard (47 s, 1920x1080, 30 fps)

| Shot | Time | Picture |
|---|---|---|
| `archive` | 0-9 s | The memory tower standing over a village and meadows, slow push in |
| `break` | 9-17 s | One soft flash; the land splits in five and the tower's storeys lift apart |
| `five` | 17-33 s | Five islands, one per account. No faction is named and none is shown as right |
| `gate` | 33-43 s | The town gate wakes. Stand-in: it does not assign the town to a story region |
| title | 43-47 s | Shardbound |

The island colours and emblems are placeholders, not faction designs. The music is the existing `art-source/audio/music/wilds.ogg` as a scratch bed.

Hero reveals (`hero-cael.mp4`, `hero-mira.mp4`, 6 s each): the approved model on a clifftop, a close pass up it, the existing attack clip, then a held pose with name and weapon. No backstory claims. Skipping them must still require an explicit choice.

## Narration

`narration.csv` holds the lines, IDs and timings (seconds from the start of each shot). Captions are the text fallback and stay on with voice.
Every claim is something people in the world already believe (docs/design/story.md, "What their people believe"); nothing about what is hidden.

Voice plan, not started:
1. Owner approves or edits the script.
2. Design three takes of one calm adult narrator with `tools/voices` (Qwen3-TTS VoiceDesign, free, no real person imitated). Not Mira's or Cael's voice.
3. Owner picks one; make each line by cloning it, one file per ID, 48 kHz 16-bit WAV, with transcript and provenance.
4. A person listens to every line; duck music under it.

## Village props (`art-source/environment/village/`)

`SM_Village_Marker` (waypost, about 3.2 m, blank boards) and `SM_Training_Dummy` (about 1.95 m, teal and cream rings; no red, which means danger).
FBX in centimetres, pivot at ground centre, front +X, `UCX_` collision. Material slots are the town's (`M_Timber`, `M_Straw`, `M_ClothCream`, `M_ClothTeal`, `M_Iron`, `M_Gold`, `M_StoneTrim`, `M_CrystalGlow`), using the textures in `../town/`.
`unreal/Scripts/import_town.py` does not pick up this folder yet.

## Provenance

The look follows the direction the owner picked on 2026-12-30: soft open-world (games named as direction only). `land.py` renders, `grade.py` paints; `wild.py` is copied from `tools/art3d/direction/botw`. The owner approved the stills, and the full 1080p30 render (2026-12-31) uses the detailed hero models; the videos are awaiting review.

Shots, props and layout: original work by Claude, built in code in Blender, no image generator. Reused from this repository: the town pieces and textures (see `../environment/town/README.md`), the Mira and Cael models and clips (CC0 base bodies, see `../characters/`), the Alegreya fonts (OFL, `../ui/fonts/`) and the project's own music.
