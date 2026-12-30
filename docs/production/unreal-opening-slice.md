# UE-NAR-01 — Opening vertical slice: implementation and verification brief

**Status:** Opening structure CONFIRMED by owner, implementation PROPOSED; not implemented or playtested.  
**Baseline:** main d4b52cc83d508e0e184397e9984cf07581c65a6a, reviewed 2026-12-29.  
**Target:** Windows, Unreal Engine 5.9, C++; approximately fifteen minutes of onboarding leading into the first main story area.

## Owner decision and scope

Owner clarification, 2026-12-29: “There should be a small cutscene with a narrator and some video playing giving some background and lore on the world. Then a cutscene to choose between both characters, then like a tutorial village to showcase the various mechanics before we head to the first main town/city/area in the story.”

**Confirmed structure:** narrated world-introduction video → cinematic choice between the two currently playable preview heroes → tutorial village → first main town/city/story area. Recorded in the decision register as **D045**. This supersedes the first-day-first onboarding sequence as proposed in D043; it does not approve the draft plot, exact lore narration, final locations, tutorial objectives, timing, art or balance. D043's prioritization remains the proposed first-15-minute target.

- [First-day draft](../story/first-day.md) and [first-15-minute outline](../story/first-15-minutes.md) remain story-development references, **deferred to the first main story area or later**, not tutorial requirements. Wren's identity, loss/fate, Marta's role, time-displacement twist and chapter-5 payoff are OPEN. Do not depict those events as settled canon or put spoilers in the prologue.
- Narration must draw solely from approved material in [story.md](../design/story.md), D033/D034: the world has five factions, contrasting accounts of its past, and mystery. Do not reveal the concealed agreement or prescribe which account is true in the introduction; remain consistent with protagonist-specific faction perspective (D008). Exact narration, imagery, narrator identity, regional names and presentation require narrative review. No newly invented lore is approved in this spec.
- Mira and Cael are the two available **preview kits**, not the final cast size. Exactly eight established selectable protagonists in the full game (D003). Selection fixes protagonist identity; separate from eventual control switching. No forced partner, third party member, reserve roster or ninth recruitable character. Tutorial is solo. Keep D004–D009, D024 and later independent character stories/romances intact; no automatic joining on selection. No temporary partner implementation is required for UE-NAR-01.
- Use existing town meshes as a separate neutral tutorial-village greybox and the existing guardian combat system as a non-canon training proxy. This is not assigning the current town or guardian to a final narrative region. Main-area transition may terminate at a clearly labelled destination placeholder until the first story area is authored. No requirement to build an expansive second map, chapters, eight hero assets or party systems now.
- Preserve WASD, mouse aim/interact, remappable abilities (D036), third-person close camera (D044), approved art and glass UI direction. No fixed Q or Space prompt if rebound; final tuning remains OPEN. Blender-only original art (D040); no copied assets or recognizable music, no paid service or new LFS until approval.
- First implementation is an opt-in preview (proposed **-OpeningPrototype**), preserving the current sandbox startup and automated suites. No permanent story-save consequences.

## Minute-by-minute preview (proposed timings)

Targets, not enforced countdowns. Skip, retry, reading and exploration must be safe. Each teaching challenge has a clear goal, contextual action label, success feedback and retry/assist path. Names below are internal stable IDs, not final UI wording.

| Minutes | Beat | Player action and completion | Implementation/fallback |
| --- | --- | --- | --- |
| 0–1 | opening.prologue | Watch narrated world introduction; pause or skip. | Short original video/animatic or in-engine sequence with captions on by default. Reviewed narration only; placeholder title cards and subtitle text if video, voice or sequence missing. Explicit scene finish, no story state based on playback position. |
| 1–2 | opening.select | Watch or skip short introductions for Mira and Cael; inspect name/kit, confirm one hero. | Cinematic showcase of existing meshes/animations with controller-independent choice UI; one explicit selection required even if cinematic skipped. On missing assets show portrait/name/kit; never auto-pick except explicit command-line test override. No alternate hero joins. |
| 2–4 | opening.village | Walk/look through a small village route; cross a marker and use a contextual interaction, e.g. door/training sign. | Safe spawn and camera clearance with existing house/town meshes. Teach relative WASD, mouse look/crosshair, interaction and optional settings. No irreversible choice or dialogue lore gate. |
| 4–6 | opening.attack | Learn basic attack with validated damage against a marked inert dummy or training prop. | Feedback for hit/range/aim, non-combat UI not consumed by attack, dummy cannot injure player. Retry freely; if display assets missing use visible geometry. |
| 6–8 | opening.ability | Land one actual kit-specific ability against training prop; learn readable aim/range and cooldown, optionally try other unlocked abilities. | Real validation, cast and hit events; expose current remapped keys and cooldowns, never require pressing an irrelevant key or teach all mechanics by listing them. No real XP or loot. |
| 8–10 | opening.dodge | Recognize a telegraph, execute a properly timed dodge in a safe practice area. | Actual dodge validation and a harmless guardian-style warning. No HP loss on practice failure; repeat or slower assistance. Explicit assist can advance, but records assisted instead of mastery. |
| 10–13 | opening.trial | Combine attacks, an ability and dodge against a short training adversary; learn health and failure/retry. | Existing guardian logic/mesh may stand in as labelled non-canon training opponent; tuning and title are provisional. Only active after explicit encounter start; solo route for both heroes. On loss reset at safe checkpoint. No story boss death, lore, reward or compulsory party AI. |
| 13–15 | opening.depart | Complete the training victory, approach the exit and explicitly enter/continue toward first main area. | Save/activate preview checkpoint and transfer to authored destination or neutral arrival marker/placeholder with completion UI. No unexplained reset, forced replay, or implication that main-area narrative is complete. |

Teach relevant mechanics incrementally, not by reading a wall of controls. Prevent accidental softlocks: wrong input/right input but wrong target does not grant completion; optional prompts may dismiss; stalled player gets a contextual hint, then explicit assisted progression if necessary (not required selection or transition). No tutorial item/reward farming.

## Proposed gameplay contracts

Freeze signatures with gameplay/HUD/cutscene/encounter owners before parallel code. Names here are interface-level proposals, not API assertions. Use one opening director with deterministic rules separate from UI, actors, Sequencer, raw inputs and combat. New work Unreal text source and data only; Godot/C# remain historical.

- **Data:** stable beat ID, entry/end actions, permitted events, required/optional goals, presentation and line references, next state, retry checkpoint, cue IDs. Editable source under unreal/data/ (choose format with runtime owner). Separate generic mechanics from story media. Resolve actor roles (opening.village_spawn, opening.dummy, opening.practice_hazard, opening.training_opponent, opening.exit, opening.destination) on load. Missing required gameplay markers block startup with diagnostic; missing media assets fall back.
- **State:** selected protagonist stable ID (distinct from control ID), current beat, completed objective IDs, assistance flags, checkpoint ID and encounter state, one-shot flags. Before selection ID is unset; precisely one explicit select completes choice. Selection immutable once village begins except an explicit restart. No permanent story save, XP/loot or relationship mutation in v1. If persistence is introduced, schema/version migration and reset policy documented.
- **Events:** typed, validated entry point for PrologueFinished(scene), HeroConfirmed(hero), MarkerReached(role), InteractionCompleted(id), TrainingHit(targetId), AbilityResolved(targetId, success), DodgeResolved(trainingId, success), TrainingOpponentDefeated(encounterId), DestinationEntered(id). Reject foreign actor/encounter, duplicate, premature or late events and raw-key guesses. Exactly one transition per intended event. Log beat completion, rejection, retry and checkpoint in test mode. Real combat path remains shared between player/AI later; presentation cannot grant damage or success.
- **HUD:** publish read-only objective/short contextual hint, actual bound actions, progress, assist state and active caption/choice. UI sends explicit selection/skip/retry/continue intents; director validates. No per-frame actor search. Keep health/cooldowns, warnings and tutorial messages legible without overlap. Narrative subtitles and action prompts use separate placement.
- **Interaction boundary:** click resolves to eligible interactable or combat action, never both; actual aim/attack is validated through existing controls. Tutorial input highlighting is based on current binding, not hardcoded text.
- **Encounter boundary:** sandbox guardian hunting/respawn unchanged in default mode. Opt-in training guardian active only during trial; stop respawn on completion. Retry restores health/cooldown and opponent to safe position per prototype reset policy, keeps identity/prior tutorial state and equipment, and avoids duplicate reward. Training hit/dodge uses actual gameplay validation; practice hazards have no damage. No party logic.
- **Cinematic boundary:** acquire/release camera/input locks exactly once (including finish, skip, pause, missing asset and failure). Preserve settings and input focus; choice must be explicit after skip. Skipping prologue/hero showcase is equivalent in world state to watching them, not equivalent to choosing a hero. Apply scene end positions/sound flags once; no permanent gate on playback timer or media availability.
- **Transition/checkpoint:** only after trial resolved or clearly authorized assisted policy. Preserve chosen hero, relevant tutorial completion and permitted equipment/health across transition, normalize combat state and save logical destination ID. If authored main area exists, stream/load once and place at safe destination marker; otherwise display placeholder arrival and completion. Explicit restart resets preview, normal sandbox untouched. Test idempotent repeated exit interactions, safe failure on unavailable destination and no spawn in hazard. No invented production save/death economy.

## Narration, cinematics, art and sound deliveries

The owner requested video and narration, not just a text intro. Build a reusable player first with placeholder playable media; final Blender-created original sequence rendered to video or Unreal in-engine media as appropriate, reproducible source and editor import. Codec/decode/package support must be verified in UE 5.9 Windows; fallback remains readable and skippable. Do not use protected existing footage, art, dialogue or music. No specific narrator voice, plot text or art is approved by this plan.

| Asset/scene group | Required for mechanics proof | Polished delivery after review |
| --- | --- | --- |
| Prologue | Placeholder title-card animatic or in-engine camera clip, subtitle fixture, skip/pause/fallback | Short narrator-led original lore montage/video; choose imagery and script only from approved worldbuilding, no reveal; original narrated VO, music/ambience mixed for intelligibility. |
| Hero choice | Existing Mira/Cael mesh, brief animation, name/kit labels, confirmation | Original short character showcase with distinct kit silhouettes and camera staging; no new backstory claims. Accessible text-only selection fallback. |
| Village / interaction | House, path, marker/door/sign, basic lighting | Original reusable Blender environment assets; navigable small village with readable landmarks, no final geographic names. |
| Combat practice | Visible generic dummy, existing hit/cooldown/telegraph visuals | Original props, punchy feedback, clear target and safe practice hazard; no animal attack goal. |
| Trial / departure | Safe arena, existing guardian proxy, gate/exit and destination marker | Original training proxy look and readable effects; curated route to approved first-main-area entry when available. |

One editor host writes Unreal Content/.uasset/.umap. Others deliver original source and provenance under art-source/ per [delivery rules](../technical/unreal-delivery.md); Blender FBX centimetres/Z-up/+X, visible faces complete, fit camera through doors. Extend reproducible import scripts; no large/generated assets committed before LFS approval. Reuse existing approved hero assets, do not redesign.

Narrative manifest proposal: stable scene/line IDs PRO-001… (narrator), SEL-MIRA-001… / SEL-CAEL-001… (only if reviewed lines needed), TUT-HINT-001… (neutral teaching captions). IDs are placeholders, not authored dialogue. Per-row line/script revision, speaker role, locale/subtitle text, optional audio soft reference, timing/branch conditions, cue/mix. Validate unique IDs, no blank captions, no missing required choices, text-only fallback. Later first-day W1…A7 IDs stay unchanged in separate draft; do not pull into tutorial.

- Accessible captions default on; readable backing, adjustable via existing/future settings, not conveyed by color alone. Narration/text conveys key imagery and sound cues, pause allows reading; skip immediately releases lock and restores audio/camera. No auto-selection when skipping. Test audio muted, video missing, and text fallback. Avoid flashing or unnecessarily aggressive camera motion.
- Narrator is an original placeholder role; exact casting and script need narrative review. Existing owner-selected Mira-5/Cael-1 voice references and documented tools/voices workflow may be used where authorized, only for reviewed reusable preview lines. No real-person impersonation, new cost/account or unlicensed media. Wren/Marta/final story voices deferred.
- Audio source 48 kHz 16-bit WAV with ID filename, transcript, voice/version, license/provenance and timing. Audio team checks transcription, peaks/clipping, timing and levels; people must listen for performance. Existing lawful ambience/combat cues can be reused; new original narrator underscore, village ambience, tutorial success cues and transition sound may be designed independently. Duck music under VO/captions; resume correctly on pause/skip/exit. No recognizable music from references.

## Dispatch and integration

Proposed local task IDs, not created tracker tickets. One writer per file; freeze shared interfaces first, use separate worktrees, no simultaneous editor binary edits.

| Packet | Priority / owner | Independent deliverable | Dependencies / acceptance |
| --- | --- | --- | --- |
| UE-NAR-01a | P0 gameplay | Typed opening state machine, beat/data/checkpoint contract and unit/automation tests; neutral greybox route. | Start on verified main; freeze contract before b/c integration. |
| UE-NAR-01b | P0 UI/cinematic | Media/sequence adapter, accessible subtitle and pause/skip, explicit hero-select showcase/choice, objective presenter with mocked data. | Interface freeze; preserve approved glass/HUD, current bindings, focus and locks. No final media required. |
| UE-NAR-01c | P0 combat/training | Dummy hit, ability practice, harmless timed dodge, gated trial/retry/defeat with both heroes. | Existing combat and dodge fixes verified; preserve normal sandbox. |
| UE-NAR-01d | P1 art/animation | Blender tutorial village route/props, dummy and exit marker, draft prologue visual storyboard and hero showcase shots. | Generic cues independent of narrative choices; no final world geography/anchor assets. |
| UE-NAR-01e | P1 narrative/audio | Approved-worldbuilding prologue outline for owner review, narration/VO manifest, original generic ambience and success cues, placeholder media timing. | Exact narration and narrator casting gated; no Wren or undisclosed lore. |
| UE-NAR-01f | P0 editor/QA | Reproducible media/asset import and assembly, opt-in opening, checkpoint transition / fallback, automation and manual captures. | a–c compiled/reviewed, d/e available or fallback; single editor owner. |
| UE-NAR-01g | P1 PM/playtest | Confirm watched/skipped flows, pacing and learning, first-main-area arrival and motivation to continue; prioritize next tasks. | Integrated f verified or limitations labelled. No canon without owner recorded decision. |

Merge order a → b/c (disjoint ownership) → f; d/e source and review in parallel, sequential editor imports for f; then g. PRs contain issue ID, scope, build/test commands/outcomes, manual evidence/screenshots or precise limitations. D042 permits tested reviewed merges; never present static check as playtest. Exact commit logs from QA host/Claude when local UE unavailable.

## Verification and playtest exit gates

Baseline [PR 53–55 report](unreal-pr53-55-verification.md) applies to a prior integration commit, not results for this spec. New tests and full regression suite must run before implementation status is green.

| Check | Acceptance evidence |
| --- | --- |
| Rules / data automation | Both preview hero IDs; prologue before select, select required, duplicate/foreign hero/events rejected, legal solo path and stage completion once; test remap, assist flags, immutable identity, retry preserves prior steps, new run resets; unique IDs and valid required roles / references. |
| Cinematic/media | Watch/skip equivalent world state; hero choice remains explicit with skip; missing video/voice/sequence yields legible captions and fallback selection. Pause, Escape/settings, audio mute, caption visibility and restore of camera/input/audio tested. No hidden canon flags. |
| Tutorial | Actual interaction/dummy hit/ability/dodge validation; practice attempts cause no HP loss; successful timed dodge differs from button press/outside radius, cooldown/damage feedback and assist recorded. No accidental attack on interaction. Prompts reflect changed bindings. |
| Trial | Guardian proxy gated, no early attacks or repeat reward, solo viable for Mira/Cael, defeat once, loss retry safe with no identity/equipment/tutorial loss. Default sandbox unaffected. |
| Transition | After explicit authorized completion, destination entered exactly once, chosen hero and logical checkpoint preserved; missing map uses neutral arrival, no progression claimed. Restart fresh and can replay; no intentional permanent save modification. |
| E2E | Build UE 5.9 Windows, run existing automation and -SmokeTest (movement, aim, abilities/dodge, collisions, guardian win/loss/restart). Add proposed -OpeningSmokeTest: both kits, watched/skipped intro, explicit select, missing-media fallback, training retry/assist, trial loss/retry, checkpoint/arrival. Explicit success/error and beat logs; screenshots of cinematic, choice, village, practice and arrival. Capture exact SHA/version. |
| Manual QA | Actual keyboard/mouse both kits, text/video and voice/audio quality, subtitle legibility across settings, exploration/indoor camera, remap, interaction/attack ambiguity, retry, pause/skip, result and destination; record defects, evidence and timings. |
| Owner playtest | Target 12–18 minutes first uninterrupted run (not enforced). Ask if narration gives context without spoiling, selection differentiates heroes, prompts teach mechanics naturally, trial feels fair, destination invites exploration. Record observations, confusion/stall points, successful unassisted dodge and motivation; no final tuning from automation alone. |

Proposed smoke invocation (not implemented): UE5.9 editor executable unreal/Shardbound.uproject -game -windowed -OpeningPrototype -OpeningSmokeTest -Hero=Mira (then Cael). Override is for automation only; separate test exercises explicit UI selection. Verify exit status and explicit beat summary; crash-free alone insufficient.

**Exit condition:** prologue/video flow or documented fallback, explicit hero selection, full tutorial and transition for both kits, tests green with logs, manual verification and no critical playability defects, assets lawful and graceful missing-media fallbacks. A neutral arrival placeholder counts only as a tutorial vertical-slice completion, not completion of the first main city/story. Narrative approval, final media, final region and all eight protagonist implementations remain separate gates.

## Sources and limitations

[Handoff](../HANDOFF.md), [decision register](decisions.md) D003–D009, D016, D024, D028, D033–D046 plus the confirmed 2026-12-29 owner structure above; [story status](../story/README.md), [approved story direction](../design/story.md), [cutscene/voice plan](../design/cutscenes-and-voices.md), [Unreal setup](../technical/unreal-setup.md), [delivery](../technical/unreal-delivery.md).

Document-only proposal. No build, runtime, tests of gameplay, assets/VO or plot approvals claimed. Minute targets, event names, neutral training proxy, transfer checkpoint, task split and exact media implementation are recommendations subject to review. The prologue, choice, village, main-area *order* is owner-confirmed; recorded in D045. D046 establishes Unreal-only active development.

