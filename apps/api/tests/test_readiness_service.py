import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.models import Finding
from etrp.services.readiness_service import ReadinessService


class ReadinessServiceTests(unittest.TestCase):
    def test_readiness_snapshot_declines_with_open_findings(self) -> None:
        service = ReadinessService()
        findings = [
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
                title="Logging gap",
                severity=7,
                control_ids=["soc2.cc7"],
                estimated_effort=2,
                business_impact=8,
            ),
        ]

        snapshot = service.compute_readiness("repo_1", findings)

        self.assertEqual(snapshot.repository_id, "repo_1")
        self.assertLess(snapshot.hero_score, 100)
        self.assertLess(snapshot.security_posture, 100)
        self.assertLess(snapshot.control_coverage, 100)


if __name__ == "__main__":
    unittest.main()
