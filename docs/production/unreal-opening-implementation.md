# UE-NAR-01 — opt-in opening mechanics preview

Status (2026-12-30): source in review; not linked, played, or approved. Based on verified Unreal-only main 8ec3c24b428374494a67d2ebcfa2334a49f5d8f5. D045/D046; D003 still requires eight final protagonists. This branch isolates the runtime flow to an opt-in preview rather than replacing the sandbox.

## Implemented in this branch
- **Rules:** eight beats plus completion, immutable explicit preview identity, typed and ordered events, marker+interaction prerequisites, actual basic/ability/dodge success, explicit trial start and retry, destination completion. Runtime-only state; no save changes, no canon claims.
- **Cinematic fallback:** four 8-second in-engine town-camera shots with draft non-spoiler captions, Enter skip, settings pause, two existing hero meshes/idle/weapon showcases when available and text fallback; no automatic hero choice. View/visibility restored and transient actors removed. [Storyboard and proposed narrator manifest](unreal-opening-presentation.md). This is **not** the final narrated video.
- **Training:** reused neutral town, proximity-gated contextual attack/interact, visible objective markers, actual damage path differentiates basic attacks and damaging abilities, harmless warning requires successful timed dodge from inside to outside, trial reuses balanced guardian and explicit checkpoint reset with pending actions cleared. Hero selection is locked; Tab disabled. Guardian respawn suppressed in opening, not default sandbox.
- **Departure:** explicit interaction at exit completes the preview with the selected protagonist and logical destination, **not** a loaded main city or persistent save. No production XP/gear/party/story consequences.
- **Testing:** independent opening smoke mode sends real input events, fixtures position the player between lessons (does not prove navigation), no synthetic completion events, health mutations or forced victory. Tests watch/skip by flag, explicit hero selection, basic/ability hits, timed dodge, start and real-input trial attempt, exit. Separate fail-closed Python gate for 13 named checks, exact hero marker, one 5.9 engine marker, one zero-failure completion. Ordinary 68-check sandbox smoke unchanged.
- **Deferred:** true video playback/narration/VO, complete Blender art and story city, persistent checkpoint, assist UI/restart, real human feel, packaged build; no new plot, characters, regions or music.

## Verification performed by Codex
- Nine affected C++ translation units compiled individually against UE5.9 installed MSVC with existing UBT response files, generated headers and PCH: Character, Guardian (final trial-reset version), OpeningTraining, OpeningFlowTests, OpeningPresentation, PlayerController, HUD, GameMode, SmokeTest. Compilation is not a UHT/link/full game result.
- Portable rules harness executed exact test source: 156 assertions, no failures. UE automation registration `Shardbound.Opening.Flow` and `Shardbound.Opening.Assist`; runtime execution pending.
- `python -m unittest discover -s unreal/Scripts -p "test_*.py"` on staged old+new verifier files: 22 tests passed (14 existing, 8 new).
- Code review, no new binary assets. No runtime screenshots or actual opening log obtained; don't claim an automated win before new logs.

## QA handoff
On editor host with Unreal 5.9 and imported existing assets, build as documented. Run the full Shardbound automation and fresh default `-SmokeTest` and `verify_smoke.py` (68 checks). Then run once per hero (fresh log name; override is test input choice only):
```powershell
$ue = "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
$project = (Resolve-Path unreal/Shardbound.uproject).Path
& $ue $project -game -windowed -OpeningSmokeTest -OpeningHero=Mira -log=opening-mira.log
& $ue $project -game -windowed -OpeningSmokeTest -OpeningHero=Cael -OpeningWatch -log=opening-cael.log
python unreal/Scripts/verify_opening_smoke.py unreal/Saved/Logs/opening-mira.log --hero Mira
python unreal/Scripts/verify_opening_smoke.py unreal/Saved/Logs/opening-cael.log --hero Cael
```
`-OpeningSmokeTest` implies `-OpeningPrototype`; `-OpeningWatch` waits for the timed caption sequence. Do not combine ordinary `-SmokeTest` with opening smoke. Scripted trial uses actual combat and has bounded timeout; tune test timing only after seeing real results, not by bypassing the rules. Frame-rate/asset failure and loss/retry are separate manual/engine scenarios.

Manual launch after verified build/import: `& $ue $project -game -windowed -OpeningPrototype`. Check initial camera and captions at 1024x768 / 1600x900; 1/2 actual selection, escape pause and resume, remapped controls, missing media/mesh fallback, exploration without fixture teleports, wrong target and failed dodge don't advance, trial death then explicit retry and same hero, real win and placeholder departure. Record screenshots/clip and test exact commit. Repeat both heroes. Fix blockers before merge. No actual launch claims.

## Remaining production work
Claude: separate packaging/config and original Blender cinematic/asset/voice production branches, then independently build, run automation/smoke and review this PR. Do not commit build output, generated binary assets or unapproved lore. PM to update handoff once evidence arrives, then schedule owner's playtest. Trial balance and all timings remain provisional. First main city and final eight-hero set are later deliverables, not current acceptance.
