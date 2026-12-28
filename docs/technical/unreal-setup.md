# Unreal setup and status

Last updated: 2026-12-28.

## Status: builds and runs
Verified 2026-12-28 on Windows with Unreal 5.9.0, Visual Studio 2022 17.14 (MSVC 14.44.35230), Windows SDK 10.0.26100: `ShardboundEditor` builds, the game starts in its own window and the self-test below passes. **No person has played it yet**, so feel is unverified. A packaged build has not been tried. Git LFS is not enabled.

## Setting up a machine
1. Epic Games Launcher: install Unreal 5.9 (about 31 GB without extras).
2. Visual Studio 2022 17.14 (latest update) with **Game development with C++** and the Windows 11 SDK 26100.

## Play
Double-click `unreal/Play.cmd`: it builds if needed and opens the game. Close the window to quit. Or open `unreal/Shardbound.uproject` in the editor and press Play.

WASD moves, the mouse aims, left click attacks (a short line), Q E R F use abilities (a coloured sphere), Space dodges. In the console, `Rebind Dodge LeftShift` remaps a key and saves it. All shapes, effects and numbers are placeholders.

## Self-test
Run the editor with `<uproject> -game -windowed -SmokeTest -log=smoke.log`. It presses the bound keys, checks movement, mouse facing, dodge and the four abilities, saves a screenshot, and quits. Look for `SMOKE DONE: 0 failures` in `unreal/Saved/Logs/smoke.log`. Leave the mouse alone while it runs. It does not check that the attack does anything.

## Next steps
1. The owner plays it and says how movement and the camera feel.
2. Bring in the town pieces and the Lancer as they arrive (see [delivery rules](unreal-delivery.md)); decide on Git LFS with the owner before the first binary asset.
3. Try Epic's experimental MCP support (**Unreal MCP** and **Editor Toolset** plugins, localhost only, no authentication). Not tried.
4. Port the combat rules from `src/Shardbound.Core` with tests.
5. The owner's requests from playtesting: a much fuller world, enterable houses, voiced cutscenes, new animations, real ability effects, and a story that builds attachment.
