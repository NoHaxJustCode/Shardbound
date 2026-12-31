# Unreal setup and status

Last updated: 2026-12-28.

## Status: builds and runs
Verified 2026-12-28 on Windows with Unreal 5.9.0, Visual Studio 2022 17.14 (MSVC 14.44.35230), Windows SDK 10.0.26100: `ShardboundEditor` builds, the game starts in its own window and the self-test below passes. **No person has played it yet**, so feel is unverified. Packaging was added later (see below). Git LFS is not enabled.

## Setting up a machine
1. Epic Games Launcher: install Unreal 5.9 (about 31 GB without extras).
2. Visual Studio 2022 17.14 (latest update) with **Game development with C++** and the Windows 11 SDK 26100.

## Play
Double-click `unreal/Play.cmd`: it builds if needed and opens the game. Close the window to quit. Or open `unreal/Shardbound.uproject` in the editor and press Play.

The game opens on a choice of hero (1 Mira, 2 Cael); Tab brings it back outside a fight, and `-Hero=Cael` on the command line skips it. The camera is third-person over the right shoulder. The mouse turns the view and the centre crosshair aims, WASD moves relative to the camera, left click attacks, Q E R F are the four abilities of each hero, Space dodges, Escape frees the mouse. In the console, `Rebind Dodge LeftShift` remaps a key and saves it. Numbers are provisional.

## Town corner
`art-source/environment/town` is imported by `unreal/Scripts/import_town.py` (Play.cmd runs it when the assets are missing) into `unreal/Content`, which is not committed until Git LFS is decided. To re-import after the source changes, delete `unreal/Content/Shardbound/Environment/Town`. Play.cmd does not notice that the source changed. The game places the meshes from `ShardboundTown.cpp`; without them it shows a pillar yard. The house can be walked into, and the camera pulls in at walls. The drawn look (approved 2026-12-28) is in: flat textures with roughness 1 and no normal maps (their bumps came out as ink specks), an ink-outline post-process that import_town.py builds from the code in the art README, and a warm sun with cool fill and sky light set in `ShardboundGameMode.cpp`. Two shadowless fill lights keep walls in shade readable, the paving is tinted down, and the same post-process paints flat clouds on the sky. There is no toon shadow step. To re-import after changing the look, delete the Town folder under Content.

## Characters
`unreal/Scripts/import_characters.py` imports the Lancer (`art-source/characters/mira`: idle, walk, run, thrust, spear on `weapon_r`) and Cael (`art-source/characters/cael`: his own skeleton, sword, the same look) and the stone guardian (idle, walk, slam). Each hero's numbers are in `AShardboundCharacter::Kit`: Cael has 130 health, a 14 damage cut with 1.2 m reach and a Cleave on Q (30 damage, 2.2 m around, every 4 s). Both blink, and Cael looks serious while the guardian is fighting.

Attack and ability effects are drawn shapes (flat colour with ink edges) built each frame by `ShardboundEffects.cpp` on a procedural mesh with the generated material `M_FX`; they are not Niagara and do not yet use the art in `art-source/vfx`. Teal is Mira, gold is Cael, red means danger. Effects only show what happens: the hero and guardian code decide hits, including Guard's 40-point shield and the delay before Shatterfield, Starfall and Faultline land. Her look follows the art README: unlit flat colour with one hard shadow, an overlay outline, and a custom stencil so that the town's ink pass leaves her alone. The game traces toward the sun and puts all of her in shade behind a building. Play.cmd imports when assets are missing; after art or script changes delete `unreal/Content/Shardbound/Characters` and `Environment/Town`. Skeletons, clips and scale are unchanged from the first import. The guardian was exported in metres and its imported clips lose the root bone scale of 100, so the game scales it by 100; export new models in centimetres.

## Guardian fight
`ShardboundGuardian.cpp`, numbers provisional and taken from the prototype rules at 1 unit = 2 cm: it notices Mira at 8.4 m, walks up, and marks a 2.2 m circle where she stands. The red ring fills for 1.2 s, then hits for 25. Its health is 300 and hers 100. The thrust does 10 within 3 m ahead, Q does 20 along 9 m every 3 s. It has no path finding, gives up beyond 22 m from its post, and stands up again 15 s after falling. After a loss both restart after 4 s. There is no death animation for either. A basic hit pauses the hero's pose for 0.08 s.

Sound uses the files in `art-source/audio` (heavy style) plus Kenney concrete footsteps from `tools/audio/recordings`, imported by `Scripts/import_audio.py`. `ShardboundSound.cpp` plays each cue at the moment of the cast or the hit, and switches from the town theme to the fight theme while the guardian is hunting. Hits, blows taken and big landings shake the camera lightly. Escape pauses the game, frees the mouse and shows the settings: 1/2 music, 3/4 effects, 5 shake on or off; they are saved per user.

## Packaging
`unreal/Package.cmd` (or `Package.cmd Shipping`) makes a Windows build that runs without the editor, in `unreal/Saved/Packaged/<config>/Windows`. It deletes and re-imports `Content/Shardbound`, fails if `Scripts/check_content.py` finds an asset missing, and cooks everything under `/Game/Shardbound` (the game loads by path, so nothing else would pull it in). A Development package then runs the self-test below on itself. Close the editor first. The game has no Quit button yet; use Alt+F4.

## Self-test
Run the editor with `<uproject> -game -windowed -SmokeTest -log=smoke.log`. It presses the bound keys and moves the mouse, checks movement, mouse look, dodge and the four abilities, saves a screenshot, and quits. Look for `SMOKE DONE: 0 failures` in `unreal/Saved/Logs/smoke.log`. Leave the mouse alone while it runs. With the town imported it also walks through the house door and into the house wall. It fights the guardian (hit, dodge, win, lose, restart). It also checks that the Lancer idles, runs and thrusts, and saves screenshots of her and the guardian; look at those, because the checks do not see the guardian.

## Next steps
1. The owner plays it and says how movement and the camera feel.
2. Finish the drawn look (see [delivery rules](unreal-delivery.md)); decide on Git LFS with the owner before the first binary asset.
3. Try Epic's experimental MCP support (**Unreal MCP** and **Editor Toolset** plugins, localhost only, no authentication). Not tried.
4. Port the combat rules from `reference/godot-rules` with tests.
5. The owner's requests from playtesting: a much fuller world, enterable houses, voiced cutscenes, new animations, real ability effects, and a story that builds attachment.
