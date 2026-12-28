# Unreal setup and status

Last updated: 2026-12-28.

## Status: tried to compile, blocked by the old C++ compiler
`unreal/` has **never compiled or run**. On 2026-12-28 a build of `ShardboundEditor` with Unreal 5.9 stopped before compiling any file: the installed MSVC 14.44.35207 is banned by the engine. Treat all the code as untested.

| Item | State |
|---|---|
| Unreal Engine | **5.9.0 installed** |
| Visual Studio 2022 | 17.14.5 installed, needs an update; no game development workload |
| MSVC toolset | 14.44.35207, **banned**; needs 14.44.35211 or later in the 14.44 line, or 14.50.35723 or later (14.51 is banned) |
| Windows SDK | 10.0.22621 (the minimum; 10.0.26100 preferred) |
| .NET SDK | 10.x installed; the engine also bundles its own |
| Git LFS | Installed, not yet enabled for this repository |

Versions from `Engine/Config/Windows/Windows_SDK.json` in the installed engine.

## Install step still needed
Visual Studio Installer: update Visual Studio 2022, then Modify and add **Game development with C++** (roughly 10 to 15 GB, estimate). The owner has been asked and has not yet answered. Do not start it without their yes.

## Build and run (untried)
Right-click `unreal/Shardbound.uproject` → Generate Visual Studio project files, then open the `.uproject` and accept the rebuild prompt. Press Play.

Expected: a floor with eight pillars, a cylinder hero seen from an angled camera. WASD moves, the mouse aims, left click attacks (a short line), Q E R F use abilities (a coloured sphere), Space dodges. In the console, `Rebind Dodge LeftShift` remaps a key and saves it. All shapes, effects and numbers are placeholders.

## Next steps
1. Update Visual Studio as above.
2. Compile, fix what fails, play it, and replace this status section with what was really verified.
3. Try Epic's experimental MCP support: enable the **Unreal MCP** and **Editor Toolset** plugins, turn on auto start of the server (localhost only, no authentication), and point the assistant at `http://127.0.0.1:8000/mcp`. Not tried yet, so its reliability is unknown.
4. Decide on Git LFS with the owner before the first binary asset (see [delivery rules](unreal-delivery.md)).
5. Port the combat rules from `src/Shardbound.Core` with tests (Unreal Automation Tests).
6. Then the owner's requests from playtesting: a much fuller world, enterable houses, voiced cutscenes, new animations, real ability effects, and a story that builds attachment.
