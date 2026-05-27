import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.workflows import can_transition


class WorkflowTests(unittest.TestCase):
    def test_scan_allows_progression_to_analysis(self) -> None:
        self.assertTrue(can_transition("scan", "pending", "ingesting"))
        self.assertTrue(can_transition("scan", "ingesting", "analyzing"))
        self.assertFalse(can_transition("scan", "completed", "analyzing"))

    def test_finding_requires_ordered_progression(self) -> None:
        self.assertTrue(can_transition("finding", "detected", "ranked"))
        self.assertTrue(can_transition("finding", "approved", "patch_generated"))
        self.assertFalse(can_transition("finding", "detected", "validated"))

    def test_validation_accepts_terminal_outcomes_only_from_running(self) -> None:
        self.assertTrue(can_transition("validation", "running", "success"))
        self.assertTrue(can_transition("validation", "running", "manual_review_required"))
        self.assertFalse(can_transition("validation", "queued", "success"))


if __name__ == "__main__":
    unittest.main()
