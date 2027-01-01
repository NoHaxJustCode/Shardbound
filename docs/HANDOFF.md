# Handoff: start here

Snapshot: 2027-01-01 (ET). This page wins over older documents where they disagree. Labels: **CONFIRMED** means the owner (Avinash) said it; **PROPOSED** means Claude suggested it.

## The short version

The owner played the Godot game and rejected it, then chose to **rebuild in 3D in Unreal Engine**. The Godot game has been removed from the active tree (D046); it is at commit `de1ab19`, and what the rebuild still needs is in [reference/](../reference/README.md). Unreal C++ is in `unreal/` and **builds, runs and packages on Unreal 5.9**. `main` now has the opt-in opening, the new open world around the town, detailed Mira and Cael, and the guardian fight. The next goal is one great first 15 minutes.

## Decisions (details in the [decision register](production/decisions.md))

CONFIRMED:
- 3D, in Unreal Engine (D037, [ADR 0003](adr/0003-unreal-and-3d.md)).
- WASD moves, mouse points and interacts, abilities on remappable keys (D036).
- Third-person camera close behind the hero, like Fortnite (D044).
- About 10 hours long. Only gear farming may be grindy. Gear changes how you look (D038).
- Fuller map, enterable houses, voiced cutscenes, new animations, real effects (D039).
- Merge tested, reviewed work without asking. Ask before spending money or signing up to anything (D042).
- Stylized 3D anime-fantasy aesthetic with physically based materials and high-fidelity parallax occlusion mapping on suitable surfaces (D047); smooth 30 fps cinematics (D048). [Material standard](design/pbr-materials.md).

PROPOSED:
- Left click attack and interact; Q, E, R, F abilities; Space dodge.
- Pause new chapters and side stories until the first 15 minutes is great (D043).
- Wren, nine, as the person who is lost. **Not approved.**

## Current execution — 2027-01-01

The owner confirmed D045: **narrated lore cinematic → cinematic choice of Mira/Cael (preview only) → tutorial village → first main story area**. The older Wren-first script is a deferred draft and not the tutorial. The opening implementation and seven parallel task packets are in [UE-NAR-01](production/unreal-opening-slice.md). D003 still requires eight final selectable protagonists. No final lore or locations approved by this change.

| Task | Status | Owner / next verification |
|---|---|---|
| UE-COMBAT-03 / UE-UX-02 | Merged [PR 56](https://github.com/NoHaxJustCode/Shardbound/pull/56); Claude reported 7/7 automation and 68/68 smoke on its branch. | Remaining actual fallback attack and Vault/Lunge direction regressions tracked for later verification; owner feel pending. |
| UE-COMBAT-04 | Merged [PR 58](https://github.com/NoHaxJustCode/Shardbound/pull/58); guardian recovery 1.1s, Cael careful wins scripted fights. | See [balance report](production/unreal-balance-guardian.md); numbers provisional, human feel pending. |
| UE-NAR-01 | Mechanics preview merged ([PR 61](https://github.com/NoHaxJustCode/Shardbound/pull/61)). Opt-in: `unreal/Play.cmd -OpeningPrototype`. Enter skips the prologue, 1/2 picks Mira/Cael. | [Implementation and QA](production/unreal-opening-implementation.md); owner playtest. |
| UE-REPO-01 | D046 Unreal-only cleanup merged ([PR 59](https://github.com/NoHaxJustCode/Shardbound/pull/59)): Godot removed, shared audio and fonts moved to `art-source/`. Verified by a fresh-clone build and 68/68 smoke. | Audit/remove active Godot-only paths with recovery and dependency checks; preserve original/shared source assets used by Unreal. |
| Packaging | Merged ([PR 65](https://github.com/NoHaxJustCode/Shardbound/pull/65)): `unreal/Package.cmd [Development\|Shipping]`, see [setup](technical/unreal-setup.md). Sharp at 4K. No Quit button yet (Alt+F4). | Claude. Add Quit; leave the Shipping `.pdb` out of anything shared. |
| Gear and loot | Six rarities, new weapons and mantles, charms, enchantments, inscriptions and a gear screen (I); see [gear.md](design/gear.md). Built, 10/10 automation, 68/68 smoke and gear showcase on the owner's PC (2026-12-31); opening smoke 13/13 per hero before the last visual and test change. | Owner playtest; numbers provisional; mouse clicks on the gear screen not tested by hand. |
| New world | Merged ([PR 66](https://github.com/NoHaxJustCode/Shardbound/pull/66)), with the detailed heroes and weapon grips. | Owner playtest. |

The owner approved merging PRs 61, 65 and 66 ("looks good", 2026-12-31). Whether they played the build by hand is **not known**.

Merged `main` `1b43b83`, checked on the owner's Windows PC (2026-12-31): Python tests 25/25, automation 9/9, 158/158 imported assets, Development and Shipping packaged, smoke 68/68 in 5 of 5 runs, opening smoke 13/13 in 3 of 3 runs for each hero, no crash. Shipping has no log, so it was only checked to reach the hero choice. Nobody has listened to it.

**HUD / native resolution:** [draft PR 75](https://github.com/NoHaxJustCode/Shardbound/pull/75) stacks on PR 74. Scales Canvas HUD, opening and gear controls; five direct UE 5.9 translation units compiled and nine viewport geometry checks passed. Actual 4K screenshots and live input are still required. The 4K text issue remains in merged main until verified integration.

**Watch:** import warns of degenerate tangent bases on 28 town and wild meshes (looked fine in screenshots). One graphics crash while drawing an animated character was seen once during the world work and has not recurred.

No actual narrated video is in the game and there is no authored first story area yet. No new protagonist assets or later content expansion until the tutorial slice is demonstrably fun.

## Material fidelity work — 2027-01-01

Owner supplied the visual reference and explicitly requested PBR with hyperrealistic POM. Preserve original designs, existing style and gameplay. Start with one cobblestone material and a comparison test scene; do not bulk-replace production materials until Unreal shader compile, real lighting and performance gates pass. Existing `wild_land.py` stylized tone pass may flatten the PBR response; isolate and compare before adjusting it. No PBR material is claimed integrated as of this note. See [material standard](design/pbr-materials.md).

### Active review queue — do not merge unverified runtime changes

| Workstream | Exact review head | Verified / next gate |
|---|---|---|
| [PR 73: PBR cobble preview](https://github.com/NoHaxJustCode/Shardbound/pull/73) | `b3816699810ee6f852121bf1db9c010fbc2ccfd7` | 37 unit + 1 native 2048 generator/preflight integration tests; standalone HLSL compiled, not UE material permutations. Strict manifest/height encoding gate and fixed-exposure same-camera comparison + 2x2 repeat preview. Actual Blender and Unreal preview, visual approval, GPU frame times required. |
| [PR 64: 1440p30 cinematic source](https://github.com/NoHaxJustCode/Shardbound/pull/64), depends on PR 62 | `c429a4a56e88fe3f6579b41a62e6ce7c4edc4759` | 14 Python tests; native 30fps frame gate and strict per-cue narrator stem/voice mix. Actual original voice take, full render, ffprobe, listening and real playback still pending. Use a provisional voice for technical QA, final cast/script review remains open. |
| [PR 74: media, village-to-arrival](https://github.com/NoHaxJustCode/Shardbound/pull/74) | `6684dd85b3921cc8e7cc37081dc163b1a409fd6f` | 17 Python checks; 2 direct UE C++ TU compiles; preserve gear/wild-world contracts. Actual full build, 16 checks for each hero, natural playback and skip, collision-safe arrival and manual traversal still pending. |
| [PR 75: native HUD](https://github.com/NoHaxJustCode/Shardbound/pull/75), depends on PR 74 | `756f783df5f80bae87b6f5e9526ef7595435b2d2` | 5 direct C++ TU compiles, 9 viewport geometry checks. Full build/link, UE automation, screenshots at native 1080p/1440p/4K/ultrawide, gear mouse interaction required. |

Independent QA rechecked old archived logs: five 68/68 smoke runs and six 13/13 opening runs (both heroes), plus ten successful gear automation records. These predate the above drafts. UE 5.9 is installed and old packaged logs show RTX 5080 D3D12/SM5; don't claim SM6 or change global shader model without an isolated benchmark. No cinematic MP4s in the old package. Local UE commandlet stopped at Turnkey startup before the new Python ran; Blender and ffprobe weren't found on PATH or conventional install locations. Direct Claude project contact was impeded by a Windows Firewall prompt; do not grant network permissions or bypass it. QA requests are on the PR conversations.

Order: verify existing SM5 and optional isolated SM6 PBR preview, render/cast narration, integrate #74 then #75, run full UE automation + 68 baseline + updated 16 checks per route with and without actual media, package in disposable checkout, manually play both routes and evaluate the gameplay/loot. Package.cmd regenerates Content/Shardbound, so keep PBR preview separate. Final performance and owner playtest remain outstanding. Old PR 63 overlaps main's native render configuration; do not blindly merge.

## What the owner rejected, and why

| Rejected | Their reason | Lesson |
|---|---|---|
| The whole Godot build (playtest) | Walk, interact, random text, no attachment; circles for effects | Build people and place before more content |
| Flat vector art | Far too little detail | Detail matters |
| 3D models rendered to sprites (merged in PR 20) | Strongly disliked | Do not reuse as final art |
| Hand-modelled Blender Lancer | Low resolution, no texture or shadow, face not anatomically correct | Start from a professionally made base mesh, show one still early |
| Slate, jade and brass interface colours | Not appealing | They approved the glass look |
| Synthesised sound effects, then ringing metal layers | Off and out of place; hollow, like hitting a tin can | Recorded layers, deep and weighty. References for feel only: Clair Obscur: Expedition 33, League of Legends, Call of Duty, Halo |

Approved: the glass interface ("UI is nice now"), the "Heavy" sound style, the first story pitch, names and cast (D033, D034).

## Art and tools

- Target: painted anime, clean outlines, third-person view (D044, replaces the angled view), large detailed Lancer (teal, spear) and Blade (orange, sword), stone golem boss, mossy ruins, banners, teal crystals. Original designs only. The owner's reference picture is not in the repository; ask them for it.
- Blender only; no AI image generator (D040).
- Meshy: dropped (free plan could not connect and requires credit).
- Tripo 3D: offered by the owner for base models. Not connected. Free output must not ship; paid plans need the owner's yes. Check licence terms first.
- itch.io/game-assets/free, opengameart.org and devassets.com are for inspiration, mainly on characters, not assets to ship.

## What exists

| Area | Where | State |
|---|---|---|
| Godot game: story to three endings, combat, inscriptions, UI, sound | commit `de1ab19` | Retired (D046) |
| Rules and data for Unreal | [unreal/README.md](unreal/README.md), `unreal/data/` | Ready to use |
| First town in 3D | [unreal/town.md](unreal/town.md) | Draft, not agreed with story or art |
| Story | [story/README.md](story/README.md) | Status of each file listed there |
| 3D effects | [design/effects-3d.md](design/effects-3d.md), `art-source/vfx/` | Designed, source art made, nothing built in Unreal |
| Sound and music | `art-source/audio/`, `tools/audio/` | In the Unreal game. Claude cannot hear; levels only measured |
| Interface | `reference/godot-ui/`, fonts in `art-source/ui/` | Approved look, to be rebuilt in Unreal |
| Unreal project | `unreal/`, [setup and status](technical/unreal-setup.md), [delivery rules](technical/unreal-delivery.md) (proposed) | Builds on Unreal 5.9 and passes its self-test (2026-12-28), including the guardian fight. The town is in the approved drawn style; the restyled Lancer and Cael are in |

## Unfinished team work

Character art: the Lancer (Mira) has her final look, approved by the owner ("perfect", 2026-12-28: smooth and sharp, in the direction of Persona 5), and is rigged with expressions, animated (idle, walk, run, lance attack) and exported in [art-source/characters/mira](../art-source/characters/mira/README.md), with import notes. It is in the Unreal project with the flat shading and outlines described there; the owner has not judged the animations. Her build scripts are in [tools/art3d/heroes](../tools/art3d/heroes/README.md). Cael (the Blade) is approved in the same look ("yes its good", 2026-12-29), animated (idle, walk, run, sword attack) and exported in [art-source/characters/cael](../art-source/characters/cael/README.md), whose README lists what differs from Mira's import; he is in the Unreal project as the second playable hero.

World art: draft 3D models, a town-corner render and their source are in [art3d](../art3d/README.md) and `tools/art3d/world/`. It is on `main` (PR 43). Nothing is import-tested in Unreal.

**Owner's reaction, 2026-12-28 19:14 UTC:** "Much better", sent right after seeing the new Lancer and the town-corner render. We read this as approval of the **direction** of both, **not** of finished art.

The cutscene work stopped on a usage limit before reporting. Voice options and the cutscene plan are in [design/cutscenes-and-voices.md](design/cutscenes-and-voices.md): **no cutscene code exists yet**, the owner picked both voices (Mira: mira-5, Cael: cael-1); `tools/voices/voices.py` makes new lines from their reference clips. The script to build from is [story/first-day.md](story/first-day.md).

## Unmerged branches

| Branch | Holds | Note |
|---|---|---|
| `claude/project-thread-x8fk7g` | Three side stories (its story documents are already on `main`) | Unit tests passed; engine checks not run to the end. Paused |
| `claude/project-thread-ant2od` | Rejected vector art | Do not merge |
| `codex/nar-01-opening-draft` (PR 15), `codex/ui-01-dialogue-journal` (PR 16), `codex/s07-06-audio-director` (PR 17) | Earlier drafts | Superseded; left open for the owner |

## Tests

Godot reference, last gameplay run before the move (PR 36): 175 unit tests, 90 of 90 engine checks and the automated playthrough passed. Windows and feel were not checked for that work. Automated passes never count as the owner's view of how it feels. Those commands are at commit `de1ab19`; current tests are in the [README](../README.md).

The owner also plays on a Mac. No Unreal Mac build exists, and the game targets Windows.

## Earlier next-step notes (historical; current execution above supersedes)

1. The owner plays the test yard (`unreal/Play.cmd`) and says how movement and the camera feel.
2. Tune the lighting and the Lancer's look with the owner.
3. Settle large-file storage before the first binary asset, then finish the 3D hero and one real fight.
4. Import the effect art; give Mira's lance and the guardian's slam real effects; show the owner a clip.
5. Show one still of a character and of the town for approval before making more.
6. Build the first 15 minutes, with a voiced cutscene, then have the owner play it.

## Open questions for the owner

- Is Wren the right person to lose, or a grown friend?
- Who can you play as (suggested: Mira and Cael for now), who can travel with you, and do regions change after choices?
- Character and world art direction is accepted (see above). What still needs to change before either is finished? Use Tripo base bodies?
- Where do large files live, if it costs money?
- What should happen to a departing partner's gear (D025)? Combat numbers are all provisional.

## Older material

The sprint plan, `plan.json`, backlog and roadmap are in [archive/godot](archive/godot/README.md). `technical/architecture.md`, `content-contracts.md` and `testing.md` were written for the Godot prototype; treat their engine details as history. [AGENTS.md](../AGENTS.md) has the current working rules.
