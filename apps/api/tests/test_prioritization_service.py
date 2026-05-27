import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.models import Finding, PriorityMode
from etrp.services.prioritization_service import PrioritizationService


class PrioritizationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.findings = [
            Finding(
                id="finding_1",
                repository_id="repo_1",
                title="Critical auth gap",
                severity=10,
                control_ids=["soc2.cc6"],
                estimated_effort=7,
                business_impact=10,
            ),
            Finding(
                id="finding_2",
                repository_id="repo_1",
                title="Low-effort logging fix",
                severity=7,
                control_ids=["soc2.cc7"],
                estimated_effort=2,
                business_impact=8,
            ),
            Finding(
                id="finding_3",
                repository_id="repo_1",
                title="Medium-risk config issue",
                severity=6,
                control_ids=["soc2.cc8"],
                estimated_effort=4,
                business_impact=5,
            ),
        ]

    def test_default_ranking_prefers_severity_and_business_value(self) -> None:
        service = PrioritizationService()

        ranked = service.rank_findings(self.findings, PriorityMode.DEFAULT)

        self.assertEqual([item["finding_id"] for item in ranked], ["finding_1", "finding_2", "finding_3"])

    def test_bandwidth_first_mode_promotes_quick_wins(self) -> None:
        service = PrioritizationService()

        ranked = service.rank_findings(self.findings, PriorityMode.BANDWIDTH_FIRST)

        self.assertEqual(ranked[0]["finding_id"], "finding_2")
        self.assertGreater(ranked[0]["score"], ranked[1]["score"])

    def test_ranked_items_include_review_context_for_first_page_detail(self) -> None:
        service = PrioritizationService()

        ranked = service.rank_findings(self.findings, PriorityMode.DEFAULT)
        top_item = ranked[0]

        self.assertEqual(top_item["control_context"]["framework"], "SOC 2")
        self.assertEqual(top_item["control_context"]["control_ids"], ["soc2.cc6"])
        self.assertIn("approval", top_item["remediation_summary"]["review_notes"].lower())
        self.assertIn("Critical auth gap", top_item["remediation_summary"]["summary"])


if __name__ == "__main__":
    unittest.main()
