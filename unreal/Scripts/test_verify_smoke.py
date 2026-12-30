"""Unit tests for the smoke log verifier. Run with python -m unittest discover."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("verify_smoke.py")
spec = importlib.util.spec_from_file_location("verify_smoke", SCRIPT)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)

def full_log():
    return [
        "LogInit: Engine Version: 5.9.0-61469031+++UE5+Release-5.9",
        *(f"[2026.12.29-02.41.00:000][001]LogSmoke: Display: SMOKE PASS: {n}"
          for n in sorted(smoke.REQUIRED)),
        "LogSmoke: Display: SMOKE DONE: 0 failures",
    ]

class SmokeGateTests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(len(smoke.REQUIRED), 68)
        self.assertEqual(smoke.verify(full_log())[1], [])

    def test_subset_even_if_zero_failures(self):
        lines = [full_log()[0], *(f"LogSmoke: Display: SMOKE PASS: {n}"
                 for n in smoke.GROUPS["core input"]), full_log()[-1]]
        self.assertTrue(any("Missing required check" in p for p in smoke.verify(lines)[1]))

    def test_missing_same_frame_dodge(self):
        lines = [line for line in full_log() if "same-frame back and dodge travels backward" not in line]
        self.assertIn("Missing required check: same-frame back and dodge travels backward", smoke.verify(lines)[1])

    def test_failure_even_with_zero_summary(self):
        lines = full_log()
        lines.insert(-1, "LogSmoke: Display: SMOKE FAIL: unexpected check")
        self.assertTrue(any("Failed check" in p for p in smoke.verify(lines)[1]))

    def test_incomplete(self):
        self.assertTrue(smoke.verify(full_log()[:-1])[1])

    def test_concatenated_runs(self):
        self.assertTrue(smoke.verify(full_log() * 2)[1])

    def test_split_partial_sessions(self):
        lines = full_log()
        lines.insert(30, lines[0])
        self.assertTrue(smoke.verify(lines)[1])

    def test_conflicting_engine_marker(self):
        lines = full_log()
        lines.insert(1, "LogInit: Engine Version: 5.8.0-12345")
        self.assertTrue(smoke.verify(lines)[1])

    def test_wrong_engine(self):
        lines = full_log()
        lines[0] = "LogInit: Engine Version: 5.8.0-12345"
        self.assertTrue(smoke.verify(lines)[1])

    def test_nonzero_summary(self):
        lines = full_log()
        lines[-1] = "LogSmoke: Display: SMOKE DONE: 1 failures"
        self.assertTrue(smoke.verify(lines)[1])

    def test_fatal_after_summary(self):
        self.assertTrue(smoke.verify(full_log() + ["LogWindows: Error: Fatal error:"])[1])

    def test_duplicate_pass(self):
        lines = full_log()
        lines.insert(-1, lines[1])
        self.assertTrue(smoke.verify(lines)[1])

    def test_unknown_pass_allowed(self):
        lines = full_log()
        lines.insert(-1, "LogSmoke: Display: SMOKE PASS: new feature")
        self.assertFalse(smoke.verify(lines)[1])

    def test_post_completion_check(self):
        self.assertTrue(smoke.verify(full_log() + ["LogSmoke: Display: SMOKE PASS: new"])[1])

if __name__ == "__main__":
    unittest.main()
