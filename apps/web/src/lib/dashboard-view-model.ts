import {
  priorityModeLabels,
  priorityModes,
  type PriorityMode,
  type ReadinessFrameworkViewPayload,
  type RepositoryDescriptor,
  type RepositoryRankingPayload,
  type RepositoryReadinessPayload,
  type RepositorySummaryPayload,
} from "./contracts.ts";

export interface ScorecardItemViewModel {
  label: string;
  value: number;
  tone: "critical" | "watch" | "healthy";
  caption: string;
}

export interface TopFindingViewModel {
  id: string;
  title: string;
  severity: number;
  businessImpact: number;
  estimatedEffort: number;
  controlCountLabel: string;
  summary: string;
}

export interface QueueItemViewModel {
  findingId: string;
  title: string;
  score: number;
  severity: number;
  businessImpact: number;
  estimatedEffort: number;
  controlCount: number;
  reason: string;
  isTopPriority: boolean;
  controlCoverage: {
    framework: string;
    controlIds: string[];
    summary: string;
  };
  remediationReview: {
    status: string;
    summary: string;
    expectedOutcome: string;
    reviewNotes: string;
    planDetail: {
      objective: string;
      affectedControlContext: string;
      scopeBoundaries: string;
      expectedOutcome: string;
      approvalNotes: string;
      implementationCautions: string;
    };
  };
  approval: {
    status: string;
    summary: string;
    requiredChecks: string[];
    readyForPatchGeneration: boolean;
    approvedBy: {
      name: string;
      email: string;
    } | null;
    approvedAt: string | null;
    note: string;
    auditLog: {
      event: string;
      at: string;
      actorName: string;
      actorEmail: string;
      note: string;
    }[];
  };
  patchProposal: {
    status: string;
    summary: string;
    unifiedDiff: string;
    explanation: string;
    touchedFiles: string[];
    riskNotes: string[];
    exportMetadata: {
      format: string;
      targetBranch: string;
      prTitle: string;
    };
  } | null;
  validationRun: {
    status: string;
    summary: string;
    executionMode: string;
    targetRepoPath: string | null;
    commandResults: {
      command: string;
      status: string;
      exitCode: number;
      stdoutExcerpt: string;
      stderrExcerpt: string;
      summary: string;
    }[];
    checks: {
      name: string;
      status: string;
      detail: string;
    }[];
    history: {
      ranAt: string;
      executionMode: string;
      status: string;
      targetRepoPath: string | null;
      commandResults: {
        command: string;
        status: string;
        exitCode: number;
        stdoutExcerpt: string;
        stderrExcerpt: string;
        summary: string;
      }[];
    }[];
  } | null;
  prExport: {
    status: string;
    branchName: string;
    prTitle: string;
    prBody: string;
    unifiedDiff: string;
  } | null;
  localGitApply: {
    status: string;
    summary: string;
    targetRepoPath: string;
    repoDetected: boolean;
    branchName: string | null;
    branchStatus: string | null;
    operatorGuidance: string[];
    stagedFiles: string[];
  } | null;
  remoteGitPush: {
    status: string;
    summary: string;
    remoteName: string;
    remoteUrl: string | null;
    branchName: string;
    commitSha: string | null;
    prTitle: string;
    prBody: string;
    operatorGuidance: string[];
  } | null;
  githubPullRequest: {
    status: string;
    summary: string;
    repositoryFullName: string;
    branchName: string;
    baseBranch: string | null;
    prTitle: string;
    prBody: string;
    prNumber: number | null;
    prUrl: string | null;
    operatorGuidance: string[];
  } | null;
  latestWorkflowJob: {
    jobId: string;
    operation: string;
    status: string;
    createdAt: string;
    startedAt: string | null;
    completedAt: string | null;
    resultSummary: string;
  } | null;
}

export interface QueueViewModel {
  heading: string;
  modeLabel: string;
  summary: string;
  items: QueueItemViewModel[];
}

export interface NextActionViewModel {
  findingId: string;
  action: string;
  findingLabel: string;
  projectedScoreLift: number;
}

export interface RepositoryOptionViewModel {
  id: string;
  label: string;
  source: string;
  defaultBranch: string;
  isSelected: boolean;
}

export interface PriorityModeOptionViewModel {
  value: PriorityMode;
  label: string;
  isSelected: boolean;
}

export interface FrameworkReadinessViewModel {
  framework: string;
  readinessScore: number;
  focusArea: string;
  tone: ScorecardItemViewModel["tone"];
  caption: string;
}

export interface DashboardViewModel {
  hero: {
    title: string;
    score: number;
    summary: string;
  };
  readinessDetail: {
    heading: string;
    summary: string;
  };
  repository: {
    selectedId: string;
    name: string;
    source: string;
    defaultBranch: string;
    options: RepositoryOptionViewModel[];
  };
  priorityModes: PriorityModeOptionViewModel[];
  scorecard: ScorecardItemViewModel[];
  frameworks: FrameworkReadinessViewModel[];
  topFindings: TopFindingViewModel[];
  queue: QueueViewModel;
  selectedFinding: {
    findingId: string;
    title: string;
    severity: number;
    businessImpact: number;
    estimatedEffort: number;
    rankingRationale: string;
    controlCoverage: {
      framework: string;
      controlIds: string[];
      summary: string;
    };
    remediationReview: {
      status: string;
      summary: string;
      expectedOutcome: string;
      reviewNotes: string;
      planDetail: {
        objective: string;
        affectedControlContext: string;
        scopeBoundaries: string;
        expectedOutcome: string;
        approvalNotes: string;
        implementationCautions: string;
      };
    };
    approval: {
      status: string;
      summary: string;
      requiredChecks: string[];
      readyForPatchGeneration: boolean;
      approvedBy: {
        name: string;
        email: string;
      } | null;
      approvedAt: string | null;
      note: string;
      auditLog: {
        event: string;
        at: string;
        actorName: string;
        actorEmail: string;
        note: string;
      }[];
    };
    patchProposal: {
      status: string;
      summary: string;
      unifiedDiff: string;
      explanation: string;
      touchedFiles: string[];
      riskNotes: string[];
      exportMetadata: {
        format: string;
        targetBranch: string;
        prTitle: string;
      };
    } | null;
    validationRun: {
      status: string;
      summary: string;
      executionMode: string;
      targetRepoPath: string | null;
      commandResults: {
        command: string;
        status: string;
        exitCode: number;
        stdoutExcerpt: string;
        stderrExcerpt: string;
        summary: string;
      }[];
      checks: {
        name: string;
        status: string;
        detail: string;
      }[];
      history: {
        ranAt: string;
        executionMode: string;
        status: string;
        targetRepoPath: string | null;
        commandResults: {
          command: string;
          status: string;
          exitCode: number;
          stdoutExcerpt: string;
          stderrExcerpt: string;
          summary: string;
        }[];
      }[];
    } | null;
    prExport: {
      status: string;
      branchName: string;
      prTitle: string;
      prBody: string;
      unifiedDiff: string;
    } | null;
    localGitApply: {
      status: string;
      summary: string;
      targetRepoPath: string;
      repoDetected: boolean;
      branchName: string | null;
      branchStatus: string | null;
      operatorGuidance: string[];
      stagedFiles: string[];
    } | null;
    remoteGitPush: {
      status: string;
      summary: string;
      remoteName: string;
      remoteUrl: string | null;
      branchName: string;
      commitSha: string | null;
      prTitle: string;
      prBody: string;
      operatorGuidance: string[];
    } | null;
    githubPullRequest: {
      status: string;
      summary: string;
      repositoryFullName: string;
      branchName: string;
      baseBranch: string | null;
      prTitle: string;
      prBody: string;
      prNumber: number | null;
      prUrl: string | null;
      operatorGuidance: string[];
    } | null;
    latestWorkflowJob: {
      jobId: string;
      operation: string;
      status: string;
      createdAt: string;
      startedAt: string | null;
      completedAt: string | null;
      resultSummary: string;
    } | null;
  };
  nextActions: NextActionViewModel[];
}

export function buildDashboardViewModel(
  repositories: RepositoryDescriptor[],
  selectedRepositoryId: string,
  summary: RepositorySummaryPayload,
  readiness: RepositoryReadinessPayload,
  ranking: RepositoryRankingPayload,
): DashboardViewModel {
  const queueItems: QueueItemViewModel[] = ranking.items.map((item, index) => {
    const previewMatch = summary.prioritized_queue_preview.find((preview) => preview.finding_id === item.finding_id);
    const blockerMatch = summary.top_blockers.find((finding) => finding.id === item.finding_id);
    const title = item.title ?? previewMatch?.title ?? blockerMatch?.title ?? item.finding_id;
    const framework =
      item.control_context?.framework ?? readiness.framework_views[0]?.framework ?? "SOC 2";
    const controlIds = item.control_context?.control_ids ?? [];
    const controlSummary =
      item.control_context?.summary ??
      `${item.control_count} ${framework} controls influence this finding's coverage posture.`;
    const remediationStatus = item.remediation_summary?.status ?? "review_required";
    const remediationSummary =
      item.remediation_summary?.summary ??
      `${title} should be reviewed as a bounded remediation plan before implementation moves forward.`;
    const expectedOutcome =
      item.remediation_summary?.expected_outcome ??
      "Reduce trust pressure for the selected finding while keeping approval scope narrow.";
    const reviewNotes =
      item.remediation_summary?.review_notes ??
      "Use this panel for approval review only; patch generation and execution stay out of scope.";
    const planDetail = item.remediation_summary?.plan_detail;
    const planObjective =
      planDetail?.objective ??
      `Approve a bounded remediation objective for ${title} before implementation planning moves forward.`;
    const affectedControlContext =
      planDetail?.affected_control_context ??
      `${framework} control coverage for this finding is the review anchor for approval.`;
    const scopeBoundaries =
      planDetail?.scope_boundaries ??
      "Keep this slice limited to the selected finding, its mapped controls, and plan-review decisions only.";
    const planExpectedOutcome =
      planDetail?.expected_outcome ?? expectedOutcome;
    const approvalNotes =
      planDetail?.approval_notes ?? reviewNotes;
    const implementationCautions =
      planDetail?.implementation_cautions ??
      "Do not widen into patch generation, validation runs, or execution orchestration from this review view.";
    const approval = item.approval;
    const approvalStatus = approval?.status ?? "awaiting_approval";
    const approvalSummary =
      approval?.summary ?? "The remediation plan is ready for explicit reviewer approval before patch work begins.";
    const requiredChecks = approval?.required_checks ?? [
      "Control owner alignment confirmed",
      "Rollback path documented",
      "Evidence update expectations captured",
    ];
    const readyForPatchGeneration = approval?.ready_for_patch_generation ?? false;
    const approvedBy = approval?.approved_by
      ? {
          name: approval.approved_by.name,
          email: approval.approved_by.email,
        }
      : null;
    const approvedAt = approval?.approved_at ?? null;
    const approvalNote = approval?.note ?? "";
    const auditLog = (approval?.audit_log ?? []).map((event) => ({
      event: event.event,
      at: event.at,
      actorName: event.actor_name,
      actorEmail: event.actor_email,
      note: event.note,
    }));
    const patchProposal = item.patch_proposal;
    const patchProposalViewModel = patchProposal
      ? {
          status: patchProposal.status,
          summary: patchProposal.summary,
          unifiedDiff: patchProposal.unified_diff,
          explanation: patchProposal.explanation,
          touchedFiles: patchProposal.touched_files,
          riskNotes: patchProposal.risk_notes,
          exportMetadata: {
            format: patchProposal.export_metadata.format,
            targetBranch: patchProposal.export_metadata.target_branch,
            prTitle: patchProposal.export_metadata.pr_title,
          },
        }
      : null;
    const validationRun = item.validation_run;
    const validationRunViewModel = validationRun
      ? {
          status: validationRun.status,
          summary: validationRun.summary,
          executionMode: validationRun.execution_mode,
          targetRepoPath: validationRun.target_repo_path ?? null,
          commandResults: validationRun.command_results.map((result) => ({
            command: result.command,
            status: result.status,
            exitCode: result.exit_code,
            stdoutExcerpt: result.stdout_excerpt,
            stderrExcerpt: result.stderr_excerpt,
            summary: result.summary,
          })),
          checks: validationRun.checks,
          history: validationRun.history.map((entry) => ({
            ranAt: entry.ran_at,
            executionMode: entry.execution_mode,
            status: entry.status,
            targetRepoPath: entry.target_repo_path ?? null,
            commandResults: entry.command_results.map((result) => ({
              command: result.command,
              status: result.status,
              exitCode: result.exit_code,
              stdoutExcerpt: result.stdout_excerpt,
              stderrExcerpt: result.stderr_excerpt,
              summary: result.summary,
            })),
          })),
        }
      : null;
    const prExport = item.pr_export;
    const prExportViewModel = prExport
      ? {
          status: prExport.status,
          branchName: prExport.branch_name,
          prTitle: prExport.pr_title,
          prBody: prExport.pr_body,
          unifiedDiff: prExport.unified_diff,
        }
      : null;
    const localGitApply = item.local_git_apply;
    const localGitApplyViewModel = localGitApply
      ? {
          status: localGitApply.status,
          summary: localGitApply.summary,
          targetRepoPath: localGitApply.target_repo_path,
          repoDetected: localGitApply.repo_detected,
          branchName: localGitApply.branch_name ?? null,
          branchStatus: localGitApply.branch_status ?? null,
          operatorGuidance: localGitApply.operator_guidance ?? [],
          stagedFiles: localGitApply.staged_files,
        }
      : null;
    const remoteGitPush = item.remote_git_push;
    const remoteGitPushViewModel = remoteGitPush
      ? {
          status: remoteGitPush.status,
          summary: remoteGitPush.summary,
          remoteName: remoteGitPush.remote_name,
          remoteUrl: remoteGitPush.remote_url ?? null,
          branchName: remoteGitPush.branch_name,
          commitSha: remoteGitPush.commit_sha ?? null,
          prTitle: remoteGitPush.pr_title,
          prBody: remoteGitPush.pr_body,
          operatorGuidance: remoteGitPush.operator_guidance ?? [],
        }
      : null;
    const githubPullRequest = item.github_pull_request;
    const githubPullRequestViewModel = githubPullRequest
      ? {
          status: githubPullRequest.status,
          summary: githubPullRequest.summary,
          repositoryFullName: githubPullRequest.repository_full_name,
          branchName: githubPullRequest.branch_name,
          baseBranch: githubPullRequest.base_branch ?? null,
          prTitle: githubPullRequest.pr_title,
          prBody: githubPullRequest.pr_body,
          prNumber: githubPullRequest.pr_number ?? null,
          prUrl: githubPullRequest.pr_url ?? null,
          operatorGuidance: githubPullRequest.operator_guidance ?? [],
        }
      : null;
    const latestWorkflowJob = item.latest_workflow_job;
    const latestWorkflowJobViewModel = latestWorkflowJob
      ? {
          jobId: latestWorkflowJob.job_id,
          operation: latestWorkflowJob.operation,
          status: latestWorkflowJob.status,
          createdAt: latestWorkflowJob.created_at,
          startedAt: latestWorkflowJob.started_at ?? null,
          completedAt: latestWorkflowJob.completed_at ?? null,
          resultSummary: latestWorkflowJob.result_summary,
        }
      : null;

    return {
      findingId: item.finding_id,
      title,
      score: item.score,
      severity: item.severity,
      businessImpact: item.business_impact,
      estimatedEffort: item.estimated_effort,
      controlCount: item.control_count,
      reason: item.rank_reason,
      isTopPriority: index === 0,
      controlCoverage: {
        framework,
        controlIds,
        summary: controlSummary,
      },
      remediationReview: {
        status: remediationStatus,
        summary: remediationSummary,
        expectedOutcome,
        reviewNotes,
        planDetail: {
          objective: planObjective,
          affectedControlContext,
          scopeBoundaries,
          expectedOutcome: planExpectedOutcome,
          approvalNotes,
          implementationCautions,
        },
      },
      approval: {
        status: approvalStatus,
        summary: approvalSummary,
        requiredChecks,
        readyForPatchGeneration,
        approvedBy,
        approvedAt,
        note: approvalNote,
        auditLog,
      },
      patchProposal: patchProposalViewModel,
      validationRun: validationRunViewModel,
      prExport: prExportViewModel,
      localGitApply: localGitApplyViewModel,
      remoteGitPush: remoteGitPushViewModel,
      githubPullRequest: githubPullRequestViewModel,
      latestWorkflowJob: latestWorkflowJobViewModel,
    };
  });

  const nextActionLabels = new Map(queueItems.map((item) => [item.findingId, item.title]));
  const selectedItem = queueItems[0] ?? buildFallbackSelectedFinding(summary, readiness);

  return {
    hero: {
      title: "Overall Enterprise Trust Readiness",
      score: summary.readiness.hero_score,
      summary: buildHeroSummary(summary.readiness.hero_score, ranking.mode),
    },
    readinessDetail: {
      heading: "Framework readiness",
      summary: buildReadinessSummary(readiness.framework_views),
    },
    repository: {
      selectedId: selectedRepositoryId,
      name: summary.repository.name,
      source: summary.repository.source,
      defaultBranch: summary.repository.default_branch,
      options: repositories.map((repository) => ({
        id: repository.id,
        label: repository.name,
        source: repository.source,
        defaultBranch: repository.default_branch,
        isSelected: repository.id === selectedRepositoryId,
      })),
    },
    priorityModes: priorityModes.map((mode) => ({
      value: mode,
      label: priorityModeLabels[mode],
      isSelected: mode === ranking.mode,
    })),
    scorecard: [
      toScorecardItem("Security Posture", summary.scorecard.security_posture),
      toScorecardItem("Compliance Control Coverage", summary.scorecard.control_coverage),
      toScorecardItem("Remediation Backlog Health", summary.scorecard.backlog_health),
      toScorecardItem("Evidence Readiness", summary.scorecard.evidence_readiness),
    ],
    frameworks: readiness.framework_views.map((frameworkView) => toFrameworkView(frameworkView)),
    topFindings: summary.top_blockers.map((finding) => {
      const queueMatch = queueItems.find((item) => item.findingId === finding.id);

      return {
        id: finding.id,
        title: finding.title,
        severity: finding.severity,
        businessImpact: finding.business_impact,
        estimatedEffort: finding.estimated_effort,
        controlCountLabel: queueMatch ? String(queueMatch.controlCount) : "n/a",
        summary: queueMatch?.reason ?? "Requires remediation planning and validation.",
      };
    }),
    queue: {
      heading: "Prioritized Queue",
      modeLabel: priorityModeLabels[ranking.mode] ?? humanizeMode(ranking.mode),
      summary: "The first page now consumes the backend ranking payload directly, including explainability.",
      items: queueItems,
    },
    selectedFinding: {
      findingId: selectedItem.findingId,
      title: selectedItem.title,
      severity: selectedItem.severity,
      businessImpact: selectedItem.businessImpact,
      estimatedEffort: selectedItem.estimatedEffort,
      rankingRationale: selectedItem.reason,
      controlCoverage: selectedItem.controlCoverage,
      remediationReview: selectedItem.remediationReview,
      approval: selectedItem.approval,
      patchProposal: selectedItem.patchProposal,
      validationRun: selectedItem.validationRun,
      prExport: selectedItem.prExport,
      localGitApply: selectedItem.localGitApply,
      remoteGitPush: selectedItem.remoteGitPush,
      githubPullRequest: selectedItem.githubPullRequest,
      latestWorkflowJob: selectedItem.latestWorkflowJob,
    },
    nextActions: summary.recommended_next_actions.map((action) => ({
      findingId: action.finding_id,
      action: action.action,
      findingLabel: nextActionLabels.get(action.finding_id) ?? action.finding_id,
      projectedScoreLift: action.projected_score_lift,
    })),
  };
}

function toScorecardItem(label: string, value: number): ScorecardItemViewModel {
  return {
    label,
    value,
    tone: scoreTone(value),
    caption: scoreCaption(value),
  };
}

function buildHeroSummary(score: number, mode: string): string {
  if (score >= 80) {
    return `Strong baseline readiness with room to accelerate using the ${humanizeMode(mode)} queue.`;
  }
  if (score >= 60) {
    return `The platform is viable but exposed. The ${humanizeMode(mode)} queue should drive the next set of fixes.`;
  }
  return "Trust readiness is under pressure. Immediate queue work is needed before enterprise review cycles.";
}

function buildReadinessSummary(frameworks: ReadinessFrameworkViewPayload[]): string {
  if (frameworks.length === 0) {
    return "Framework-specific readiness detail will appear here as the backend expands beyond the headline score.";
  }

  const primaryFramework = frameworks[0];
  return `${primaryFramework.framework} is the current review lens. Focus attention on ${primaryFramework.focus_area.toLowerCase()} before widening scope.`;
}

function toFrameworkView(frameworkView: ReadinessFrameworkViewPayload): FrameworkReadinessViewModel {
  return {
    framework: frameworkView.framework,
    readinessScore: frameworkView.readiness_score,
    focusArea: frameworkView.focus_area,
    tone: scoreTone(frameworkView.readiness_score),
    caption: scoreCaption(frameworkView.readiness_score),
  };
}

function scoreTone(value: number): ScorecardItemViewModel["tone"] {
  if (value < 60) {
    return "critical";
  }
  if (value < 75) {
    return "watch";
  }
  return "healthy";
}

function scoreCaption(value: number): string {
  if (value < 60) {
    return "Needs urgent attention";
  }
  if (value < 75) {
    return "Improvement window";
  }
  return "Healthy direction";
}

function humanizeMode(mode: string): string {
  return mode
    .split("_")
    .map((part) => `${part.slice(0, 1).toUpperCase()}${part.slice(1)}`)
    .join("-");
}

function buildFallbackSelectedFinding(
  summary: RepositorySummaryPayload,
  readiness: RepositoryReadinessPayload,
): QueueItemViewModel {
  const blocker = summary.top_blockers[0];
  const framework = readiness.framework_views[0]?.framework ?? "SOC 2";
  const title = blocker?.title ?? "No active finding selected";

  return {
    findingId: blocker?.id ?? "finding_unavailable",
    title,
    score: 0,
    severity: blocker?.severity ?? 0,
    businessImpact: blocker?.business_impact ?? 0,
    estimatedEffort: blocker?.estimated_effort ?? 0,
    controlCount: 0,
    reason: "Ranking rationale will appear once the backend returns a queue item for this finding.",
    isTopPriority: true,
    controlCoverage: {
      framework,
      controlIds: [],
      summary: "Control coverage context will populate from ranking data when available.",
    },
    remediationReview: {
      status: "review_required",
      summary: `${title} remains in review territory until a richer remediation summary is available.`,
      expectedOutcome: "Keep the approval conversation focused on business risk, controls, and scope.",
      reviewNotes: "Patch generation, diffs, and execution flows remain out of scope for this slice.",
      planDetail: {
        objective: `Approve a bounded remediation objective for ${title} before implementation planning moves forward.`,
        affectedControlContext: `${framework} control coverage for this finding is the review anchor for approval.`,
        scopeBoundaries:
          "Keep this slice limited to the selected finding, its mapped controls, and plan-review decisions only.",
        expectedOutcome: "Keep the approval conversation focused on business risk, controls, and scope.",
        approvalNotes: "Confirm reviewer coverage, ownership, and evidence expectations before approval.",
        implementationCautions:
          "Do not widen into patch generation, validation runs, or execution orchestration from this review view.",
      },
    },
    approval: {
      status: "awaiting_approval",
      summary: "The remediation plan is ready for explicit reviewer approval before patch work begins.",
      requiredChecks: [
        "Control owner alignment confirmed",
        "Rollback path documented",
        "Evidence update expectations captured",
      ],
      readyForPatchGeneration: false,
      approvedBy: null,
      approvedAt: null,
      note: "",
      auditLog: [],
    },
    patchProposal: null,
    validationRun: null,
    prExport: null,
    localGitApply: null,
    remoteGitPush: null,
    githubPullRequest: null,
    latestWorkflowJob: null,
  };
}
