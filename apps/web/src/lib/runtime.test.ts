import test from "node:test";
import assert from "node:assert/strict";

import { readDashboardRuntime } from "./runtime.ts";

test("readDashboardRuntime falls back to default mode when an invalid mode is supplied", () => {
  const runtime = readDashboardRuntime({
    location: {
      href: "http://127.0.0.1:4173/?api=http://127.0.0.1:8000&repo=repo_demo&mode=invalid_mode",
    },
  } as Window & typeof globalThis);

  assert.equal(runtime.baseUrl, "http://127.0.0.1:8000");
  assert.equal(runtime.repositoryId, "repo_demo");
  assert.equal(runtime.mode, "default");
});

test("readDashboardRuntime reads target repo path from query string", () => {
  const runtime = readDashboardRuntime({
    location: {
      href: "http://127.0.0.1:4173/?targetRepoPath=/tmp/target-repo",
    },
  } as Window & typeof globalThis);

  assert.equal(runtime.targetRepoPath, "/tmp/target-repo");
});
