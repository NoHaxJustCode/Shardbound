# PBR + parallax occlusion mapping: isolated material proof of concept

2027-01-01. Owner confirmed physically based rendering (PBR) with high-fidelity
parallax occlusion mapping (POM), in the project's original stylized 3D anime
visual direction. This is an opt-in material test, **not** a change to the
approved characters, existing levels or shipped materials. Never reproduce the
reference picture's specific assets.

## Input contract

Use the original procedural Cobble map generator for this initial importer.
Appropriately licensed project art requires a separate reviewed provenance contract.
Start with one near-camera 2m × 2m repeatable
cobblestone tile. Teach the material pipeline on the village path before broad
rollout; the next candidates are stone and wood.

Put four native square 2048 or 4096 px PNGs at
`art-source/environment/pbr/Cobble_{D,N,ORM,H}.png`. All maps use matching UVs,
resolution and tiling. Also supply the generator's unmodified
`art-source/environment/pbr/Cobble.meta.json` (see the [art-source README](../../art-source/environment/pbr/README.md)).
Regenerate the whole set together rather than mixing seeds, retouching one
map, changing encodings, or hand-editing its manifest. No mere upscaling,
baked directional lighting or forced mipmap disable.

Before any UE asset is written, the importer requires the version-1 manifest,
declared original-project provenance, generator/Blender version metadata, seed,
2 m tile scale, 0.035 m height range, and the exact four map names plus valid
matching full-file SHA-256 digests. It checks square shared dimensions against
the manifest, exact PNG IHDR channels/bit depth/header CRC, base color sRGB
marker (none on data maps), and generator IDAT/IEND framing. This is deliberately
a strict Cobble generator contract, not a generic licensed-image importer. The
manifest verifies file consistency and declared provenance, not independent
authorship or authenticity. Header/framing preflight does not decompress the
IDAT pixels, validate normals, ORM values or seamlessness, or prove rendering.
UE must still import and decode the maps successfully.

| Map | Channels and meaning | Unreal texture settings |
| --- | --- | --- |
| D | RGB8 authored albedo, sRGB, no baked direct light | Default color compression, sRGB on |
| N | RGB8 tangent-space DirectX (-Y); X right, Z up | Normalmap compression, sRGB off, green flip off |
| ORM | RGB8 linear: R ambient occlusion, G roughness, B metallic (stone/mortar = 0) | Masks compression, sRGB off |
| H | Grayscale16 linear scalar surface height, white = highest, black = deepest | Grayscale from red (G8/G16), sRGB off |

Height source must be 16-bit grayscale; TC_Grayscale is G8/G16 from red in `TextureDefines.h`. Actual cooked pixel format/precision depends on import and target; inspect the texture format and check height quantization in the target build. No claim that G16 survives import until this inspection. Use repeatable texture addressing. Tangent basis and clean, consistently scaled
UV0 are mandatory; the quality comparison uses one 0..1 UV tile over a 200cm
square. `UVTiling=1` means this size; changing the mesh scale or UV tiling
requires recalculating HeightRatio (apparent relief metres divided by metres
per tile, start conservatively). For initial 2m cobbles, ratio 0.018 represents
3.6 cm nominal peak-to-mortar height. Editor slider permits 0–0.06; HLSL clamps
actual values to that range even with overrides. Tune via the material instance,
not by changing source UVs between A and B. POM is limited to rigid, opaque
architecture/terrain. **Do not apply to faces, hair, foliage, cloth, animated
characters, thin geometry or cutout surfaces.** Keep material silhouettes clean.

## Generate the preview (isolated project preferred)

Requires installed Unreal 5.9, PythonScriptPlugin, EditorScriptingUtilities and
the above maps. Close any Editor using the same test project before invoking.
From the checkout root on Windows PowerShell (substitute the installed engine
path if different):

```powershell
$ue = "$env:USERPROFILE\Epic Games\UE_5.9"
$env:SHARDBOUND_PBR_SURFACE = "Cobble"
$project = (Resolve-Path unreal\Shardbound.uproject).Path
$script = (Resolve-Path unreal\Scripts\import_pbr_pom.py).Path
& "$ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $project -run=pythonscript "-script=$script" -AllowCommandletRendering -unattended -nosplash -nop4 -log
```

Use real rendering, not `-nullrhi`, when checking shader compilation. Check the
commandlet exit and log for `PBR/POM PREVIEW DONE:`, texture import and shader
errors. Empty material-compile errors in a non-rendering commandlet are not
proof of valid shaders. Require `PBR SOURCE PREFLIGHT PASSED:` before the
import logs. The importer preflights the manifest and all four source maps before
writing and refuses to touch an existing surface preview folder. If an import
fails halfway, review the log and incomplete assets in that isolated test
project; do not delete production assets or use force replacement. No UAssets
or other generated binaries are included in the source commit.

It creates only:

- `/Game/Shardbound/ArtPreview/PBR/Cobble/Textures/Cobble_D` (and N, ORM, H)
- `/Game/Shardbound/ArtPreview/PBR/Cobble/M_Cobble_PBR`
- `/Game/Shardbound/ArtPreview/PBR/Cobble/MI_Cobble_POM`
- `/Game/Shardbound/ArtPreview/PBR/Cobble/MI_Cobble_Flat`

Optional companion `preview_pbr_pom.py` (in a disposable editor checkout, Python console or `-ExecutePythonScript`) creates a distinct comparison level `/Game/Shardbound/ArtPreview/PBR/Comparison/PBR_Cobble_Compare` with matched 2m planes, lighting and cameras, plus four edge-touching 2m POM planes forming a 4m square repeat test. Do not launch it through Play mode: the default game mode constructs the town. Inspect it inside the editor. The importer does not change any current town, wild area, character materials,
assets, project settings, lighting, collision or gameplay. Assign the two
instances to identical temporarily placed preview planes (one 100cm Engine
Plane uniformly scaled 2x) for comparison. `Stone` and `Wood` are reserved
names for later similarly structured original map sets and are rejected today.

## Technical approach

Default lit opaque PBR graph: base color, tangent normal, AO, roughness and
metallic from the same common UV. Heightmap object is non-virtual sampled in
the custom POM node; height and all other maps use explicit UV gradients from
the undisplaced UV so divergent ray traversal does not cause invalid implicit
derivatives. World camera vector transforms into the mesh tangent basis.
March 12–32 layers according to view angle and interpolate the first
height-depth crossing. Maximum 33 height lookups; fade near extremely grazing
angles (0.06–0.24 normalized view Z), clamp UV excursion to 0.12 per tile, fade
from 10m to 24m based on pixel depth. Invalid, back-facing, zero-depth or far
conditions return undistorted UVs. Low/Medium material quality and
`MI_Cobble_Flat` compile non-POM variants (normal & PBR still active); High/Epic
permit POM. No forced per-user quality setting.

This does not provide geometric displacement, correct silhouettes, additional
geometry/collision, per-pixel ray-traced self-shadow, or physically displaced
depth/shadow buffers. This first pass intentionally omits PixelDepthOffset and
world position offset to avoid initial shadow/TSR/depth artifacts. Real
geometry remains appropriate for large stones, path edges, pronounced
silhouette changes and close-up hero props. PBR response can still be stylized
with authored color; visual acceptance is separate from shader correctness.

## Review and quality gates

1. In Material Editor and preview scene, verify color/normal/ORM/height import
   properties, valid shaders and no checkerboard/default material in both
   instances at all four levels (`r.MaterialQualityLevel`: 0 low, 1 high,
   2 medium, 3 epic). The existing packaged baseline uses D3D12/SM5; validate that actual renderer first, and separately test explicitly configured DX12/SM6 in a disposable checkout. Verify platform permutations; do not globally change renderer settings without a benchmark. Confirm height white=top; recessed grout must
   shift relative to peaks as the view changes. Confirm green channel (normal
   bumps face correctly under directional light), roughness and metallic.
2. Side-by-side swatches are diagnostic, but not pixel-identical-view evidence.
   For the definitive A/B pair, pilot `Compare_Close_Normal` and lock editor
   viewport exposure to a fixed manual EV100 (disable Game Settings/automatic
   exposure in that viewport or use a test-only manual-exposure post-process
   volume). Record the chosen EV100, camera transform/lens, render resolution,
   anti-aliasing, material quality and lighting. Capture A at native 1440p;
   change only `A_Normal_Only` mesh material slot 0 from `MI_Cobble_Flat` to
   `MI_Cobble_POM`, allow shaders/mips and temporal history to settle, capture B
   from the very same unchanged camera; restore Flat. Repeat the same procedure
   at shallow, top-down and gameplay-distance views. Keep evidence uncropped or
   apply identical crops. Do not approve POM using separate close-camera images.
   For seam testing, pilot `Repeat_Oblique` and `Repeat_Top` on the 2x2 patch;
   inspect both crossing tile boundaries at native resolution, including while
   strafing and zooming. Distinguish texture wrap/mips/repetition from a mesh
   edge or shadow seam; repeat on a single 4m plane using test-only doubled
   UVs if the result is ambiguous. Record any visible repeating patterns,
   crawling/ghosting, texture memory and normal third-person camera distance.
3. Compare the baseline two-tone post pass in `wild_land.py` enabled/disabled
   **only on a test scene**. The tone post-processing may suppress the subtle
   material response or exaggerate normal changes; don't blindly change the
   approved global art look. Build a separate sample/look before migrating
   production materials. Maintain expressive characters and readable combat.
4. Benchmark GPU/frame-time with the same native render settings/camera, both
   materials, and a normal village scene (stat gpu, GPU profiler, record 1% low
   and peak frames). Target 1440p/60+ fps on RTX 5080; 30 fps native cinematics
   remain a separate 30fps export/playback gate. Aim for a provisional ≤1ms
   incremental GPU cost on the sampled full scene; if over, shrink POM coverage,
   shorten distance, tune steps or use static fallback. No performance claim
   before measurement.
5. Obtain visual signoff on the first scene before broad integration. Any
   production migration gets a separate PR with import/regression tests and
   actual gameplay measurements, not a mechanical replacement of all materials.

## Verification recorded for this source

- Pure Python source preflight/ray oracle and scene contract: 29/29 unit tests
  passed from `unreal/Scripts` via
  `python -B -m unittest test_pbr_pom_contract test_preview_pbr_pom -v`.
  Synthetic PNG header/framing fixtures do not decode or render; the tests
  cover manifest integrity, channel encodings, metadata, malformed and
  mismatched input sets, trace bounds, and repeat-patch geometry.
- The exact custom HLSL body compiled using Windows SDK DXC as a standalone
  SM6 pixel shader (explicit gradient sampling, warnings-as-errors). This
  verifies HLSL syntax and bounded loop in its wrapper, not Unreal's
  generated material graph/permutations or final rendering.
- UE 5.9 editor Python APIs/pin conventions were inspected against the
  installed public MaterialEditingLibrary and MaterialExpressions C++ source.
  An isolated content-only UE5.9.0 commandlet using synthetic 2K maps reached D3D12 RHI initialization on RTX 5080 (SM5), logged access-denied MachineId writes and a UBT platform validation launch, then stopped advancing at TurnkeySupport startup. It was terminated before Python ran; no texture/graph compile result. Full engine import/compilation remains a required gate.
- No actual visual sample, frame-time, packaged-play or artistic acceptance
  claimed by this source patch.


## Dedicated comparison map

After generating the native Blender source set and importing the two instances, in the disposable editor project run `py "<absolute checkout>/unreal/Scripts/preview_pbr_pom.py"` in the Unreal editor Python console. This creates a new editor-only map at `/Game/Shardbound/ArtPreview/PBR/Comparison/PBR_Cobble_Compare` and refuses to replace an existing map. It assigns two 2 m Engine planes to the flat vs POM materials and provides symmetric close, head-on, and grazing perspective cameras with shared directional key/fill. It also adds a separate 2x2 edge-touching tile patch and its own oblique/top cameras for seam inspection. Follow gate 2 above for the fixed-exposure same-camera material swap, not a side-by-side-only verdict. Pilot the cameras in the Editor viewport; do **not** enter Play mode (the project game mode spawns the existing town). This validates the isolated surface prior to in-game material A/B and two-tone post-pass comparisons. Keep the generated map local.

Coordinator verification: 8 texture-generation tests + 25 shader/source
contract/oracle tests + 4 comparison layout tests passed (37 unit tests total).
The repeat scene uses the same validated mesh/material/spawn API as the original
comparison layout. Actual editor map creation and rendering were not executed.

A native-size preflight integration test uses the original generator's full 2048
procedural, PNG encoder and manifest writer in a temporary directory. Only
`bpy.app.version_string` is stubbed; actual Blender execution and preview drawing
are pending. The generated output must pass preflight; a changed IDAT byte must
then be rejected. Run from `unreal/Scripts` with NumPy installed:
`python -B -m unittest -v test_pbr_cobble_integration`. No generated assets are
retained. No final visual grade or measured GPU result claimed.

Keep the preview checkout separate from package builds: `unreal/Package.cmd` regenerates `Content/Shardbound`, removing the local preview map and materials. Never package from the user working tree or the dedicated PBR preview checkout.
