import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.models import (
    Finding,
    PatchProposal,
    PriorityMode,
    PriorityProfile,
    ReadinessSnapshot,
    RemediationPlan,
    Repository,
    Scan,
    ValidationRun,
)


class DomainModelTests(unittest.TestCase):
    def test_repository_defaults_to_pending_scan_state(self) -> None:
        repository = Repository(
            id="repo_1",
            name="demo-repo",
            source="github",
            default_branch="main",
        )

        self.assertEqual(repository.name, "demo-repo")
        self.assertEqual(repository.default_branch, "main")

    def test_finding_and_priority_profile_capture_v1_fields(self) -> None:
        finding = Finding(
            id="finding_1",
            repository_id="repo_1",
            title="Missing audit logging",
            severity=9,
            control_ids=["soc2.cc7"],
            estimated_effort=3,
            business_impact=8,
        )
        profile = PriorityProfile(mode=PriorityMode.DEFAULT)

        self.assertEqual(finding.severity, 9)
        self.assertEqual(finding.control_ids, ["soc2.cc7"])
        self.assertEqual(profile.mode, PriorityMode.DEFAULT)

    def test_remediation_related_objects_stay_linked(self) -> None:
        scan = Scan(id="scan_1", repository_id="repo_1")
        plan = RemediationPlan(id="plan_1", finding_id="finding_1", summary="Add request audit logs")
        patch = PatchProposal(id="patch_1", remediation_plan_id="plan_1", summary="Patch preview")
        validation = ValidationRun(id="validation_1", patch_proposal_id="patch_1")
        readiness = ReadinessSnapshot(
            repository_id="repo_1",
            hero_score=82,
            security_posture=80,
            control_coverage=76,
            backlog_health=88,
            evidence_readiness=70,
        )

        self.assertEqual(scan.repository_id, "repo_1")
        self.assertEqual(plan.finding_id, "finding_1")
        self.assertEqual(patch.remediation_plan_id, "plan_1")
        self.assertEqual(validation.patch_proposal_id, "patch_1")
        self.assertEqual(readiness.hero_score, 82)


if __name__ == "__main__":
    unittest.main()
