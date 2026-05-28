# Hackathon MVP Package

This document is the hackathon-oriented handoff for the Enterprise Trust Readiness Platform. It captures the MVP, product scope, polished demo path, release-gate expectations, and a short demo script.

## MVP

The MVP is an enterprise-readiness review workflow that turns a compliance finding into an approval-ready remediation path, patch review, validation review, and Git/PR handoff.

The shipped MVP supports:

- repository-level dashboard entry
- prioritized remediation queue
- selected-finding explainability
- approval state with reviewer identity and audit trail
- patch proposal review
- validation review and executed target-repo validation
- PR export review
- local git apply
- remote git push
- GitHub PR creation
- durable persistence
- async job orchestration and polling
- baseline production hardening

## Product Scope

### In Scope

- review-first trust-readiness workflow
- deterministic Python backend with persisted workflow state
- lightweight TypeScript frontend dashboard
- git-based handoff into a target repository
- demo-safe release gate

### Out Of Scope For Hackathon MVP

- full multi-user auth UI
- role-based approvals
- background worker infrastructure beyond in-process async jobs
- real hosted deployment stack
- production observability platform integrations
- generalized repo-specific validation configuration UI

## Architecture Diagram

```mermaid
flowchart LR
    U["Reviewer"] --> W["TypeScript Dashboard"]
    W --> A["FastAPI App"]
    A --> S["SQLite State Store"]
    A --> G["Target Git Repo"]
    G --> GH["Remote / GitHub PR"]
    A --> J["Async Workflow Jobs"]
    J --> S
```

## Workflow Diagram

```mermaid
flowchart TD
    D["Dashboard"] --> F["Selected Finding Review"]
    F --> P["Approval Checkpoint"]
    P --> PP["Patch Proposal Review"]
    PP --> V["Validation Review"]
    V --> E["PR Export Review"]
    E --> LG["Local Git Apply"]
    LG --> RV["Target Repo Validation"]
    RV --> RP["Remote Git Push"]
    RP --> PR["GitHub PR Creation"]
```

## Polish The Demo Path

Use the seeded demo repository path and the included target-repo prep script so the live demo is reproducible.

### Demo Prep

1. Start the backend:

```bash
PYTHONPATH=apps/api/src python3 -m uvicorn etrp.app:app --host 127.0.0.1 --port 8000
```

2. Start the frontend:

```bash
cd apps/web
npm run dev
```

3. Prepare a clean target repo for the local-git and validation steps:

```bash
bash scripts/prepare-demo-target-repo.sh /tmp/etrp-demo-target-repo
```

4. Open the dashboard:

```text
http://127.0.0.1:4173/?api=http://127.0.0.1:8000&repo=repo_demo&mode=default&targetRepoPath=/tmp/etrp-demo-target-repo
```

## Short Scripted Demo

Suggested 3-5 minute demo flow:

1. Show the dashboard landing state and explain that the entry point is the trust-readiness score plus prioritized remediation queue.
2. Open the selected finding and call out control context, remediation objective, scope boundaries, and approval notes.
3. Approve the remediation plan and point to the recorded reviewer identity and audit trail.
4. Generate and review the patch proposal diff.
5. Run validation and then run target-repo validation against the prepared demo repo.
6. Prepare PR export and show the branch name, PR title, and unified diff.
7. Apply locally and explain the hardened git safeguards.
8. Show async workflow job status as the operation progresses.
9. If a configured remote is available, continue to remote push and GitHub PR creation; otherwise show the blocked-state guidance.

## Release Gate

The release gate command is:

```bash
npm run test:release
```

It currently verifies:

- backend unit and contract coverage
- frontend rendering/runtime coverage
- full dashboard review flow
- target-repo validation execution
- async workflow jobs
- auth and hardening behavior
- production web build

## Clean Clone Verification

Recommended verification from a clean local clone:

```bash
git clone <repo-path> /tmp/etrp-clean-clone
cd /tmp/etrp-clean-clone
npm run test:release
```

For this hackathon package, the same command was verified from a fresh local clone before handoff.

## Sample Protected Production Config

A sample production config file is included at:

- [apps/api/.env.production.example](/Users/kunalkachru/Documents/Codex/2026-05-25-superpowers-plugin-superpowers-openai-curated-i/apps/api/.env.production.example)

Example startup using the environment-backed settings:

```bash
set -a
source apps/api/.env.production.example
set +a
PYTHONPATH=apps/api/src python3 -m uvicorn etrp.app:app --factory --host 0.0.0.0 --port 8000
```

## Completion Summary

For hackathon purposes, the project is now:

- MVP-complete
- demo-ready
- release-gated
- documented for judges and walkthroughs
