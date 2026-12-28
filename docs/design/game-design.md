# Game design: Shardbound

> **Update 2026-12-28:** the game is now 3D in Unreal with WASD movement, mouse aim and remappable ability keys (D036, D037). Where this page says 2D, right-click movement or QWER, it describes the Godot reference game.

Status: baseline from player decisions, with proposed details identified in the decision register.

## Identity and pillars

- A lore-rich action RPG whose central mystery is uncovered through evidence and contradictory inherited histories.
- Responsive MOBA-inspired aimed abilities, character-specific resources, Resonance, and challenging fair bosses.
- Loot and buildcraft: frequent ordinary rewards, genuinely rare exceptional items and enchantments that change gameplay.
- Exploration: handcrafted open zones connected by towns and gateways, with procedural wilderness.
- Faction rivalry and high-risk Warfront expeditions are integral to the adventure.
- **One meaningful partnership:** choose one of eight characters as protagonist; select at most one of the seven encounters as an active partner. Travel solo if desired, at significantly higher combat difficulty than with a partner.
- Colorful stylized anime adventure with increasingly dark implications, expressive visual-novel-style dialogue, original adaptive music.
- Windows PC; single-player; no network dependency; incremental systems layered on a playable prototype.

## Core loop
Visit town/guild, prepare character builds, accept story or optional contracts, explore and fight, find equipment/inscriptions/evidence, return safely, invest shared progression and character-specific skills, then unlock new zones and narrative branches. Players can return to earlier zones for secrets and faction changes. Warfronts introduce repeatable risk/reward; story areas preserve authored pacing and fixed region levels.

## Protagonist and partner
Eight authored adult characters, each a valid protagonist with inherited faction memories, individual personality, combat/resource kit, point of view and starting relationships. The other seven are independent NPCs. Only one partner may travel alongside the protagonist. They fight using automatic AI. Switch direct control on a short cooldown; protagonist identity is invariant. Partnership and romance are distinct. Any other character can be romanced; no mandatory romance. Departure/reunion depends on context. See partnerships.md and characters.md.

## Realms and travel
Open zones with towns, gateways, authored dungeons, handcrafted major landmarks and procedural wilderness. Verdantis (living frontier), Veyr (arcane industrial hub), Ossara (sleeping gods), Nerathis (drowned kingdom), and the hidden Unwritten are proposed locations. Gateways are unlocked through narrative milestones. Earlier content remains explorable. The Freebound can operate from a gateway guild hub; races are distinct from political factions.

## Factions
Five factions have opposed interests, distinctive cultures, gear and questlines. Players can join an existing faction and advance through achievements and story contracts. They participate as adventurers, not army commanders. Territory, merchant inventory, access, quest conditions and NPC allegiance can change due to decisions and simulation. Avoid simplistic one-race/one-faction logic. Defection details are open. Higher ranks can unlock equipment, contracts, regional access and faction-specific progression.

## Warfront
- Contested territory near each Realm, mixing procedural routes with authored landmarks and encounters.
- Rival NPC adventurers, faction patrols, roaming minibosses, world bosses, contested caches, caravans and hidden dungeons.
- Enter prepared; obtain unsecured loot; decide whether to push further; return to friendly outposts to secure resources.
- Death/respawn removes some unsecured loot/resources. Permanent equipment remains safe; exact lost fraction is a tuning question. Secure inventory cannot also be lost due to an expedition failure.
- Fixed story-region enemy levels; scale Warfronts and optional endgame encounters through explicit difficulty rules rather than making everything match player level.
- Rare encounters may depend on weather/time, but should include discoverable clues and avoid opaque mandatory waits.

## Guild headquarters
Upgradeable base with recruitable service NPCs (not playable partners): forge, inscription station, contracts, creature sanctuary, archive/lore journal, social space, merchants, gateways. Simple gear crafting and upgrades; no complex mandatory professions or army management. Services should open gradually.

## Progression and side content
Shared party/journey level; individual character skills; simplified equipment with deep enchantments; racial exploration/combat perks; pet utility for exploration and combat; optional hidden bosses, unusual loot contracts, rare equipment and secret areas. Endgame is optional high-level bosses and challenging dungeons, not mandatory endless grinding. Narrative choices can permanently affect faction control, relationships and world outcomes.

## Difficulty, audio, controls
Challenging but fair. Right-click movement, QWER abilities, mouse aiming, basic attacks, abilities, dodge, character switching. Proposed mapping and ability counts in combat-and-loot.md. Full day/night, weather, NPC schedules and dynamic events in the long-term game; prototype only the systems needed in the slice. Original music and SFX with state-based transitions.

## Out of scope for first playable slice
Full five-Realm campaign, all eight completed kits or 56 origin/partner permutations, voice acting, elaborate headquarters, complete faction simulation, procedural narrative generation, automatic dialogue writing, network multiplayer, monetization, gamepad polish, commercial-grade asset library.
