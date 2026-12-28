# Content and state contracts (proposed)

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D036). Current state and next steps: [HANDOFF.md](../HANDOFF.md).

Illustrative schemas; these are not implemented APIs. Define typed C# records/interfaces and validate with versioned registry before production.

## Stable identifiers
Use namespaced stable IDs e.g. character.cael, ability.cael.shardstep, faction.auric, quest.first_contradiction, fact.archive_shutdown, enchant.fractured_second. Never key save state by localized display string or array index. Each definition immutable once loaded; instances carry mutable state and unique instance IDs. IDs must be unique; references resolve; content versions explicit. For a rename, keep stable ID or migration alias.

## Definitions and instances
| Definition | Representative fields | Instance/state |
|---|---|---|
| CharacterDef | id, originFactionId, raceId, resourceDef, abilities[], skillTreeId, persona, portrait/audio | level-derived stats, current resource, assigned skills, position/status |
| AbilityDef | id, actor eligibility, geometry, range, delay, cooldown, cost, effects[], tags[], cues | cooldown remaining, cast/interrupt state |
| EnchantDef | id, rarity, capacity cost, trigger, conditions, effects, stack policy, chain safety | inscription level/roll, proc counter, cooldown |
| ItemDef | id, slot, rarity family, allowed tags, capacity, base attributes | unique ID, rolls, upgrades, inscriptions, secured/unsecured ownership |
| LootTableDef | id, weighted entries, level bounds, conditions | seed stream/counters/results |
| RelationState | pair IDs, directional impressions, commitment, prior events, promises/knowledge | indexes from narrative history |
| NarrativeNodeDef | id, speaker/text key, conditions, choices, effects, transitions | visited/outcome/fact state |
| Faction/Settlement | IDs, doctrine, initial relations, locations, services | influence, controller, reputation, availability |
| ZoneDef | id, fixed/scalable, biome, POI refs, connections | seed/version, visited POIs, event state |

## Example enchant (illustrative)
```json
{
  "id": "enchant.fractured_second",
  "rarity": "epic",
  "capacityCost": 3,
  "trigger": {"event": "AttackHit", "everyNthOccurrence": 5},
  "effects": [{"type": "RepeatDamage", "delaySeconds": 0.8, "damageMultiplier": 0.45}],
  "recursionPolicy": "noDerivedTriggers"
}
```
No hardcoded effects by item display name. Validate positive duration/range, probabilities in [0,1], legal targets and compatible slots, bounded event chains and stacking rules. Exact values are tuning placeholders.

## Commands / events
Commands express intent, events express successful outcomes. Each command produces explicit success/failure plus reason. Combat pipeline validates actor, targets, status, resources, cooldown, executes ability via engine adapter, resolves ordered effects, publishes semantic events, and evaluates bounded triggers. Derived events carry chain/origin IDs and proc policies. Examples: AbilityCast, HitResolved, DamageApplied, StatusAdded, ResonanceTriggered, ActorDefeated, PartnerJoined, PartnerDeparted, TruthDisclosed, QuestAdvanced, TerritoryChanged, LootSecured. Never emit successful outcome on rejected command. State mutation only via authoritative module.

## Narrative example
```yaml
id: event.seris_confrontation
conditions:
  - active_partner: character.seris
  - protagonist_knows: fact.archive_exploitation
  - partner_does_not_know: fact.archive_exploitation
  - disclosure_due: true
choices:
  - id: confess
    effects:
      - disclose_to: character.seris
        fact: fact.archive_exploitation
      - adjust_trust: -10
      - unlock_quest: quest.rebuild_trust
  - id: justify
    effects:
      - adjust_resentment: 20
      - evaluate_loyalty: true
```
Use explicit typed condition/effect registry; no arbitrary executable content. Confrontation could occur through alternate evidence discovery even without a current partnership; above node illustrates one guarded route. Validate graph edges, reachable exits, no missing actor IDs, mutually exclusive state, required quest solutions without a partner, and spoiler knowledge guards.

## Runtime invariants
- MC selected exactly once per run; candidate list = eight IDs minus MC.
- activePartnerId nullable, distinct from MC, max one. Controlled ID is MC or valid active partner.
- Shared progression accessible to new partners; individualized skill allocations.
- Hostility/departure reconciles active partner and controller atomically.
- Each item instance has exactly one inventory owner/storage state. Banking moves ownership/state once; no duplication.
- Health/resources clamped; cooldowns nonnegative; enchant capacity never exceeded; no self-trigger loop.
- Story required evidence obtainable in valid solo/replacement paths.
