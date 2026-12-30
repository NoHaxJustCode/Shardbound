# Development backlog

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../../HANDOFF.md).

Status: B001 done; B002 to B008 implemented but not accepted (see sprints/plan.json); everything else NOT STARTED. B001–B021 are the original epic-level descriptions; not GitHub issues yet. The [sprint delivery plan](sprint-plan.md) decomposes every epic into agent-sized cards/work packages with explicit dependencies, acceptance and verification. Start at S00-01 (B001). Scope changes require updated acceptance criteria. Development agents may split tasks, but do not begin blocked work unless planning/interface-only.

| ID | Milestone | Task | Dependencies | Acceptance criteria |
|---|---|---|---|---|
| B001 | M0 | Bootstrap Godot .NET project and C# solution | — | Choose pinned compatible editor/.NET versions, minimal Windows target scene, pure core library + test project, gitignore, actual setup/build/run instructions; launch locally if tools available, run tests or report missing runtime. |
| B002 | M1 | Player movement and mouse aiming | B001 | Right-click movement with pathfinding, collisions, camera follows, aimed indicator, adjustable speed, same speed in every direction; manual smoke. |
| B003 | M1 | Combat action contract and simple basic hit | B002 | Validates actor/target/range, applies hit/damage, health clamp, death state; shared player/AI command contract and tests. |
| B004 | M1 | Aimed ability, resource and cooldown | B003 | One Cael or Seris skillshot; command validates cost/cooldown, hit feedback, no double casts; test. |
| B005 | M1 | Enemy AI, dodge and telegraph | B004 | One enemy uses telegraphed attack with avoidable damage, death/reset loop, fair hitboxes and input. |
| B006 | M2 | Party aggregate and character selection stub | B005 | Exactly one MC, optional one partner; no self/third; solo supported; selected identity separate from controlled actor. |
| B007 | M2 | Partner AI + swap control | B006 | Two prototype kits, auto abilities for non-controlled partner, control switch cooldown, AI exclusive with player input, departure sets control MC. |
| B008 | M2 | Tags and Resonance resolver | B004,B007 | At least one compatible interaction and incompatible case; bounded chain/recursion rules, deterministic domain tests. |
| B009 | M3 | Immutable definitions and content registry | B004 | Validate stable IDs, references, typed effects with fixtures; no duplicate authoritative IDs. |
| B010 | M3 | Item instances and inventory/equip | B009,B006 | Five slots, unique ownership, equipped stats applied/removed correctly, no over-capacity. |
| B011 | M3 | Seeded drops and rune application | B010,B008 | Weighted loot, rarity display, at least five original enchantments, visible chance/protection rules, tests on proc and failure. |
| B012 | M4 | Versioned save snapshots | B011 | Save/load identity, inventory, progression and partner; corrupt save handling and no duplicate items; tested round trip. |
| B013 | M4 | Handcrafted town/gateway and seeded wilderness | B005,B012 | Scene travel/checkpoint; seeded POIs reachable; distinct non-story scaling rule; consistent reload. |
| B014 | M4 | Warfront unsecured/bank/death loop | B011,B013 | Enter, collect, bank, respawn; secured gear safe; no duplicate items through reload or repeated commands. |
| B015 | M5 | Truth ledger and authored quest/dialogue graph | B012,B013 | Two contrasting origin beliefs, evidence/disclosure per actor; one VN scene, gated choices, save persistence, solo route. |
| B016 | M5 | Relationship state and partner departure/reunion | B007,B015 | All 8 data identities validated; partner change atomic; independent ex state, conditional reunion, confrontation based on context; no third or romance-only required path. |
| B017 | M6 | Faction membership, reputation and dynamic event | B013,B015 | Two factions, rank contract, territory event with player decision; state persists; no army UI. |
| B018 | M6 | Day/night, schedules and HQ service | B017,B012 | Game clock, one schedule, one time/weather-conditioned event, one HQ upgrade; offscreen aggregate update. |
| B019 | M7 | Boss and side quest reward | B008,B011,B015 | Phase-based original boss with telegraphs, optional quest yields unique loot; solo/duo paths possible. |
| B020 | M7 | UX, original audio and slice validation | B014,B016,B018,B019 | UI clarity, sound cues/music transitions, controls/settings, tested benchmark, provenance and end-to-end checklist. |
| B021 | M8 | Roster and campaign expansion plan | B020 | Validate one origin/partner arc at a time, 56-directed combination matrix, five leaders evidence/ending paths, maintain playable release. |

## Issue/PR format
- Context and intended player impact
- Scope and non-goals, dependencies
- Relevant spec and decisions
- Measurable acceptance criteria
- Automated and manual test steps, actual outcomes
- Risks/open decisions and screenshots where applicable

Use isolated branches; tackle one task at a time. Update status in PR or issue when actually completed. No unsupported claims about the game running.
