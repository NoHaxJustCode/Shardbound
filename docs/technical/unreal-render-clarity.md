# UE rendering clarity — native-resolution playtest baseline

2026-12-30. Baseline main `8ec3c24b428374494a67d2ebcfa2334a49f5d8f5`; source-only quality configuration proposal for the owner's report that everything looks low resolution.

## What we actually found

- Main's `unreal/Play.cmd` always launched with `-windowed -ResX=1600 -ResY=900`, even if the owner preferred a larger window/fullscreen. No `DefaultGameUserSettings.ini` was present.
- The local UE5.9 test host's existing `Saved/Config/WindowsEditor/GameUserSettings.ini` has `sg.ResolutionQuality=0`, 1280 × 720 and borderless mode; its previous smoke log uses an explicit 1280 × 720 window, RTX 5080 with 15.6 GiB dedicated VRAM, Epic AA/texture quality, 8x anisotropy and a 1000 MiB texture pool. That was the previous smoke session, **not** a measurement of the owner's reported session.
- UE5.9's installed `LegacyScreenPercentageDriver.cpp` and `BaseEngine.ini` confirm that 0 resolution quality means use the project default. Without an override, the desktop default is display-based automatic scaling. The engine interpolates **pixel counts** between 720p→720p and 2160p→1080p, so output is not necessarily scene render resolution. At 100% Windows DPI, 900p output implies ~751p internal (83%), 1080p ~787p (73%), 1440p ~873p (61%), 2160p 1080p (50%). Exact live render sizes depend on viewport and DPI. UE also normally chooses a secondary viewport scale from Windows DPI; high-DPI window settings default off in BaseEngine. These are evidenced resolution bottlenecks, not guesses about GPU limits.
- Town and hero import scripts do not systematically force lower texture sizes. Local source PNG header inventory: town 43 textures (27 × 1024², 15 × 256², 1 × 2048²); 15 small textures are typically simple colors, food/prop materials, etc. Mira/Cael each 9 textures: 3 × 2048², 4 × 1024², 1 × 2048×1024, 1 × 768×1024 hair. Town source has deliberately baked shading and roughness 1; normal maps were intentionally left unconnected because the approved ink outlines would produce excessive speckling. The shader samples neighboring depth/normal pixels to draw lines and inherits scene resolution. Existing outline thickness and motion-blur-disabled postprocess are unchanged.
- Texture streaming budget pressure, compression, mip selection, texel density on large walls/props, and TSR ghosting or oversoft silhouettes remain **hypotheses** for visual QA; no live streaming warning or comparative screenshot was established by this audit. Native rendering cannot invent mesh geometry/painted detail. No artificial upscale or reimport/new binary assets were made.

## Configuration change

- `DefaultEngine.ini`: set desktop **default** rendering scale to manual 100%, explicitly retain native TSR (AA method 4), set default motion blur off, allow high DPI in game mode, and use a 100% secondary game-viewport scale. The primary `r.ScreenPercentage` itself is **not pinned** in project config, so explicit saved resolution quality (>0), game settings and overrides still control internal scale. A saved user opt-in dynamic-resolution choice is not overwritten.
- `DefaultGameUserSettings.ini`: fresh settings permit native borderless desktop resolution, 0/default primary scale and no dynamic resolution. Version 5 is the installed 5.9 engine's current schema, so existing valid settings are not reset. Existing user settings take precedence; no Saved/config file is overwritten. On an older saved windowed resolution remain respectful of that choice.
- `DefaultScalability.ini`: 16x anisotropy for Epic/Cinematic; Epic texture pool 2048 MiB and VRAM-limited. Lower scalability presets and their memory budgets remain untouched. This may improve texture detail at grazing angles or under streaming pressure, but isn't proof of a source texture problem.
- `Play.cmd`: no forced output resolution. The default launch now respects the Unreal settings; optionally forward engine arguments. No changes to hero kits, gameplay, opening flow, assets, or saves.

## Suggested playtest presets

Preferred: native 2560×1440 output with native 100% primary scale and Epic texture/AA quality on the RTX 5080. Native 1080p for lower load, or 4K native if the display and frame pacing support it. 4K with 75% primary scale is a deliberate performance alternative; it renders roughly 2880×1620 before TSR rather than confusing output size with scene render size. These are recommended options, not forced settings or promised FPS.

Start normally with `Play.cmd` (saved/default size). For controlled comparisons on a suitable display:

```cmd
Play.cmd -windowed -ResX=1920 -ResY=1080
Play.cmd -windowed -ResX=2560 -ResY=1440
Play.cmd -fullscreen -ResX=3840 -ResY=2160
Play.cmd -OpeningPrototype
```

Add `-OpeningPrototype` to any resolution comparison when that flow is available. The startup resolution may be clamped to the actual monitor/work area; fullscreen may switch display mode. Explicit Unreal launch arguments can affect the runtime window state, so the normal launcher does not provide them automatically.

Inspect the gameplay console values `r.ScreenPercentage`, `r.ScreenPercentage.Default`, `r.ScreenPercentage.Default.Desktop.Mode`, `r.SecondaryScreenPercentage.GameViewport`, `r.AntiAliasingMethod`, `sg.ResolutionQuality`, `r.DynamicRes.OperationMode`, `r.Streaming.PoolSize` and `stat streaming`; use actual output/renderer stats, not a scaled chat screenshot. In an isolated QA session, temporarily use `r.ScreenPercentage 100` or `r.ScreenPercentage 75` to compare; do not ship a hard console override or silently edit the player's saved settings. A persistent in-game resolution/quality selector belongs to the UI/settings implementation, not this config-only change.

## Verification status

Static validation against installed 5.9 source/config: desktop enum Manual = 0, TSR = 4, nonzero saved scale overrides the project default, secondary DPI scale is explicitly supported, user settings version = 5, texture configuration uses ordinary scalability groups. Tested by source inspection and INI/launcher structural checks. The old and new actual rendered views have **not** yet been compared in the running editor; no performance or perceived-sharpness guarantee.

On the editor/QA host:
1. Save existing screenshot evidence from the same hero pose, camera orientation, town/plaza scene and lighting. Reproduce output dimensions and inspect actual rendering scale.
2. Use the new config at 1080p/1440p/4K, including 125%/150% Windows scaling where practical. Capture native screenshots, compare detail in faces/hair, world surfaces, silhouettes, fonts/HUD and outlines while still and while moving. Ensure no excess ghosting/shimmer, overly thick/ringing black lines, HUD clipping or incorrect click targets. Ensure the explicit primary scale of a pre-existing valid saved preference is retained.
3. At 1440p native record frame time/FPS, GPU memory and streaming over-budget status, including first load and dense effects. If the Epic preset is too expensive, lower user-selected quality/scale instead of automatically switching every player's screen resolution.
4. Run ordinary sandbox SmokeTest plus opening flow tests unchanged. Test launch arguments and saved settings persistence without deleting a user config. Follow with owner playtest.
5. If scene looks sharper but art is still unconvincing, prioritize authored near-camera materials/details, meshes/animations and improved source texture texel density; do not erase the original drawn style by applying aggressive sharpening or disabling all mips. A/B FXAA/TSR, mip filtering or outline blendable location only if captures substantiate that they are the next bottleneck.
