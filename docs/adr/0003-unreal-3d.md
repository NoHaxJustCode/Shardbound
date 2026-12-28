# ADR 0003: move to 3D in Unreal Engine

Date: 2026-12-28. Status: accepted by the owner. Supersedes the engine choice in ADR 0001.

## Context
The owner played the 2D Godot build and rejected it: flat world, no attachment, weak effects and animation. They asked for 3D, voiced cutscenes and houses to enter.

## Decision
Rebuild in Unreal Engine (5.8 planned), in this repository. Keep the Godot game untouched as reference. Story, sounds, music, rules and data carry over ([carry-over guide](../unreal/README.md)); scenes, 2D art, menus and saves are rebuilt.

## Consequences
- Stronger tools for cutscenes, faces, lighting and effects.
- Combat, menus and saves have to be rebuilt.
- Very large install; building happens mainly on the owner's Windows PC.
- Unreal assets are binary and do not merge, so give each file one owner at a time. How to store large files (for example Git LFS, which can cost money) must be settled with the owner before committing big assets.
- Unreal 5.8's MCP support for AI assistants is experimental and untested here.
- Unreal is free to start; a 5% royalty applies above $1 million revenue.
