# Roadmap and release gates

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../../HANDOFF.md).

## Scope discipline
Build individual systems alongside a running prototype. A successful prototype is not a polished commercial release. Several months is the target for a strong technical prototype; polished art, eight protagonists, fully authored romance, five realms, dynamic faction states and adaptive score may require substantially more time. Timeline estimates are planning assumptions, not commitments.

## Execution plan
The [sprint delivery plan](sprint-plan.md) maps M0–M7 to S00–S07 and M8 expansion to S08–S15 planning slots. Use it for dispatch, status, review and verification; this document remains the milestone/scope summary. Gate acceptance and measured capacity govern the actual calendar.

## Milestones
| Milestone | Goal | Exit gate |
|---|---|---|
| M0 Foundation | Engine, solution, local workflow, original placeholders | Fresh clone builds and launches simple scene; tests run; setup documented |
| M1 Combat sandbox | Right-click movement, mouse aim, attacks, ability resource/cooldown, enemy and telegraph | One character can fight/defeat one enemy and reset; validated mechanics |
| M2 Duo + effects | Second character, AI partner, switch, one Resonance rule, solo | Both controls functional, AI attacks automatically, swap cooldown, solo completion, no third actor |
| M3 Loot + progression | Inventory, simple five-slot gear, seeded loot, capacity and 5–10 initial enchants | Defeat miniboss, equip drop, verify effect, safe enchanting failure, reproducible data |
| M4 Exploration + persistence | Small town/field/Warfront, gateway, seed validation, banking/respawn | Secure vs unsecured loot, death preserves gear, save/load stable, reachable generated POIs |
| M5 Narrative + relationships | Two origin beliefs, evidence ledger, VN conversation, recruitment, breakup/reunion demo | Demonstrate withheld/revealed truth and former partner independent action; no third partner; solo route |
| M6 Faction/world events | Two factions, ranks, one dynamic skirmish and time/weather event, simple HQ | Persist faction/territory outcomes and offscreen coarse event; story progression intact |
| M7 Slice polish | Authored boss, music/sfx transitions, UI clarity, 20 original enchantments as viable | End-to-end reproducible playthrough, tested build, art provenance, performance profiling |
| M8 Campaign expansion | Other characters/Realms, five leaders and full truth, branching finale | Expand content gradually, validate all required solo/pair/origin paths |

## Vertical slice target
One small handcrafted opening Realm area (town + story zone), one procedural Warfront instance, two competing factions, two or three available authored characters (choose one prototype origin and one partner at a time), 1–3 minibosses, one major boss with a distinctive mechanic, one relationship branching scene, original placeholder art/audio. MVP narrower than final roster, clearly mark unfinished characters. Verify story mystery, combat fun, rare-loot payoff and meaningful companion decision before scaling.

Provisional schedule: 12–16+ weeks part-time for M0–M7 depending on actual availability and assets; first combat sandbox much sooner. Re-estimate after M1 with measured velocity. No coding agent should claim a deadline is guaranteed.

## Definition of done per milestone
Playable build, explicit manual acceptance test and repeatable domain checks, content validation, no new known critical softlocks, documented limitations, merged only with maintainer approval. Keep the game runnable between milestones.
