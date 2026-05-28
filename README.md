# Enterprise Trust Readiness Platform

This repository contains the initial monorepo scaffold for the Enterprise Trust Readiness Platform described in the specs under `docs/superpowers/specs/`.

## Hackathon Note

This project was built iteratively with OpenAI Codex, with the implementation history and repository check-in performed through Codex as part of the hackathon workflow requirement.

Hackathon handoff:

- [Hackathon MVP Package](/Users/kunalkachru/Documents/Codex/2026-05-25-superpowers-plugin-superpowers-openai-curated-i/docs/hackathon-mvp-package.md)

## Layout

- `apps/api` - Python backend modular monolith
- `apps/web` - TypeScript frontend workspace
- `packages/contracts` - shared contract documentation
- `docs/superpowers/specs` - master spec and implementation plan

## Current Integrated Slice

The repository now contains a working end-to-end review flow between the Python API and the TypeScript frontend:

- FastAPI endpoints for repository list, summary, ranking, and readiness
- durable SQLite-backed demo repository state for `repo_demo`
- frontend dashboard sections for hero readiness, scorecard, top blockers, prioritized queue, and recommended next actions
- selected-finding review, approval identity/audit trail, patch proposal, executed validation, PR export, local git apply, remote push, and GitHub PR flows
- additive async workflow jobs with queued, running, completed, and failed status plus polling-friendly UI status
- hardened local git apply safeguards for dirty repos, missing files, patch mismatch, and branch reuse reporting
- production-hardening middleware for request IDs, security headers, standardized error payloads, and optional API-key auth
- shared contract documentation in `packages/contracts/platform-contracts.md`

## Run Locally

Backend:

```bash
PYTHONPATH=apps/api/src python3 -m uvicorn etrp.app:app --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd apps/web
npm run dev
```

Open the dashboard with:

```text
http://127.0.0.1:4173/?api=http://127.0.0.1:8000&repo=repo_demo&mode=default
```

The frontend reads the backend directly. Invalid `mode` values are normalized to `default` before the ranking request is sent.

For hardened environments, the backend can require an API key via the `X-ETRP-API-Key` header. Production settings now require configuring an API key before startup.

## Demo Quickstart

Prepare the target repo used in the scripted demo:

```bash
bash scripts/prepare-demo-target-repo.sh /tmp/etrp-demo-target-repo
```

Then open:

```text
http://127.0.0.1:4173/?api=http://127.0.0.1:8000&repo=repo_demo&mode=default&targetRepoPath=/tmp/etrp-demo-target-repo
```

## Testing And Release Gate

Use the full release gate before and after each major phase:

```bash
npm run test:release
```

This release gate currently verifies:

- backend unit and API contract coverage
- end-to-end review flow coverage through approval, patch proposal, validation, PR export, local git apply, remote git push, and GitHub PR creation states
- executed target-repo validation coverage with persisted command results and rerun history
- async workflow job submission, status polling, and durable job history
- auth, health, request-ID, and standardized error payload coverage
- frontend rendering and runtime coverage
- frontend production build

Recommended testing cadence:

- after each focused implementation slice: run the smallest relevant backend and frontend tests first
- after each phase completion: run `npm run test:release`
- before demos, submissions, or merges: run `npm run test:release` again from a clean working tree

Current boundary:

- the release gate fully exercises the local deterministic product flow
- live GitHub PR creation is implemented with explicit blocked states and mocked success coverage, but a real end-to-end GitHub mutation still depends on a valid `gh` login and a GitHub-backed remote
