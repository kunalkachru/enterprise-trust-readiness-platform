from etrp.domain.models import Finding, ReadinessSnapshot, Repository


def build_repository_list_payload(repositories: list[Repository]) -> list[dict[str, str]]:
    return [
        {
            "id": repository.id,
            "name": repository.name,
            "source": repository.source,
            "default_branch": repository.default_branch,
        }
        for repository in repositories
    ]


def build_readiness_payload(readiness: ReadinessSnapshot) -> dict[str, object]:
    return {
        "repository_id": readiness.repository_id,
        "hero_score": readiness.hero_score,
        "scorecard": {
            "security_posture": readiness.security_posture,
            "control_coverage": readiness.control_coverage,
            "backlog_health": readiness.backlog_health,
            "evidence_readiness": readiness.evidence_readiness,
        },
        "framework_views": [
            {
                "framework": "SOC 2",
                "readiness_score": readiness.control_coverage,
                "focus_area": "Engineering controls",
            }
        ],
    }


def build_ranking_payload(
    repository_id: str,
    mode: str,
    ranked_items: list[dict[str, object]],
) -> dict[str, object]:
    return {
        "repository_id": repository_id,
        "mode": mode,
        "items": ranked_items,
    }


def build_repository_summary_payload(
    repository: Repository,
    readiness: ReadinessSnapshot,
    findings: list[Finding],
    ranked_items: list[dict[str, object]] | None = None,
    approval_statuses: dict[str, str] | None = None,
) -> dict[str, object]:
    queue_preview = ranked_items or _build_default_queue_preview(findings, approval_statuses)
    top_blockers = [
        {
            "id": finding.id,
            "title": finding.title,
            "severity": finding.severity,
            "business_impact": finding.business_impact,
            "estimated_effort": finding.estimated_effort,
        }
        for finding in sorted(findings, key=lambda item: (item.severity, item.business_impact), reverse=True)[:3]
    ]
    return {
        "repository": {
            "id": repository.id,
            "name": repository.name,
            "source": repository.source,
            "default_branch": repository.default_branch,
        },
        "readiness": {
            "hero_score": readiness.hero_score,
        },
        "scorecard": build_readiness_payload(readiness)["scorecard"],
        "top_blockers": top_blockers,
        "prioritized_queue_preview": queue_preview[:3],
        "recommended_next_actions": [
            {
                "finding_id": item["finding_id"],
                "action": "Review remediation plan",
                "projected_score_lift": max(1, int(item["severity"]) // 2),
            }
            for item in queue_preview[:3]
        ],
    }


def _build_default_queue_preview(
    findings: list[Finding],
    approval_statuses: dict[str, str] | None = None,
) -> list[dict[str, object]]:
    approval_statuses = approval_statuses or {}
    return [
        {
            "finding_id": finding.id,
            "title": finding.title,
            "severity": finding.severity,
            "business_impact": finding.business_impact,
            "estimated_effort": finding.estimated_effort,
            "control_count": len(finding.control_ids),
            "rank_reason": "Default preview emphasizes severe blockers with broad control impact.",
            "control_context": {
                "framework": "SOC 2",
                "control_ids": finding.control_ids,
                "summary": (
                    f"Touches {len(finding.control_ids)} SOC 2 controls that shape enterprise-readiness coverage."
                ),
            },
            "approval": {
                "status": "approved" if approval_statuses.get(finding.id) == "approved" else "awaiting_approval",
                "summary": (
                    f"{finding.title} has been approved for the next patch-generation review step."
                    if approval_statuses.get(finding.id) == "approved"
                    else f"{finding.title} is ready for explicit reviewer approval before any patch generation is unlocked."
                ),
                "required_checks": (
                    [
                        "Approval recorded",
                        "Patch generation remains a separate follow-on step",
                    ]
                    if approval_statuses.get(finding.id) == "approved"
                    else [
                        "Control owner alignment confirmed",
                        "Rollback path documented",
                        "Evidence update expectations captured",
                    ]
                ),
                "ready_for_patch_generation": approval_statuses.get(finding.id) == "approved",
            },
            "remediation_summary": {
                "status": "review_required",
                "summary": (
                    f"{finding.title} should be reviewed as a focused remediation candidate before any patch "
                    "generation is considered."
                ),
                "expected_outcome": (
                    f"Reduce trust pressure across {max(1, len(finding.control_ids))} mapped controls."
                ),
                "review_notes": (
                    "Approval review stays at plan-summary level for this slice; implementation remains out of scope."
                ),
                "plan_detail": {
                    "objective": (
                        f"Confirm the remediation objective for {finding.title} before any implementation artifacts "
                        "are proposed."
                    ),
                    "affected_control_context": (
                        f"Review centers on SOC 2 control coverage across "
                        f"{max(1, len(finding.control_ids))} mapped "
                        f"{'control' if len(finding.control_ids) == 1 else 'controls'}."
                    ),
                    "scope_boundaries": (
                        "Keep this approval slice limited to the selected finding, mapped controls, and bounded "
                        "review notes only."
                    ),
                    "expected_outcome": (
                        f"Reduce trust pressure across {max(1, len(finding.control_ids))} mapped controls."
                    ),
                    "approval_notes": (
                        "Reviewers should confirm owner coverage, evidence updates, and rollback expectations before "
                        "implementation is approved."
                    ),
                    "implementation_cautions": (
                        "Do not expand this slice into patch generation, validation orchestration, or execution "
                        "actions."
                    ),
                },
            },
        }
        for finding in sorted(findings, key=lambda item: (item.severity, item.business_impact), reverse=True)
    ]
