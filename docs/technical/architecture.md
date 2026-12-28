# Technical architecture

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D036). Current state and next steps: [HANDOFF.md](../HANDOFF.md).

Status: PROPOSED until toolchain validated (ADR 0001). Windows-targeted offline modular monolith; no backend/server required. Godot 4 .NET/C#; pin actual editor/.NET versions during B001. Prefer local simple modules; avoid overengineering before profiling.

## Layers and dependency direction
```
GodotClient (Scenes, Input, Rendering, Navigation, Physics, Audio)
            -> Application (Commands, orchestration, session)
            -> Core (rules and typed state)
            <- Persistence (snapshots, migrations)
            <- Content (definition loading and validation)
Tests -> Core/Application; integration tests -> GodotClient
```
Domain contracts should not hold Godot Node references. Godot remains responsible for physics collision and actual scene navigation; use ports/adapters for geometry queries and clocks rather than reimplementing engine physics in Core. Separate presentation signals from deterministic domain events. Scene state is projection of canonical game state plus transient animation. Avoid a global event bus for every action: explicit synchronous commands for rule changes, bounded event queue for follow-on effects/presentation.

## Ownership
| Module | Owns |
|---|---|
| Character/Party | selected MC ID, optional active partner, controlled actor ID, shared XP, skill allocations |
| Combat/Abilities | action validation, resources, cooldown clock, status effects, hit/effect pipeline |
| Enchantments/Loot | definition tables, item instances, seeded rolls, proc rules and capacity |
| Relationship/Narrative | pair state, promises, knowledge per actor/faction, quests, authored condition/result graph |
| Factions/World | faction membership/reputation/territory, scheduled NPC objectives and offscreen events |
| Exploration | world seeds, zone connectivity, authored landmarks, discovered/sealed content |
| Guild/Pets/Crafting | service NPCs, upgrades, stored inventory, pet utility, simple crafting |
| Persistence | versioned snapshots, atomic writes, backups, migrations and validation |
| App/GameSession | transaction coordinator for cross-domain commands, scene travel, time step and save orchestration |

Gameplay state changes through explicit commands (e.g., CastAbility, SwitchControl, RecruitPartner, DepartPartner, DiscloseTruth, SecureLoot). Validate invariants before state mutation; materialize results and publish events. Cross-aggregate operations such as replacing partner or banking loot must be all-or-nothing in visible state. Use single-threaded authoritative simulation initially. Background generation may produce immutable data, but apply it on the game thread.

## Runtime
- Target responsive 60 FPS on ordinary Windows PCs; measure on documented test hardware. Godot physics update handles movement and collision; fixed-step game combat state to avoid frame-rate-dependent cooldowns. Rendering may interpolate.
- Partner and enemy AI: behavior/state machine or lightweight utility scoring; select abilities based on context, range, resource and opportunities; the same command path as player. Replan decisions at lower frequency than movement, avoid pathfinding each tick. Guarantee controlled avatar doesn't also run AI.
- Near scene full detail; offscreen settlements/factions use coarse scheduled updates and state transitions. No per-frame simulation of all Realms. Preserve causal story constraints; scripted events may override a simulation result explicitly.
- Procedural zone generation: seed + generation version + biome + authored POIs + connectivity validation + deterministic spawn streams. Save seed, generated IDs and state deltas; preserve compatible generation or snapshot when algorithm changes.
- Use deterministic domain RNG streams where suitable for loot, AI tests and world generation. Do not claim deterministic Godot physics across platforms.
- Audio director observes meaningful transitions (explore, danger, boss, scene) and manages buses and transitions; no audio required for domain tests.

## Saving
Versioned JSON DTO snapshots written locally (Godot user data directory). Include schema/game/content/generation version, timestamp, session RNG state (or stable seed/counters), protagonist, partner, controlled character, shared XP, character states, inventory ownership, knowledge, relationships, quests, faction state, world seed/diffs, guild/pets, current scene/checkpoint and expedition state. Serialize domain data only; use stable IDs; avoid reflection of entire scene tree. Write temporary file, validate and atomically replace where supported, keep prior backup. Missing content IDs and schema mismatches must fail gracefully or migrate explicitly. Test crash-safe pathways; never silently reset a user's save. First prototype may use versioned reset policy if documented.

## Proposed repo layout
```
src/Shardbound.Core/           # pure C# class library
src/Shardbound.Application/    # orchestration
src/Shardbound.Persistence/    # DTOs, migrations
game/                          # Godot project, scenes/scripts
game/content/                  # .tres/JSON assets, registry
game/assets/                   # original or licensed assets
tests/                         # domain/integration tests
tools/                         # optional validators/simulators
docs/
```
Validate actual .NET/Godot project and solution structure during bootstrap. Use editor resources for art-linked definitions, plain typed runtime definitions for rules and JSON for test fixtures/save data. Keep a single authoritative definition per ID.

## Developer tools (staged)
Start CLI content validator, combat logs, reproducible seeds, loot simulation, debug overlay. Later ability/quest editor, relationship inspector, faction and procgen preview. No large generic editor before it pays for itself.

## Risks
Narrative combinatorics (eight origins, 56 directed pairs); prioritize reusable story graph nodes and independent arcs, test coverage matrices. Cross-effect determinism and recursion; bounded triggers. NPC schedule/system complexity; abstract distant entities. Asset production and polished storytelling dominate time estimates; use placeholders. Save schema/content evolution; migrations and stable IDs. Performance; profile real gameplay before optimizing.
