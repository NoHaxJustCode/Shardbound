# Carrying Shardbound to Unreal

The Godot game on `main` is the reference. Rebuild from this page and `data/`; when they disagree with the C#
in `src/Shardbound.Core`, the C# and its tests (`tests/Shardbound.Core.Tests`) are right. All numbers are
provisional. The town plan is in [town.md](town.md).

## What carries over, and how

| Part | Form | How to bring it in |
|---|---|---|
| Fighters, abilities | `data/kits.json` | DataAssets or DataTables |
| Enemy kinds, wild packs | `data/enemies.json` | DataTables |
| Bosses, place fights, spots | `data/places.json` | Fight data carries over; 2D layouts are only a sketch |
| Gear, inscriptions, loot weights | `data/items.json` | DataTables |
| Factions | `data/factions.json` | DataTable |
| Dialogue, facts | `data/story.json` | Import as text, choices, conditions, effects. The story team is rewriting the opening, so don't build that part from it |
| Rules below | This page and the C# tests | Rewrite in C++; use the tests as the checklist |
| Sounds, music | Audio files in `game/` | Import |
| Godot scripts, scenes, 2D sprites, menus | Nothing | Rebuild |
| Save files | Nothing | New format; keep the stable IDs (`item.weapon.glass_edge`) |

Reusing the C# itself would need the third-party [UnrealSharp](https://github.com/UnrealSharp/UnrealSharp)
plugin. The core is small (about 4,300 lines), so a C++ rewrite is the safer choice.

**Units.** Data is in old pixels. Multiply by 2 for Unreal units (cm): 1 px = 2 cm. Walk speed 260 becomes
520 cm/s. Times are seconds.

## Controls (Avinash, 2026-12-28; replaces click-to-move)

| Action | Default (remappable; defaults other than WASD and mouse are suggestions) |
|---|---|
| Move | WASD, relative to the camera |
| Aim | Mouse cursor, projected onto the ground |
| Basic attack, interact | Left click |
| Abilities (old Q, W, E, R) | Q, E, R, F |
| Dodge | Space |
| Swap fighter | Tab |

What changes from the Godot rules, which assumed clicking:

- No pathfinding for the controlled fighter. Partner and enemies still need a navmesh.
- No target lock and no walking into range. The basic attack goes toward the cursor and hits what is within
  its range (suggested: a 90 degree arc for Cael, a fast projectile for Mira). Cooldown unchanged.
  Held button repeats.
- Over a door, person or object in reach, with no fight on, left click interacts instead.
- Abilities already aim at the cursor, so they are unchanged. A ground ability past its range lands at full range.
- Dodge goes in the movement direction, or toward the cursor when standing still.
- The "stop" order and held-button steering are gone.
- Ranges and enemy speeds were tuned for click movement. WASD makes dodging warnings easier: retune by play.

## Combat rules

- One path for player and AI: check dead, cooldown, resource; then pay, start cooldown, apply. A refused action
  changes nothing. A miss still costs.
- Mira: 100 health, mana refills 8/s. Cael: 130 health, starts empty, earns 20 per landed basic.
- **Brittle and Impact:** Brittle marks last 3 s. An Impact hit on a Brittle target consumes the mark for 15
  extra damage; that target cannot react again for 1 s. The bonus cannot chain.
- Shields do not stack (larger wins). Slows do not stack (stronger wins) and never slow the dodge.
- Dodge: 280 cm in 0.15 s, 2 s cooldown, no invulnerability. A strike hurts by where you stand when it lands.
- Enemy loop: notice, chase, wind up in plain sight, strike, recover. Being hurt alerts an idle enemy.
- Boss strikes: **Circle** hurts inside the marked area, **Ring** hurts everywhere outside it. Each phase is a
  fixed repeating list. Phases split health evenly and never go back. The Warden has 900 health (`Boss.cs`).
- Lesser enemies (`EnemyKind`): shardling rushes; spitter keeps its distance; burster marks a circle around
  itself and dies in the blast; mender never attacks and heals others by 8% of their maximum.
- Plain arena enemy: 300 health, miniboss 600, slam 25 damage, 140 cm radius, 0.8 s wind-up.

## Party

- One protagonist, at most one partner. Swap has a 1 s cooldown; a fallen fighter forces a swap.
- Partner AI, in order: get out of a marked area (dodge, else walk); follow if no enemy within 900 cm of the
  leader; use the strongest ready ability that would connect; approach; basic attack. It reacts to warnings
  after 0.4 s.

## Gear and progress

- Slots: weapon, armor, two accessories, artifact. Gear adds health and damage. Every damaging ability gets
  the damage bonus. Gear must change how the character looks (Avinash).
- Inscribing: each inscription shows its own chance. The rune is always used. On failure the gear can be
  destroyed (risk by rarity: 10/20/30/40/50%). A protection rune prevents that and is used only on failure.
  Reforged gear +10%, a spare rune +15%, capped at 95%.
- Inscriptions fire on basic hit, skill hit or dodge, every Nth time. Effects never trigger other effects; the
  same inscription on two items counts once.
- One party level, cap 10, 100 XP each. One skill point per level per character: Vigor +10 health or Edge +2 damage, 3 ranks each.
- Wild enemies scale 1x to level 3, 1.25x to level 6, then 1.5x. Story fights never scale.
- Wild loot sits in a pouch until banked at an outpost; death loses the pouch (temporary rule).
- Each won encounter pays once: 60 XP (150 miniboss), one item, a rune half the time (miniboss: rune and
  protection rune).

## Smaller systems

- Guild and world clock (`World/Realm.cs`), reforging (`Items/Crafting.cs`: 15 shards, +8 health, +2 damage),
  pet (`World/Pet.cs`: heals 5 every 8 s, at most 5 times a fight), trail secret (`Story/SecretTrail.cs`),
  chapter goals (`Story/MainRoad.cs`).
- The wilderness generator (`World/Wilderness.cs`) is a 2D grid. Keep the idea (seeded camps and lair), not
  the layout.
- Not needed: the 2D movement helpers and the save code.

## Where the Godot game stopped (2026-12-28)

- **Works on `main`:** story playable as Mira or Cael, four abilities each, risky inscriptions, wild packs with
  four lesser enemy kinds, six story places including the Doorkeeper, side-story hooks, saves. Last run before
  the last merge: 175 unit tests, 90 of 90 engine checks and the full automated playthrough passed.
- **Unfinished:** balance (never tuned by a human), a level curve for 10 hours, combat effects. Windows and
  feel were not checked for the latest work. Avinash's playtest verdict was strongly negative: flat world,
  no attachment.
- **Next:** create the Unreal project; rebuild WASD movement, mouse aim and one fight; build the town in
  [town.md](town.md) as one great first 15 minutes before adding regions.
