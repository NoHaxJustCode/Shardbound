"""Regression tests for planning validation (not gameplay). Run with unittest discovery."""
import copy
import json
import unittest

import sprint_plan


class PlanValidationTest(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(sprint_plan.PLAN_FILE.read_text(encoding="utf-8"))
        # Reset execution state so failure fixtures stay valid as real work advances.
        for sprint in self.plan["sprints"]:
            sprint.update(gate_status="not_started", gate_evidence=None)
            for task in sprint["tasks"]:
                task.update(status="not_started", evidence=None)
                for package in task.get("work_packages", []):
                    package.update(status="not_started", evidence=None)

    def rejects(self, change, pattern):
        p = copy.deepcopy(self.plan)
        change(p)
        with self.assertRaisesRegex(ValueError, pattern):
            sprint_plan.validate(p)

    def test_current_plan_structure(self):
        sprint_plan.validate(json.loads(sprint_plan.PLAN_FILE.read_text(encoding="utf-8")))

    def test_unknown_dependency(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][0]["dependencies"].append("S99-99"),
                     "unknown dependency")

    def test_cycle(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][0]["dependencies"].append("S00-02"),
                     "Dependency cycle")

    def test_duplicate_id(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][1].update(id="S00-01"), "Duplicate ID")

    def test_missing_done_evidence(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][0].update(status="done"), "missing evidence")

    def test_premature_sprint_gate(self):
        self.rejects(lambda p: p["sprints"][0].update(gate_status="done", gate_evidence="fixture"),
                     "gate done with incomplete tasks")

    def test_advisory_role_cannot_be_writer(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][0].update(writer="qa"), "unsupported writer")

    def test_future_dependency(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][0]["dependencies"].append("S01-01"),
                     "future sprint dep")

    def test_invalid_package_chain(self):
        def mutate(p):
            rollup = next(t for s in p["sprints"] for t in s["tasks"] if t.get("work_packages"))
            rollup["work_packages"][1].update(dependencies=[])
        self.rejects(mutate, "package order/deps not explicit")

    def test_missing_epic_mapping(self):
        def mutate(p):
            for s in p["sprints"]:
                for t in s["tasks"]:
                    if t["epic"] == "B021":
                        t["epic"] = "B020"
        self.rejects(mutate, "Unmapped backlog epics")

    def test_started_before_dependency(self):
        self.rejects(lambda p: p["sprints"][0]["tasks"][1].update(status="in_progress"),
                     "started/done before prerequisite")


if __name__ == "__main__":
    unittest.main()
