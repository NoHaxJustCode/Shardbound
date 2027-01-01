"""Portable source contract and POM ray-march tests; no Unreal runtime required."""
import math
from pathlib import Path
import struct
import tempfile
import unittest

from pbr_pom_contract import (
    MAX_STEPS, MAX_UV_OFFSET, POM_HLSL, SUFFIXES, png_size, trace_uv, validate_sources,
)


def header(size=2048, color=2, bits=8):
    # Header fixture exercises the preflight parser only. It is not a decodable PNG.
    return b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">IIBBBBBI", size, size, bits, color, 0, 0, 0, 0)


class TextureSourceTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        for kind in SUFFIXES:
            (self.root / f"Cobble_{kind}.png").write_bytes(header(color=0 if kind == "H" else 2))

    def test_valid_dimensions(self):
        self.assertEqual(set(validate_sources(self.root, "Cobble")), set(SUFFIXES))

    def test_missing_file(self):
        (self.root / "Cobble_H.png").unlink()
        with self.assertRaises(FileNotFoundError):
            validate_sources(self.root, "Cobble")

    def test_other_surface_not_allowed(self):
        with self.assertRaises(ValueError):
            validate_sources(self.root, "../Skin")

    def test_mismatched_dimensions(self):
        (self.root / "Cobble_H.png").write_bytes(header(4096, color=0))
        with self.assertRaisesRegex(ValueError, "share"):
            validate_sources(self.root, "Cobble")

    def test_native_resolution_not_low_res(self):
        (self.root / "Cobble_D.png").write_bytes(header(1024))
        with self.assertRaisesRegex(ValueError, "native"):
            png_size(self.root / "Cobble_D.png")

    def test_orm_rgb_required(self):
        (self.root / "Cobble_ORM.png").write_bytes(header(color=0))
        with self.assertRaisesRegex(ValueError, "channel"):
            validate_sources(self.root, "Cobble")

    def test_invalid_png_header(self):
        (self.root / "Cobble_D.png").write_bytes(b"not a PNG")
        with self.assertRaisesRegex(ValueError, "header"):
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
