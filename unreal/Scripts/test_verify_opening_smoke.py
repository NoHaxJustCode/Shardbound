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
    def test_fatal_after_completion(self):
        self.assertTrue(verify(log() + ["LogWindows: Error: Fatal error:"], "Mira")[1])

if __name__ == "__main__":
    unittest.main()
