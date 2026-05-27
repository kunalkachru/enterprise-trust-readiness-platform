import { priorityModes, type PriorityMode } from "./contracts.ts";

const DEFAULT_BASE_URL = "http://127.0.0.1:8000";
const DEFAULT_REPOSITORY_ID = "repo_demo";
const DEFAULT_MODE: PriorityMode = "default";

export interface DashboardRuntime {
  baseUrl: string;
  repositoryId: string;
  mode: PriorityMode;
  targetRepoPath: string;
}

interface DashboardConfig {
  baseUrl?: string;
  repositoryId?: string;
  mode?: PriorityMode;
  targetRepoPath?: string;
}

type DashboardWindow = Window &
  typeof globalThis & {
    __ETRP_CONFIG__?: DashboardConfig;
  };

export function readDashboardRuntime(browserWindow: DashboardWindow): DashboardRuntime {
  const url = new URL(browserWindow.location.href);
  const config = browserWindow.__ETRP_CONFIG__ ?? {};
  const requestedMode = url.searchParams.get("mode") ?? config.mode;

  return {
    baseUrl: url.searchParams.get("api") ?? config.baseUrl ?? DEFAULT_BASE_URL,
    repositoryId: url.searchParams.get("repo") ?? config.repositoryId ?? DEFAULT_REPOSITORY_ID,
    mode: isPriorityMode(requestedMode) ? requestedMode : DEFAULT_MODE,
    targetRepoPath: url.searchParams.get("targetRepoPath") ?? config.targetRepoPath ?? "",
  };
}

function isPriorityMode(mode: string | null | undefined): mode is PriorityMode {
  return typeof mode === "string" && priorityModes.includes(mode as PriorityMode);
}
