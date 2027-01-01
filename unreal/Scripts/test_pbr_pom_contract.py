"""Portable source contract and POM ray-march tests; no Unreal runtime required."""
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from pbr_pom_contract import (
    COBBLE_METADATA, MAX_STEPS, MAX_UV_OFFSET, POM_HLSL, SUFFIXES, png_size, trace_uv, validate_sources,
)


def chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff))


def fixture(size=2048, color=2, bits=8, srgb=False):
    # Deliberately tiny compressed bytes; not decodable as the IHDR dimensions.
    # These fixtures test only header/framing/integrity, never PNG pixel decode.
    marker = chunk(b"sRGB", b"\0") if srgb else b""
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, bits, color, 0, 0, 0))
            + marker + chunk(b"IDAT", zlib.compress(b"\0\0"))
            + chunk(b"IEND", b""))


class TextureSourceTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.manifest_path = self.root / "Cobble.meta.json"
        for kind in SUFFIXES:
            self.write_map(kind, fixture(color=0 if kind == "H" else 2,
                                         bits=16 if kind == "H" else 8,
                                         srgb=kind == "D"))
        self.manifest = dict(COBBLE_METADATA, blender="5.0.0", seed=2917, resolution=2048,
                             sha256={f"Cobble_{kind}.png": sha256(self.map_path(kind).read_bytes()).hexdigest()
                                     for kind in SUFFIXES})
        self.write_manifest()

    def map_path(self, kind):
        return self.root / f"Cobble_{kind}.png"

    def write_map(self, kind, payload):
        self.map_path(kind).write_bytes(payload)

    def write_manifest(self):
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_valid_dimensions(self):
        self.assertEqual(set(validate_sources(self.root, "Cobble")), set(SUFFIXES))

    def test_missing_file(self):
        self.map_path("H").unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Cobble_H"):
            validate_sources(self.root, "Cobble")

    def test_missing_manifest(self):
        self.manifest_path.unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Cobble.meta.json"):
            validate_sources(self.root, "Cobble")

    def test_other_surface_not_allowed(self):
        for name in ("../Skin", "Stone", "Wood"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_sources(self.root, name)

    def test_mismatched_dimensions(self):
        self.write_map("H", fixture(4096, color=0, bits=16))
        with self.assertRaisesRegex(ValueError, "share"):
            validate_sources(self.root, "Cobble")

    def test_native_resolution_not_low_res(self):
        self.write_map("D", fixture(1024, srgb=True))
        with self.assertRaisesRegex(ValueError, "native"):
            png_size(self.map_path("D"))

    def test_exact_rgb8_required(self):
        for kind in ("D", "N", "ORM"):
            for color, bits in ((0, 8), (2, 16), (6, 8)):
                with self.subTest(kind=kind, color=color, bits=bits):
                    self.write_map(kind, fixture(color=color, bits=bits, srgb=kind == "D"))
                    with self.assertRaisesRegex(ValueError, "channel"):
                        png_size(self.map_path(kind))

    def test_h16_grayscale_required(self):
        for color, bits in ((0, 8), (2, 16), (4, 16)):
            with self.subTest(color=color, bits=bits):
                self.write_map("H", fixture(color=color, bits=bits))
                with self.assertRaisesRegex(ValueError, "channel"):
                    png_size(self.map_path("H"))

    def test_color_tag_required_only_for_d(self):
        self.write_map("D", fixture())
        with self.assertRaisesRegex(ValueError, "sRGB"):
            png_size(self.map_path("D"))
        for kind in ("N", "ORM", "H"):
            self.write_map(kind, fixture(color=0 if kind == "H" else 2,
                                         bits=16 if kind == "H" else 8, srgb=True))
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "color marker"):
                png_size(self.map_path(kind))

    def test_invalid_png_header(self):
        self.write_map("D", b"not a PNG")
        with self.assertRaisesRegex(ValueError, "header"):
            validate_sources(self.root, "Cobble")

    def test_invalid_header_crc(self):
        payload = bytearray(self.map_path("D").read_bytes())
        payload[32] ^= 1
        self.write_map("D", payload)
        with self.assertRaisesRegex(ValueError, "header"):
            png_size(self.map_path("D"))

    def test_truncated_png(self):
        self.write_map("D", self.map_path("D").read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "framing"):
            png_size(self.map_path("D"))

    def test_tampered_idat_detected_by_full_file_digest(self):
        payload = bytearray(self.map_path("N").read_bytes())
        payload[42] ^= 1  # inside IDAT; header and ending intact
        self.write_map("N", payload)
        self.assertEqual(png_size(self.map_path("N")), (2048, 2048))
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch.*Cobble_N"):
            validate_sources(self.root, "Cobble")

    def test_manifest_resolution_mismatch(self):
        self.manifest["resolution"] = 4096
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "resolution does not match"):
            validate_sources(self.root, "Cobble")

    def test_manifest_contract_metadata_mismatch(self):
        for key, bad in (("format_version", True), ("height", "linear uint8"),
                         ("normal", "OpenGL"), ("tile_metres", 3.0), ("seed", True),
                         ("provenance", "Unknown"), ("blender", "")):
            with self.subTest(key=key):
                original = self.manifest[key]
                self.manifest[key] = bad
                self.write_manifest()
                with self.assertRaises(ValueError):
                    validate_sources(self.root, "Cobble")
                self.manifest[key] = original

    def test_bad_hash_list(self):
        original = self.manifest["sha256"].copy()
        for bad in ({}, dict(original, extra="a" * 64),
                    dict(original, **{"Cobble_D.png": "not a digest"})):
            with self.subTest(bad=bad):
                self.manifest["sha256"] = bad
                self.write_manifest()
                with self.assertRaisesRegex(ValueError, "sha256|SHA-256"):
                    validate_sources(self.root, "Cobble")

    def test_duplicate_manifest_key(self):
        self.manifest_path.write_text('{"seed": 1, "seed": 2}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_sources(self.root, "Cobble")

    def test_invalid_manifest_json(self):
        self.manifest_path.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            validate_sources(self.root, "Cobble")

class PomTraceTest(unittest.TestCase):
    UV = (0.3, 0.4)
    VIEW = (0.6, 0.0, 0.8)

    def test_white_is_peak_no_shift(self):
        self.assertEqual(trace_uv(self.UV, self.VIEW, 0, .018, lambda uv: 1), (self.UV, 1))

    def test_black_is_max_recession_away_from_camera(self):
        new, samples = trace_uv(self.UV, self.VIEW, 0, .018, lambda uv: 0)
        self.assertAlmostEqual(new[0], .3 - .018 * .6 / .8)
        self.assertEqual(new[1], .4)
        self.assertLessEqual(samples, MAX_STEPS + 1)

    def test_interpolates_constant_fractional_depth(self):
        new, _ = trace_uv(self.UV, self.VIEW, 0, .018, lambda uv: .37)
        self.assertAlmostEqual(new[0], .3 - .018 * .6 / .8 * .63)

    def test_backfacing_grazing_far_and_disabled(self):
        for view, dist, ratio in [((1, 0, 0), 0, .018), ((1, 0, -.2), 0, .018),
                                  (self.VIEW, 2400, .018), (self.VIEW, 0, 0),
                                  ((0, 0, 0), 0, .018)]:
            with self.subTest(view=view, dist=dist, ratio=ratio):
                self.assertEqual(trace_uv(self.UV, view, dist, ratio, lambda uv: 0), (self.UV, 0))

    def test_uv_offset_and_sample_bounds_even_for_bad_parameters(self):
        for z in (.07, .09, .15, .24, .5, .99):
            new, samples = trace_uv(self.UV, (math.sqrt(1-z*z), 0, z), 0, 10, lambda uv: 0)
            self.assertLessEqual(math.dist(self.UV, new), MAX_UV_OFFSET + 1e-7)
            self.assertLessEqual(samples, MAX_STEPS + 1)

    def test_distance_fade_smoothly_reduces_offset(self):
        shifts = []
        for dist in (0, 1000, 1500, 2000, 2400):
            new, _ = trace_uv(self.UV, self.VIEW, dist, .018, lambda uv: 0)
            shifts.append(math.dist(self.UV, new))
        self.assertEqual(shifts[0], shifts[1])
        self.assertGreater(shifts[1], shifts[2])
        self.assertGreater(shifts[2], shifts[3])
        self.assertGreater(shifts[3], shifts[4])
        self.assertEqual(shifts[-1], 0)

    def test_hlsl_uses_explicit_gradients_and_loop_cap(self):
        self.assertIn("Texture2DSampleGrad", POM_HLSL)
        self.assertIn(f"i <= {MAX_STEPS}", POM_HLSL)
        self.assertNotIn("PixelDepthOffset", POM_HLSL)


if __name__ == "__main__":
    unittest.main()
