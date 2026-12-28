# Playtest audio contract and asset provenance queue

**S07-06 / B020; tracker [#4](https://github.com/NoHaxJustCode/Shardbound/issues/4).** This is a provisional, asset-free presentation component for the combat playtest, not completed audio delivery. The coordinator owns the canonical sprint manifest and acceptance decision. The original audio render files are not available as verified assets in this branch. It contains no audio files, no substituted/generated tones, and no claimed audible result.

## Runtime contract

`game/scripts/audio/AudioDirector.cs` is a Boot-owned Godot node, not an autoload and not part of Core. It is not yet attached to any scene. The future integration writer should create one director per Boot scene and own its lifetime; do not reparent or reuse the node between scenes. Keep changes to Boot, Player, Vitals, Brute, settings, scenes and the shared plan in that writer's separately leased integration change.

- The director resolves only the eight paths below. Missing resources remain silent: `HasCue(cue)` is false, `TryPlay(cue)` returns false. No fabricated fallback. A corrupt import is a defect, not a passing asset.
- Four general SFX players and one exclusive warning player are allocated once at ready. General voices use idle slots, otherwise a new higher-priority cue may evict the oldest lowest-priority voice; equal/lower priorities drop instead. The warning player cannot be displaced by ordinary hits. Identical in-flight warnings are not restarted; a newer, different warning replaces the previous warning instead of overlapping.
- `TryPlay(cue, attenuationDb: 0f)` is a non-spatial presentation-only request. Its true result indicates dispatch, not proof of audible playback. All gameplay, including AI, uses the same accepted-action/actual-effect event sites. An integration writer may attenuate partner cues provisionally (attenuation clamped -24 to 0 dB).
- Call `StopAll()` when a fight restarts, zone changes, or the player exits the encounter. Avoid per-frame dispatch, drawing callbacks, collision probes and button attempts on rejected actions.
- `SetSfxVolume(linear)` affects existing and new voices, clamps finite gain to 0–1, ignores non-finite values, and cancels sounds when muted. The initial 0.65 gain and cue gains are provisional. The node is pausable and uses an existing SFX bus if present, or Master otherwise; it never changes global system volume or creates buses. UI/menu and Music buses, persisted settings controls, and music transitions are explicitly deferred to integration. Do not mark independent volumes passed on this branch.

## Required original asset intake

All paths are relative to `game/assets/audio/sfx/`. Short original, non-looping, preferably mono PCM WAV one-shots (44.1 or 48 kHz, no clipping, no music/voice excerpts); UI warning readability outranks cinematic complexity. These are filenames to populate after verified transfer, not present assets.

| Cue / path | Provisional brief | Duration target |
|---|---|---|
| Impact / `impact.wav` | Tactile magical metal/stone hit, short dry tail | 0.15–0.22 s |
| LanceCast / `lance_cast.wav` | Bright airy shard launch | 0.25 s |
| CleaveCast / `cleave_cast.wav` | Lower broad metallic sweep | 0.25 s |
| Dodge / `dodge.wav` | Soft directional whoosh | 0.18 s |
| CircleWarning / `circle_warning.wav` | Clearly rising danger onset | 0.55 s |
| RingWarning / `ring_warning.wav` | Distinct descending bell/wind cue; safe center | 0.55 s |
| Resonance / `resonance.wav` | Crystalline crack with harmonic release | 0.4–0.6 s |
| Reward / `reward.wav` | Brief satisfying gem/coin chime | 0.7–1.0 s |

Music is not part of the current class. Future original `music/explore.ogg` and `music/combat.ogg` can be loop-edited from validated original renders, fading on exploration/combat/boss/outcome transitions, normally subordinate to warnings. Do not use protected recordings, recognizable hooks, ripped assets, or substitute generators. Do not require the full final score for the first human combat-feel test.

## Integration event map (pending, not applied)

| Cue | Existing code seam on pinned base `75791ef` | Exactly when |
|---|---|---|
| LanceCast / CleaveCast | `Player.CastSkill` | Only after `CombatRules.Use` succeeds, differentiate `Kit.Shape` before projectile or cleave effect. A successful miss still emits cast. |
| Dodge | `Player.StartDodge` | Only after successful `CombatRules.Use`; AI uses this same path. |
| Impact | `Vitals.ShowHit` | Actual positive damage. This centralizes basic, skill, enemy and other valid hits; avoid another sound in `BasicHit`/projectile. |
| Resonance | `Vitals.Strike` | Only `result.Resonated`, in addition to the ordinary impact. |
| CircleWarning / RingWarning | `Brute._PhysicsProcess`: `EnemyOrder.StartWindup` | After `_strike` selection and telegraph placement; choose ring via `Inverted`, not hue. Do not trigger in DrawTelegraph or every tick. |
| Reward | `Boot.Reward`, `Boot.BossReward` | Only actual new payout after successful Claim / new XP or item grant, never already-claimed boss rewards or every outcome frame. |
| Stop/reset | `Boot.Restart`, `Boot.EnterZone` | Cancel stale voices before a new encounter; no audio bookkeeping in save state. |

Presentation should keep existing visual warnings, text and timing. No mechanic, hitbox, resource, damage, party limit, progression, save-schema or RNG changes are authorized by this draft.

## Provenance record

No asset provenance rows are claimed as delivered. Before integration, add one record per actual file including path, creator/source, original generation model or authoring method, date, descriptive brief/prompt, permission/licence, subsequent edits and conversion/loop processing, duration/sample rate/channels and SHA-256. Confirm bytes decode, imports resolve and no unauthorized material is present. Do not commit generated import caches, local device paths or failed/partial transfers.

## Verification and acceptance

Performed on the isolated source only: Windows Roslyn / .NET SDK 10.0.405 direct compile with the installed GodotSharp 4.8 Debug assembly, .NET 10.0 reference pack and Godot 4.8 source generator; `/nullable:enable /warnaserror+`; exit 0, generated Godot method/property/path/serialization bindings and compiled DLL. Exact source SHA-256: `88c441a84763226d6b7a517bb52377e0d331effa4ae1e9faDE1F3A9A9EDA0A19`. This checks C# API compatibility and source generation, not project integration or runtime.

The integration writer/independent QA must run the following on the integrated branch. All are **NOT_RUN** here:

1. `dotnet build Shardbound.sln`, `dotnet test Shardbound.sln`, Godot headless import, `python tools/run_engine_smoke.py` at all configured rates and `python tools/sprint_plan.py --check`. Run one build/smoke job per machine.
2. Before adding audio, instantiate one director in an isolated engine smoke fixture, check that missing cues return false (including before ready/after mute), no audio files are opened, exactly five child players are created, `StopAll` is safe repeatedly, and freeing the scene does not leave voices or nodes. Explicitly test both supported warning IDs once approved assets exist.
3. With validated assets: verify `HasCue` true for every expected path; test voice count bound and priority on rapid hits, simultaneous warning plus hits, replacement of a distinct warning and suppression of a repeated in-flight warning. Valid attack/skill/dodge emits once, rejected action emits no cue; actual positive damage emits once; Resonance triggers once; reward claims emit once; repeated restarts clear stale voices. Verify player and automatic partner seams.
4. Verify local SFX volume clamping, mute and unmute; integration adds independent persisted Music/SFX/UI volumes, restore defaults and backward-compatible settings load, checks pause/resume and zone/outcome fades. Reset and relaunch, no changes to real user saves.
5. Human Windows listening and playthrough: cues align to visual warning onset, circle/ring are distinguishable without relying on sound alone, skill/dodge/hit/resonance/reward clearly differentiated, no clipping/audio fatigue, ambience does not mask enemy warnings, old sounds do not persist in a new encounter. Document exact build SHA and failures; leave any unrun feel checks NOT_RUN.

No screenshots or audio preview are claimed: this class has not been attached or audibly tested. The S07-06 acceptance gate remains unchanged.
