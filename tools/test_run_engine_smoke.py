"""Negative controls for the engine smoke runner's verdict. No engine needed."""
import unittest

from run_engine_smoke import evaluate


def output(*checks, result=None, extra=""):
    lines = [f"CHECK {status} {name}  detail" for status, name in checks]
    fails = sum(status == "FAIL" for status, _ in checks)
    lines.append(result if result is not None else f"RESULT checks={len(checks)} fails={fails}")
    return "\n".join(lines) + "\n" + extra


GOOD = (("PASS", "a"), ("PASS", "b"))


class EvaluateTest(unittest.TestCase):
    def rejects(self, text, returncode=0, expected=2):
        self.assertTrue(evaluate(returncode, text, expected))

    def test_accepts_exact_clean_run(self):
        self.assertEqual([], evaluate(0, output(*GOOD, extra="WARNING: Could not set V-Sync mode\n"), 2))

    def test_zero_checks(self):
        self.rejects(output())
        self.rejects(output(), expected=0)

    def test_missing_or_extra_check(self):
        self.rejects(output(("PASS", "a")))
        self.rejects(output(*GOOD, ("PASS", "c")))

    def test_duplicate_check(self):
        self.rejects(output(("PASS", "a"), ("PASS", "a")))

    def test_failed_check(self):
        self.rejects(output(("PASS", "a"), ("FAIL", "b")))

    def test_missing_result_line(self):
        self.rejects(output(*GOOD, result=""))

    def test_nonzero_exit(self):
        self.rejects(output(*GOOD), returncode=1)

    def test_engine_errors(self):
        for line in ("ERROR: Condition failed.", "SCRIPT ERROR: Invalid call.", "USER ERROR: boom"):
            self.rejects(output(*GOOD, extra=line + "\n"))


if __name__ == "__main__":
    unittest.main()
