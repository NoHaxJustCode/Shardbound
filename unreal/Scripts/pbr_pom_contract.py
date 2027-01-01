"""Source contract and bounded POM math for the opt-in material preview.

The HLSL body is injected only into the project's generated editor material.
The Python reference is a small deterministic oracle, not a renderer.
"""
from hashlib import sha256
import json
from math import ceil, hypot, sqrt
from pathlib import Path
import re
import struct
import zlib

SURFACES = ("Cobble",)  # Stone and Wood require their own authored contracts.
SUFFIXES = ("D", "N", "ORM", "H")
MIN_SIZE, MAX_SIZE = 2048, 4096
MIN_STEPS, MAX_STEPS = 12, 32
DEFAULT_HEIGHT_RATIO = 0.018
MAX_HEIGHT_RATIO = 0.06
MAX_UV_OFFSET = 0.12
GRAZE_START, GRAZE_END = 0.06, 0.24
FADE_NEAR_CM, FADE_FAR_CM = 1000.0, 2400.0


# Versioned contract shared with tools/art3d/pbr/make_cobble.py.
# A manifest is evidence of integrity and declared provenance, not a signature.
COBBLE_METADATA = {
    "format_version": 1,
    "generator": "make_cobble.py",
    "tile_metres": 2.0,
    "height_range_metres": 0.035,
    "normal": "DirectX green down",
    "height": "linear uint16; white high",
    "ORM": "linear R AO / G roughness / B metallic=0",
    "provenance": "Original procedural surface authored for Shardbound; no external assets.",
}


def _chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff))


def png_size(path: Path):
    """Preflight exact generator PNG structure, not decoded pixels.

    Check header, color marker and single-IDAT framing. Full file SHA-256
    validation follows separately. Unreal must still decode/import pixels.
    """
    suffix = path.stem.rsplit("_", 1)[-1]
    if suffix not in SUFFIXES:
        raise ValueError(f"Unknown map suffix: {path}")
    with path.open("rb") as stream:
        data = stream.read(33)
        if (len(data) != 33 or data[:8] != b"\x89PNG\r\n\x1a\n"
                or data[8:16] != b"\0\0\0\rIHDR"
                or data[8:] != _chunk(b"IHDR", data[16:29])):
            raise ValueError(f"Invalid PNG header: {path}")
        width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", data[16:29])
        expected = (16, 0) if suffix == "H" else (8, 2)
        if (bit_depth, color_type) != expected or (comp, filt, interlace) != (0, 0, 0):
            raise ValueError(f"Unsupported channel/bit-depth/encoding contract: {path}; expected {'grayscale16' if suffix == 'H' else 'RGB8'}")
        if width != height or width not in (MIN_SIZE, MAX_SIZE):
            raise ValueError(f"Use native square 2048px or 4096px maps: {path} ({width}x{height})")
        if suffix == "D" and stream.read(13) != _chunk(b"sRGB", b"\0"):
            raise ValueError(f"Base color must contain the generator sRGB marker: {path}")
        block = stream.read(8)
        if len(block) != 8 or block[4:] != b"IDAT":
            raise ValueError(f"Unexpected PNG color marker or IDAT structure: {path}")
        length = struct.unpack(">I", block[:4])[0]
        # The original generator emits one IDAT and one empty IEND; permit no
        # extra metadata, trailing chunks or truncated compressed payloads.
        end_offset = stream.tell() + length + 4  # IDAT payload and CRC
        if not length or end_offset + 12 != path.stat().st_size:
            raise ValueError(f"Truncated or unexpected PNG framing: {path}")
        stream.seek(end_offset)
        if stream.read(12) != _chunk(b"IEND", b""):
            raise ValueError(f"Invalid PNG end framing: {path}")
    return width, height


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest field: {key}")
        result[key] = value
    return result


def _sha256_file(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_sources(root, surface):
    """Reject missing/changed/uncontracted source sets before Unreal writes."""
    if surface not in SURFACES:
        raise ValueError(f"Unsupported authored surface: {surface!r}; expected {SURFACES}")
    source = Path(root)
    files = {kind: source / f"{surface}_{kind}.png" for kind in SUFFIXES}
    manifest_path = source / f"{surface}.meta.json"
    for path in (*files.values(), manifest_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required PBR source file missing: {path}")
    with manifest_path.open("r", encoding="utf-8") as stream:
        manifest = json.load(stream, object_pairs_hook=_unique_object)
    expected_fields = set(COBBLE_METADATA) | {"blender", "seed", "resolution", "sha256"}
    if not isinstance(manifest, dict) or set(manifest) != expected_fields:
        raise ValueError("Cobble manifest fields must exactly match the version 1 contract")
    for key, value in COBBLE_METADATA.items():
        actual = manifest[key]
        # bool compares equal to 0/1 in Python; reject incorrect JSON types.
        if type(actual) is not type(value) or actual != value:
            raise ValueError(f"Cobble manifest invalid {key}: expected {value!r}")
    if not isinstance(manifest["blender"], str) or not manifest["blender"].strip():
        raise ValueError("Cobble manifest must declare Blender version")
    if type(manifest["seed"]) is not int:
        raise ValueError("Cobble manifest seed must be an integer")
    if type(manifest["resolution"]) is not int or manifest["resolution"] not in (MIN_SIZE, MAX_SIZE):
        raise ValueError("Cobble manifest resolution must be 2048 or 4096")
    hashes = manifest["sha256"]
    if not isinstance(hashes, dict) or set(hashes) != {p.name for p in files.values()}:
        raise ValueError("Cobble manifest sha256 must list exactly the four texture maps")
    for filename, digest in hashes.items():
        if not isinstance(digest, str) or re.fullmatch(r"[a-f0-9]{64}", digest) is None:
            raise ValueError(f"Invalid SHA-256 manifest digest: {filename}")
    sizes = {kind: png_size(path) for kind, path in files.items()}
    if len(set(sizes.values())) != 1:
        raise ValueError(f"Texture maps must share one tile resolution: {sizes}")
    if next(iter(sizes.values())) != (manifest["resolution"], manifest["resolution"]):
        raise ValueError("Cobble manifest resolution does not match texture dimensions")
    for path in files.values():
        if _sha256_file(path) != hashes[path.name]:
            raise ValueError(f"SHA-256 mismatch: {path}; regenerate the complete source set")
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
