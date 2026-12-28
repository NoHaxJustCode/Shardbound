# Agent development instructions

## Product boundaries
- Original, single-player 3D action RPG with an angled top-down camera, for Windows; do not copy existing games' assets, story, characters, maps, interfaces, or music.
- Exactly eight selectable established protagonists. After selection, the other seven are people in the world; at most one may be an active partner (party maximum two). No hidden ninth recruitable character, inactive reserve roster, or three-person party.
- Solo travel is valid and significantly harder. All partner AI abilities are automatic. The player may switch active control with a short cooldown while the partner exists. Character choice remains the protagonist identity.
- All seven other characters can be romantic candidates. Reunions can occur conditionally; former/unselected partners continue independent stories and can become allies, rivals or enemies.
- Keep progression shared by the protagonist's journey with character-specific trees, fixed story regions and scalable Warfront/endgame zones. Death retains equipment but risks unsecured expedition resources.
- Never commit generated or ripped copyrighted/game assets, secrets, personal information, build caches, or machine-specific config.
- Narrative names, numerical tuning, exact plot twists and implementations marked PROPOSED are not approved canon. Do not silently turn OPEN items into final design.

## Source of truth and instructions
- Read README.md and docs/production/decisions.md; then task-specific docs, ADRs, and existing code.
- The latest confirmed product decision wins over prior brainstorming. Report conflicts in docs rather than guessing.
- User-confirmed decisions take precedence over proposed design. Ask the maintainer before changing an approved product rule or creating significant new canon.
- Keep AGENTS.md short and durable; detailed specs belong in docs. Update the decision register whenever a major decision changes.

## Engineering workflow
1. Identify issue/backlog ID, its dependencies and acceptance criteria. Confirm scope and inspect the existing branch before edits.
2. Keep one focused change per branch; avoid simultaneous edits to shared contracts. Do not rewrite history or force push.
3. Preserve a playable prototype after every feature. Add tests for core behavior. Do not claim tests ran unless actually executed.
4. Prefer simple, typed, data-driven C# domain modules; keep Godot scene presentation/physics/input separate from rule logic. Avoid premature ECS, network services, or a bespoke scripting language.
5. Route player and AI actions through common validation and execution. Use stable IDs and seeded RNG where reproducibility matters; don't store live Godot Nodes in domain/save state.
6. Validate new content references and save compatibility. Add migration or document reset policy explicitly.
7. Include a manual playthrough for user-facing changes; capture repro steps for bugs. If editor/runtime is unavailable, state exactly what was untested.
8. Update relevant docs, backlog state and ADRs in the same change when scope/contract changes. Do not invent a completion status.
9. PR summary: problem, implementation, test commands and outcomes, manual verification, known limitations, screenshots when relevant, and issue link. No merge until requested or maintainer approval.
10. Keep assets original/licensed and document provenance. Placeholder assets are encouraged for the first slice.

## Current priority
Read [docs/HANDOFF.md](docs/HANDOFF.md) first. The game is moving to 3D in Unreal Engine (D036); controls are WASD, mouse aim and remappable ability keys (D037). The Godot 4.8 code is reference only: do not add features to it. The priority is a playable first 15 minutes in Unreal (D043, proposed). Godot and C# wording above applies to the reference code; keep the same principles in Unreal (rules separate from presentation, data-driven content, one validation path for player and AI). The sprint plan, `plan.json` and the Godot skills are historical. The owner allows merging tested, reviewed work (D042), which replaces the no-merge rule in step 9.
