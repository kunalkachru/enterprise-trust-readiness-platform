from etrp.domain.models import Finding, ReadinessSnapshot


class ReadinessService:
    def compute_readiness(self, repository_id: str, findings: list[Finding]) -> ReadinessSnapshot:
        total_severity = sum(finding.severity for finding in findings)
        total_findings = len(findings)
        total_controls = len({control_id for finding in findings for control_id in finding.control_ids})

        hero_score = max(0, 100 - (total_severity * 2) - total_findings)
        security_posture = max(0, 100 - (total_severity * 3))
        control_coverage = max(0, 100 - (total_controls * 8))
        backlog_health = max(0, 100 - (total_findings * 6))
        evidence_readiness = max(0, 100 - (total_findings * 5))

        return ReadinessSnapshot(
            repository_id=repository_id,
            hero_score=hero_score,
            security_posture=security_posture,
            control_coverage=control_coverage,
            backlog_health=backlog_health,
            evidence_readiness=evidence_readiness,
        )
