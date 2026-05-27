# Enterprise Trust Readiness Platform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first end-to-end foundation for the Enterprise Trust Readiness Platform, including project skeleton, backend core domain model, repository scan pipeline scaffolding, prioritization scaffolding, and a minimal dashboard API surface that can grow into the full v1 platform.

**Architecture:** Use a TypeScript frontend plus Python backend modular monolith with async-worker-ready boundaries. Persist durable product state in Postgres later, but start by establishing the code structure, stable domain objects, API contracts, and test harness so future implementation stays aligned with the master spec.

**Tech Stack:** TypeScript frontend, Python backend, Redis/Postgres-ready architecture, unittest/pytest-ready backend tests, workspace-based monorepo layout

---

## File Structure

- `apps/api/`
  - Python backend application package
- `apps/api/src/etrp/`
  - Core backend source
- `apps/api/tests/`
  - Backend tests
- `apps/web/`
  - TypeScript frontend workspace
- `packages/contracts/`
  - Shared contracts and schema docs for frontend/backend alignment
- `docs/superpowers/specs/`
  - Master spec and implementation planning artifacts

## Task 1: Create the Monorepo Skeleton

**Files:**
- Create: `package.json`
- Create: `README.md`
- Create: `apps/api/pyproject.toml`
- Create: `apps/api/src/etrp/__init__.py`
- Create: `apps/api/tests/__init__.py`
- Create: `apps/web/package.json`
- Create: `packages/contracts/README.md`

- [ ] **Step 1: Add root workspace manifest and repo overview**
- [ ] **Step 2: Add Python backend package manifest**
- [ ] **Step 3: Add frontend workspace manifest**
- [ ] **Step 4: Add contracts package placeholder**
- [ ] **Step 5: Verify the file tree is coherent**

## Task 2: Establish Backend Settings and Application Identity

**Files:**
- Create: `apps/api/src/etrp/config.py`
- Create: `apps/api/src/etrp/app.py`
- Test: `apps/api/tests/test_config.py`

- [ ] **Step 1: Write failing tests for settings defaults and app metadata**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement minimal settings and app metadata objects**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 3: Define Stable Core Domain Models

**Files:**
- Create: `apps/api/src/etrp/domain/__init__.py`
- Create: `apps/api/src/etrp/domain/models.py`
- Test: `apps/api/tests/test_domain_models.py`

- [ ] **Step 1: Write failing tests for Repository, Scan, Finding, PriorityProfile, RemediationPlan, PatchProposal, ValidationRun, and ReadinessSnapshot**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement minimal dataclass-based domain models and enums**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 4: Define Workflow Lifecycles and Transition Guards

**Files:**
- Create: `apps/api/src/etrp/domain/workflows.py`
- Test: `apps/api/tests/test_workflows.py`

- [ ] **Step 1: Write failing tests for allowed scan, finding, remediation plan, patch, and validation status transitions**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement transition guard helpers**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 5: Create the Repository Scan Service Skeleton

**Files:**
- Create: `apps/api/src/etrp/services/__init__.py`
- Create: `apps/api/src/etrp/services/repository_service.py`
- Create: `apps/api/src/etrp/services/scan_service.py`
- Test: `apps/api/tests/test_scan_service.py`

- [ ] **Step 1: Write failing tests for repository registration and scan creation**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement in-memory service layer for repository and scan orchestration**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 6: Create Prioritization Scaffolding

**Files:**
- Create: `apps/api/src/etrp/services/prioritization_service.py`
- Test: `apps/api/tests/test_prioritization_service.py`

- [ ] **Step 1: Write failing tests for default ranking and user-priority mode reranking**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement minimal deterministic prioritization logic**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 7: Create Readiness Scorecard Scaffolding

**Files:**
- Create: `apps/api/src/etrp/services/readiness_service.py`
- Test: `apps/api/tests/test_readiness_service.py`

- [ ] **Step 1: Write failing tests for hero score and scorecard generation**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement minimal readiness score computation based on findings**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 8: Expose a Minimal Backend API Surface

**Files:**
- Create: `apps/api/src/etrp/api.py`
- Test: `apps/api/tests/test_api_contracts.py`

- [ ] **Step 1: Write failing tests for API-facing repository summary and readiness payload contracts**
- [ ] **Step 2: Run backend tests to verify failure**
- [ ] **Step 3: Implement minimal API assembly functions returning structured payloads**
- [ ] **Step 4: Run backend tests to verify pass**
- [ ] **Step 5: Commit**

## Task 9: Scaffold the Frontend Workspace

**Files:**
- Create: `apps/web/README.md`
- Create: `apps/web/src/`
- Create: `apps/web/src/app/`
- Create: `apps/web/src/components/`
- Create: `apps/web/src/lib/`

- [ ] **Step 1: Add frontend structure notes aligned to dashboard, queue, finding detail, and RL cockpit surfaces**
- [ ] **Step 2: Add placeholder module files for future UI implementation**
- [ ] **Step 3: Verify workspace layout**
- [ ] **Step 4: Commit**

## Task 10: Document Backend-Frontend Contracts

**Files:**
- Create: `packages/contracts/platform-contracts.md`

- [ ] **Step 1: Write the stable shapes for Repository, Finding, PriorityProfile, ReadinessSnapshot, RemediationPlan summary, and queue response**
- [ ] **Step 2: Add notes for OpenEnv observation/action/reward mapping**
- [ ] **Step 3: Review against the master spec for consistency**
- [ ] **Step 4: Commit**

## Self-Review Notes

- This plan covers the initial implementation foundation rather than the full v1 feature set.
- The first execution focus is on a tested backend domain core and repository/readiness scaffolding.
- Postgres, Redis workers, GitHub integration, and actual LLM orchestration should be layered in after the stable domain and API contracts are in place.

## Execution Handoff

Plan saved in the user-preferred specs directory. Recommended execution approach:

1. Subagent-Driven (recommended) - best once the workspace contains the initial structure and tasks can be delegated cleanly
2. Inline Execution - fine for the first few foundational tasks while the repository is still being established
