# Enterprise Trust Readiness Platform

This repository contains the initial monorepo scaffold for the Enterprise Trust Readiness Platform described in the specs under `docs/superpowers/specs/`.

## Hackathon Note

This project was built iteratively with OpenAI Codex, with the implementation history and repository check-in performed through Codex as part of the hackathon workflow requirement.

## Layout

- `apps/api` - Python backend modular monolith
- `apps/web` - TypeScript frontend workspace
- `packages/contracts` - shared contract documentation
- `docs/superpowers/specs` - master spec and implementation plan

## Current Integrated Slice

The repository now contains a working end-to-end review flow between the Python API and the TypeScript frontend:

- FastAPI endpoints for repository list, summary, ranking, and readiness
- durable file-backed demo repository state for `repo_demo`
- frontend dashboard sections for hero readiness, scorecard, top blockers, prioritized queue, and recommended next actions
- selected-finding review, approval, patch proposal, validation, PR export, and local git apply flows
- hardened local git apply safeguards for dirty repos, missing files, patch mismatch, and branch reuse reporting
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
