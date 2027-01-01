# UE-NAR-02 — Optional cinematic media ingest contract (D045)

Status: adapter source compiled in isolation with installed UE 5.9 headers; combined build, runtime media decode, narration, packaged media and full playthrough remain unverified. D045 approves the opening structure only. This contract does not approve new lore or final story text.

## Media delivered by Art/Narrative/Audio

Use only original or appropriately licensed project assets. Do not fetch protected game footage, music, or recordings. The game runs without these optional files, using its camera/caption version of the opening.

| File under `unreal/Content/Movies/` (case-exact) | Intended use |
| --- | --- |
| `opening-animatic.mp4` | Short narrator-led background sequence, after player starts the opening |
| `hero-mira.mp4` | Optional Mira cinematic reveal, never confirms choice |
| `hero-cael.mp4` | Optional Cael cinematic reveal, never confirms choice |

Recommended preview encoding (verify on Windows target): MP4 container, H.264/AVC, yuv420p, constant 30 fps, landscape 16:9, 1920x1080 minimum, 2560x1440 preferred, AAC-LC stereo 48 kHz. Encode from the original authored scene and narration, not captured copyrighted assets. Burn accurate readable captions into the video with generous title-safe margins; do not rely on embedded closed-caption track decoding. Keep sound levels consistent and avoid sudden loud peaks. Exact narration text, voice talent and story naming require review against D045. Keep all three filenames distinct; no remote URLs or dynamic player-specified paths.

Keep videos loose and accessible as Non-UFS files in packaged builds. The project packaging settings now explicitly set `bSkipMovies=True` and allowlist the three basenames with `NonUFSMovies`, matching files that exist. UE 5.9 UAT and settings source was inspected; missing files remain optional. Keep only the intended named exports under `Content/Movies`, because UAT matches these basenames as substrings. The media adapter checks the exact local project-content path before creating a player. Missing files are expected in development; do not commit unapproved binary assets. Record provenance separately.

## Integration boundaries

- On entering a media-supported beat, call `Start` once, with the corresponding enum, per controller-owned presentation state.
- Call `Tick` every frame, including settings transitions; pass true when settings are open. While Opening, Playing, or Paused, do not advance the fallback camera-clock; fallback must resume on missing files, error or timeout. Keep Skip and selection controls reachable.
- `Draw` takes a const state plus a destination rectangle and returns true only when media texture dimensions and resource indicate an image, so keep fallback captions until it returns true. When true, suppress only duplicate fallback captions and keep action controls over the video; aspect-fit and black letterbox are built in.
- `Finished` is a latched native end-of-playback notification; host decides what to do. For opening, dispatch its existing prologue-finished event once. After explicit 1/2 confirmation, the chosen hero's clip is optional and gameplay remains locked during the reveal; end, failure or skip gives control in the village. Media itself never chooses a hero or bypasses tutorial.
- `Stop` at any beat exit, skip, restart, reset and EndPlay. Repeated Stop is safe. Strong UObject references live in the implementation, with transient outers and explicit cleanup. No external or dynamic URLs are opened.

## Verification matrix

1. With no files, opt into opening: existing camera/captions, reveal and village are unchanged; no new audio; no repeated start/error.
2. With only opening file present, Start opens once, UI skip remains available, video image aspect fits, captions appear once, narrator is audible and synced; natural end leads to selection. Hero reveal falls back.
3. With all files, the selection tableau waits for input; explicit confirmation chooses the intended hero and starts only that hero's reveal. Enter can skip the reveal; no movement or attack during it, no lingering audio.
4. Settings opened during asynchronous load: no playback or audio until resume. Settings opened while playing: video and audio pause, then resume where left; verify no clock jump, repeated toggle or fallback captions over media.
5. Missing file, deliberately invalid local MP4, unsupported codec, or stalled decode: falls back promptly; no soft-lock, no spontaneous selection. Skip while loading/playing, repeated Skip, restart, and exit to menu should stop audio/close player.
6. Re-run from Windows packaged build (not just PIE), inspect staged Movie paths and verify both video/image and audio output. Include recorded test settings, codec, graphics API and screenshots as appropriate. No media runtime tests were executed for this adapter yet.

The 5-second open and media-clock stall bounds are proposed engineering defaults, not creative timing decisions. Optional media through this adapter is only one part of UE-NAR-02; actual finished cinematic delivery and end-to-end acceptance are separate.

## Local staging

Use `python unreal/Scripts/stage_opening_media.py --source <approved-export-directory> --project unreal --check` first; then rerun without `--check` in the isolated QA checkout. It requires all three MP4s, validates basic container structure and SHA-256, never overwrites a different existing file, and reports bytes and hashes. This is not a codec/frame-rate/audio verification. For the quality gate inspect original exports with a trusted local media probe, confirm 30 fps constant, 1080p or higher, all expected frames, narration and captions synced, verify packaged files and real-frame playback. No legacy 720p/12fps render qualifies.


## Real-media evidence gate

For a rendered Windows session (not null RHI), launch `-OpeningSmokeTest -OpeningWatch -OpeningHero=Mira` with the approved exports staged; repeat Cael. Verify using `python unreal/Scripts/verify_opening_smoke.py <log> --hero Mira --require-media` (and Cael). The gate expects exactly one media-clock-advanced 1080p-or-higher texture submitted to Canvas and one natural native playback end for each expected clip; wrong, missing, skipped, fallback or duplicate clip evidence fails. This is deliberately stricter than ordinary no-clip opening smoke, but does not measure display presentation timing or prove audible narration. Independently use ffprobe to verify authored source 30 fps CFR and actual frame count, check recorded audio/captions, play/pause/skip by hand, and verify packaged loose Movie hashes. No runtime media proof has yet been collected.
