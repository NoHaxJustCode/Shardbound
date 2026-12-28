# Combat and progression

## Combat target
Responsive real-time 2D top-down action with mouse movement (right-click to move) and mouse aim. Skillshots, short readable windups, cooldowns and character-specific resources. Clear enemy telegraphs; dodge timing and positioning are rewarded. Protagonist plus at most one partner. Each character can be controlled, default MC when solo; other character uses automated AI. Bosses include cinematic multiphase creatures and dangerous humanoids with readable player-like kits.

Controls follow League of Legends (D030): right-click to move (hold to steer), Q, W, E and R are ability keys, aimed at the cursor. S stops and cancels held steering until right-click is pressed again. The first sandbox has a provisional Q (piercing lance) and Space dodge. For now walls stop the lance, but not basic attacks or marked ground strikes. The duo prototype uses two placeholder kits (Lancer and Blade); F1 picks the hero, F2 adds or removes the partner, Tab swaps control. If the controlled fighter falls, control passes to the survivor, and defeat needs both down (provisional). Proposed: R as the ultimate, right-click an enemy for a basic attack, Space dodge, 1/2 or Tab swap control, F pet ability. Keyboard remapping is open. Ability kits are provisional. The roster kits in characters.md have two standard abilities plus an ultimate, so what the fourth key does is not designed yet.

## Ability rules
Every ability has stable ID, target geometry (self, single, line, cone, circular ground, projectile), cost, cooldown, windup/active/recovery, range, effect definitions, tags, animation/audio cues, interrupt and hit policies. Player and AI submit the same action commands; only valid commands consume resources/start cooldown. Clarify intended behavior for miss, interruption, death and invulnerability in per-ability data. Damage, healing, status and movement effects are reusable. Enemy targeting, hitbox overlap and visual feedback must agree.

## Resonance
Ability tags apply status marks or temporary constructs (crystal, conductive field, fractured ground, growth, spectral echo, gravity anchor, etc.). Other abilities trigger compatible interactions, e.g. impact + brittle crystals -> shard burst, conductive field + crystal projectile -> refracted arc. Prefer a bounded interaction table to arbitrary per-pair custom code. AI recognizes nearby compatible opportunities but never needs perfect timing for a viable duo. Solo characters can interact with own constructs for reduced/alternate benefit if balanced. Proc chains require explicit recursion, event-chain ID, internal cooldown and cap; never permit self-amplifying loops. No target exact balance values yet.

## Character progression
Shared journey level, per-character skill tree and build. Proposed: retain unlocked skills by character and shared level so new partners are usable without XP grinding. Simplified five gear slots: weapon, armor, two accessories, artifact. Equipment definitions vs unique instances; random stat rolls, level, upgrades, rarity, capacity, rune inscriptions. Item rarity distinct from enchant rarity. Specific rare artifacts and side quests carry unique effects or lore. Pets support exploration and combat as AI/helper effects, not extra controllable characters.

## Loot and enchantment
Six proposed rarity names: Common, Uncommon, Rare, Epic, Legendary, Mythic. Hybrid frequency: ordinary loot frequent, special finds rare. No numerical rates canon. Weighted seeded loot tables by encounters/difficulty/region; ensure reward visibility and test distributions.

Enchantments are character/item modifiers with triggers and reusable effects, not just numeric buffs. Examples (all original):
- Fractured Second: every fifth attack hit repeats a portion of damage after a delay.
- Familiar Pact: pet inherits a portion of elemental damage.
- Borrowed Time: heavy damage accelerates partner cooldown.
- Misdirection: dodge creates temporary decoy.
- Gravitational Debt: repeated hits trigger a pull.
- Spellweaver: alternating basic and ability casts creates a magical bonus.
- Second Horizon: compatible projectiles briefly pass through marked barriers.
- Worldscar: ultimate generates temporary altered movement/gravity zone.

Use inscription capacity; costly effects consume more capacity. Chance-based application with optional protection materials. Failure outcome and exact probabilities must be displayed before committing. Confirmed by D031 (2026-12-28): each inscription has its own displayed odds, failure can destroy the gear, and protection and success-chance modifiers exist. This replaces the earlier proposed gear-safe default, which the current build still implements. Exact odds and protection semantics are not yet decided. Simple crafting/upgrades and item salvage; no mandatory profession trees.

### Prototype rules (provisional, S03)
- Gear, skills and inscriptions change between fights only.
- 100 XP per level, maximum level 10, one point per level per character (Vigor +10 health, Edge +2 damage, 3 ranks each).
- TEMPORARY while D025 is open: an attempt uses up the rune; a committed ward is used up instead if it fails; a ward is kept on success; gear is never lost. Chances are 50 to 80% and shown before committing.
- Definitions are C# data checked by `ContentRegistry` (`PrototypeContent.cs`); no JSON or Godot Resources yet.

### Prototype expedition and save rules (provisional, S04)
- TEMPORARY while D024 is open: death loses all unbanked items, runes and wards; gear, banked things and XP are kept. Unbanked items cannot be equipped.
- Only the outpost banks; it also heals. Camps refill after returning to town.
- Save file `user://save.json` (Windows: `%APPDATA%\Godot\app_userdata\Shardbound`), one backup. An unusable save is never overwritten; move it away to start over.
- A load resumes at the last checkpoint. Quitting or using the town gate during a fight therefore escapes it with the loot; anti-reload rules are undecided.

### Prototype world rules (provisional, S06)
- Two placeholder factions; joining is once only (defection unresolved, D023). Rank 2 at 30 standing, 3 at 80.
- A contract or a skirmish pledge is completed by winning one wilderness fight. An unjoined skirmish resolves at midnight.
- 4 game minutes per second, paused with the game. Weather changes every six hours and comes from the world seed.
- Wilderness wins pay shards. Rank 2 and 10 shards hire a smith; 20 shards build a storeroom (+10 bag space).

### Prototype slice rules (provisional, S07)
- Boss: 900 health, phases at two thirds and one third. Circles hurt inside; rings hurt outside. First win: 300 XP, a ward and a unique weapon.
- Three stones in order (town, trial, wilderness) give a unique artifact once.
- Reforging: 15 shards, once per item, +8 health and/or +2 damage where the item already has it. The moth costs 10 shards and mends 5 health every 8 s of fighting, five times at most.
- 20 inscriptions, built from five effects and three triggers.

## Warfront loot state
Loot acquired in a Warfront is unsecured until banking at a valid outpost. Equipment already equipped/secured persists through death. Death respawns at checkpoint/outpost and risks a defined amount of unsecured resources only. Prevent duplication on banking, reload and death. Decision on save restrictions in expeditions is open; don't silently implement save-scumming prevention.
