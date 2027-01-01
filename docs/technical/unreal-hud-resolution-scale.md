# Canvas HUD: native-resolution readability patch

2027-01-01. Locally integrated against draft PR #74 head
`6684dd85b3921cc8e7cc37081dc163b1a409fd6f` (main base
`bf3b706b124f42865f103124feefa9bea487ddae`). Draft; not merged.
The handoff reports a 4K HUD/opening with ~15 px type. This change is a
proposal addressing actual fixed-pixel/clamped UI code; it is **not** a new
interface skin or a new renderer/DPI setting.

## Scope and implementation

`ShardboundHudScale::Viewport(width,height) = min(width/1280,height/900)`.
Coordinates come from the real UCanvas clip dimensions, not from physical
display DPI or TSR scene resolution. At equivalent 16:9 game views:

| Output | Shared HUD scale |
| --- | ---: |
| 1280×720 | 0.8 |
| 1600×900 | 1.0 |
| 1920×1080 | 1.2 |
| 2560×1440 | 1.6 |
| 3840×2160 | 2.4 |

A 4K font previously drawing 15 physical pixels without scaling should now
draw approximately 36 pixels at the same nominal font size; font rasterization
and actual perceived clarity must be checked in screenshots. Width prevents
oversized layouts in portrait/narrow windows; no fixed low-value cap blocks
large screens. Invalid/missing viewports early return. Draw coordinates,
text and background/padding use consistent scale, so text does not grow beyond
the card. Actual string measurement remains authoritative for fitting labels.

- `ShardboundHUD.cpp`: crosshair, health/shield, settings/legacy selection,
  alerts, hints and their backing panels scale together. Ability strip uses
  the same scale and reserves scaled bottom space for the health/shield.
- `ShardboundActionHUD.h`: removes 1.2 cap and scales the 88 px health reserve.
- `ShardboundOpeningPresentation.cpp`: objective cards, fallback prologue,
  selection, media preparation/skip prompt and arrival objective typography
  and margins scale together;
  existing story/choices/flow/camera logic not changed.
- `ShardboundGearUI.cpp`: original 1200×720 sheet still fits a 1280×800
  reference; drawing and hit tests share precisely the same FSheet transform.
  Button and header text fit within their actual columns/bounds; rim,
  notification padding and text scale too. No gear rule, prices, identity or
  button action changes.

This does not solve font-texture quality at high scale, change the approved
glass style, implement independent accessibility sizing or add new UI
interactions. Text fitting may shrink long remapped keys in narrow windows;
inspect readability before changing content or control behavior.

## Integration boundary

This patch does not touch the controller or narrative flow. Baseline source
files were fetched by the exact PR #74 head SHA and verified against the
GitHub blob hashes; unchanged gear and action-strip files match the staged
baseline. HUD was three-way merged and both opening conflicts reconciled
manually. Media lifecycle, reveal, camera/preview, retry and arrival logic
are unchanged; the obsolete full-screen completion placeholder was not
reintroduced. Existing gear mutual exclusion and input are preserved.
Media-embedded captions remain part of the video, not Canvas text.
Apply only after PR #74 and re-check the baseline SHA before publishing.

## Verification and acceptance

New `Shardbound.HUD.ResolutionScale` Unreal automation and expanded
`Shardbound.HUD.ActionStrip` cover 720p, 900p, 1080p, 1440p, 4K, ultrawide,
small/narrow window fitting, text overflow fallback, invalid dimensions, and
scaled spacing. All five modified C++ translation units directly compiled successfully
(exit 0) against the installed UE 5.9 MSVC toolchain using an existing Gear
checkout response, PCH and generated headers, with exact PR #74 source
headers substituted (matching generated-body line numbers). Objects are
isolated; this is not a fresh UHT/UBT build, link, or test execution.

Independent geometry verification passed at 1280x720, 1600x900, 1920x1080,
2560x1440, 3840x2160, 3440x1440, 540x960, 640x480 and 1024x768. Checks
include strip centering, scaled health reserve, selection card fit,
gear-sheet centering and sample equip-button click bounds. Source checks
confirm untouched opening media lifecycle and camera/preview logic.
These are arithmetic/source checks, not live input or rendered tests.

Run the new/updated tests after integrated UBT/UHT build. Capture native
screenshots (not compressed chat thumbnails) at 1280×720, 1920×1080,
2560×1440, 3840×2160 and 3440×1440, plus an ordinary non-16:9 window.
Check settings, both selection routes, media/fallback caption/prompt,
tutorial objective and ability cards with long remapped keys, guardian
health/alert, gear bag (full, selected, equip/inscribe controls), gear news,
and arrival HUD. Compare identical UI proportions, text clipping and
contrast; click gear controls at scaled locations and verify the actual
button action still matches its panel. Run 125%/150% Windows display scaling
where possible; don't multiply OS DPI again on actual Canvas pixels. Re-run
baseline and both opening smokes on the final integrated commit. Keep exact
resolution, source SHA, command/report and screenshot evidence. User visual
acceptance and performance remain separate.
