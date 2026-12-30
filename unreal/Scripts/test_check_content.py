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
