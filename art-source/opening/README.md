# Opening: animatic, narrator plan, hero reveals, village props

**Status: draft for the owner's review. PROPOSED, not approved canon** (UE-NAR-01, D045). Nothing here has been imported into or checked in Unreal.

## Rebuild

Python 3.13 with `bpy` 5.3.1, numpy, pillow and opencv-python, plus ffmpeg and ffprobe on PATH. CPU capable; 1440p/30fps production renders are substantially longer and require more disk space than the old draft. The previous five-minute figure does not apply.
From the repository root; `FRAMES` and `OUT` are any folders outside it (renders are not committed).

```
python tools/art3d/opening/prologue.py $FRAMES
WHO=cael python tools/art3d/opening/heroes.py $FRAMES
WHO=mira python tools/art3d/opening/heroes.py $FRAMES
python tools/art3d/opening/finish.py $FRAMES $OUT      # opening-animatic.mp4, hero-*.mp4, captions .srt, storyboard
python tools/art3d/opening/props.py art-source/environment/village $OUT/village-props.png
```

Production defaults to **native 2560x1440, 30 fps, 32 Cycles samples**. Set environment variable `SHARDBOUND_CINEMATIC_RES=1080` for native 1920x1080 instead (same 30 fps and timing). All three render scripts must use the same setting and a fresh frame/output directory. The full 47 s prologue contains 1410 frames (1290 Blender shots + 120 compositor title frames); each 6 s hero clip contains 180 frames. No frame duplication, interpolation from 12 fps, or upscaling. Existing cut timing, captions and narrative unchanged; use the optional narrator ingest below for a provisional narrated export.

For Windows PowerShell, use the following equivalent commands with approved local art assets available:

```powershell
$env:SHARDBOUND_CINEMATIC_RES = "1440"
python tools/art3d/opening/prologue.py $FRAMES
$env:WHO = "cael"; python tools/art3d/opening/heroes.py $FRAMES
$env:WHO = "mira"; python tools/art3d/opening/heroes.py $FRAMES
python tools/art3d/opening/finish.py $FRAMES $OUT
```

`--still` on the render scripts writes 640x360 quick preview PNGs into `$FRAMES/preview`, never the full export directory. For a native-resolution quality check before the expensive full render, append `--sample` to all four render/compositing commands above. This creates 1-second, 30-frame motion samples of each of the four Blender shots and each hero attack, in `$OUT/quality-check/sample-*.mp4`. These are QA-only, omit audio, and must never be staged as final cinematic files. `--sample` and `--still` are mutually exclusive on the render scripts.

The compositor checks all expected native-size PNGs before finishing a full render. FFmpeg uses H.264 High, 8-bit yuv420p, CRF 18, medium preset, bounded 30 Mbit/s video at 1440p (20 Mbit/s at 1080p), 2-second maximum GOP and fast-start MP4; existing scratch audio remains AAC at 48 kHz stereo. ffprobe verifies actual decoded frame count, every frame timestamp (uniform 1/30 s cadence), codec, dimensions, nominal/average FPS and total duration; it prints each clip's video/format metadata including bitrate when available. Encoding quality and real-time RTX 5080 playback still require a human review and game/packaged playback test. Do not overwrite approved exports without review. The original scene detail, materials and lighting are unchanged; resolution improvements do not make the draft models final quality.

Run the pure-Python quality checks from the repository root:
```
python -m unittest discover -s tools/art3d/opening -p "test_quality.py"
```

## Storyboard (47 s, native 1440p/30 fps master, 1080p/30 fps option)

| Shot | Time | Picture |
|---|---|---|
| `archive` | 0-9 s | A stepped memory tower, slow push in |
| `break` | 9-17 s | One soft flash, then its five storeys drift apart |
| `five` | 17-33 s | Five islands, one per account. No faction is named and none is shown as right |
| `gate` | 33-43 s | The town gate wakes. Stand-in: it does not assign the town to a story region |
| title | 43-47 s | Shardbound |

The island colours and emblems are placeholders, not faction designs. The music is the existing `art-source/audio/music/wilds.ogg` as a scratch bed.

Hero reveals (`hero-cael.mp4`, `hero-mira.mp4`, 6 s each): a close pass up the approved model, the existing attack clip, then a held pose with name and weapon. No backstory claims. Skipping them must still require an explicit choice.

## Narration

`narration.csv` holds the lines, IDs and timings (seconds from the start of each shot). Captions are the text fallback and stay on with voice.
Every claim is something people in the world already believe (docs/design/story.md, "What their people believe"); nothing about what is hidden.

Voice plan (final casting and recording not yet approved):
1. Owner approves or edits the script.
2. Design three takes of one calm adult narrator with `tools/voices` (Qwen3-TTS VoiceDesign, free, no real person imitated). Not Mira's or Cael's voice.
3. Owner picks one; make each line by cloning it, one file per ID, 48 kHz 16-bit WAV, with transcript and provenance.
4. A person listens to every line; duck music under it.

## Village props (`art-source/environment/village/`)

`SM_Village_Marker` (waypost, about 3.2 m, blank boards) and `SM_Training_Dummy` (about 1.95 m, teal and cream rings; no red, which means danger).
FBX in centimetres, pivot at ground centre, front +X, `UCX_` collision. Material slots are the town's (`M_Timber`, `M_Straw`, `M_ClothCream`, `M_ClothTeal`, `M_Iron`, `M_Gold`, `M_StoneTrim`, `M_CrystalGlow`), using the textures in `../town/`.
`unreal/Scripts/import_town.py` does not pick up this folder yet.

## Provenance

Shots, props and layout: original work by Claude, built in code in Blender, no image generator. Reused from this repository: the town pieces and textures (see `../environment/town/README.md`), the Mira and Cael models and clips (CC0 base bodies, see `../characters/`), the Alegreya fonts (OFL, `../ui/fonts/`) and the project's own music.

### Provisional narrator ingest (UE-NAR-01)

The source pipeline can now accept one dry original performance per CSV cue, named
`PRO-001.wav` through `PRO-009.wav` (48 kHz, 16-bit mono PCM). Voice selection
and the draft script remain owner review gates; a provisional take is sufficient
for technical playback testing, not approval of the final voice or story.

```powershell
python tools/art3d/opening/finish.py $FRAMES $OUT --voice-dir $VOICE_DIR --require-narration
```

All nine files must be present and fit their existing cue windows without time
stretching. Missing, invalid, clipped, near-silent, overlapping or oversized cues
fail before frame compositing. The 47-second dry stem is written outside the
repository, with sample-accurate starts, peak headroom and 10 ms edge fades. The
existing original scratch music is reduced to 20% beneath the narration. No
new music, voice, or generated audio binaries are checked in. Keep the voice
files and their source/transcript/provenance together outside the repository.
The default command without voice remains a clearly marked scratch-only export.

The narrated MP4 must have a verified stereo 48 kHz AAC stream and the expected
duration as well as the native CFR video gate. Stream checks cannot establish
spoken words, natural pacing, intelligibility, or audible Unreal playback:
listen to each line and the full mix, check captions and click-free transitions,
then play the actual staged asset in Unreal. Verify both selected hero reveals
and both natural completion and skip.

Source verification: 14 Python tests passed (6 quality + 8 narration) with
synthetic PCM test signals, plus Python compile checks. Actual narration files,
full FFmpeg encoding, Unreal playback and artistic approval are pending.

