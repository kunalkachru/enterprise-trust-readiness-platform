import test from "node:test";
import assert from "node:assert/strict";

import { buildDashboardViewModel } from "./dashboard-view-model.ts";

const repositoriesFixture = [
  {
    id: "repo_demo",
    name: "payments-service",
    source: "github",
    default_branch: "main",
  },
  {
    id: "repo_ops",
    name: "ops-console",
    source: "github",
    default_branch: "trunk",
  },
];

const summaryFixture = {
  repository: {
    id: "repo_demo",
    name: "payments-service",
    source: "github",
    default_branch: "main",
  },
  readiness: {
    hero_score: 71,
  },
  scorecard: {
    security_posture: 64,
    control_coverage: 58,
    backlog_health: 76,
    evidence_readiness: 67,
  },
  top_blockers: [
    {
      id: "finding_auth",
      title: "Privileged admin routes bypass SSO",
      severity: 10,
      business_impact: 9,
      estimated_effort: 4,
    },
  ],
  prioritized_queue_preview: [
    {
      finding_id: "finding_auth",
      title: "Privileged admin routes bypass SSO",
      score: 61,
      severity: 10,
      business_impact: 9,
      estimated_effort: 4,
      control_count: 3,
      rank_reason: "Blocks multiple controls and is cheap to remediate.",
    },
  ],
  recommended_next_actions: [
    {
      finding_id: "finding_auth",
      action: "Review remediation plan",
      projected_score_lift: 5,
    },
  ],
};

const readinessFixture = {
  repository_id: "repo_demo",
  hero_score: 71,
  scorecard: {
    security_posture: 64,
    control_coverage: 58,
    backlog_health: 76,
    evidence_readiness: 67,
  },
  framework_views: [
    {
      framework: "SOC 2",
      readiness_score: 58,
      focus_area: "Engineering controls",
    },
    {
      framework: "ISO 27001",
      readiness_score: 61,
      focus_area: "Access review workflow",
    },
  ],
};

const rankingFixture = {
  repository_id: "repo_demo",
  mode: "risk_first",
  items: [
    {
      finding_id: "finding_auth",
      title: "Privileged admin routes bypass SSO",
      score: 61,
      severity: 10,
      business_impact: 9,
      estimated_effort: 4,
      control_count: 3,
      rank_reason: "Blocks multiple controls and is cheap to remediate.",
      control_context: {
        framework: "SOC 2",
        control_ids: ["soc2.cc6", "soc2.cc7", "soc2.cc8"],
        summary: "Touches three SOC 2 engineering controls tied to identity and auditability.",
      },
      remediation_summary: {
        status: "review_required",
        summary: "Privileged admin routes bypass SSO should be routed back through the central auth boundary before any patch is approved.",
        expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
        review_notes: "Confirm rollback expectations, owner coverage, and evidence updates before approval.",
        plan_detail: {
          objective: "Move privileged admin entry points back behind the primary SSO policy boundary.",
          affected_control_context: "Impacts SOC 2 identity, authorization, and audit evidence coverage.",
          scope_boundaries: "Review is limited to admin routes, auth middleware, and approval-event logging.",
          expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
          approval_notes: "Confirm rollback ownership, evidence capture, and reviewer sign-off assumptions.",
          implementation_cautions: "Do not widen this slice into user directory migration or rollout automation.",
        },
      },
      approval: {
        status: "approved",
        summary: "The remediation plan is approved and recorded for the next review step.",
        required_checks: [
          "Approval recorded",
          "Patch generation remains a separate follow-on step",
        ],
        ready_for_patch_generation: true,
        approved_by: {
          name: "Kunal Kachru",
          email: "kunalkachru23@gmail.com",
        },
        approved_at: "2026-05-27T09:30:00Z",
        note: "Reviewed for ownership, rollback, and evidence impact.",
        audit_log: [
          {
            event: "approved",
            at: "2026-05-27T09:30:00Z",
            actor_name: "Kunal Kachru",
            actor_email: "kunalkachru23@gmail.com",
            note: "Reviewed for ownership, rollback, and evidence impact.",
          },
        ],
      },
      patch_proposal: {
        status: "generated",
        summary: "A reviewable patch proposal is ready for inspection.",
        unified_diff:
          "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();",
        explanation: "Routes privileged admin traffic back through the central SSO gate.",
        touched_files: ["src/auth.ts", "src/admin-routes.ts"],
        risk_notes: [
          "Verify legacy support tooling still receives the expected auth context.",
          "Confirm audit events still emit for admin access.",
        ],
        export_metadata: {
          format: "unified_diff",
          target_branch: "main",
          pr_title: "Route privileged admin traffic through SSO",
        },
      },
      validation_run: {
        status: "success",
        summary: "Repository validation checks passed against the staged target repository.",
        execution_mode: "target_repo",
        target_repo_path: "/tmp/non-repo",
        command_results: [
          {
            command: "git diff --cached --check",
            status: "passed",
            exit_code: 0,
            stdout_excerpt: "",
            stderr_excerpt: "",
            summary: "Command completed successfully.",
          },
          {
            command: "npm test",
            status: "passed",
            exit_code: 0,
            stdout_excerpt: "repo validation ok",
            stderr_excerpt: "",
            summary: "repo validation ok",
          },
        ],
        checks: [
          {
            name: "git diff --cached --check",
            status: "passed",
            detail: "Command completed successfully.",
          },
          {
            name: "npm test",
            status: "passed",
            detail: "repo validation ok",
          },
        ],
        history: [
          {
            ran_at: "2026-05-28T08:00:00Z",
            execution_mode: "proposal_review",
            status: "success",
            target_repo_path: null,
            command_results: [],
          },
          {
            ran_at: "2026-05-28T08:30:00Z",
            execution_mode: "target_repo",
            status: "success",
            target_repo_path: "/tmp/non-repo",
            command_results: [
              {
                command: "git diff --cached --check",
                status: "passed",
                exit_code: 0,
                stdout_excerpt: "",
                stderr_excerpt: "",
                summary: "Command completed successfully.",
              },
            ],
          },
        ],
      },
      pr_export: {
        status: "prepared",
        branch_name: "codex/finding-auth-sso",
        pr_title: "Route privileged admin traffic through SSO",
        pr_body: "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage\n\nValidation:\n- Original rule re-check passed\n- Patch minimality passed",
        unified_diff:
          "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();",
      },
      local_git_apply: {
        status: "blocked",
        summary: "Target path is not a git repository yet.",
        target_repo_path: "/tmp/non-repo",
        repo_detected: false,
        staged_files: [],
      },
      remote_git_push: {
        status: "blocked",
        summary: "Target repository has no remote named origin configured.",
        remote_name: "origin",
        branch_name: "codex/finding-auth-sso",
        pr_title: "Route privileged admin traffic through SSO",
        pr_body: "Summary:\n- Route privileged admin traffic through the central SSO gate",
        operator_guidance: [
          "Configure a git remote before attempting to push this reviewed branch.",
        ],
      },
      github_pull_request: {
        status: "blocked",
        summary: "The configured remote is not a GitHub remote, so GitHub PR creation cannot proceed.",
        repository_full_name: "",
        branch_name: "codex/finding-auth-sso",
        pr_title: "Route privileged admin traffic through SSO",
        pr_body: "Summary:\n- Route privileged admin traffic through the central SSO gate",
        operator_guidance: [
          "Use a GitHub-backed remote if you want the platform to open a GitHub pull request automatically.",
        ],
      },
      latest_workflow_job: {
        job_id: "job_local_apply_1",
        operation: "local_git_apply",
        status: "running",
        created_at: "2026-05-28T09:00:00Z",
        started_at: "2026-05-28T09:00:01Z",
        completed_at: null,
        result_summary: "Applying the reviewed diff to the target repository.",
      },
    },
    {
      finding_id: "finding_logging",
      title: "Audit trail gaps for admin overrides",
      score: 43,
      severity: 7,
      business_impact: 7,
      estimated_effort: 3,
      control_count: 2,
      rank_reason: "Improves auditability with manageable effort.",
      control_context: {
        framework: "SOC 2",
        control_ids: ["soc2.cc7", "soc2.cc8"],
        summary: "Touches two SOC 2 controls focused on monitoring and evidence quality.",
      },
      remediation_summary: {
        status: "review_required",
        summary: "Tighten audit logging coverage for privileged override paths before implementation work is approved.",
        expected_outcome: "Improve audit evidence confidence for enterprise review.",
        review_notes: "Validate data retention and evidence capture assumptions before patch generation.",
        plan_detail: {
          objective: "Close privileged override audit gaps that weaken enterprise review confidence.",
          affected_control_context: "Impacts SOC 2 monitoring and evidence-retention controls.",
          scope_boundaries: "Keep the plan bounded to override-path logs and evidence annotations only.",
          expected_outcome: "Improve audit evidence confidence for enterprise review.",
          approval_notes: "Review data retention assumptions and evidence ownership before approval.",
          implementation_cautions: "Avoid broad logging replatforming or SIEM migration in this batch.",
        },
      },
      approval: {
        status: "awaiting_approval",
        summary: "The remediation plan is ready for explicit reviewer approval.",
        required_checks: [
          "Retention assumptions reviewed",
          "Evidence owner confirmed",
        ],
        ready_for_patch_generation: false,
        approved_by: null,
        approved_at: null,
        note: "",
        audit_log: [],
      },
    },
  ],
};

test("buildDashboardViewModel maps backend payloads into interactive first-page sections", () => {
  const viewModel = buildDashboardViewModel(
    repositoriesFixture,
    "repo_demo",
    summaryFixture,
    readinessFixture,
    rankingFixture,
  );

  assert.equal(viewModel.hero.title, "Overall Enterprise Trust Readiness");
  assert.equal(viewModel.hero.score, 71);
  assert.equal(viewModel.repository.selectedId, "repo_demo");
  assert.equal(viewModel.repository.options[1].label, "ops-console");
  assert.deepEqual(viewModel.scorecard[0], {
    label: "Security Posture",
    value: 64,
    tone: "watch",
    caption: "Improvement window",
  });
  assert.match(viewModel.readinessDetail.summary, /SOC 2/);
  assert.equal(viewModel.frameworks[1].framework, "ISO 27001");
  assert.equal(viewModel.topFindings[0].title, "Privileged admin routes bypass SSO");
  assert.equal(viewModel.queue.heading, "Prioritized Queue");
  assert.equal(viewModel.queue.modeLabel, "Risk-first");
  assert.equal(viewModel.priorityModes[2].value, "bandwidth_first");
  assert.equal(viewModel.queue.items[1].findingId, "finding_logging");
  assert.match(viewModel.queue.items[0].reason, /multiple controls/);
  assert.equal(viewModel.nextActions[0].projectedScoreLift, 5);
  assert.equal(viewModel.selectedFinding.findingId, "finding_auth");
  assert.equal(viewModel.selectedFinding.controlCoverage.framework, "SOC 2");
  assert.match(viewModel.selectedFinding.remediationReview.reviewNotes, /approval/i);
  assert.match(viewModel.selectedFinding.remediationReview.planDetail.objective, /SSO policy boundary/);
  assert.match(viewModel.selectedFinding.remediationReview.planDetail.scopeBoundaries, /admin routes/);
  assert.match(
    viewModel.selectedFinding.remediationReview.planDetail.implementationCautions,
    /rollout automation/i,
  );
  assert.equal(viewModel.selectedFinding.approval.status, "approved");
  assert.equal(viewModel.selectedFinding.approval.requiredChecks.length, 2);
  assert.equal(viewModel.selectedFinding.approval.readyForPatchGeneration, true);
  assert.equal(viewModel.selectedFinding.approval.approvedBy?.email, "kunalkachru23@gmail.com");
  assert.match(viewModel.selectedFinding.approval.note, /ownership/i);
  assert.equal(viewModel.selectedFinding.approval.auditLog[0]?.event, "approved");
  assert.equal(viewModel.selectedFinding.patchProposal.status, "generated");
  assert.match(viewModel.selectedFinding.patchProposal.unifiedDiff, /enforceSsoPolicy/);
  assert.equal(viewModel.selectedFinding.patchProposal.touchedFiles[0], "src/auth.ts");
  assert.equal(viewModel.selectedFinding.validationRun?.status, "success");
  assert.equal(viewModel.selectedFinding.validationRun?.checks[0].status, "passed");
  assert.equal(viewModel.selectedFinding.validationRun?.executionMode, "target_repo");
  assert.equal(viewModel.selectedFinding.validationRun?.targetRepoPath, "/tmp/non-repo");
  assert.equal(viewModel.selectedFinding.validationRun?.commandResults[1]?.command, "npm test");
  assert.equal(viewModel.selectedFinding.validationRun?.history.length, 2);
  assert.equal(viewModel.selectedFinding.prExport?.status, "prepared");
  assert.match(viewModel.selectedFinding.prExport?.branchName ?? "", /codex\/finding-auth-sso/);
  assert.equal(viewModel.selectedFinding.localGitApply?.status, "blocked");
  assert.equal(viewModel.selectedFinding.localGitApply?.targetRepoPath, "/tmp/non-repo");
  assert.equal(viewModel.selectedFinding.remoteGitPush?.status, "blocked");
  assert.equal(viewModel.selectedFinding.remoteGitPush?.remoteName, "origin");
  assert.equal(viewModel.selectedFinding.githubPullRequest?.status, "blocked");
  assert.equal(viewModel.selectedFinding.latestWorkflowJob?.status, "running");
  assert.match(viewModel.selectedFinding.latestWorkflowJob?.resultSummary ?? "", /applying the reviewed diff/i);
});
