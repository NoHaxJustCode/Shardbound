# ADR 0003 — 3D, built in Unreal Engine

Date: 2026-12-28. Status: accepted by the owner (D037). Supersedes the engine choice in ADR 0001; its rule that game rules stay separate from presentation still holds.

## Context
After playtesting the 2D Godot build the owner asked for a fuller world, voiced cutscenes, houses the player can enter, new animations and real ability effects, then asked for 3D and chose to move to Unreal at once, without a trial step.

## Decision
- Unreal Engine 5.8, C++ for rules and input, Blueprints only for presentation wiring.
- The Unreal project lives in `unreal/`. The Godot game stays in `game/`, `src/` and `tests/` as the working reference until the Unreal build replaces it. Do not add features to it.
- Story, voices, sounds, music and design rules carry over. Combat, menus and saves are rebuilt.

## Consequences
- Editor assets are binary and cannot be merged: one writer at a time (see [delivery rules](../technical/unreal-delivery.md)).
- Only a machine with the engine installed can compile and verify.
- Unreal is free to use, with a royalty only after a product earns US$1 million.
