import { renderFrameworkReadiness } from "../components/framework-readiness.ts";
import {
  renderFindingHighlights,
  renderFindingReview,
  renderPatchProposalReview,
  renderPrExportReview,
  renderRemediationPlanSummary,
  renderValidationReview,
  renderWorkflowJobStatus,
} from "../components/finding-detail.ts";
import { renderReadinessScorecard } from "../components/readiness-scorecard.ts";
import { renderRemediationQueue } from "../components/remediation-queue.ts";
import { renderRuntimeStatus } from "../components/rl-cockpit.ts";
import {
  approveFinding,
  createWorkflowJob,
  fetchRepositories,
  fetchWorkflowJob,
  generatePatchProposal,
  generateValidationRun,
  preparePrExport,
  fetchRepositoryRanking,
  fetchRepositoryReadiness,
  fetchRepositorySummary,
} from "../lib/api.ts";
import { buildDashboardViewModel } from "../lib/dashboard-view-model.ts";
import { priorityModes, type RepositoryDescriptor } from "../lib/contracts.ts";
import type { DashboardRuntime } from "../lib/runtime.ts";

export async function loadDashboardPage(root: HTMLElement, runtime: DashboardRuntime): Promise<void> {
  let currentRuntime = { ...runtime };
  let requestVersion = 0;
  let selectedFindingId = "";
  let latestViewModel: ReturnType<typeof buildDashboardViewModel> | null = null;
  const delay = async (ms: number): Promise<void> => new Promise((resolve) => window.setTimeout(resolve, ms));

  const renderCurrentDashboard = (): void => {
    if (latestViewModel === null) {
      return;
    }

    const renderedViewModel = withSelectedFinding(latestViewModel, selectedFindingId);
    root.innerHTML = renderDashboardDocument(renderedViewModel, currentRuntime);
    bindDashboardControls(
      root,
      currentRuntime,
      renderedViewModel,
      (nextRuntime) => {
        currentRuntime = nextRuntime;
        void refreshDashboard();
      },
      (findingId) => {
        selectedFindingId = findingId;
        renderCurrentDashboard();
      },
      async (findingId, approvalInput) => {
        await approveFinding(currentRuntime.baseUrl, currentRuntime.repositoryId, findingId, approvalInput);
        await refreshDashboard();
      },
      async (findingId) => {
        await generatePatchProposal(currentRuntime.baseUrl, currentRuntime.repositoryId, findingId);
        await refreshDashboard();
      },
      async (findingId) => {
        await generateValidationRun(currentRuntime.baseUrl, currentRuntime.repositoryId, findingId);
        await refreshDashboard();
      },
      async (findingId) => {
        await runWorkflowJob(findingId, { operation: "target_repo_validation" });
      },
      async (findingId) => {
        await preparePrExport(currentRuntime.baseUrl, currentRuntime.repositoryId, findingId);
        await refreshDashboard();
      },
      async (findingId) => {
        await runWorkflowJob(findingId, {
          operation: "local_git_apply",
          target_repo_path: currentRuntime.targetRepoPath,
        });
      },
      async (findingId) => {
        await runWorkflowJob(findingId, { operation: "remote_git_push" });
      },
      async (findingId) => {
        await runWorkflowJob(findingId, { operation: "github_pull_request" });
      },
    );
  };

  const refreshDashboard = async (): Promise<void> => {
    const activeRequest = ++requestVersion;
    renderLoading(root);

    try {
      const repositories = await fetchRepositories(currentRuntime.baseUrl);
      const selectedRepositoryId = resolveSelectedRepositoryId(repositories, currentRuntime.repositoryId);

      if (selectedRepositoryId !== currentRuntime.repositoryId) {
        currentRuntime = {
          ...currentRuntime,
          repositoryId: selectedRepositoryId,
        };
      }

      const [summary, readiness, ranking] = await Promise.all([
        fetchRepositorySummary(currentRuntime.baseUrl, currentRuntime.repositoryId),
        fetchRepositoryReadiness(currentRuntime.baseUrl, currentRuntime.repositoryId),
        fetchRepositoryRanking(currentRuntime.baseUrl, currentRuntime.repositoryId, currentRuntime.mode),
      ]);

      if (activeRequest !== requestVersion) {
        return;
      }

      const viewModel = buildDashboardViewModel(
        repositories,
        currentRuntime.repositoryId,
        summary,
        readiness,
        ranking,
      );
      selectedFindingId = resolveSelectedFindingId(viewModel, selectedFindingId);
      latestViewModel = withSelectedFinding(viewModel, selectedFindingId);

      renderCurrentDashboard();
    } catch (error) {
      if (activeRequest === requestVersion) {
        renderError(root, error);
      }
    }
  };

  const runWorkflowJob = async (
    findingId: string,
    payload: {
      operation: string;
      target_repo_path?: string;
    },
  ): Promise<void> => {
    const job = await createWorkflowJob(currentRuntime.baseUrl, currentRuntime.repositoryId, findingId, payload);
    await refreshDashboard();

    for (let attempt = 0; attempt < 40; attempt += 1) {
      const latestJob = await fetchWorkflowJob(
        currentRuntime.baseUrl,
        currentRuntime.repositoryId,
        findingId,
        job.job_id,
      );
      if (latestJob.status === "completed" || latestJob.status === "failed") {
        break;
      }
      await delay(150);
    }

    await refreshDashboard();
  };

  await refreshDashboard();
}

export function renderDashboardDocument(
  viewModel: ReturnType<typeof buildDashboardViewModel>,
  runtime: DashboardRuntime,
): string {
  return `
    <section class="dashboard-shell">
      <header class="hero-panel">
        <div>
          <p class="eyebrow">Repository summary</p>
          <h1>${escapeHtml(viewModel.hero.title)}</h1>
          <p class="hero-copy">${escapeHtml(viewModel.hero.summary)}</p>
        </div>
        <div class="hero-score" aria-label="Overall enterprise trust readiness">
          <span class="hero-score__value">${viewModel.hero.score}</span>
          <span class="hero-score__label">Readiness</span>
        </div>
      </header>

      <section class="repository-banner">
        <div>
          <p class="eyebrow">Connected repository</p>
          <h2>${escapeHtml(viewModel.repository.name)}</h2>
          <p>${escapeHtml(viewModel.repository.source)} · ${escapeHtml(viewModel.repository.defaultBranch)}</p>
        </div>
        <div class="control-stack">
          <label class="control-field" for="repository-select">
            <span>Repository</span>
            <select id="repository-select" name="repository">
              ${viewModel.repository.options
                .map(
                  (option) => `
                    <option value="${escapeHtml(option.id)}"${option.isSelected ? " selected" : ""}>
                      ${escapeHtml(option.label)}
                    </option>
                  `,
                )
                .join("")}
            </select>
          </label>
          <fieldset class="mode-switcher" data-selected-mode="${escapeHtml(runtime.mode)}">
            <legend>Priority mode</legend>
            <div class="mode-switcher__options">
              ${viewModel.priorityModes
                .map(
                  (mode) => `
                    <label class="mode-chip">
                      <input
                        type="radio"
                        name="priority-mode"
                        value="${escapeHtml(mode.value)}"
                        ${mode.isSelected ? "checked" : ""}
                      />
                      <span>${escapeHtml(mode.label)}</span>
                    </label>
                  `,
                )
                .join("")}
            </div>
          </fieldset>
          <label class="control-field" for="target-repo-path">
            <span>Target repo path</span>
            <input
              id="target-repo-path"
              name="target-repo-path"
              type="text"
              value="${escapeHtml(runtime.targetRepoPath)}"
              placeholder="/absolute/path/to/git/repo"
            />
          </label>
        </div>
      </section>

      <section class="repository-banner repository-banner--meta">
        <dl class="runtime-meta">
          <div>
            <dt>Priority mode</dt>
            <dd>${escapeHtml(viewModel.queue.modeLabel)}</dd>
          </div>
          <div>
            <dt>Repository ID</dt>
            <dd>${escapeHtml(runtime.repositoryId)}</dd>
          </div>
          <div>
            <dt>API base</dt>
            <dd>${escapeHtml(runtime.baseUrl)}</dd>
          </div>
          <div>
            <dt>Target repository path</dt>
            <dd>${escapeHtml(runtime.targetRepoPath || "Not set")}</dd>
          </div>
        </dl>
      </section>

      <div class="dashboard-grid">
        ${renderReadinessScorecard(viewModel.scorecard)}
        ${renderFrameworkReadiness(
          viewModel.readinessDetail.heading,
          viewModel.readinessDetail.summary,
          viewModel.frameworks,
        )}
        ${renderRuntimeStatus(viewModel.nextActions)}
        ${renderFindingHighlights(viewModel.topFindings, viewModel.selectedFinding.findingId)}
        ${renderFindingReview(viewModel.selectedFinding)}
        ${renderWorkflowJobStatus(viewModel.selectedFinding)}
        ${renderRemediationPlanSummary(viewModel.selectedFinding)}
        ${renderPatchProposalReview(viewModel.selectedFinding)}
        ${renderValidationReview(viewModel.selectedFinding)}
        ${renderPrExportReview(viewModel.selectedFinding)}
        ${renderRemediationQueue(viewModel.queue)}
      </div>
    </section>
  `;
}

export function resolveSelectedRepositoryId(
  repositories: RepositoryDescriptor[],
  requestedRepositoryId: string,
): string {
  if (repositories.some((repository) => repository.id === requestedRepositoryId)) {
    return requestedRepositoryId;
  }

  return repositories[0]?.id ?? requestedRepositoryId;
}

function bindDashboardControls(
  root: HTMLElement,
  runtime: DashboardRuntime,
  viewModel: ReturnType<typeof buildDashboardViewModel>,
  onChange: (nextRuntime: DashboardRuntime) => void,
  onFindingSelect: (findingId: string) => void,
  onApproveFinding: (
    findingId: string,
    approvalInput: {
      approver_name: string;
      approver_email: string;
      note: string;
    },
  ) => Promise<void>,
  onGeneratePatch: (findingId: string) => Promise<void>,
  onRunValidation: (findingId: string) => Promise<void>,
  onExecuteTargetRepoValidation: (findingId: string) => Promise<void>,
  onPreparePrExport: (findingId: string) => Promise<void>,
  onApplyLocalGit: (findingId: string) => Promise<void>,
  onPushRemoteGit: (findingId: string) => Promise<void>,
  onCreateGithubPr: (findingId: string) => Promise<void>,
): void {
  const repositorySelect = root.querySelector("#repository-select");

  if (repositorySelect instanceof HTMLSelectElement) {
    repositorySelect.addEventListener("change", () => {
      onChange({
        ...runtime,
        repositoryId: repositorySelect.value,
      });
    });
  }

  const targetRepoPath = root.querySelector("#target-repo-path");
  if (targetRepoPath instanceof HTMLInputElement) {
    targetRepoPath.addEventListener("change", () => {
      onChange({
        ...runtime,
        targetRepoPath: targetRepoPath.value,
      });
    });
  }

  for (const modeControl of root.querySelectorAll('input[name="priority-mode"]')) {
    if (modeControl instanceof HTMLInputElement) {
      modeControl.addEventListener("change", () => {
        if (!priorityModes.includes(modeControl.value as (typeof priorityModes)[number])) {
          return;
        }

        onChange({
          ...runtime,
          mode: modeControl.value as DashboardRuntime["mode"],
        });
      });
    }
  }

  for (const findingControl of root.querySelectorAll<HTMLElement>("[data-finding-select]")) {
    findingControl.addEventListener("click", () => {
      const findingId = findingControl.dataset.findingSelect;

      if (findingId === undefined || findingId === viewModel.selectedFinding.findingId) {
        return;
      }

      onFindingSelect(findingId);
    });
  }

  for (const approvalControl of root.querySelectorAll<HTMLButtonElement>("[data-approve-finding]")) {
    approvalControl.addEventListener("click", () => {
      const findingId = approvalControl.dataset.approveFinding;

      if (findingId === undefined) {
        return;
      }

      const approverName =
        root.querySelector<HTMLInputElement>(`[data-approval-name="${findingId}"]`)?.value.trim() ?? "";
      const approverEmail =
        root.querySelector<HTMLInputElement>(`[data-approval-email="${findingId}"]`)?.value.trim() ?? "";
      const approvalNote =
        root.querySelector<HTMLTextAreaElement>(`[data-approval-note="${findingId}"]`)?.value.trim() ?? "";

      void onApproveFinding(findingId, {
        approver_name: approverName,
        approver_email: approverEmail,
        note: approvalNote,
      });
    });
  }

  for (const patchControl of root.querySelectorAll<HTMLButtonElement>("[data-generate-patch]")) {
    patchControl.addEventListener("click", () => {
      const findingId = patchControl.dataset.generatePatch;

      if (findingId === undefined) {
        return;
      }

      void onGeneratePatch(findingId);
    });
  }

  for (const validationControl of root.querySelectorAll<HTMLButtonElement>("[data-run-validation]")) {
    validationControl.addEventListener("click", () => {
      const findingId = validationControl.dataset.runValidation;

      if (findingId === undefined) {
        return;
      }

      void onRunValidation(findingId);
    });
  }

  for (const executedValidationControl of root.querySelectorAll<HTMLButtonElement>("[data-execute-target-validation]")) {
    executedValidationControl.addEventListener("click", () => {
      const findingId = executedValidationControl.dataset.executeTargetValidation;

      if (findingId === undefined) {
        return;
      }

      void onExecuteTargetRepoValidation(findingId);
    });
  }

  for (const exportControl of root.querySelectorAll<HTMLButtonElement>("[data-prepare-pr-export]")) {
    exportControl.addEventListener("click", () => {
      const findingId = exportControl.dataset.preparePrExport;

      if (findingId === undefined) {
        return;
      }

      void onPreparePrExport(findingId);
    });
  }

  for (const localGitControl of root.querySelectorAll<HTMLButtonElement>("[data-apply-local-git]")) {
    localGitControl.addEventListener("click", () => {
      const findingId = localGitControl.dataset.applyLocalGit;

      if (findingId === undefined) {
        return;
      }

      void onApplyLocalGit(findingId);
    });
  }

  for (const remotePushControl of root.querySelectorAll<HTMLButtonElement>("[data-push-remote-git]")) {
    remotePushControl.addEventListener("click", () => {
      const findingId = remotePushControl.dataset.pushRemoteGit;

      if (findingId === undefined) {
        return;
      }

      void onPushRemoteGit(findingId);
    });
  }

  for (const githubPrControl of root.querySelectorAll<HTMLButtonElement>("[data-create-github-pr]")) {
    githubPrControl.addEventListener("click", () => {
      const findingId = githubPrControl.dataset.createGithubPr;

      if (findingId === undefined) {
        return;
      }

      void onCreateGithubPr(findingId);
    });
  }
}

function renderLoading(root: HTMLElement): void {
  root.innerHTML = `
    <section class="dashboard-shell">
      <div class="status-card">
        <p class="eyebrow">Dashboard</p>
        <h1>Loading repository readiness</h1>
        <p>Fetching repositories, readiness detail, and ranking payloads.</p>
      </div>
    </section>
  `;
}

function renderError(root: HTMLElement, error: unknown): void {
  const message = error instanceof Error ? error.message : "Unknown error";
  root.innerHTML = `
    <section class="dashboard-shell">
      <div class="status-card status-card--error">
        <p class="eyebrow">Dashboard unavailable</p>
        <h1>Unable to load repository data</h1>
        <p>${escapeHtml(message)}</p>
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

function resolveSelectedFindingId(
  viewModel: ReturnType<typeof buildDashboardViewModel>,
  requestedFindingId: string,
): string {
  if (viewModel.queue.items.some((item) => item.findingId === requestedFindingId)) {
    return requestedFindingId;
  }

  return viewModel.queue.items[0]?.findingId ?? viewModel.selectedFinding.findingId;
}

function withSelectedFinding(
  viewModel: ReturnType<typeof buildDashboardViewModel>,
  selectedFindingId: string,
): ReturnType<typeof buildDashboardViewModel> {
  const selectedQueueItem =
    viewModel.queue.items.find((item) => item.findingId === selectedFindingId) ?? viewModel.queue.items[0];

  if (selectedQueueItem === undefined) {
    return viewModel;
  }

  return {
    ...viewModel,
    queue: {
      ...viewModel.queue,
      items: viewModel.queue.items.map((item) => ({
        ...item,
        isTopPriority: item.findingId === selectedQueueItem.findingId,
      })),
    },
    selectedFinding: {
      findingId: selectedQueueItem.findingId,
      title: selectedQueueItem.title,
      severity: selectedQueueItem.severity,
      businessImpact: selectedQueueItem.businessImpact,
      estimatedEffort: selectedQueueItem.estimatedEffort,
      rankingRationale: selectedQueueItem.reason,
      controlCoverage: selectedQueueItem.controlCoverage,
      remediationReview: selectedQueueItem.remediationReview,
      approval: selectedQueueItem.approval,
      patchProposal: selectedQueueItem.patchProposal,
      validationRun: selectedQueueItem.validationRun,
      prExport: selectedQueueItem.prExport,
      localGitApply: selectedQueueItem.localGitApply,
      remoteGitPush: selectedQueueItem.remoteGitPush,
      githubPullRequest: selectedQueueItem.githubPullRequest,
      latestWorkflowJob: selectedQueueItem.latestWorkflowJob,
    },
  };
}
