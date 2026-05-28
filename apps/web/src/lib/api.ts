import type {
  PriorityMode,
  RepositoryDescriptor,
  RepositoryRankingPayload,
  RepositoryReadinessPayload,
  RepositorySummaryPayload,
} from "./contracts.ts";

export async function fetchRepositories(baseUrl: string): Promise<RepositoryDescriptor[]> {
  return fetchJson<RepositoryDescriptor[]>(
    `${baseUrl}/api/repositories`,
    "repository list",
  );
}

export async function fetchRepositorySummary(
  baseUrl: string,
  repositoryId: string,
): Promise<RepositorySummaryPayload> {
  return fetchJson<RepositorySummaryPayload>(
    `${baseUrl}/api/repositories/${repositoryId}/summary`,
    "repository summary",
  );
}

export async function fetchRepositoryRanking(
  baseUrl: string,
  repositoryId: string,
  mode: PriorityMode,
): Promise<RepositoryRankingPayload> {
  return fetchJson<RepositoryRankingPayload>(
    `${baseUrl}/api/repositories/${repositoryId}/ranking?mode=${encodeURIComponent(mode)}`,
    "repository ranking",
  );
}

export async function fetchRepositoryReadiness(
  baseUrl: string,
  repositoryId: string,
): Promise<RepositoryReadinessPayload> {
  return fetchJson<RepositoryReadinessPayload>(
    `${baseUrl}/api/repositories/${repositoryId}/readiness`,
    "repository readiness",
  );
}

export async function approveFinding(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
  approvalInput: {
    approver_name: string;
    approver_email: string;
    note: string;
  },
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/approve`,
    "finding approval",
    approvalInput,
  );
}

export async function generatePatchProposal(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/patch-proposal`,
    "patch proposal",
  );
}

export async function generateValidationRun(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/validation-run`,
    "validation run",
  );
}

export async function executeTargetRepoValidation(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/validation-run/execute`,
    "target repo validation",
  );
}

export async function preparePrExport(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/pr-export`,
    "PR export",
  );
}

export async function applyLocalGitExport(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
  targetRepoPath: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/local-git-apply`,
    "local git apply",
    {
      target_repo_path: targetRepoPath,
    },
  );
}

export async function pushRemoteGitBranch(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/remote-git-push`,
    "remote git push",
  );
}

export async function createGithubPullRequest(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
): Promise<void> {
  await postJson(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/github-pr`,
    "github pull request",
  );
}

export interface WorkflowJobPayload {
  job_id: string;
  operation: string;
  status: string;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  result_summary: string;
}

export async function createWorkflowJob(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
  payload: {
    operation: string;
    target_repo_path?: string;
  },
): Promise<WorkflowJobPayload> {
  const response = await postJson<{ job: WorkflowJobPayload }>(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/jobs`,
    "workflow job",
    payload,
  );
  return response.job;
}

export async function fetchWorkflowJob(
  baseUrl: string,
  repositoryId: string,
  findingId: string,
  jobId: string,
): Promise<WorkflowJobPayload> {
  const response = await fetchJson<{ job: WorkflowJobPayload }>(
    `${baseUrl}/api/repositories/${repositoryId}/findings/${findingId}/jobs/${jobId}`,
    "workflow job",
  );
  return response.job;
}

async function fetchJson<T>(url: string, label: string): Promise<T> {
  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(`Failed to load ${label}: ${response.status}`);
  }

  return (await response.json()) as T;
}

async function postJson<T>(url: string, label: string, body?: object): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: body === undefined
      ? undefined
      : {
          "Content-Type": "application/json",
        },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    throw new Error(`Failed to submit ${label}: ${response.status}`);
  }

  return (await response.json()) as T;
}
