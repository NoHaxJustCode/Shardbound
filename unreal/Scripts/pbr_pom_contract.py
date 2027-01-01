"""Source contract and bounded POM math for the opt-in material preview.

The HLSL body is injected only into the project's generated editor material.
The Python reference is a small deterministic oracle, not a renderer.
"""
from math import ceil, hypot, sqrt
from pathlib import Path
import struct

SURFACES = ("Cobble", "Stone", "Wood")
SUFFIXES = ("D", "N", "ORM", "H")
MIN_SIZE, MAX_SIZE = 2048, 4096
MIN_STEPS, MAX_STEPS = 12, 32
DEFAULT_HEIGHT_RATIO = 0.018
MAX_HEIGHT_RATIO = 0.06
MAX_UV_OFFSET = 0.12
GRAZE_START, GRAZE_END = 0.06, 0.24
FADE_NEAR_CM, FADE_FAR_CM = 1000.0, 2400.0


def png_size(path: Path):
    """Inspect the PNG IHDR only; actual image decoding happens in Unreal."""
    with path.open("rb") as stream:
        data = stream.read(33)
    if len(data) != 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[8:16] != b"\0\0\0\rIHDR":
        raise ValueError(f"Invalid PNG header: {path}")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    # Albedo/normal/ORM must carry distinct RGB channels. Height can also be grayscale.
    suffix = path.stem.rsplit("_", 1)[-1]
    permitted_colors = (0, 2, 4, 6) if suffix == "H" else (2, 6)
    if color_type not in permitted_colors or bit_depth not in (8, 16):
        raise ValueError(f"Unsupported channel/bit-depth contract: {path}")
    if width != height or width not in (MIN_SIZE, MAX_SIZE):
        raise ValueError(f"Use native square 2048px or 4096px maps: {path} ({width}x{height})")
    return width, height


def validate_sources(root, surface):
    if surface not in SURFACES:
        raise ValueError(f"Unknown rigid surface: {surface!r}; expected {SURFACES}")
    source = Path(root)
    files = {kind: source / f"{surface}_{kind}.png" for kind in SUFFIXES}
    sizes = {kind: png_size(path) for kind, path in files.items()}
    if len(set(sizes.values())) != 1:
        raise ValueError(f"Texture maps must share one tile resolution: {sizes}")
    return files


def smoothstep(lo, hi, value):
    t = max(0.0, min(1.0, (value - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def trace_uv(uv, view, depth_cm, height_ratio, height):
    """CPU oracle for the bounded ray convention (white=top, black=mortar)."""
    length = sqrt(sum(v * v for v in view))
    if length < 1e-5:
        return uv, 0
    vx, vy, vz = (v / length for v in view)
    fade = smoothstep(GRAZE_START, GRAZE_END, vz) * (1 - smoothstep(FADE_NEAR_CM, FADE_FAR_CM, depth_cm))
    ratio = min(MAX_HEIGHT_RATIO, max(0.0, height_ratio)) * fade
    if ratio <= 1e-5 or vz <= 0:
        return uv, 0
    ray = (-vx * ratio / max(vz, GRAZE_START), -vy * ratio / max(vz, GRAZE_START))
    raylen = hypot(*ray)
    ray = tuple(v * min(1.0, MAX_UV_OFFSET / max(raylen, 1e-5)) for v in ray)
    steps = ceil(MAX_STEPS + (MIN_STEPS - MAX_STEPS) * max(0.0, min(1.0, vz)))
    samples = 0

    def gap(t):
        nonlocal samples
        samples += 1
        pos = tuple(u + r * t for u, r in zip(uv, ray))
        return 1 - max(0.0, min(1.0, height(pos))) - t

    previous_t = 0.0
    previous_gap = gap(previous_t)
    if previous_gap <= 0:
        return uv, samples
    for i in range(1, steps + 1):
        t = i / steps
        current_gap = gap(t)
        if current_gap <= 0:
            w = max(0.0, min(1.0, previous_gap / max(previous_gap - current_gap, 1e-5)))
            t = previous_t + (t - previous_t) * w
            return tuple(u + r * t for u, r in zip(uv, ray)), samples
        previous_t, previous_gap = t, current_gap
    return tuple(u + r for u, r in zip(uv, ray)), samples


# Inputs: UV, ViewTS, PixelDepthCm, HeightRatio, HeightTex (Texture2D object),
# BaseDX and BaseDY from the undistorted tiled UV. Use explicit gradients even
# inside a divergent loop: no implicit mip derivative of displaced UVs.
POM_HLSL = f"""
float vlen = length(ViewTS);
if (vlen < 0.00001) return UV;
float3 v = ViewTS / vlen;
float fade = smoothstep({GRAZE_START}, {GRAZE_END}, v.z)
           * (1.0 - smoothstep({FADE_NEAR_CM}, {FADE_FAR_CM}, PixelDepthCm));
float relief = clamp(HeightRatio, 0.0, {MAX_HEIGHT_RATIO}) * fade;
if (v.z <= 0.0 || relief <= 0.00001) return UV;
float2 ray = -v.xy * relief / max(v.z, {GRAZE_START});
ray *= min(1.0, {MAX_UV_OFFSET} / max(length(ray), 0.00001));
int steps = (int)ceil(lerp({MAX_STEPS}.0, {MIN_STEPS}.0, saturate(v.z)));
float previousT = 0.0;
float previousGap = 1.0 - saturate(Texture2DSampleGrad(HeightTex, HeightTexSampler, UV, BaseDX, BaseDY).r);
if (previousGap <= 0.0) return UV;
[loop] for (int i = 1; i <= {MAX_STEPS}; ++i)
{{
    if (i > steps) break;
    float t = (float)i / (float)steps;
    float2 pos = UV + ray * t;
    float currentGap = 1.0 - saturate(Texture2DSampleGrad(HeightTex, HeightTexSampler, pos, BaseDX, BaseDY).r) - t;
    if (currentGap <= 0.0)
    {{
        float w = saturate(previousGap / max(previousGap - currentGap, 0.00001));
        return UV + ray * lerp(previousT, t, w);
    }}
    previousT = t;
    previousGap = currentGap;
}}
return UV + ray;
"""
