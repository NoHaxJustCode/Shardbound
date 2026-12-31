# UE-NAR-01 — opt-in opening mechanics preview

Status (2026-12-30): built, linked and tested on Unreal 5.9 (see **Integration QA** below). Nobody has played it by hand and the owner has not approved it. Based on verified Unreal-only main 8ec3c24b428374494a67d2ebcfa2334a49f5d8f5. D045/D046; D003 still requires eight final protagonists. This branch isolates the runtime flow to an opt-in preview rather than replacing the sandbox.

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

## Integration QA (2026-12-30, Unreal 5.9, Windows)

Run in a separate checkout of PR 61 head `4f026f7` with freshly imported assets, then repeated on the fixed code.

| Check | Result |
| --- | --- |
| Build and link `ShardboundEditor` | Succeeded |
| All `Shardbound` automation | 9 of 9 |
| Default `-SmokeTest` and `verify_smoke.py` | 68 of 68 |
| Python tests | 22 passed |
| Opening smoke, Mira (skip) and Cael (`-OpeningWatch`) | 13 of 13 each, after the test fix below |
| Scripted playthrough, Cael 1600x900, Mira 1280x720 | No failures |
| Mira, 1024x768, Attack/forward/back/dodge/ability 1 rebound | No failures; prompts show the new keys, old forward key does nothing |
| Both heroes, hero and guardian art removed | Choice cards and cylinder stand-ins work; a basic hit still passes the lesson (checked up to the ability lesson) |

The playthroughs were driven by a temporary, uncommitted in-game script that sends key events and turns the camera by setting its yaw, **not by a person** and not through the operating system's keyboard and mouse. It walked between lessons (no teleports) and covered prologue pause and skip, explicit choice, Tab and number keys not switching hero, attack and ability misses, failed dodges, pause during a wind-up, death with no auto respawn, retry, the trial win and departure. Screens were viewed; nothing was listened to.

Fixed:

- The opening smoke test's Cael never landed a hit in the trial: it dodged on every wind-up and was thrown out of range. It now walks out of the mark. Game rules and numbers are unchanged.
- At window shapes other than 16:9, the cinematic camera added bars and the ink outlines doubled on the prologue and choice screens.

Seen, not changed:

- A click right as the hero falls retries at once, so someone mashing attack may barely see the fall.
- HUD and caption text is small, about 12 px tall at 900p.
- Opening settings from the prologue shows the sandbox health bar behind the panel.
- The goat stands on the straight line from the dummy back to the dodge marker; walk round it.
- Not checked: packaged build, real mouse look in the opening, feel and difficulty, frame rate.

`unreal/Play.cmd -OpeningPrototype` starts the preview; without the flag it starts the usual game.

## Remaining production work
Claude: separate packaging/config and original Blender cinematic/asset/voice production branches. Do not commit build output, generated binary assets or unapproved lore. PM to update handoff once evidence arrives, then schedule owner's playtest. Trial balance and all timings remain provisional. First main city and final eight-hero set are later deliverables, not current acceptance.
