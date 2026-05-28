export type PriorityMode =
  | "default"
  | "balanced"
  | "bandwidth_first"
  | "deal_first"
  | "risk_first";

export const priorityModes = [
  "default",
  "balanced",
  "bandwidth_first",
  "deal_first",
  "risk_first",
] as const satisfies readonly PriorityMode[];

export interface RepositoryDescriptor {
  id: string;
  name: string;
  source: string;
  default_branch: string;
}

export interface ReadinessSummary {
  hero_score: number;
}

export interface ScorecardPayload {
  security_posture: number;
  control_coverage: number;
  backlog_health: number;
  evidence_readiness: number;
}

export interface TopBlockerPayload {
  id: string;
  title: string;
  severity: number;
  business_impact: number;
  estimated_effort: number;
}

export interface RankedFindingPayload {
  finding_id: string;
  title: string;
  score: number;
  severity: number;
  business_impact: number;
  estimated_effort: number;
  control_count: number;
  rank_reason: string;
  control_context: {
    framework: string;
    control_ids: string[];
    summary: string;
  };
  approval?: {
    status: string;
    summary: string;
    required_checks: string[];
    ready_for_patch_generation: boolean;
    approved_by: {
      name: string;
      email: string;
    } | null;
    approved_at: string | null;
    note: string;
    audit_log: {
      event: string;
      at: string;
      actor_name: string;
      actor_email: string;
      note: string;
    }[];
  };
  patch_proposal?: {
    status: string;
    summary: string;
    unified_diff: string;
    explanation: string;
    touched_files: string[];
    risk_notes: string[];
    export_metadata: {
      format: string;
      target_branch: string;
      pr_title: string;
    };
  };
  validation_run?: {
    status: string;
    summary: string;
    execution_mode: string;
    target_repo_path: string | null;
    command_results: {
      command: string;
      status: string;
      exit_code: number;
      stdout_excerpt: string;
      stderr_excerpt: string;
      summary: string;
    }[];
    checks: {
      name: string;
      status: string;
      detail: string;
    }[];
    history: {
      ran_at: string;
      execution_mode: string;
      status: string;
      target_repo_path: string | null;
      command_results: {
        command: string;
        status: string;
        exit_code: number;
        stdout_excerpt: string;
        stderr_excerpt: string;
        summary: string;
      }[];
    }[];
  };
  pr_export?: {
    status: string;
    branch_name: string;
    pr_title: string;
    pr_body: string;
    unified_diff: string;
  };
  local_git_apply?: {
    status: string;
    summary: string;
    target_repo_path: string;
    repo_detected: boolean;
    branch_name?: string;
    branch_status?: string;
    operator_guidance?: string[];
    staged_files: string[];
  };
  remote_git_push?: {
    status: string;
    summary: string;
    remote_name: string;
    remote_url?: string;
    branch_name: string;
    commit_sha?: string;
    pr_title: string;
    pr_body: string;
    operator_guidance?: string[];
  };
  github_pull_request?: {
    status: string;
    summary: string;
    repository_full_name: string;
    branch_name: string;
    base_branch?: string;
    pr_title: string;
    pr_body: string;
    pr_number?: number;
    pr_url?: string;
    operator_guidance?: string[];
  };
  latest_workflow_job?: {
    job_id: string;
    operation: string;
    status: string;
    created_at: string;
    started_at: string | null;
    completed_at: string | null;
    result_summary: string;
  };
  remediation_summary: {
    status: string;
    summary: string;
    expected_outcome: string;
    review_notes: string;
    plan_detail?: {
      objective: string;
      affected_control_context: string;
      scope_boundaries: string;
      expected_outcome: string;
      approval_notes: string;
      implementation_cautions: string;
    };
  };
}

export interface RecommendedNextActionPayload {
  finding_id: string;
  action: string;
  projected_score_lift: number;
}

export interface RepositorySummaryPayload {
  repository: RepositoryDescriptor;
  readiness: ReadinessSummary;
  scorecard: ScorecardPayload;
  top_blockers: TopBlockerPayload[];
  prioritized_queue_preview: RankedFindingPayload[];
  recommended_next_actions: RecommendedNextActionPayload[];
}

export interface RepositoryRankingPayload {
  repository_id: string;
  mode: PriorityMode;
  items: RankedFindingPayload[];
}

export interface ReadinessFrameworkViewPayload {
  framework: string;
  readiness_score: number;
  focus_area: string;
}

export interface RepositoryReadinessPayload {
  repository_id: string;
  hero_score: number;
  scorecard: ScorecardPayload;
  framework_views: ReadinessFrameworkViewPayload[];
}

export const priorityModeLabels: Record<PriorityMode, string> = {
  default: "Recommended default",
  balanced: "Balanced",
  bandwidth_first: "Bandwidth-first",
  deal_first: "Deal-first",
  risk_first: "Risk-first",
};
