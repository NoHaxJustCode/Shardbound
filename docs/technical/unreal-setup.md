# Unreal setup and status

Last updated: 2026-12-28.

## Status: the Unreal code has never been compiled or run
`unreal/` was written by hand before the engine was installed. Treat every file in it as untested.

| Item | State |
|---|---|
| Epic Games Launcher | Installed on the owner's PC |
| Unreal Engine 5.8 | **Not installed** |
| Visual Studio 2022 | Installed (17.14.5), but **too old for UE 5.8** and without the game development workload |
| MSVC toolset | 14.44.35207 installed; UE 5.8 needs 14.44.35211 or later (14.51 is not supported) |
| Windows SDK | 10.0.22621 installed (the minimum; 10.0.26100 recommended) |
| .NET SDK | 10.x installed |
| Git LFS | Installed, not yet enabled for this repository |

Versions from [Epic's specifications](https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine?application_version=5.8).

## Install steps
1. Epic Games Launcher: the owner signs in, then Unreal Engine → Library → add engine 5.8 → Install, and accepts the license. Leave out other platforms and debug symbols. Roughly 40 to 60 GB (estimate; the launcher shows the real figure). Put it on the drive with the most room.
2. Visual Studio Installer: update Visual Studio 2022, then Modify and add **Game development with C++** (roughly 10 to 15 GB, estimate). The owner has been asked whether to do this and has not yet answered.

Nobody but the owner types the Epic password or accepts the license. Nothing paid.

## Build and run (untried)
Right-click `unreal/Shardbound.uproject` → Generate Visual Studio project files, then open the `.uproject` and accept the rebuild prompt. Press Play.

Expected: a floor with eight pillars, a cylinder hero seen from an angled camera. WASD moves, the mouse aims, left click attacks (a short line), Q E R F use abilities (a coloured sphere), Space dodges. In the console, `Rebind Dodge LeftShift` remaps a key and saves it. All shapes, effects and numbers are placeholders.

## Next steps
1. Install the two items above.
2. Compile, fix what fails, play it, and replace this status section with what was really verified.
3. Try Epic's experimental MCP support: enable the **Unreal MCP** and **Editor Toolset** plugins, turn on auto start of the server (localhost only, no authentication), and point the assistant at `http://127.0.0.1:8000/mcp`. Not tried yet, so its reliability is unknown.
4. Decide on Git LFS with the owner before the first binary asset (see [delivery rules](unreal-delivery.md)).
5. Port the combat rules from `src/Shardbound.Core` with tests (Unreal Automation Tests).
6. Then the owner's requests from playtesting: a much fuller world, enterable houses, voiced cutscenes, new animations, real ability effects, and a story that builds attachment.
