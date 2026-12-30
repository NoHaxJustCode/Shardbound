# Combat and progression

> **Update 2026-12-28:** the game is now 3D in Unreal with WASD movement, mouse aim and remappable ability keys (D036, D037). Where this page says 2D, right-click movement or QWER, it describes the retired Godot prototype (D046), and so do the code and file names under the "Prototype" headings.

## Combat target
Responsive real-time 2D top-down action with mouse movement (right-click to move) and mouse aim. Skillshots, short readable windups, cooldowns and character-specific resources. Clear enemy telegraphs; dodge timing and positioning are rewarded. Protagonist plus at most one partner. Each character can be controlled, default MC when solo; other character uses automated AI. Bosses include cinematic multiphase creatures and dangerous humanoids with readable player-like kits.

Controls follow League of Legends (D030): right-click to move (hold to steer), Q, W, E and R are ability keys, aimed at the cursor. S stops and cancels held steering until right-click is pressed again. The first sandbox has a provisional Q (piercing lance) and Space dodge. For now walls stop the lance, but not basic attacks or marked ground strikes. The duo prototype uses two placeholder kits (Lancer and Blade); F1 picks the hero, F2 adds or removes the partner, Tab swaps control. If the controlled fighter falls, control passes to the survivor, and defeat needs both down (provisional). Proposed: R as the ultimate, right-click an enemy for a basic attack, Space dodge, 1/2 or Tab swap control, F pet ability. Keyboard remapping is open. Ability kits are provisional. The roster kits in characters.md have two standard abilities plus an ultimate, so their fourth key is not designed yet.

### Prototype abilities (provisional; data in `Party/Kit.cs`)
| Key | Lancer (mana) | Blade (echo, earned by basic hits) |
|---|---|---|
| Q | Lance: piercing bolt, leaves brittle | Cleave: hits all around, shatters brittle |
| W | Shatterfield: circle that bursts, slows, leaves brittle | Guard: absorbs 40 damage for 4 s |
| E | Vault: rush that hits what it passes, shatters brittle | Lunge: free rush that hits what it passes, leaves brittle |
| R | Starfall: heavy, wide, delayed circle, shatters brittle | Faultline: heavy delayed circle around you, slows, shatters brittle |

Each fighter can now mark and shatter alone. Shields and slows never add up: the larger wins. The partner AI uses the same abilities, strongest first; it never rushes a ranged fighter into the enemy and guards only once hurt.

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

Use inscription capacity; costly effects consume more capacity. Chance-based application with optional protection materials. Failure outcome and exact probabilities must be displayed before committing. Owner rule (D031): each inscription shows its own odds, a failure can destroy the gear, protection runes can protect it, and other things can raise the chance. Simple crafting/upgrades and item salvage; no mandatory profession trees.

### Prototype rules (provisional, S03)
- Gear, skills and inscriptions change between fights only.
- 100 XP per level, maximum level 10, one point per level per character (Vigor +10 health, Edge +2 damage, 3 ranks each).
- Inscribing (D031; every figure is provisional): an attempt always uses up the inscription rune. Basic success is 40 to 80% by inscription. A failure destroys the gear 10% (Common), 20%, 30%, 40% or 50% (Legendary) of the time, worn or not. So a Common attempt on plain gear is 80% success, 2% gear lost; a Legendary one is 40% and 30%.
- A protection rune committed to the attempt keeps the gear safe. It is used up if the attempt fails and kept if it succeeds.
- Reforged gear adds 10 points of success. Feeding in a second copy of the same rune adds 15 and uses it up. Bonuses stop at 95%.
- Definitions are C# data checked by `ContentRegistry` (`PrototypeContent.cs`); no JSON or Godot Resources yet.

### Prototype expedition and save rules (provisional, S04)
- TEMPORARY while D024 is open: death loses all unbanked items, runes and wards; gear, banked things and XP are kept. Unbanked items cannot be equipped.
- Only the outpost banks; it also heals. Camps refill after returning to town.
- Camps: the first is a lone guardian, the second adds 2 shardlings, the third a shardling, a spitter and a burster, the lair a shardling and a mender. The camp wakes together, and the fight is won, with one lot of XP and loot, when all of them are down.
- Lesser enemies are data in `EnemyKind.cs`: the shardling runs up and swipes; the spitter marks the ground from afar and backs away; the burster marks a wide circle around itself and is gone once it goes off; the mender hurts nobody and heals the others.
- Save file `user://save.json` (Windows: `%APPDATA%\Godot\app_userdata\Shardbound`), one backup. An unusable save is never overwritten; move it away to start over.
- A load resumes at the last checkpoint. Quitting or using the town gate during a fight therefore escapes it with the loot; anti-reload rules are undecided.

### Story places (provisional)
- `Place.cs` lists them: dominion, covenant, legion, court, freebound, unwritten. Each has a layout and one fight whose strikes repeat in a fixed order.
- The Doorkeeper (unwritten) has 1300 health and three phases. Its violet strikes hurt little but slow walking by 60% for 2.5 s; the dodge is not slowed.
- A win pays once (150 XP and miniboss loot, straight into the bag), sets the story flag `place.<id>.won`, and leaves the place quiet for good. Falling starts the fight over and loses nothing. With a full bag the item joins the unbanked finds.
- Side stories can use a quiet place: `AddFind` puts something there to take once, `StoryFight` lists fights a story can start (60 XP, won once, called off by falling), and `Walk` lists people who walk with the party from one named spot to another.
- Places cannot be entered from an expedition. A save made in one resumes in town.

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
