import unittest
from preview_pbr_pom import SAMPLES, CAMERAS, REPEAT_SAMPLES, REPEAT_CAMERAS, ROOT, MAP

class ComparisonContractTests(unittest.TestCase):
    def test_equal_geometry_uv_scale(self):
        a, b = SAMPLES
        self.assertEqual(a.scale, b.scale)
        self.assertEqual(a.scale, (2.0, 2.0, 1.0))
        self.assertEqual(a.location[0], b.location[0])
        self.assertEqual(a.location[2], b.location[2])
        self.assertEqual(a.location[1], -b.location[1])
        self.assertGreater(abs(a.location[1] - b.location[1]), 200)

    def test_distinct_materials_under_isolated_root(self):
        self.assertTrue(MAP.startswith(ROOT + "/"))
        self.assertNotEqual(SAMPLES[0].material, SAMPLES[1].material)
        self.assertTrue(SAMPLES[0].material.endswith("_Flat"))
        self.assertTrue(SAMPLES[1].material.endswith("_POM"))
        self.assertTrue(all(s.material.startswith(ROOT + "/") for s in SAMPLES))

    def test_close_cameras_are_symmetric(self):
        a, b = CAMERAS[-2:]
        self.assertEqual(a[1][0], b[1][0])
        self.assertEqual(a[1][2], b[1][2])
        self.assertEqual(a[1][1], -b[1][1])
        self.assertEqual(a[2], b[2])

    def test_repeat_tile_patch_is_contiguous_same_geometry_and_material(self):
        self.assertEqual(len(REPEAT_SAMPLES), 4)
        self.assertEqual({s.location for s in REPEAT_SAMPLES},
                         {(700, 700, 0), (900, 700, 0), (700, 900, 0), (900, 900, 0)})
        self.assertTrue(all(s.scale == SAMPLES[1].scale and s.material == SAMPLES[1].material
                            for s in REPEAT_SAMPLES))
        self.assertEqual(len({s.name for s in SAMPLES + REPEAT_SAMPLES}), 6)
        for name, xyz, rot in REPEAT_CAMERAS:
            self.assertTrue(name.startswith("Repeat_"))
            self.assertEqual(xyz[1], 800)
            self.assertLess(rot[1], 0)

if __name__ == "__main__":
    unittest.main()
