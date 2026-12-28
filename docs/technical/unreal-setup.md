# Unreal setup and status

Last updated: 2026-12-28.

## Status: builds and runs
Verified 2026-12-28 on Windows with Unreal 5.9.0, Visual Studio 2022 17.14 (MSVC 14.44.35230), Windows SDK 10.0.26100: `ShardboundEditor` builds, the game starts in its own window and the self-test below passes. **No person has played it yet**, so feel is unverified. A packaged build has not been tried. Git LFS is not enabled.

## Setting up a machine
1. Epic Games Launcher: install Unreal 5.9 (about 31 GB without extras).
2. Visual Studio 2022 17.14 (latest update) with **Game development with C++** and the Windows 11 SDK 26100.

## Play
Double-click `unreal/Play.cmd`: it builds if needed and opens the game. Close the window to quit. Or open `unreal/Shardbound.uproject` in the editor and press Play.

The camera is third-person over the right shoulder. The mouse turns the view and the centre crosshair aims, WASD moves relative to the camera, left click attacks (a short line), Q E R F use abilities (a coloured sphere), Space dodges, Escape frees the mouse. In the console, `Rebind Dodge LeftShift` remaps a key and saves it. All shapes, effects and numbers are placeholders.

## Town corner
`art-source/environment/town` is imported by `unreal/Scripts/import_town.py` (Play.cmd runs it when the assets are missing) into `unreal/Content`, which is not committed until Git LFS is decided. To re-import after the source changes, delete `unreal/Content/Shardbound/Environment/Town`. Play.cmd does not notice that the source changed. The game places the meshes from `ShardboundTown.cpp`; without them it shows a pillar yard. The house can be walked into, and the camera pulls in at walls. The guardian is not imported yet. Materials are plain: no toon or outline shader.

## Self-test
Run the editor with `<uproject> -game -windowed -SmokeTest -log=smoke.log`. It presses the bound keys and moves the mouse, checks movement, mouse look, dodge and the four abilities, saves a screenshot, and quits. Look for `SMOKE DONE: 0 failures` in `unreal/Saved/Logs/smoke.log`. Leave the mouse alone while it runs. With the town imported it also walks through the house door and into the house wall. It does not check that the attack does anything.

## Next steps
1. The owner plays it and says how movement and the camera feel.
2. Bring in the guardian and the Lancer (see [delivery rules](unreal-delivery.md)); decide on Git LFS with the owner before the first binary asset.
3. Try Epic's experimental MCP support (**Unreal MCP** and **Editor Toolset** plugins, localhost only, no authentication). Not tried.
4. Port the combat rules from `src/Shardbound.Core` with tests.
5. The owner's requests from playtesting: a much fuller world, enterable houses, voiced cutscenes, new animations, real ability effects, and a story that builds attachment.
