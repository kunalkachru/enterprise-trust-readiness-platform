# Platform Contracts

This document reflects the payloads the current Python backend exposes today. It is intentionally descriptive, not aspirational.

The current dashboard integration consumes:

- `GET /api/repositories`
- `GET /api/repositories/{repository_id}/summary`
- `GET /api/repositories/{repository_id}/readiness`
- `GET /api/repositories/{repository_id}/ranking?mode={priority_mode}`
- `POST /api/repositories/{repository_id}/findings/{finding_id}/approve`
- `POST /api/repositories/{repository_id}/findings/{finding_id}/patch-proposal`
- `POST /api/repositories/{repository_id}/findings/{finding_id}/validation-run`
- `POST /api/repositories/{repository_id}/findings/{finding_id}/pr-export`
- `POST /api/repositories/{repository_id}/findings/{finding_id}/local-git-apply`

The frontend runtime defaults to `repo_demo` and `default`, clamps invalid priority modes back to `default`, falls back to the first repository returned by `GET /api/repositories` when a requested repository is unavailable, and accepts an optional `targetRepoPath` query parameter for local git apply review.

## Durable State Behavior

The backend now defaults to a file-backed demo state store rooted at:

- `apps/api/.data/state-store.json`

What persists today:

- finding workflow status
- generated patch proposals
- generated validation runs
- generated PR export packages
- local git apply status

What remains seeded/static today:

- repository descriptors
- demo findings
- readiness computation inputs

The current persistence layer is intentionally small: it preserves the review workflow across app reloads without introducing a database yet.

## Repository List Payload

`GET /api/repositories`

```json
[
  {
    "id": "repo_demo",
    "name": "demo-saas-platform",
    "source": "github",
    "default_branch": "main"
  },
  {
    "id": "repo_ops",
    "name": "ops-trust-portal",
    "source": "github",
    "default_branch": "trunk"
  }
]
```

## Repository Summary Payload

`GET /api/repositories/{repository_id}/summary`

```json
{
  "repository": {
    "id": "repo_demo",
    "name": "demo-saas-platform",
    "source": "github",
    "default_branch": "main"
  },
  "readiness": {
    "hero_score": 47
  },
  "scorecard": {
    "security_posture": 31,
    "control_coverage": 68,
    "backlog_health": 82,
    "evidence_readiness": 85
  },
  "top_blockers": [
    {
      "id": "finding_1",
      "title": "Critical auth gap",
      "severity": 10,
      "business_impact": 10,
      "estimated_effort": 7
    }
  ],
  "prioritized_queue_preview": [
    {
      "finding_id": "finding_1",
      "title": "Critical auth gap",
      "score": 36,
      "severity": 10,
      "business_impact": 10,
      "estimated_effort": 7,
      "control_count": 2,
      "rank_reason": "Default ranking favors trust impact, severity, and multi-control readiness lift."
    }
  ],
  "recommended_next_actions": [
    {
      "finding_id": "finding_1",
      "action": "Review remediation plan",
      "projected_score_lift": 5
    }
  ]
}
```

Notes:

- `readiness` in the summary payload currently contains only `hero_score`.
- The detailed score dimensions are exposed separately in the top-level `scorecard`.
- `prioritized_queue_preview` now mirrors ranking-style items including `title`, so the queue can render human-readable labels without joining against separate finding objects.
- `prioritized_queue_preview` items now also include additive review metadata for first-page finding detail and remediation-summary panels.
- `remediation_summary.plan_detail` is an additive nested block used by the selected-finding remediation panel to render approval-ready detail without widening into execution flows.
- `approval` is an additive review-only block used by the selected-finding flow to expose explicit approval state and gating checks before any patch generation is unlocked.
- `approval` is now stateful for the in-memory demo backend: approving a finding updates subsequent summary and ranking payloads for that finding.
- `patch_proposal` is an additive review block that appears after approval and patch generation, keeping the diff review inside the platform before any export flow.
- `validation_run` is an additive review block that appears after patch generation and exposes a reviewable validation checkpoint before any broader automation.
- `pr_export` is an additive review block that appears after validation and prepares a PR-ready package without creating branches, pushing commits, or opening pull requests.
- `local_git_apply` is an additive execution-status block that appears after PR export review and records whether the reviewed package was blocked or staged against a real local git repository path.
- local git apply now includes Phase 2 hardening: dirty-working-tree blocking, expected-file preflight, patch-content preflight, branch reuse reporting, and operator guidance for next actions.

## Repository Ranking Payload

`GET /api/repositories/{repository_id}/ranking?mode={priority_mode}`

```json
{
  "repository_id": "repo_demo",
  "mode": "default",
  "items": [
    {
      "finding_id": "finding_1",
      "title": "Critical auth gap",
      "score": 36,
      "severity": 10,
      "business_impact": 10,
      "estimated_effort": 7,
      "control_count": 2,
      "rank_reason": "Default ranking favors trust impact, severity, and multi-control readiness lift.",
      "control_context": {
        "framework": "SOC 2",
        "control_ids": ["soc2.cc6", "soc2.cc9"],
        "summary": "Touches 2 SOC 2 controls mapped to enterprise-readiness review for Critical auth gap."
      },
      "approval": {
        "status": "awaiting_approval",
        "summary": "Critical auth gap is ready for explicit reviewer approval before any patch generation is unlocked.",
        "required_checks": [
          "Control owner alignment confirmed",
          "Rollback path documented",
          "Evidence update expectations captured"
        ],
        "ready_for_patch_generation": false
      },
      "patch_proposal": {
        "status": "generated",
        "summary": "A reviewable patch proposal is ready for inspection.",
        "unified_diff": "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();\n",
        "explanation": "Routes the core remediation for Critical auth gap back through the intended control boundary.",
        "touched_files": ["src/auth.ts", "src/admin-routes.ts"],
        "risk_notes": [
          "Verify legacy support tooling still receives the expected auth context.",
          "Confirm audit events still emit for admin access."
        ],
        "export_metadata": {
          "format": "unified_diff",
          "target_branch": "main",
          "pr_title": "Route privileged admin traffic through SSO"
        }
      },
      "validation_run": {
        "status": "success",
        "summary": "Validation checks passed for the generated patch proposal.",
        "checks": [
          {
            "name": "Original rule re-check",
            "status": "passed",
            "detail": "Privileged admin routes now flow through the central SSO gate."
          },
          {
            "name": "Patch minimality",
            "status": "passed",
            "detail": "Touched files stay limited to the auth boundary and route entrypoints."
          }
        ]
      },
      "pr_export": {
        "status": "prepared",
        "branch_name": "codex/finding-auth-sso",
        "pr_title": "Route privileged admin traffic through SSO",
        "pr_body": "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage\n\nValidation:\n- Original rule re-check passed\n- Patch minimality passed",
        "unified_diff": "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();"
      },
      "local_git_apply": {
        "status": "staged",
        "summary": "The reviewed diff has been applied and staged in the target repository.",
        "target_repo_path": "/tmp/target-repo",
        "repo_detected": true,
        "branch_name": "codex/finding-auth-sso",
        "branch_status": "created",
        "operator_guidance": [
          "Review the staged changes in the target repository before creating or pushing any commit.",
          "Run repository-specific validation in the target repository before opening a PR."
        ],
        "staged_files": ["src/auth.ts"]
      },
      "remediation_summary": {
        "status": "review_required",
        "summary": "Critical auth gap should be reviewed as a bounded remediation plan before any patch generation or execution flow is approved.",
        "expected_outcome": "Reduce trust exposure across 2 mapped controls while keeping scope focused on the current enterprise-readiness blocker.",
        "review_notes": "Approval review should confirm owner coverage, rollback expectations, and evidence updates before implementation proceeds.",
        "plan_detail": {
          "objective": "Contain Critical auth gap inside an approval-ready remediation objective before any execution artifacts are generated.",
          "affected_control_context": "Impacts SOC 2 review coverage across 2 mapped controls.",
          "scope_boundaries": "Keep this review slice limited to the selected finding, its mapped controls, and the bounded remediation approach under approval.",
          "expected_outcome": "Reduce trust exposure across 2 mapped controls while preserving a narrow approval scope.",
          "approval_notes": "Reviewers should confirm ownership, rollback expectations, and evidence updates before implementation approval.",
          "implementation_cautions": "Do not widen this slice into patch generation, validation runs, or execution orchestration."
        }
      }
    }
  ]
}
```

`plan_detail` currently contains:

- `objective`
- `affected_control_context`
- `scope_boundaries`
- `expected_outcome`
- `approval_notes`
- `implementation_cautions`

`approval` currently contains:

- `status`
- `summary`
- `required_checks`
- `ready_for_patch_generation`

`approval.status` currently moves between:

- `awaiting_approval`
- `approved`

`patch_proposal` currently contains:

- `status`
- `summary`
- `unified_diff`
- `explanation`
- `touched_files`
- `risk_notes`
- `export_metadata`

`validation_run` currently contains:

- `status`
- `summary`
- `checks`

`pr_export` currently contains:

- `status`
- `branch_name`
- `pr_title`
- `pr_body`
- `unified_diff`

`local_git_apply` currently contains:

- `status`
- `summary`
- `target_repo_path`
- `repo_detected`
- `branch_name` when staging succeeds
- `branch_status` when staging succeeds
- `operator_guidance`
- `staged_files`

## Approval Endpoint

`POST /api/repositories/{repository_id}/findings/{finding_id}/approve`

This endpoint records approval for the selected finding in the current in-memory backend and returns the updated approval block.

```json
{
  "finding_id": "finding_1",
  "approval": {
    "status": "approved",
    "summary": "Critical auth gap has been approved for the next patch-generation review step.",
    "required_checks": [
      "Approval recorded",
      "Patch generation remains a separate follow-on step"
    ],
    "ready_for_patch_generation": true
  }
}
```

## Patch Proposal Endpoint

`POST /api/repositories/{repository_id}/findings/{finding_id}/patch-proposal`

This endpoint generates and returns a reviewable patch proposal for an approved finding in the current in-memory backend.

```json
{
  "finding_id": "finding_1",
  "patch_proposal": {
    "status": "generated",
    "summary": "A reviewable patch proposal is ready for inspection.",
    "unified_diff": "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();\n",
    "explanation": "Routes the core remediation for Critical auth gap back through the intended control boundary.",
    "touched_files": ["src/auth.ts", "src/admin-routes.ts"],
    "risk_notes": [
      "Verify legacy support tooling still receives the expected auth context.",
      "Confirm audit events still emit for admin access."
    ],
    "export_metadata": {
      "format": "unified_diff",
      "target_branch": "main",
      "pr_title": "Route privileged admin traffic through SSO"
    }
  }
}
```

## Validation Endpoint

`POST /api/repositories/{repository_id}/findings/{finding_id}/validation-run`

This endpoint generates and returns a reviewable validation result for a generated patch proposal in the current in-memory backend.

```json
{
  "finding_id": "finding_1",
  "validation_run": {
    "status": "success",
    "summary": "Validation checks passed for the generated patch proposal.",
    "checks": [
      {
        "name": "Original rule re-check",
        "status": "passed",
        "detail": "Privileged admin routes now flow through the central SSO gate."
      },
      {
        "name": "Patch minimality",
        "status": "passed",
        "detail": "Touched files stay limited to the auth boundary and route entrypoints."
      }
    ]
  }
}
```

## PR Export Endpoint

`POST /api/repositories/{repository_id}/findings/{finding_id}/pr-export`

This endpoint prepares and returns a PR-ready export package for a validated finding in the current file-backed demo backend.

```json
{
  "finding_id": "finding_1",
  "pr_export": {
    "status": "prepared",
    "branch_name": "codex/finding-auth-sso",
    "pr_title": "Route privileged admin traffic through SSO",
    "pr_body": "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage\n\nValidation:\n- Original rule re-check passed\n- Patch minimality passed",
    "unified_diff": "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();"
  }
}
```

## Local Git Apply Endpoint

`POST /api/repositories/{repository_id}/findings/{finding_id}/local-git-apply`

This endpoint accepts a target repository path, detects whether that path is a real local git checkout, and then either returns a blocked status or creates/switches to the prepared export branch, applies the reviewed diff, and stages the changed files.

Phase 2 hardening now blocks local apply when:

- the target path is not a git repository
- the target repository has uncommitted changes
- expected touched files are missing
- the reviewed patch no longer matches the target file contents

Request body:

```json
{
  "target_repo_path": "/tmp/target-repo"
}
```

Blocked response example:

```json
{
  "finding_id": "finding_1",
  "local_git_apply": {
    "status": "blocked",
    "summary": "Target repository path is not a git repository yet.",
    "target_repo_path": "/tmp/not-a-repo",
    "repo_detected": false,
    "operator_guidance": [
      "Choose a real git repository path before applying this reviewed export package."
    ],
    "staged_files": []
  }
}
```

Successful response example:

```json
{
  "finding_id": "finding_1",
  "local_git_apply": {
    "status": "staged",
    "summary": "The reviewed diff has been applied and staged in the target repository.",
    "target_repo_path": "/tmp/target-repo",
    "repo_detected": true,
    "branch_name": "codex/finding-auth-sso",
    "branch_status": "created",
    "operator_guidance": [
      "Review the staged changes in the target repository before creating or pushing any commit.",
      "Run repository-specific validation in the target repository before opening a PR."
    ],
    "staged_files": ["src/auth.ts"]
  }
}
```

`mode` currently accepts:

- `default`
- `balanced`
- `bandwidth_first`
- `deal_first`
- `risk_first`

## Repository Readiness Payload

`GET /api/repositories/{repository_id}/readiness`

```json
{
  "repository_id": "repo_demo",
  "hero_score": 47,
  "scorecard": {
    "security_posture": 31,
    "control_coverage": 68,
    "backlog_health": 82,
    "evidence_readiness": 85
  },
  "framework_views": [
    {
      "framework": "SOC 2",
      "readiness_score": 68,
      "focus_area": "Engineering controls"
    }
  ]
}
```

## Stable Domain Objects

These objects still define the initial cross-layer vocabulary:

- Repository
- Scan
- Finding
- PriorityProfile
- RemediationPlan
- PatchProposal
- ValidationRun
- ReadinessSnapshot

## OpenEnv Mapping Notes

Current observation candidates should be derived from:

- repository fingerprint
- repository list
- repository summary payload
- repository readiness payload
- current prioritized queue
- readiness scorecard
- selected priority mode

Current action families should support:

- choose next finding
- choose priority mode
- choose remediation strategy

The current first-page review slice uses the queue item as the selected-finding source of truth. Frontend selection is client-side; switching repositories or priority modes refetches the dashboard payloads and then reapplies the selected finding if it still exists.

Current reward components should support:

- validated remediation success
- readiness score lift
- critical risk reduction
