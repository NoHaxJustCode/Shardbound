# Shardbound

> **Picking this project up? Read [docs/HANDOFF.md](docs/HANDOFF.md) first.**

Working title for an original, single-player, 3D action RPG for Windows, seen from an angled camera.

Five factions remember five incompatible versions of a catastrophic event. Choose one of eight established protagonists, investigate the Sundering, and journey alone or with one other character. Your partner can become a friend, lover, rival, or enemy. Combat combines skillshots, character-specific resources, build-defining enchantments, and cross-character Resonance. Contested Warfronts connect exploration, dynamic faction events, and high-risk loot.

**Moving to Unreal (2026-12-28):** new work goes in `unreal/`, which builds and runs as an early test yard; start with [Unreal setup and status](docs/technical/unreal-setup.md). The description below is of the Godot build, kept as reference.

**Status:** Early prototype. You choose Mira or Cael, hear the opening of the story and fight in a small arena. Right-click to move or attack, S to stop, Q, W, E and R for abilities, Space to dodge, Enter to restart after a fight. F1 switches hero, F2 adds a partner who fights alongside you, Tab swaps which one you control, F3 brings in a miniboss, and I opens the gear screen (items, skill points and inscriptions from won fights; X twice discards an item). F uses a gateway: the trial arena leads to a town, and the town to a wilderness where loot is lost on death unless you bank it at the outpost. Later camps there are packs. The game saves itself and resumes at your last checkpoint. In town, talk to Tamsin and read the old ledger with F, talk to your partner with T, and read the journal with J. After chapter 2 a travel gate in town leads to five factions, and the story runs through to three endings; [the outline](docs/design/story.md) has spoilers. The town also has a faction board, a guild hall, a courier and a campfire that passes time. A sealed door in town leads to a placeholder boss, weathered stones hide a side trail, the smith reforges gear (V on the gear screen), and Esc opens settings. The first implementation target is a small continuously playable combat sandbox. The full narrative and systems are long-term goals, not the scope of the first release.

## Start here

| Document | Purpose |
|---|---|
| [Handoff](docs/HANDOFF.md) | Current state, decisions, unfinished work and next steps |
| [Unreal setup](docs/technical/unreal-setup.md) and [delivery rules](docs/technical/unreal-delivery.md) | Install steps and how to hand in work |
| [Unreal carry-over](docs/unreal/README.md) | Rules and data to rebuild from |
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
| [Roadmap](docs/production/roadmap.md) | Ordered milestones, scoped first slice |
| [Sprint delivery plan](docs/production/sprint-plan.md) | Ordered execution plan, 106 cards / 127 dispatchable units and gate evidence |
| [Task backlog](docs/production/backlog.md) | Agent-sized tasks with dependencies and acceptance criteria |
| [Decision register](docs/production/decisions.md) | Confirmed vs provisional vs open design decisions |
| [Architecture decisions](docs/adr/0001-engine-and-architecture.md) | Proposed engine and architecture tradeoffs |
| [Asset and audio direction](docs/design/art-audio.md) | Original visuals, sound, music, rights and placeholder policy |

## Initial workflow

1. Read AGENTS.md and the decision register.
2. Pick the first ready sprint task in [the delivery plan](docs/production/sprint-plan.md); B001 starts with S00-01. Scope narrowly.
3. Create an isolated feature branch and build the smallest working increment.
4. Validate acceptance criteria and maintain a playable main branch.
5. Update docs for changed contracts; describe tests, limitations and follow-ups in the PR.

## Run the Godot reference game

Install the **.NET** build of [Godot 4.8](https://godotengine.org/download/) and the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0). Then import `game/project.godot` in Godot and press **F5**.

From the repository root:

```
dotnet build Shardbound.sln
dotnet test Shardbound.sln
```

Engine smoke test (opens a game window; set `GODOT` to the Godot .NET executable):

```
python tools/run_engine_smoke.py
```

Full playthrough with simulated clicks and keys, from a first launch to after the boss (build and import first; it uses its own save, never yours):

```
python tools/run_playthrough.py
```

## Mac build

With Godot's 4.8 .NET export templates installed (they can be built from Linux or Windows):

    mkdir -p build/macos
    godot --headless --path game --export-release macOS ../build/macos/Shardbound.zip

The app is ad-hoc signed and not notarized, so macOS asks the player to allow it in Privacy & Security.
