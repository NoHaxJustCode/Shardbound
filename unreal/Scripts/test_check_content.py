import tempfile
import unittest
from pathlib import Path

import check_content


class CheckContentTests(unittest.TestCase):
    def test_expects_what_the_real_art_source_holds(self):
        names = check_content.expected(check_content.REPO)
        for name in ("Environment/Town/Meshes/SM_House_Shell/SM_House_Shell",
                     "Characters/Guardian/Animations/A_Guardian_Slam",
                     "Characters/Cael/SM_Cael_Sword", "Audio/town", "Audio/footstep_concrete_000"):
            self.assertIn(name, names)

    def test_expects_the_open_land_only_when_the_checkout_has_it(self):
        with tempfile.TemporaryDirectory() as temp:
            scripts = Path(temp) / "unreal" / "Scripts"
            scripts.mkdir(parents=True)
            self.assertEqual(check_content.wild(Path(temp)), [])
            (scripts / "wild_land.py").write_text('import unreal\nPLANTS = ["grass0"]\nSTONES = ["rock0"]\n')
            (scripts / "wild_shapes.py").write_text('def all_shapes():\n    return {"well": None}\n')
            names = check_content.wild(Path(temp))
            for name in ("Materials/M_Screen", "Meshes/SM_Wild_grass0", "Meshes/SM_Wild_Mount", "Meshes/SM_Wild_well"):
                self.assertIn(f"Environment/Wild/{name}", names)

    def test_reports_only_what_was_not_imported(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            done = repo / "unreal" / "Content" / "Shardbound" / "Effects" / "Materials"
            done.mkdir(parents=True)
            (done / "M_FX.uasset").touch()
            gone = check_content.missing(repo)
            self.assertNotIn("Effects/Materials/M_FX", gone)
            self.assertIn("Environment/Town/M_InkOutline", gone)


if __name__ == "__main__":
    unittest.main()
