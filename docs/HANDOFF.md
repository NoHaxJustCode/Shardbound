# Handoff: start here

Snapshot: 2026-12-28, about 17:20 UTC. This page wins over older documents where they disagree. More detail is being added under `docs/handoff/`.

## What changed today (CONFIRMED by the owner, Avinash)

1. **The game becomes 3D, in Unreal Engine** (5.8 planned). The Godot 4.8 game on `main` is now **reference only**. Do not add to it.
2. **Controls:** WASD moves, the mouse points and interacts, abilities are on other, remappable keys. This replaces right-click to move and QWER (D030).
3. **The owner played the Godot build and rejected it.** It was walking, interacting and random-feeling text, with no attachment. They want a much fuller map, houses you can enter, voice-acted cutscenes, new animations and real ability effects instead of red and blue circles.
4. **Merging:** the owner gave free rein to merge tested, reviewed work. Spending money and signing up to services are not covered.

## Our suggestions, not yet approved

- Default keys: left click to attack and interact; Q, E, R, F for abilities; Space to dodge.
- Make one great first 15 minutes before any more chapters or side stories.
- A new opening in which Wren, a nine-year-old, is taken. **The owner has not approved that Wren is the one lost.**

## State

| Area | State |
|---|---|
| Godot game on `main` | Title to three endings, tested by automation only. Rejected on feel. Reference for rules, story, sound and UI. |
| Unreal project | Just started. Engine not installed yet: waiting on the owner to install Unreal and approve a Visual Studio update. |
| Story, art, effects, cutscenes | In progress on separate branches. |

## Next steps, in order

1. Owner installs Unreal and approves the Visual Studio update.
2. Create the Unreal project on its own branch; get a 3D hero moving with WASD, mouse aim, four abilities and dodge.
3. Build the first 15 minutes on it.
4. Have the owner play it. Automated tests never count as their view of how it feels.

## Rules that still apply

Read [AGENTS.md](../AGENTS.md) and the [decision register](production/decisions.md). Use original or properly licensed assets only. Never commit secrets, personal details or machine paths.
