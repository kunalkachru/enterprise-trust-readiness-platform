from etrp.domain.models import Finding, PriorityMode


class PrioritizationService:
    def rank_findings(
        self,
        findings: list[Finding],
        mode: PriorityMode,
        approval_statuses: dict[str, str] | None = None,
        approval_records: dict[str, dict[str, object]] | None = None,
    ) -> list[dict[str, object]]:
        ranked: list[dict[str, object]] = []
        approval_statuses = approval_statuses or {}
        approval_records = approval_records or {}

        for finding in findings:
            if mode == PriorityMode.BANDWIDTH_FIRST:
                score = (finding.business_impact * 2) + finding.severity - (finding.estimated_effort * 3)
            elif mode == PriorityMode.RISK_FIRST:
                score = (finding.severity * 4) + finding.business_impact - finding.estimated_effort
            elif mode == PriorityMode.DEAL_FIRST:
                score = (finding.business_impact * 4) + finding.severity - finding.estimated_effort
            elif mode == PriorityMode.BALANCED:
                score = (finding.business_impact * 3) + (finding.severity * 3) - (finding.estimated_effort * 2)
            else:
                score = (finding.severity * 4) + (finding.business_impact * 3) - (finding.estimated_effort * 2)

            ranked.append(
                {
                    "finding_id": finding.id,
                    "title": finding.title,
                    "score": score,
                    "severity": finding.severity,
                    "business_impact": finding.business_impact,
                    "estimated_effort": finding.estimated_effort,
                    "control_count": len(finding.control_ids),
                    "rank_reason": self._build_rank_reason(finding, mode),
                    "control_context": self._build_control_context(finding),
                    "approval": self._build_approval(
                        finding,
                        approval_statuses.get(finding.id, "planned"),
                        approval_records.get(finding.id),
                    ),
                    "remediation_summary": self._build_remediation_summary(finding),
                }
            )

        return sorted(ranked, key=lambda item: (item["score"], item["severity"]), reverse=True)

    def _build_rank_reason(self, finding: Finding, mode: PriorityMode) -> str:
        if mode == PriorityMode.BANDWIDTH_FIRST:
            return "Quick-win candidate with strong business value relative to effort."
        if mode == PriorityMode.RISK_FIRST:
            return "High-severity issue prioritized to reduce trust and security risk first."
        if mode == PriorityMode.DEAL_FIRST:
            return "Issue prioritized for enterprise deal impact and customer trust pressure."
        if mode == PriorityMode.BALANCED:
            return "Balanced ranking across severity, business impact, and implementation effort."
        return "Default ranking favors trust impact, severity, and multi-control readiness lift."

    def _build_control_context(self, finding: Finding) -> dict[str, object]:
        control_count = len(finding.control_ids)
        control_label = "control" if control_count == 1 else "controls"

        return {
            "framework": "SOC 2",
            "control_ids": finding.control_ids,
            "summary": (
                f"Touches {control_count} SOC 2 {control_label} mapped to enterprise-readiness review for "
                f"{finding.title}."
            ),
        }

    def _build_remediation_summary(self, finding: Finding) -> dict[str, object]:
        control_count = max(1, len(finding.control_ids))

        return {
            "status": "review_required",
            "summary": (
                f"{finding.title} should be reviewed as a bounded remediation plan before any patch generation "
                "or execution flow is approved."
            ),
            "expected_outcome": (
                f"Reduce trust exposure across {control_count} mapped controls while keeping "
                "scope focused on the current enterprise-readiness blocker."
            ),
            "review_notes": (
                "Approval review should confirm owner coverage, rollback expectations, and evidence updates before "
                "implementation proceeds."
            ),
            "plan_detail": {
                "objective": (
                    f"Contain {finding.title} inside an approval-ready remediation objective before any execution "
                    "artifacts are generated."
                ),
                "affected_control_context": (
                    f"Impacts SOC 2 review coverage across {control_count} mapped "
                    f"{'control' if control_count == 1 else 'controls'}."
                ),
                "scope_boundaries": (
                    "Keep this review slice limited to the selected finding, its mapped controls, and the bounded "
                    "remediation approach under approval."
                ),
                "expected_outcome": (
                    f"Reduce trust exposure across {control_count} mapped controls while preserving a narrow "
                    "approval scope."
                ),
                "approval_notes": (
                    "Reviewers should confirm ownership, rollback expectations, and evidence updates before "
                    "implementation approval."
                ),
                "implementation_cautions": (
                    "Do not widen this slice into patch generation, validation runs, or execution orchestration."
                ),
            },
        }

    def _build_approval(
        self,
        finding: Finding,
        workflow_status: str,
        approval_record: dict[str, object] | None = None,
    ) -> dict[str, object]:
        if workflow_status in {
            "approved",
            "patch_generated",
            "validated",
            "partially_validated",
            "failed_validation",
            "manual_review",
        }:
            return {
                "status": str(approval_record.get("status", "approved")) if approval_record else "approved",
                "summary": str(approval_record.get("summary")) if approval_record else (
                    f"{finding.title} has been approved for the next patch-generation review step."
                ),
                "required_checks": list(approval_record.get("required_checks", [])) if approval_record else [
                    "Approval recorded",
                    "Patch generation remains a separate follow-on step",
                ],
                "ready_for_patch_generation": bool(
                    approval_record.get("ready_for_patch_generation", True)
                ) if approval_record else True,
                "approved_by": approval_record.get("approved_by") if approval_record else None,
                "approved_at": approval_record.get("approved_at") if approval_record else None,
                "note": str(approval_record.get("note", "")) if approval_record else "",
                "audit_log": list(approval_record.get("audit_log", [])) if approval_record else [],
            }

        return {
            "status": "awaiting_approval",
            "summary": (
                f"{finding.title} is ready for explicit reviewer approval before any patch generation is unlocked."
            ),
            "required_checks": [
                "Control owner alignment confirmed",
                "Rollback path documented",
                "Evidence update expectations captured",
            ],
            "ready_for_patch_generation": False,
            "approved_by": None,
            "approved_at": None,
            "note": "",
            "audit_log": [],
        }
