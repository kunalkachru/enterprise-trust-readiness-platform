import test from "node:test";
import assert from "node:assert/strict";

import { renderDashboardDocument } from "./dashboard-page.ts";
import { buildDashboardViewModel } from "../lib/dashboard-view-model.ts";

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

const viewModel = buildDashboardViewModel(
  repositoriesFixture,
  "repo_demo",
  {
    repository: repositoriesFixture[0],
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
        control_context: {
          framework: "SOC 2",
          control_ids: ["soc2.cc6", "soc2.cc7", "soc2.cc8"],
          summary: "Touches three SOC 2 engineering controls tied to identity and auditability.",
        },
        remediation_summary: {
          status: "review_required",
          summary: "Review the auth remediation plan before approving patch generation.",
          expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
          review_notes: "Confirm rollback expectations, owner coverage, and evidence updates before approval.",
          plan_detail: {
            objective: "Move privileged admin entry points back behind the primary SSO boundary.",
            affected_control_context: "Impacts SOC 2 access control and audit-evidence review for privileged actions.",
            scope_boundaries: "Keep the approval slice limited to admin routes, auth policy hooks, and evidence logging.",
            expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
            approval_notes: "Confirm rollback owners, evidence updates, and reviewer sign-off assumptions.",
            implementation_cautions: "Do not expand into directory migration, rollout automation, or PR generation.",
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
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage\n\nValidation:\n- Original rule re-check passed\n- Patch minimality passed",
          unified_diff:
            "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();",
        },
        local_git_apply: {
          status: "blocked",
          summary: "Target path is not a git repository yet.",
          target_repo_path: "/tmp/non-repo",
          repo_detected: false,
          operator_guidance: [
            "Choose a real git repository path before applying this reviewed export package.",
          ],
          staged_files: [],
        },
        remote_git_push: {
          status: "blocked",
          summary: "Target repository has no remote named origin configured.",
          remote_name: "origin",
          operator_guidance: [
            "Configure a git remote before attempting to push this reviewed branch.",
          ],
          branch_name: "codex/finding-auth-sso",
          pr_title: "Route privileged admin traffic through SSO",
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage",
        },
        github_pull_request: {
          status: "blocked",
          summary: "The configured remote is not a GitHub remote, so GitHub PR creation cannot proceed.",
          repository_full_name: "",
          branch_name: "codex/finding-auth-sso",
          pr_title: "Route privileged admin traffic through SSO",
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage",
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
    ],
    recommended_next_actions: [
      {
        finding_id: "finding_auth",
        action: "Review remediation plan",
        projected_score_lift: 5,
      },
    ],
  },
  {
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
    ],
  },
  {
    repository_id: "repo_demo",
    mode: "deal_first",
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
          summary: "Review the auth remediation plan before approving patch generation.",
          expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
          review_notes: "Confirm rollback expectations, owner coverage, and evidence updates before approval.",
          plan_detail: {
            objective: "Move privileged admin entry points back behind the primary SSO boundary.",
            affected_control_context: "Impacts SOC 2 access control and audit-evidence review for privileged actions.",
            scope_boundaries: "Keep the approval slice limited to admin routes, auth policy hooks, and evidence logging.",
            expected_outcome: "Reduce identity-related trust exposure before enterprise review.",
            approval_notes: "Confirm rollback owners, evidence updates, and reviewer sign-off assumptions.",
            implementation_cautions: "Do not expand into directory migration, rollout automation, or PR generation.",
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
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage\n\nValidation:\n- Original rule re-check passed\n- Patch minimality passed",
          unified_diff:
            "diff --git a/src/auth.ts b/src/auth.ts\n--- a/src/auth.ts\n+++ b/src/auth.ts\n@@\n- bypassAdminAuth();\n+ enforceSsoPolicy();",
        },
        local_git_apply: {
          status: "blocked",
          summary: "Target path is not a git repository yet.",
          target_repo_path: "/tmp/non-repo",
          repo_detected: false,
          operator_guidance: [
            "Choose a real git repository path before applying this reviewed export package.",
          ],
          staged_files: [],
        },
        remote_git_push: {
          status: "blocked",
          summary: "Target repository has no remote named origin configured.",
          remote_name: "origin",
          operator_guidance: [
            "Configure a git remote before attempting to push this reviewed branch.",
          ],
          branch_name: "codex/finding-auth-sso",
          pr_title: "Route privileged admin traffic through SSO",
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage",
        },
        github_pull_request: {
          status: "blocked",
          summary: "The configured remote is not a GitHub remote, so GitHub PR creation cannot proceed.",
          repository_full_name: "",
          branch_name: "codex/finding-auth-sso",
          pr_title: "Route privileged admin traffic through SSO",
          pr_body:
            "Summary:\n- Route privileged admin traffic through the central SSO gate\n- Preserve audit event coverage",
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
    ],
  },
);

test("renderDashboardDocument includes repository and priority controls plus framework detail", () => {
  const html = renderDashboardDocument(viewModel, {
    baseUrl: "http://127.0.0.1:8000",
    repositoryId: "repo_demo",
    mode: "deal_first",
    targetRepoPath: "/tmp/non-repo",
  });

  assert.match(html, /<select[^>]+id="repository-select"/);
  assert.match(html, /ops-console/);
  assert.match(html, /name="priority-mode"/);
  assert.match(html, /Framework readiness/);
  assert.match(html, /Engineering controls/);
  assert.match(html, /data-selected-mode="deal_first"/);
  assert.match(html, /finding-selector/);
  assert.match(html, /Selected finding/);
  assert.match(html, /Remediation plan detail/);
  assert.match(html, /Approval checkpoint/);
  assert.match(html, /approved/);
  assert.match(html, /Approved by/);
  assert.match(html, /Kunal Kachru/);
  assert.match(html, /Approval audit trail/);
  assert.match(html, /Target repository path/);
  assert.match(html, /\/tmp\/non-repo/);
  assert.match(html, /not a git repository yet/i);
  assert.match(html, /Choose a real git repository path/i);
  assert.match(html, /Remote git push/i);
  assert.match(html, /no remote named origin/i);
  assert.match(html, /Configure a git remote/i);
  assert.match(html, /GitHub pull request/i);
  assert.match(html, /not a GitHub remote/i);
  assert.match(html, /Use a GitHub-backed remote/i);
  assert.match(html, /Approval recorded/);
  assert.doesNotMatch(html, /Approve remediation plan/);
  assert.match(html, /Patch proposal review/);
  assert.match(html, /Unified diff/);
  assert.match(html, /Route privileged admin traffic through SSO/);
  assert.match(html, /enforceSsoPolicy/);
  assert.match(html, /Validation review/);
  assert.match(html, /Repository validation checks passed/);
  assert.match(html, /Execution mode/);
  assert.match(html, /target_repo/);
  assert.match(html, /git diff --cached --check/);
  assert.match(html, /Validation history/);
  assert.match(html, /Original rule re-check/);
  assert.match(html, /passed/);
  assert.match(html, /PR export review/);
  assert.match(html, /codex\/finding-auth-sso/);
  assert.match(html, /Prepare PR export|Route privileged admin traffic through SSO/);
  assert.match(html, /Create, apply, and stage locally/);
  assert.match(html, /Workflow job status/);
  assert.match(html, /Applying the reviewed diff/i);
  assert.match(html, /Remediation objective/);
  assert.match(html, /Scope boundaries/);
  assert.match(html, /Implementation cautions/);
  assert.match(html, /aria-pressed="true"/);
});
