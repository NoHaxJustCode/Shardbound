import unittest
from preview_pbr_pom import SAMPLES, CAMERAS, ROOT, MAP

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

if __name__ == "__main__":
    unittest.main()
