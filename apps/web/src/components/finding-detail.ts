import type { DashboardViewModel, TopFindingViewModel } from "../lib/dashboard-view-model.ts";

export function renderFindingHighlights(findings: TopFindingViewModel[], selectedFindingId: string): string {
  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Top findings</p>
          <h2>Highest-friction blockers</h2>
        </div>
        <p class="panel-copy">The first page surfaces the issues with the strongest trust and delivery pressure.</p>
      </div>
      <div class="finding-grid">
        ${findings
          .map(
            (finding) => `
              <article class="finding-card">
                <div class="finding-card__header">
                  <span class="pill pill--severity">Severity ${finding.severity}</span>
                  <span class="pill pill--impact">Impact ${finding.businessImpact}</span>
                </div>
                <button
                  type="button"
                  class="finding-selector"
                  data-finding-select="${escapeHtml(finding.id)}"
                  aria-pressed="${finding.id === selectedFindingId ? "true" : "false"}"
                >
                  <span class="finding-selector__title">${escapeHtml(finding.title)}</span>
                  <span class="finding-selector__summary">${escapeHtml(finding.summary)}</span>
                  <dl class="finding-metrics">
                    <div>
                      <dt>Effort</dt>
                      <dd>${finding.estimatedEffort}</dd>
                    </div>
                    <div>
                      <dt>Controls</dt>
                      <dd>${finding.controlCountLabel}</dd>
                    </div>
                  </dl>
                </button>
              </article>
            `,
          )
          .join("")}
      </div>
    </section>
  `;
}

export function renderFindingReview(viewModel: DashboardViewModel["selectedFinding"]): string {
  const controlCount = viewModel.controlCoverage.controlIds.length;
  const controlLabel = controlCount === 1 ? "control" : "controls";

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Selected finding</p>
          <h2>${escapeHtml(viewModel.title)}</h2>
        </div>
        <p class="panel-copy">Explainability stays on the first page so enterprise review can happen before patch generation.</p>
      </div>
      <div class="review-grid">
        <article class="review-card">
          <p class="eyebrow">Finding detail</p>
          <dl class="review-metrics">
            <div>
              <dt>Severity</dt>
              <dd>${viewModel.severity}</dd>
            </div>
            <div>
              <dt>Business impact</dt>
              <dd>${viewModel.businessImpact}</dd>
            </div>
            <div>
              <dt>Effort</dt>
              <dd>${viewModel.estimatedEffort}</dd>
            </div>
          </dl>
          <p>${escapeHtml(viewModel.rankingRationale)}</p>
        </article>
        <article class="review-card">
          <p class="eyebrow">Control coverage context</p>
          <h3>${escapeHtml(viewModel.controlCoverage.framework)}</h3>
          <p>${escapeHtml(viewModel.controlCoverage.summary)}</p>
          <p class="review-inline-meta">${controlCount} mapped ${controlLabel}: ${escapeHtml(viewModel.controlCoverage.controlIds.join(", ") || "Awaiting control mapping")}</p>
        </article>
      </div>
    </section>
  `;
}

export function renderWorkflowJobStatus(viewModel: DashboardViewModel["selectedFinding"]): string {
  const workflowJob = viewModel.latestWorkflowJob;
  const workflowContent = workflowJob === null
    ? `<p class="review-inline-meta">Long-running workflow actions will report queued, running, and completed status here.</p>`
    : `
        <span class="pill pill--impact">${escapeHtml(workflowJob.status.replaceAll("_", " "))}</span>
        <dl class="review-metrics review-metrics--stacked">
          <div>
            <dt>Operation</dt>
            <dd>${escapeHtml(workflowJob.operation.replaceAll("_", " "))}</dd>
          </div>
          <div>
            <dt>Created at</dt>
            <dd>${escapeHtml(workflowJob.createdAt)}</dd>
          </div>
          <div>
            <dt>Started at</dt>
            <dd>${escapeHtml(workflowJob.startedAt ?? "Pending")}</dd>
          </div>
          <div>
            <dt>Completed at</dt>
            <dd>${escapeHtml(workflowJob.completedAt ?? "Pending")}</dd>
          </div>
        </dl>
        <p>${escapeHtml(workflowJob.resultSummary || "Workflow job is queued for execution.")}</p>
      `;

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Workflow job status</p>
          <h2>Async orchestration checkpoint</h2>
        </div>
        <p class="panel-copy">Long-running actions now move through queued, running, and terminal states with polling-friendly status.</p>
      </div>
      <div class="review-card review-card--plan">
        ${workflowContent}
      </div>
    </section>
  `;
}

export function renderRemediationPlanSummary(viewModel: DashboardViewModel["selectedFinding"]): string {
  const patchGateCopy = viewModel.approval.readyForPatchGeneration
    ? "Patch generation may proceed once review confirms the current approval state."
    : "Patch generation remains locked until approval is complete.";
  const approvalAction = viewModel.approval.readyForPatchGeneration
    ? `<p class="review-inline-meta">Approval has been recorded. Patch generation stays out of scope for this batch.</p>`
    : `
        <div class="review-form">
          <label class="control-field">
            <span>Approver name</span>
            <input
              type="text"
              data-approval-name="${escapeHtml(viewModel.findingId)}"
              placeholder="Reviewer name"
            />
          </label>
          <label class="control-field">
            <span>Approver email</span>
            <input
              type="email"
              data-approval-email="${escapeHtml(viewModel.findingId)}"
              placeholder="reviewer@example.com"
            />
          </label>
          <label class="control-field">
            <span>Approval note</span>
            <textarea
              data-approval-note="${escapeHtml(viewModel.findingId)}"
              rows="3"
              placeholder="Why this remediation plan is approved for the next step."
            ></textarea>
          </label>
        </div>
        <button
          type="button"
          class="approval-button"
          data-approve-finding="${escapeHtml(viewModel.findingId)}"
        >
          Approve remediation plan
        </button>
      `;

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Remediation plan detail</p>
          <h2>Approval-ready review checkpoint</h2>
        </div>
        <p class="panel-copy">This panel remains intentionally pre-execution. It captures what reviewers need before approving deeper remediation work.</p>
      </div>
      <div class="review-card review-card--plan">
        <span class="pill pill--impact">${escapeHtml(viewModel.remediationReview.status.replaceAll("_", " "))}</span>
        <p>${escapeHtml(viewModel.remediationReview.summary)}</p>
        <dl class="review-metrics review-metrics--stacked">
          <div>
            <dt>Remediation objective</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.objective)}</dd>
          </div>
          <div>
            <dt>Affected control context</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.affectedControlContext)}</dd>
          </div>
          <div>
            <dt>Scope boundaries</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.scopeBoundaries)}</dd>
          </div>
          <div>
            <dt>Expected outcome</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.expectedOutcome)}</dd>
          </div>
          <div>
            <dt>Approval notes</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.approvalNotes)}</dd>
          </div>
          <div>
            <dt>Implementation cautions</dt>
            <dd>${escapeHtml(viewModel.remediationReview.planDetail.implementationCautions)}</dd>
          </div>
        </dl>
      </div>
      <div class="review-card review-card--plan review-card--approval">
        <p class="eyebrow">Approval checkpoint</p>
        <span class="pill pill--impact">${escapeHtml(viewModel.approval.status.replaceAll("_", " "))}</span>
        <p>${escapeHtml(viewModel.approval.summary)}</p>
        <ul class="review-list">
          ${viewModel.approval.requiredChecks
            .map((check) => `<li>${escapeHtml(check)}</li>`)
            .join("")}
        </ul>
        ${
          viewModel.approval.approvedBy === null
            ? ""
            : `
                <dl class="review-metrics review-metrics--stacked">
                  <div>
                    <dt>Approved by</dt>
                    <dd>${escapeHtml(viewModel.approval.approvedBy.name)}</dd>
                  </div>
                  <div>
                    <dt>Approver email</dt>
                    <dd>${escapeHtml(viewModel.approval.approvedBy.email || "Not provided")}</dd>
                  </div>
                  <div>
                    <dt>Approved at</dt>
                    <dd>${escapeHtml(viewModel.approval.approvedAt || "Pending")}</dd>
                  </div>
                  <div>
                    <dt>Approval note</dt>
                    <dd>${escapeHtml(viewModel.approval.note || "No approval note recorded")}</dd>
                  </div>
                </dl>
              `
        }
        ${
          viewModel.approval.auditLog.length === 0
            ? ""
            : `
                <div class="review-list-block">
                  <p class="eyebrow">Approval audit trail</p>
                  <ul class="review-list">
                    ${viewModel.approval.auditLog
                      .map(
                        (event) => `
                          <li>${escapeHtml(event.event)} · ${escapeHtml(event.actorName || "Recorded reviewer")} · ${escapeHtml(event.at)}${event.note ? ` · ${escapeHtml(event.note)}` : ""}</li>
                        `,
                      )
                      .join("")}
                  </ul>
                </div>
              `
        }
        ${approvalAction}
        <p class="review-inline-meta">${escapeHtml(patchGateCopy)}</p>
      </div>
    </section>
  `;
}

export function renderPatchProposalReview(viewModel: DashboardViewModel["selectedFinding"]): string {
  const generateAction = viewModel.approval.readyForPatchGeneration && viewModel.patchProposal === null
    ? `
        <button
          type="button"
          class="approval-button"
          data-generate-patch="${escapeHtml(viewModel.findingId)}"
        >
          Generate patch proposal
        </button>
      `
    : "";
  const patchContent = viewModel.patchProposal === null
    ? `<p class="review-inline-meta">A patch proposal will appear here after approval and generation.</p>`
    : `
        <span class="pill pill--impact">${escapeHtml(viewModel.patchProposal.status.replaceAll("_", " "))}</span>
        <p>${escapeHtml(viewModel.patchProposal.summary)}</p>
        <p>${escapeHtml(viewModel.patchProposal.explanation)}</p>
        <dl class="review-metrics review-metrics--stacked">
          <div>
            <dt>Export format</dt>
            <dd>${escapeHtml(viewModel.patchProposal.exportMetadata.format)}</dd>
          </div>
          <div>
            <dt>Target branch</dt>
            <dd>${escapeHtml(viewModel.patchProposal.exportMetadata.targetBranch)}</dd>
          </div>
          <div>
            <dt>PR title</dt>
            <dd>${escapeHtml(viewModel.patchProposal.exportMetadata.prTitle)}</dd>
          </div>
          <div>
            <dt>Touched files</dt>
            <dd>${escapeHtml(viewModel.patchProposal.touchedFiles.join(", "))}</dd>
          </div>
        </dl>
        <div class="review-code-block">
          <p class="eyebrow">Unified diff</p>
          <pre><code>${escapeHtml(viewModel.patchProposal.unifiedDiff)}</code></pre>
        </div>
        <div class="review-list-block">
          <p class="eyebrow">Risk notes</p>
          <ul class="review-list">
            ${viewModel.patchProposal.riskNotes.map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
          </ul>
        </div>
      `;

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Patch proposal review</p>
          <h2>Reviewable diff checkpoint</h2>
        </div>
        <p class="panel-copy">Patch generation stays reviewable here. Export and execution still remain separate follow-on steps.</p>
      </div>
      <div class="review-card review-card--plan">
        ${generateAction}
        ${patchContent}
      </div>
    </section>
  `;
}

export function renderValidationReview(viewModel: DashboardViewModel["selectedFinding"]): string {
  const validationAction = viewModel.patchProposal !== null && viewModel.validationRun === null
    ? `
        <button
          type="button"
          class="approval-button"
          data-run-validation="${escapeHtml(viewModel.findingId)}"
        >
          Run validation
        </button>
      `
    : "";
  const targetRepoValidationAction = viewModel.localGitApply?.status === "staged"
    ? `
        <button
          type="button"
          class="approval-button"
          data-execute-target-validation="${escapeHtml(viewModel.findingId)}"
        >
          Run target repo validation
        </button>
      `
    : "";
  const validationContent = viewModel.validationRun === null
    ? `<p class="review-inline-meta">Validation results will appear here after a reviewable patch proposal exists.</p>`
    : `
        <span class="pill pill--impact">${escapeHtml(viewModel.validationRun.status.replaceAll("_", " "))}</span>
        <p>${escapeHtml(viewModel.validationRun.summary)}</p>
        <dl class="review-metrics review-metrics--stacked">
          <div>
            <dt>Execution mode</dt>
            <dd>${escapeHtml(viewModel.validationRun.executionMode)}</dd>
          </div>
          <div>
            <dt>Target repo path</dt>
            <dd>${escapeHtml(viewModel.validationRun.targetRepoPath ?? "Not applicable")}</dd>
          </div>
        </dl>
        <div class="review-list-block">
          <ul class="review-list">
            ${viewModel.validationRun.checks
              .map(
                (check) =>
                  `<li><strong>${escapeHtml(check.name)}</strong>: ${escapeHtml(check.status)}. ${escapeHtml(check.detail)}</li>`,
              )
              .join("")}
          </ul>
        </div>
        <div class="review-list-block">
          <p class="eyebrow">Command results</p>
          <ul class="review-list">
            ${viewModel.validationRun.commandResults
              .map(
                (result) =>
                  `<li><strong>${escapeHtml(result.command)}</strong>: ${escapeHtml(result.status)}. ${escapeHtml(result.summary)}</li>`,
              )
              .join("")}
          </ul>
        </div>
        <div class="review-list-block">
          <p class="eyebrow">Validation history</p>
          <ul class="review-list">
            ${viewModel.validationRun.history
              .map(
                (entry) =>
                  `<li><strong>${escapeHtml(entry.executionMode)}</strong>: ${escapeHtml(entry.status)} at ${escapeHtml(entry.ranAt)}</li>`,
              )
              .join("")}
          </ul>
        </div>
      `;

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">Validation review</p>
          <h2>Truth-gate checkpoint</h2>
        </div>
        <p class="panel-copy">Validation remains a reviewable platform artifact here before any broader workflow automation expands.</p>
      </div>
      <div class="review-card review-card--plan">
        ${validationAction}
        ${targetRepoValidationAction}
        ${validationContent}
      </div>
    </section>
  `;
}

export function renderPrExportReview(viewModel: DashboardViewModel["selectedFinding"]): string {
  const exportAction = viewModel.validationRun !== null && viewModel.prExport === null
    ? `
        <button
          type="button"
          class="approval-button"
          data-prepare-pr-export="${escapeHtml(viewModel.findingId)}"
        >
          Prepare PR export
        </button>
      `
    : "";
  const exportContent = viewModel.prExport === null
    ? `<p class="review-inline-meta">A PR-ready export package will appear here after validation succeeds.</p>`
    : `
        <span class="pill pill--impact">${escapeHtml(viewModel.prExport.status.replaceAll("_", " "))}</span>
        <p class="review-inline-meta">Branch: ${escapeHtml(viewModel.prExport.branchName)}</p>
        <p class="review-inline-meta">Title: ${escapeHtml(viewModel.prExport.prTitle)}</p>
        <div class="review-code-block">
          <p class="eyebrow">PR body</p>
          <pre><code>${escapeHtml(viewModel.prExport.prBody)}</code></pre>
        </div>
        <div class="review-code-block">
          <p class="eyebrow">Unified diff</p>
          <pre><code>${escapeHtml(viewModel.prExport.unifiedDiff)}</code></pre>
        </div>
      `;

  return `
    <section class="panel panel--wide">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">PR export review</p>
          <h2>PR-ready package checkpoint</h2>
        </div>
        <p class="panel-copy">This slice prepares a PR-ready export package for review only. No branch creation, push, or pull request opening happens here.</p>
      </div>
      <div class="review-card review-card--plan">
        ${exportAction}
        ${exportContent}
      </div>
      <div class="review-card review-card--plan">
        <p class="eyebrow">Local git apply</p>
        <dl class="review-metrics">
          <div>
            <dt>Target repository path</dt>
            <dd>${escapeHtml(viewModel.localGitApply?.targetRepoPath || "Awaiting target repo path")}</dd>
          </div>
          <div>
            <dt>Repository detection</dt>
            <dd>${escapeHtml(viewModel.localGitApply?.repoDetected ? "Git repository detected" : "Not detected yet")}</dd>
          </div>
        </dl>
        ${
          viewModel.prExport !== null
            ? `
                <button
                  type="button"
                  class="approval-button"
                  data-apply-local-git="${escapeHtml(viewModel.findingId)}"
                >
                  Create, apply, and stage locally
                </button>
              `
            : ""
        }
        ${
          viewModel.localGitApply === null
            ? `<p class="review-inline-meta">Provide a target repository path, then apply the PR-ready package into a real local git checkout.</p>`
            : `
                <span class="pill pill--impact">${escapeHtml(viewModel.localGitApply.status.replaceAll("_", " "))}</span>
                <p>${escapeHtml(viewModel.localGitApply.summary)}</p>
                ${
                  viewModel.localGitApply.branchName === null
                    ? ""
                    : `<p class="review-inline-meta">Branch: ${escapeHtml(viewModel.localGitApply.branchName)}</p>`
                }
                ${
                  viewModel.localGitApply.branchStatus === null
                    ? ""
                    : `<p class="review-inline-meta">Branch handling: ${escapeHtml(viewModel.localGitApply.branchStatus)}</p>`
                }
                ${
                  viewModel.localGitApply.stagedFiles.length === 0
                    ? ""
                    : `<p class="review-inline-meta">Staged files: ${escapeHtml(viewModel.localGitApply.stagedFiles.join(", "))}</p>`
                }
                ${
                  viewModel.localGitApply.operatorGuidance.length === 0
                    ? ""
                    : `
                        <div class="review-list-block">
                          <p class="eyebrow">Operator guidance</p>
                          <ul class="review-list">
                            ${viewModel.localGitApply.operatorGuidance.map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
                          </ul>
                        </div>
                      `
                }
              `
        }
      </div>
      <div class="review-card review-card--plan">
        <p class="eyebrow">Remote git push</p>
        ${
          viewModel.localGitApply?.status === "staged"
            ? `
                <button
                  type="button"
                  class="approval-button"
                  data-push-remote-git="${escapeHtml(viewModel.findingId)}"
                >
                  Commit and push reviewed branch
                </button>
              `
            : ""
        }
        ${
          viewModel.remoteGitPush === null
            ? `<p class="review-inline-meta">Remote push status will appear here after the reviewed branch is staged locally.</p>`
            : `
                <span class="pill pill--impact">${escapeHtml(viewModel.remoteGitPush.status.replaceAll("_", " "))}</span>
                <p>${escapeHtml(viewModel.remoteGitPush.summary)}</p>
                <p class="review-inline-meta">Remote: ${escapeHtml(viewModel.remoteGitPush.remoteName)}</p>
                <p class="review-inline-meta">Branch: ${escapeHtml(viewModel.remoteGitPush.branchName)}</p>
                <p class="review-inline-meta">PR title: ${escapeHtml(viewModel.remoteGitPush.prTitle)}</p>
                ${
                  viewModel.remoteGitPush.remoteUrl === null
                    ? ""
                    : `<p class="review-inline-meta">Remote URL: ${escapeHtml(viewModel.remoteGitPush.remoteUrl)}</p>`
                }
                ${
                  viewModel.remoteGitPush.commitSha === null
                    ? ""
                    : `<p class="review-inline-meta">Commit: ${escapeHtml(viewModel.remoteGitPush.commitSha)}</p>`
                }
                <div class="review-code-block">
                  <p class="eyebrow">PR body handoff</p>
                  <pre><code>${escapeHtml(viewModel.remoteGitPush.prBody)}</code></pre>
                </div>
                ${
                  viewModel.remoteGitPush.operatorGuidance.length === 0
                    ? ""
                    : `
                        <div class="review-list-block">
                          <p class="eyebrow">Operator guidance</p>
                          <ul class="review-list">
                            ${viewModel.remoteGitPush.operatorGuidance.map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
                          </ul>
                        </div>
                      `
                }
              `
        }
      </div>
      <div class="review-card review-card--plan">
        <p class="eyebrow">GitHub pull request</p>
        ${
          viewModel.remoteGitPush?.status === "pushed"
            ? `
                <button
                  type="button"
                  class="approval-button"
                  data-create-github-pr="${escapeHtml(viewModel.findingId)}"
                >
                  Create GitHub pull request
                </button>
              `
            : ""
        }
        ${
          viewModel.githubPullRequest === null
            ? `<p class="review-inline-meta">GitHub PR status will appear here after the reviewed branch has been pushed to a GitHub-backed remote.</p>`
            : `
                <span class="pill pill--impact">${escapeHtml(viewModel.githubPullRequest.status.replaceAll("_", " "))}</span>
                <p>${escapeHtml(viewModel.githubPullRequest.summary)}</p>
                <p class="review-inline-meta">Repository: ${escapeHtml(viewModel.githubPullRequest.repositoryFullName || "Unavailable")}</p>
                <p class="review-inline-meta">Branch: ${escapeHtml(viewModel.githubPullRequest.branchName)}</p>
                ${
                  viewModel.githubPullRequest.baseBranch === null
                    ? ""
                    : `<p class="review-inline-meta">Base branch: ${escapeHtml(viewModel.githubPullRequest.baseBranch)}</p>`
                }
                <p class="review-inline-meta">PR title: ${escapeHtml(viewModel.githubPullRequest.prTitle)}</p>
                ${
                  viewModel.githubPullRequest.prNumber === null
                    ? ""
                    : `<p class="review-inline-meta">PR number: ${escapeHtml(viewModel.githubPullRequest.prNumber)}</p>`
                }
                ${
                  viewModel.githubPullRequest.prUrl === null
                    ? ""
                    : `<p class="review-inline-meta">PR URL: ${escapeHtml(viewModel.githubPullRequest.prUrl)}</p>`
                }
                <div class="review-code-block">
                  <p class="eyebrow">PR body</p>
                  <pre><code>${escapeHtml(viewModel.githubPullRequest.prBody)}</code></pre>
                </div>
                ${
                  viewModel.githubPullRequest.operatorGuidance.length === 0
                    ? ""
                    : `
                        <div class="review-list-block">
                          <p class="eyebrow">Operator guidance</p>
                          <ul class="review-list">
                            ${viewModel.githubPullRequest.operatorGuidance.map((note) => `<li>${escapeHtml(note)}</li>`).join("")}
                          </ul>
                        </div>
                      `
                }
              `
        }
      </div>
    </section>
  `;
}

function escapeHtml(value: string | number): string {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
