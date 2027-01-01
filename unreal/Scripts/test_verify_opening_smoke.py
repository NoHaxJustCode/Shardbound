import unittest
from verify_opening_smoke import REQUIRED, verify

def log(hero="Mira"):
    return ["LogInit: Engine Version: 5.9.0-123",
            f"LogSmoke: Display: OPENING SMOKE HERO: {hero}",
            *(f"LogSmoke: Display: OPENING SMOKE PASS: {name}" for name in sorted(REQUIRED)),
            "LogSmoke: Display: OPENING SMOKE DONE: 0 failures"]

class OpeningGateTests(unittest.TestCase):
    def test_both_heroes(self):
        for hero in ("Mira", "Cael"):
            self.assertEqual(verify(log(hero), hero)[1], [])
    def test_missing_check(self):
        self.assertTrue(verify(log()[:3] + log()[4:], "Mira")[1])
    def test_wrong_hero(self):
        self.assertTrue(verify(log("Cael"), "Mira")[1])
    def test_wrong_engine(self):
        self.assertTrue(verify(["LogInit: Engine Version: 5.8.0"] + log()[1:], "Mira")[1])
    def test_duplicate_session(self):
        self.assertTrue(verify(log() + log(), "Mira")[1])
    def test_failure_and_missing_completion(self):
        self.assertTrue(verify(log()[:-1] + ["LogSmoke: Display: OPENING SMOKE FAIL: test"], "Mira")[1])
    def test_check_after_completion(self):
        self.assertTrue(verify(log() + [log()[2]], "Mira")[1])
    def test_legacy_placeholder_log_rejected(self):
        old = [line for line in log() if not any(check in line for check in
               ("physical arrival scene entered", "arrival remains navigable", "arrival permits learned dodge"))]
        self.assertTrue(verify(old, "Mira")[1])
    def test_strict_media_requires_natural_end_of_exact_clips(self):
        for hero in ("Mira", "Cael"):
            clips = ["opening-animatic", "hero-" + hero.lower()]
            media = [f"LogTemp: Display: OPENING MEDIA {clip}.mp4 {event}"
                     for clip in clips for event in ("FRAME 2560x1440", "FINISHED")]
            actual = log(hero)[:-1] + media + log(hero)[-1:]
            self.assertEqual(verify(actual, hero, True)[1], [])
            self.assertTrue(verify(log(hero), hero, True)[1])
            self.assertTrue(verify([line.replace("FINISHED", "FALLBACK") for line in actual], hero, True)[1])
            self.assertTrue(verify([line.replace("2560x1440", "1280x720") for line in actual], hero, True)[1])
            self.assertTrue(verify(actual[:-1] + media + actual[-1:], hero, True)[1])
    def test_fatal_after_completion(self):
        self.assertTrue(verify(log() + ["LogWindows: Error: Fatal error:"], "Mira")[1])

if __name__ == "__main__":
    unittest.main()
