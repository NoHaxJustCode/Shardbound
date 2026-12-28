---
name: shardbound-rpg-progression
description: "Plan or test Shardbound shared XP, individual skill trees, gear, loot, enchantments and encounter balance; not approval of final numbers or external game formulas."
---

1. Read AGENTS.md, docs/production/decisions.md (D013-D015/D020/D021/D024/D025), docs/design/game-design.md, docs/design/combat-and-loot.md, docs/technical/content-contracts.md, docs/technical/testing.md and docs/production/backlog.md. Select approved unblocked scope; numerical rates, slots, rarity names and specific enchantment rules may be proposed or open.
2. Preserve shared journey progression and individual builds; distinguish fixed story regions from scalable Warfront/endgame. Compare solo and available pairings: solo must be harder but viable, and romance cannot gate required power.
3. Use stable definition IDs and unique item instances. Track one owner and explicit secured/unsecured states. Check reversible stat modifiers, legal enchantment capacity, resource/stat bounds and bounded effect chains; keep item and enchant rarity distinct.
4. Propose pacing targets with explicit assumptions. Compare time-to-level, survival, time-to-kill, encounter reward per time and resource use. For weighted drops, record seed, samples, expected versus observed frequencies and tolerance; do not copy other games' values.
5. Verify XP thresholds, equip/unequip, gear retention, unique rewards, banking/death/reload and visible failure/protection rules in available fixtures. Partner gear ownership, exact loss fraction and tuning remain open where specified; ask before choosing. Report outliers, actual checks and missing cases.
