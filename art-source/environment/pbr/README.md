# Cobble — source-only material proof of concept

Original Shardbound tutorial-village look development, 2027-01-01. Stylized
hand-painted colour direction, physically consistent dielectric material and
pronounced near-camera relief. This is a **proposed sample**, not a claim that
the user's visual benchmark has been reached. No external image, scan or asset
is used. The art is authored as a deterministic Blender Python surface generator.

## Generate in Blender

Run in an isolated checkout or output folder; use Blender's Python with bundled
NumPy. No Python pip packages, external downloads or paid dependencies are
required. Replace the Blender executable name with the installed path if needed.
From repository root (PowerShell shown):

```powershell
blender --background --factory-startup --python tools/art3d/pbr/make_cobble.py -- --out art-source/environment/pbr --size 2048
```

For quick look-dev (do **not** use the 256px sample as final art):

```powershell
blender --background --factory-startup --python tools/art3d/pbr/make_cobble.py -- --out C:/workspace/cobble-preview --size 256 --preview-blend C:/workspace/cobble-preview/comparison.blend
```

The optional .blend contains two original material swatches under an oblique
area light: a flat normal-mapped surface and a physically displaced surface
for comparison. The latter has no normal map to avoid counting the same
relief twice. The normal-mapped Blender swatch inverts DX G at the shader;
Unreal does not. Use Blender to open and render the scene if desired. This
does not simulate Unreal POM or its cost.

The default seed is 2917. Alternate seeds are reproducible for material
variation; a new seed changes the stone layout, so regenerate all four maps
together. Existing outputs are refused by default (including the optional
.blend). Only use --overwrite for explicitly disposable outputs.

## Texture contract

Each UV tile represents **2 m by 2 m**, with roughly 30–40 cm hand-set stones.
Arrays use standard image row order (top down) with periodic edges. The
material uses irregular staggered Voronoi edge distances, periodic multi-scale
noise, varied mineral pigments, rounded and chipped shoulders, selective
mortar staining and micro-pits. Base colour contains no directional shading,
highlights or AO multiplication.

| Filename | Format/encoding | Meaning and importer requirements |
|---|---|---|
| Cobble_D.png | RGB8, sRGB | Base colour only; sRGB enabled. |
| Cobble_N.png | RGB8, linear | DirectX tangent-space normal, positive tangent Y is image-down; sRGB off; normal compression and **no green flip** in UE. |
| Cobble_ORM.png | RGB8, linear | R = AO, G = perceptual roughness, B = metallic (always 0); sRGB off, masks compression if appropriate. |
| Cobble_H.png | grayscale16, linear | Height, white = high. sRGB off; use a linear height sampler and preserve suitable precision (avoid severe compression/quantization). Invert only once **if** a selected POM function expects depth (black = high). |
| Cobble.meta.json | JSON | Seed, dimensions, physical scale, formats, provenance and SHA-256 hashes of the four generated maps. |

UE preflight requires the complete four-map set **and** the original manifest.
The manifest's exact version-1 generator fields and SHA-256 digests must match
the actual file bytes, dimensions and encoding. Any missing, re-encoded, mixed
or edited map is rejected before import; regenerate all four maps together.
The preflight examines PNG headers/framing, not decoded pixel values, and the
manifest documents declared provenance rather than authenticating an author.

The height scale is **0.035 m for the full 0–1 map range**; the default
generated mortar-to-crown span is approximately 0.029 m. Normals derive from
the same field using central differences with wraparound and physical spacing,
not from colour. For a 2 m tile use a starting UV displacement-to-tile ratio
of 0.0175 (0.035 / 2), then assess camera motion and grazing angles. Do not
treat this ratio as centimetres if the chosen shader expects normalized UV
units. If material UV scaling changes, update the ratio accordingly.

Quality gate: near-camera paving can use bounded POM on high settings, with
normal-only fallback at distance/lower settings. Do not change walkable-ground
collision or imply POM modifies silhouettes or geometry. Large stones at
silhouettes, steps and other physical obstacles remain authored meshes.
Evaluate existing ink-outline interactions; avoid tracing tiny normal-map
noise as black ink. Do not use POM on heroes' skin/eyes or foliage. Preserve
the stylized palette and original world/hero designs.

## Verification

The numerical generator and exact PNG encoder can be tested without authoring
art files (standard Python with NumPy):

```powershell
cd tools/art3d/pbr
python -m unittest -v test_make_cobble
```

Executed on 2027-01-01: **8/8 unit tests passed**. They cover input shape and
format, exact seed determinism, simultaneous U/V periodicity, normal length and
height-gradient consistency, DirectX green sign, mortar roughness/AO and raw
PNG data including big-endian grayscale16.

Also generated and encoded the complete 2048² maps **in memory only** to test
scale and precision (8.58 s map generation on the current host; not a promised
Blender render duration). Height uint16 range 3839–58328 (about 0.029 m span);
AO channel 89–250/255; roughness 157–235/255; metallic exactly zero; maximum
decoded normal unit-length error 0.0065 from RGB8 quantization. The encoder
successfully produced bytes for all four maps without creating deliverable
art files.

The generator/importer native-size preflight integration can also be run from
`unreal/Scripts` with NumPy: `python -B -m unittest -v test_pbr_cobble_integration`.
It writes actual PNGs and manifest in temporary storage and stubs only the
Blender version metadata. No generated assets are retained.

At the original test, the host did not expose Blender or bpy; **the actual Blender command,
preview scene, and visual inspection are unverified**. On the editor/Blender
host, generate at 2048, inspect 2×2 repetitions and grazing-angle swatches,
then import the four maps into UE5.9 and compare matched screenshots with
normal-only and POM enabled at 1440p. Confirm stability while strafing, shader
compile, texture streaming, frame timing and true POM depth. If the result
looks like uniformly dark cracks or repeated noisy gravel, adjust the seed,
palette, bevel and height; do not approve from numeric metrics alone.

Source scripts are shareable. Generated PNG/.blend files, manifest and any
look-dev renders are local output; do not commit them until the project owner
approves the generated-asset workflow. The generator creates only original
content for this project.
