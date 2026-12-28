# Validation and testing strategy

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../HANDOFF.md).

Only a project skeleton exists, so most tests below are planned. Build and test commands are in the README.

## Pyramid
- Pure C# domain tests (xUnit proposed) for combat costs/cooldowns/effects, inventory transitions, deterministic loot, partner constraints, narrative condition evaluation and save migrations.
- Content validation: all IDs unique and references valid; legal stat bounds, target geometry, rarity, capacity/weights; conversation graph edges, given actors/facts; all eight origins exist.
- Engine integration: scene spawn, input/aiming, Godot collision/telegraph accuracy, partner AI pathfinding and switch control, pause/menu, scene transition, save/load.
- Manual end-to-end playthrough: start -> fight -> loot -> equip -> travel -> defeat/respawn -> secure loot -> save/load; romance/replacement and story branches when available.
- Balance simulations use fixed seeds and large sampled drops in tests or tools; assess observed vs specified distributions with sensible statistical tolerances, not flaky exact frequencies.

## Critical coverage
| System | Cases |
|---|---|
| Combat | invalid target/range, zero resource, simultaneous cooldown/cast, miss/interruption policy, damage/status order, pause, death, no infinite proc loop |
| Resonance | compatible and incompatible tags; duplicate hits; derived chains and caps; solo and duo reaction; AI opportunities |
| Party | 8 valid origins; 7 candidates each; solo; reject self and second active partner; switch delay; auto AI and active input exclusive; depart while partner controlled; reconcile; save across transition |
| Narrative | contradictory evidence, disclosure to one actor only, secret withheld, input option conditions, failed conditions don't mutate state, choice persistence, solo alternate evidence route |
| Relationships | platonic and romance; affinity vs trust/resentment; avoid mandatory hostility; former partner persists, no double partner, reunion eligibility |
| Loot | seeded tables reproducible; unique instance ownership; capacity; fail/protect rune application; no duplication across secure/death/reload |
| Procgen | repeat same seed/version; landmarks reachable; no invalid spawn, connection or overlap; generated paths validated |
| World | unloaded coarse updates; NPC schedules; scripted and dynamic event precedence; changes persist |
| Save | round-trip representative session; corrupt save fallback; missing defs; schema mismatch; atomic replacement; version migration |

## Quality gate for agent changes
- Build succeeds; focused automated tests pass; document actual commands.
- Relevant new content validated.
- Manual smoke test on supported platform when practical; state untested aspects explicitly.
- No unrelated changes or untracked generated artifacts. Check diffs for accidental canon/compat changes and asset source rights.
- Performance: measure frame time at representative scene load, AI/path updates and event chain lengths; target 60 FPS (16.7 ms/frame) but document hardware and test scene before claiming performance.
- UX: no softlocks, readable telegraphs, keyboard remapping where introduced, player-visible failures. Never show a feature as complete if it is a placeholder.
