# Windows release and benchmark (S07-07)

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../../HANDOFF.md).

Nothing here publishes or installs anything. `build/` is ignored by git.

1. Get `Godot_v4.8-stable_mono_export_templates.tpz` and `SHA512-SUMS.txt` from the `4.8-stable` release of `godotengine/godot-builds`, and check the hash.
2. Copy the Godot .NET editor folder to a scratch folder and add an empty file named `_sc_` beside the exe (self-contained mode).
3. From the `.tpz` (a zip), put `windows_release_x86_64.exe`, `windows_release_x86_64_console.exe` and `version.txt` in `editor_data/export_templates/4.8.stable.mono/` in that folder.
4. With that editor:
   - `godot --headless --path game --import`
   - `godot --headless --path game --export-release Windows ../build/windows/Shardbound.exe` (create `build/windows` first). The `data_Shardbound.Game_windows_x86_64` folder beside the exe is part of the build.
5. Benchmark (about 70 seconds, leave the window in front): `build\windows\Shardbound.exe --log-file <full path>\bench.txt -- --benchmark`

The benchmark is both fighters against the boss, timed with vsync and then uncapped. It does not read or write the save. The target is 60 FPS (16.7 ms a frame).
