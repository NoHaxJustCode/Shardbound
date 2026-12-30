# Shardbound

> **Picking this project up? Read [docs/HANDOFF.md](docs/HANDOFF.md) first.**

Working title for an original, single-player, third-person 3D action RPG for Windows.

Five factions remember five incompatible versions of a catastrophic event. Choose one of eight established protagonists, investigate the Sundering, and journey alone or with one other character. Your partner can become a friend, lover, rival, or enemy. Combat combines skillshots, character-specific resources, build-defining enchantments, and cross-character Resonance. Contested Warfronts connect exploration, dynamic faction events, and high-risk loot.

Built in **Unreal Engine 5.9** (C++, in `unreal/`) with art made in **Blender**. These are the only supported development, build and test tools (D046).

**Status:** Early prototype. You choose Mira or Cael and fight a stone guardian in a town corner. Third-person camera, WASD to move, mouse to aim, left click to attack, Q, E, R and F for abilities, Space to dodge. The full narrative and systems are long-term goals, not the scope of the first release.

## Start here

| Document | Purpose |
|---|---|
| [Handoff](docs/HANDOFF.md) | Current state, decisions, unfinished work and next steps |
| [Unreal setup](docs/technical/unreal-setup.md) and [delivery rules](docs/technical/unreal-delivery.md) | Install steps and how to hand in work |
| [Unreal carry-over](docs/unreal/README.md) | Rules and data to rebuild from |
| [Reference](reference/README.md) | Retired code kept only until Unreal replaces it |
| [Story status](docs/story/README.md) | Approved and draft story documents |
| [3D effects](docs/design/effects-3d.md) | Attack and ability effect designs |
| [AGENTS.md](AGENTS.md) | Mandatory working agreement for coding agents |
| [Design baseline](docs/design/game-design.md) | Confirmed game direction and gameplay systems |
| [World and story bible](docs/design/world-bible.md) | Factions, races, Realms, mystery, evidence, ending branches |
| [Eight characters](docs/design/characters.md) | Roster, origins, kits, motivations, relationship behavior |
| [Partnership system](docs/design/partnerships.md) | Recruitment, solo play, romance, departures, consequences |
| [Combat and progression](docs/design/combat-and-loot.md) | Combat loop, abilities, Resonance, item and loot rules |
| [Architecture](docs/technical/architecture.md) | Modules, ownership, state, runtime and persistence |
| [Content contracts](docs/technical/content-contracts.md) | Definition/instance schemas, IDs, commands and events |
| [Testing and quality](docs/technical/testing.md) | Tests, performance, balance and acceptance criteria |
| [Decision register](docs/production/decisions.md) | Confirmed vs provisional vs open design decisions |
| [Architecture decisions](docs/adr/0001-engine-and-architecture.md) | Proposed engine and architecture tradeoffs |
| [Asset and audio direction](docs/design/art-audio.md) | Original visuals, sound, music, rights and placeholder policy |

## Build and play

On Windows with Unreal 5.9 and Visual Studio 2022 ([setup](docs/technical/unreal-setup.md)), double-click `unreal/Play.cmd`. It builds, imports the source art and sound from `art-source/` if needed, and opens the game.

## Test

```
python -m unittest discover -s unreal/Scripts -p "test_*.py"
```

The engine tests and the in-game self-test need the editor machine: see [the playtest gate](docs/production/unreal-playtest-gates.md). GitHub runs only the Python tests.

## Workflow

1. Read AGENTS.md, [the handoff](docs/HANDOFF.md) and the decision register.
2. Create a focused feature branch and build the smallest working increment.
3. Validate, update the docs that changed, and describe tests and limitations in the PR.
