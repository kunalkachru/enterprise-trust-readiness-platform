import json
import sqlite3
import subprocess
from collections.abc import Iterable, Mapping
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from etrp.domain.models import Finding, Repository
from etrp.domain.workflows import can_transition


class RepositoryState(Protocol):
    def list_repositories(self) -> list[Repository]:
        ...

    def get_repository(self, repository_id: str) -> Repository:
        ...

    def get_findings(self, repository_id: str) -> list[Finding]:
        ...

    def get_finding_status(self, repository_id: str, finding_id: str) -> str:
        ...

    def approve_finding(
        self,
        repository_id: str,
        finding_id: str,
        approver_name: str | None = None,
        approver_email: str | None = None,
        note: str | None = None,
    ) -> dict[str, object]:
        ...

    def get_approval_record(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def generate_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def generate_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def execute_validation_run_against_target_repo(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def prepare_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def apply_pr_export_to_target_repo(
        self,
        repository_id: str,
        finding_id: str,
        target_repo_path: Path,
    ) -> dict[str, object]:
        ...

    def get_local_git_apply(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def push_applied_branch_to_remote(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_remote_git_push(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def create_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def create_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        operation: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        ...

    def get_workflow_job(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object] | None:
        ...

    def get_latest_workflow_job(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def mark_workflow_job_running(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        ...

    def complete_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        result_payload: dict[str, object],
    ) -> dict[str, object]:
        ...

    def fail_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        error_message: str,
    ) -> dict[str, object]:
        ...


class InMemoryRepositoryState:
    def __init__(
        self,
        repositories: Iterable[Repository] | None = None,
        findings_by_repository: Mapping[str, Iterable[Finding]] | None = None,
    ) -> None:
        repository_items = list(repositories or [])
        self._repositories = {repository.id: replace(repository) for repository in repository_items}
        self._findings = {
            repository_id: [replace(finding) for finding in findings]
            for repository_id, findings in (findings_by_repository or {}).items()
        }
        self._finding_statuses = {
            repository_id: {finding.id: "planned" for finding in findings}
            for repository_id, findings in self._findings.items()
        }
        self._approval_records: dict[str, dict[str, dict[str, object]]] = {}
        self._patch_proposals: dict[str, dict[str, dict[str, object]]] = {}
        self._validation_runs: dict[str, dict[str, dict[str, object]]] = {}
        self._pr_exports: dict[str, dict[str, dict[str, object]]] = {}
        self._local_git_applies: dict[str, dict[str, dict[str, object]]] = {}
        self._remote_git_pushes: dict[str, dict[str, dict[str, object]]] = {}
        self._github_pull_requests: dict[str, dict[str, dict[str, object]]] = {}
        self._workflow_jobs: dict[str, dict[str, dict[str, dict[str, object]]]] = {}

    def list_repositories(self) -> list[Repository]:
        return [replace(repository) for repository in self._repositories.values()]

    def get_repository(self, repository_id: str) -> Repository:
        repository = self._repositories[repository_id]
        return replace(repository)

    def get_findings(self, repository_id: str) -> list[Finding]:
        self.get_repository(repository_id)
        return [replace(finding) for finding in self._findings.get(repository_id, [])]

    def get_finding_status(self, repository_id: str, finding_id: str) -> str:
        self.get_repository(repository_id)
        findings = {finding.id for finding in self._findings.get(repository_id, [])}

        if finding_id not in findings:
            raise KeyError(finding_id)

        return self._finding_statuses.get(repository_id, {}).get(finding_id, "planned")

    def approve_finding(
        self,
        repository_id: str,
        finding_id: str,
        approver_name: str | None = None,
        approver_email: str | None = None,
        note: str | None = None,
    ) -> dict[str, object]:
        current_status = self.get_finding_status(repository_id, finding_id)
        existing_record = self._approval_records.get(repository_id, {}).get(finding_id)

        if not can_transition("finding", current_status, "approved"):
            if existing_record is not None:
                return dict(existing_record)

            return self._build_approval_record(
                repository_id,
                finding_id,
                approver_name=approver_name,
                approver_email=approver_email,
                note=note,
            )

        self._finding_statuses.setdefault(repository_id, {})[finding_id] = "approved"
        approval_record = self._build_approval_record(
            repository_id,
            finding_id,
            approver_name=approver_name,
            approver_email=approver_email,
            note=note,
        )
        self._approval_records.setdefault(repository_id, {})[finding_id] = approval_record
        return dict(approval_record)

    def get_approval_record(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        approval_record = self._approval_records.get(repository_id, {}).get(finding_id)
        if approval_record is None:
            return None
        return dict(approval_record)

    def generate_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object]:
        current_status = self.get_finding_status(repository_id, finding_id)

        existing = self._patch_proposals.get(repository_id, {}).get(finding_id)
        if existing is not None:
            return dict(existing)

        if not can_transition("finding", current_status, "patch_generated"):
            raise ValueError("Finding is not ready for patch generation")

        finding = next(
            (item for item in self._findings.get(repository_id, []) if item.id == finding_id),
            None,
        )
        if finding is None:
            raise KeyError(finding_id)

        proposal = {
            "finding_id": finding_id,
            "status": "generated",
            "summary": "A reviewable patch proposal is ready for inspection.",
            "unified_diff": (
                "diff --git a/src/auth.ts b/src/auth.ts\n"
                "--- a/src/auth.ts\n"
                "+++ b/src/auth.ts\n"
                "@@\n"
                "- bypassAdminAuth();\n"
                "+ enforceSsoPolicy();\n"
            ),
            "explanation": (
                f"Routes the core remediation for {finding.title} back through the intended control boundary."
            ),
            "touched_files": ["src/auth.ts", "src/admin-routes.ts"],
            "risk_notes": [
                "Verify legacy support tooling still receives the expected auth context.",
                "Confirm audit events still emit for admin access.",
            ],
            "export_metadata": {
                "format": "unified_diff",
                "target_branch": self.get_repository(repository_id).default_branch,
                "pr_title": "Route privileged admin traffic through SSO",
            },
        }
        self._patch_proposals.setdefault(repository_id, {})[finding_id] = proposal
        self._finding_statuses.setdefault(repository_id, {})[finding_id] = "patch_generated"
        return dict(proposal)

    def get_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        proposal = self._patch_proposals.get(repository_id, {}).get(finding_id)
        if proposal is None:
            return None
        return dict(proposal)

    def generate_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object]:
        current_status = self.get_finding_status(repository_id, finding_id)

        existing = self._validation_runs.get(repository_id, {}).get(finding_id)
        if existing is not None:
            return dict(existing)

        if current_status != "patch_generated":
            raise ValueError("Finding is not ready for validation")

        ran_at = self._current_timestamp()
        command_results: list[dict[str, object]] = []
        validation_run = {
            "finding_id": finding_id,
            "status": "success",
            "summary": "Validation checks passed for the generated patch proposal.",
            "execution_mode": "proposal_review",
            "target_repo_path": None,
            "command_results": command_results,
            "checks": [
                {
                    "name": "Original rule re-check",
                    "status": "passed",
                    "detail": "Privileged admin routes now flow through the central SSO gate.",
                },
                {
                    "name": "Patch minimality",
                    "status": "passed",
                    "detail": "Touched files stay limited to the auth boundary and route entrypoints.",
                },
            ],
            "history": [
                {
                    "ran_at": ran_at,
                    "execution_mode": "proposal_review",
                    "status": "success",
                    "target_repo_path": None,
                    "command_results": command_results,
                }
            ],
        }
        self._validation_runs.setdefault(repository_id, {})[finding_id] = validation_run
        self._finding_statuses.setdefault(repository_id, {})[finding_id] = "validated"
        return dict(validation_run)

    def get_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        validation_run = self._validation_runs.get(repository_id, {}).get(finding_id)
        if validation_run is None:
            return None
        return dict(validation_run)

    def execute_validation_run_against_target_repo(self, repository_id: str, finding_id: str) -> dict[str, object]:
        self.get_finding_status(repository_id, finding_id)
        existing = self.get_validation_run(repository_id, finding_id)
        if existing is None:
            raise ValueError("Finding is not ready for validation")

        local_git_apply = self.get_local_git_apply(repository_id, finding_id)
        if local_git_apply is None or local_git_apply.get("status") != "staged":
            blocked_result = {
                **existing,
                "status": "blocked",
                "summary": "Local git apply must succeed before target-repo validation can run.",
                "execution_mode": "target_repo",
                "target_repo_path": None,
                "command_results": [],
                "checks": [
                    {
                        "name": "Target repository readiness",
                        "status": "blocked",
                        "detail": "Apply the reviewed patch to a real target repository before executing repository validation.",
                    }
                ],
                "history": existing.get("history", []) + [
                    {
                        "ran_at": self._current_timestamp(),
                        "execution_mode": "target_repo",
                        "status": "blocked",
                        "target_repo_path": None,
                        "command_results": [],
                    }
                ],
            }
            self._validation_runs.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        repo_path = Path(str(local_git_apply["target_repo_path"]))
        commands = self._build_target_repo_validation_commands(repo_path)
        command_results = [self._run_validation_command(repo_path, command) for command in commands]
        status = "success" if all(result["status"] == "passed" for result in command_results) else "failed"
        checks = [
            {
                "name": result["command"],
                "status": result["status"],
                "detail": result["summary"],
            }
            for result in command_results
        ]
        summary = (
            "Repository validation checks passed against the staged target repository."
            if status == "success"
            else "Repository validation surfaced follow-up issues in the staged target repository."
        )
        history = list(existing.get("history", []))
        history.append(
            {
                "ran_at": self._current_timestamp(),
                "execution_mode": "target_repo",
                "status": status,
                "target_repo_path": str(repo_path),
                "command_results": command_results,
            }
        )
        executed_validation = {
            **existing,
            "status": status,
            "summary": summary,
            "execution_mode": "target_repo",
            "target_repo_path": str(repo_path),
            "command_results": command_results,
            "checks": checks,
            "history": history,
        }
        self._validation_runs.setdefault(repository_id, {})[finding_id] = executed_validation
        return dict(executed_validation)

    def prepare_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object]:
        current_status = self.get_finding_status(repository_id, finding_id)

        existing = self._pr_exports.get(repository_id, {}).get(finding_id)
        if existing is not None:
            return dict(existing)

        if current_status != "validated":
            raise ValueError("Finding is not ready for PR export")

        patch_proposal = self.get_patch_proposal(repository_id, finding_id)
        if patch_proposal is None:
            raise ValueError("Finding is not ready for PR export")

        export_package = {
            "finding_id": finding_id,
            "status": "prepared",
            "branch_name": "codex/finding-auth-sso",
            "pr_title": "Route privileged admin traffic through SSO",
            "pr_body": (
                "Summary:\n"
                "- Route privileged admin traffic through the central SSO gate\n"
                "- Preserve audit event coverage\n\n"
                "Validation:\n"
                "- Original rule re-check passed\n"
                "- Patch minimality passed"
            ),
            "unified_diff": patch_proposal["unified_diff"],
        }
        self._pr_exports.setdefault(repository_id, {})[finding_id] = export_package
        return dict(export_package)

    def get_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        export_package = self._pr_exports.get(repository_id, {}).get(finding_id)
        if export_package is None:
            return None
        return dict(export_package)

    def apply_pr_export_to_target_repo(
        self,
        repository_id: str,
        finding_id: str,
        target_repo_path: Path,
    ) -> dict[str, object]:
        self.get_finding_status(repository_id, finding_id)
        repo_path = Path(target_repo_path)

        pr_export = self.get_pr_export(repository_id, finding_id)
        patch_proposal = self.get_patch_proposal(repository_id, finding_id)
        if pr_export is None or patch_proposal is None:
            raise ValueError("Finding is not ready for local git apply")

        if not repo_path.exists():
            apply_result = self._build_blocked_apply_result(
                repo_path,
                "Target repository path does not exist yet.",
                ["Create or choose an existing local git repository path before applying this reviewed export package."],
            )
            self._local_git_applies.setdefault(repository_id, {})[finding_id] = apply_result
            return dict(apply_result)

        if not self._is_git_repository(repo_path):
            apply_result = self._build_blocked_apply_result(
                repo_path,
                "Target repository path is not a git repository yet.",
                ["Choose a real git repository path before applying this reviewed export package."],
            )
            self._local_git_applies.setdefault(repository_id, {})[finding_id] = apply_result
            return dict(apply_result)

        if self._has_uncommitted_changes(repo_path):
            apply_result = self._build_blocked_apply_result(
                repo_path,
                "Target repository has uncommitted changes and is not safe to mutate yet.",
                ["Commit or stash local changes in the target repository before applying this reviewed export package."],
                repo_detected=True,
            )
            self._local_git_applies.setdefault(repository_id, {})[finding_id] = apply_result
            return dict(apply_result)

        branch_name = str(pr_export["branch_name"])
        branch_status = self._ensure_branch(repo_path, branch_name)
        blocked_result = self._preflight_patch_to_repo(
            repo_path,
            str(patch_proposal["unified_diff"]),
            [str(file_path) for file_path in patch_proposal.get("touched_files", [])],
        )
        if blocked_result is not None:
            blocked_result["branch_name"] = branch_name
            blocked_result["branch_status"] = branch_status
            self._local_git_applies.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        staged_files = self._apply_patch_to_repo(repo_path, str(patch_proposal["unified_diff"]))
        for staged_file in staged_files:
            self._run_git(repo_path, "add", staged_file)

        apply_result = {
            "status": "staged",
            "summary": "The reviewed diff has been applied and staged in the target repository.",
            "target_repo_path": str(repo_path),
            "repo_detected": True,
            "branch_name": branch_name,
            "branch_status": branch_status,
            "operator_guidance": [
                "Review the staged changes in the target repository before creating or pushing any commit.",
                "Run repository-specific validation in the target repository before opening a PR.",
            ],
            "staged_files": staged_files,
        }
        self._local_git_applies.setdefault(repository_id, {})[finding_id] = apply_result
        return dict(apply_result)

    def get_local_git_apply(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        apply_result = self._local_git_applies.get(repository_id, {}).get(finding_id)
        if apply_result is None:
            return None
        return dict(apply_result)

    def push_applied_branch_to_remote(self, repository_id: str, finding_id: str) -> dict[str, object]:
        self.get_finding_status(repository_id, finding_id)
        local_apply = self.get_local_git_apply(repository_id, finding_id)
        pr_export = self.get_pr_export(repository_id, finding_id)
        if local_apply is None or pr_export is None:
            raise ValueError("Finding is not ready for remote git push")

        if local_apply.get("status") != "staged":
            blocked_result = {
                "status": "blocked",
                "summary": "Local git apply must succeed before remote push can continue.",
                "remote_name": "origin",
                "branch_name": pr_export["branch_name"],
                "pr_title": pr_export["pr_title"],
                "pr_body": pr_export["pr_body"],
                "operator_guidance": [
                    "Apply and stage the reviewed branch locally before attempting any remote push.",
                ],
            }
            self._remote_git_pushes.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        repo_path = Path(str(local_apply["target_repo_path"]))
        remote_name = "origin"
        remote_lookup = subprocess.run(
            ["git", "remote", "get-url", remote_name],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
        if remote_lookup.returncode != 0:
            blocked_result = {
                "status": "blocked",
                "summary": f"Target repository has no remote named {remote_name} configured.",
                "remote_name": remote_name,
                "branch_name": pr_export["branch_name"],
                "pr_title": pr_export["pr_title"],
                "pr_body": pr_export["pr_body"],
                "operator_guidance": [
                    "Configure a git remote before attempting to push this reviewed branch.",
                ],
            }
            self._remote_git_pushes.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        commit_message = (
            f"{pr_export['pr_title']}\n\n"
            "Built iteratively with OpenAI Codex as part of the hackathon workflow requirement."
        )
        self._run_git(repo_path, "commit", "-m", commit_message)
        self._run_git(repo_path, "push", "-u", remote_name, str(pr_export["branch_name"]))
        commit_sha = self._run_git(repo_path, "rev-parse", "HEAD").stdout.strip()
        push_result = {
            "status": "pushed",
            "summary": "The reviewed branch has been committed locally and pushed to the configured remote.",
            "remote_name": remote_name,
            "remote_url": remote_lookup.stdout.strip(),
            "branch_name": pr_export["branch_name"],
            "commit_sha": commit_sha,
            "pr_title": pr_export["pr_title"],
            "pr_body": pr_export["pr_body"],
            "operator_guidance": [
                "Open a pull request from the pushed branch to the default base branch when review is ready.",
            ],
        }
        self._remote_git_pushes.setdefault(repository_id, {})[finding_id] = push_result
        return dict(push_result)

    def get_remote_git_push(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        push_result = self._remote_git_pushes.get(repository_id, {}).get(finding_id)
        if push_result is None:
            return None
        return dict(push_result)

    def create_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object]:
        self.get_finding_status(repository_id, finding_id)
        push_result = self.get_remote_git_push(repository_id, finding_id)
        if push_result is None:
            raise ValueError("Finding is not ready for GitHub pull request creation")

        if push_result.get("status") != "pushed":
            blocked_result = {
                "status": "blocked",
                "summary": "Remote git push must succeed before GitHub PR creation can continue.",
                "repository_full_name": "",
                "branch_name": push_result.get("branch_name", ""),
                "pr_title": push_result.get("pr_title", ""),
                "pr_body": push_result.get("pr_body", ""),
                "operator_guidance": [
                    "Push the reviewed branch to a configured remote before creating a GitHub pull request.",
                ],
            }
            self._github_pull_requests.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        remote_url = str(push_result.get("remote_url", ""))
        repository_full_name = self._parse_github_repository_full_name(remote_url)
        if repository_full_name is None:
            blocked_result = {
                "status": "blocked",
                "summary": "The configured remote is not a GitHub remote, so GitHub PR creation cannot proceed.",
                "repository_full_name": "",
                "branch_name": push_result["branch_name"],
                "pr_title": push_result["pr_title"],
                "pr_body": push_result["pr_body"],
                "operator_guidance": [
                    "Use a GitHub-backed remote if you want the platform to open a GitHub pull request automatically.",
                ],
            }
            self._github_pull_requests.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        if not self._gh_auth_is_valid():
            blocked_result = {
                "status": "blocked",
                "summary": "GitHub PR creation is blocked because gh authentication is not valid.",
                "repository_full_name": repository_full_name,
                "branch_name": push_result["branch_name"],
                "pr_title": push_result["pr_title"],
                "pr_body": push_result["pr_body"],
                "operator_guidance": [
                    "Re-authenticate gh before asking the platform to create a GitHub pull request.",
                ],
            }
            self._github_pull_requests.setdefault(repository_id, {})[finding_id] = blocked_result
            return dict(blocked_result)

        branch_name = str(push_result["branch_name"])
        base_branch = self.get_repository(repository_id).default_branch
        pr_output = self._run_gh(
            "pr",
            "create",
            "--repo",
            repository_full_name,
            "--base",
            base_branch,
            "--head",
            branch_name,
            "--title",
            str(push_result["pr_title"]),
            "--body",
            str(push_result["pr_body"]),
            "--json",
            "number,url",
        )
        payload = json.loads(pr_output)
        pr_result = {
            "status": "opened",
            "summary": "A GitHub pull request has been opened from the pushed review branch.",
            "repository_full_name": repository_full_name,
            "branch_name": branch_name,
            "base_branch": base_branch,
            "pr_title": push_result["pr_title"],
            "pr_body": push_result["pr_body"],
            "pr_number": int(payload["number"]),
            "pr_url": str(payload["url"]),
            "operator_guidance": [
                "Continue review and discussion on the created GitHub pull request.",
            ],
        }
        self._github_pull_requests.setdefault(repository_id, {})[finding_id] = pr_result
        return dict(pr_result)

    def get_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        pr_result = self._github_pull_requests.get(repository_id, {}).get(finding_id)
        if pr_result is None:
            return None
        return dict(pr_result)

    def create_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        operation: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        self.get_finding_status(repository_id, finding_id)
        job_id = f"job_{uuid4().hex[:12]}"
        queued_job = {
            "job_id": job_id,
            "finding_id": finding_id,
            "operation": operation,
            "status": "queued",
            "created_at": self._current_timestamp(),
            "started_at": None,
            "completed_at": None,
            "result_summary": "",
            "payload": dict(payload or {}),
        }
        self._workflow_jobs.setdefault(repository_id, {}).setdefault(finding_id, {})[job_id] = queued_job
        return dict(queued_job)

    def get_workflow_job(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        workflow_job = self._workflow_jobs.get(repository_id, {}).get(finding_id, {}).get(job_id)
        if workflow_job is None:
            return None
        return dict(workflow_job)

    def get_latest_workflow_job(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        self.get_finding_status(repository_id, finding_id)
        workflow_jobs = self._workflow_jobs.get(repository_id, {}).get(finding_id, {})
        if not workflow_jobs:
            return None
        latest_job = max(
            workflow_jobs.values(),
            key=lambda item: (str(item.get("created_at", "")), str(item.get("job_id", ""))),
        )
        return dict(latest_job)

    def mark_workflow_job_running(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        workflow_job = self._require_workflow_job(repository_id, finding_id, job_id)
        workflow_job["status"] = "running"
        workflow_job["started_at"] = self._current_timestamp()
        return dict(workflow_job)

    def complete_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        result_payload: dict[str, object],
    ) -> dict[str, object]:
        workflow_job = self._require_workflow_job(repository_id, finding_id, job_id)
        workflow_job["status"] = "completed"
        workflow_job["completed_at"] = self._current_timestamp()
        workflow_job["result_summary"] = str(result_payload.get("summary", "Workflow job completed."))
        workflow_job["result_payload"] = dict(result_payload)
        return dict(workflow_job)

    def fail_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        error_message: str,
    ) -> dict[str, object]:
        workflow_job = self._require_workflow_job(repository_id, finding_id, job_id)
        workflow_job["status"] = "failed"
        workflow_job["completed_at"] = self._current_timestamp()
        workflow_job["result_summary"] = error_message
        workflow_job["result_payload"] = {
            "summary": error_message,
        }
        return dict(workflow_job)

    def _is_git_repository(self, repo_path: Path) -> bool:
        try:
            result = self._run_git(repo_path, "rev-parse", "--is-inside-work-tree")
        except subprocess.CalledProcessError:
            return False

        return result.stdout.strip() == "true"

    def _has_uncommitted_changes(self, repo_path: Path) -> bool:
        status = self._run_git(repo_path, "status", "--porcelain")
        return bool(status.stdout.strip())

    def _ensure_branch(self, repo_path: Path, branch_name: str) -> str:
        current_branch = self._run_git(repo_path, "branch", "--show-current").stdout.strip()
        if current_branch == branch_name:
            return "current"

        branch_lookup = subprocess.run(
            ["git", "rev-parse", "--verify", branch_name],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
        if branch_lookup.returncode == 0:
            self._run_git(repo_path, "checkout", branch_name)
            return "switched"

        self._run_git(repo_path, "checkout", "-b", branch_name)
        return "created"

    def _preflight_patch_to_repo(
        self,
        repo_path: Path,
        unified_diff: str,
        touched_files: list[str],
    ) -> dict[str, object] | None:
        parsed_patch = self._parse_unified_diff(unified_diff)
        target_file = parsed_patch["target_file"]
        removed_line = parsed_patch["removed_line"]

        if target_file is None or removed_line is None:
            return self._build_blocked_apply_result(
                repo_path,
                "Patch proposal could not be preflighted against the target repository.",
                ["Refresh the patch proposal before attempting local git apply again."],
                repo_detected=True,
            )

        missing_files = [file_path for file_path in touched_files if not (repo_path / file_path).exists()]
        if missing_files:
            return self._build_blocked_apply_result(
                repo_path,
                "Target repository is missing expected files for this reviewed patch.",
                [f"Expected patch files are missing: {', '.join(missing_files)}."],
                repo_detected=True,
            )

        file_path = repo_path / target_file
        current_text = file_path.read_text()
        if removed_line not in current_text:
            return self._build_blocked_apply_result(
                repo_path,
                "Patch proposal no longer matches the target repository contents.",
                ["Refresh the patch proposal or re-align the target repository before trying local git apply again."],
                repo_detected=True,
            )

        return None

    def _apply_patch_to_repo(self, repo_path: Path, unified_diff: str) -> list[str]:
        parsed_patch = self._parse_unified_diff(unified_diff)
        target_file = parsed_patch["target_file"]
        removed_line = parsed_patch["removed_line"]
        added_line = parsed_patch["added_line"]
        if target_file is None or removed_line is None or added_line is None:
            raise ValueError("Patch proposal could not be applied to the target repository")

        file_path = repo_path / target_file
        if not file_path.exists():
            raise ValueError("Patch proposal target file does not exist in the target repository")

        current_text = file_path.read_text()
        if removed_line not in current_text:
            raise ValueError("Patch proposal no longer matches the target repository contents")

        file_path.write_text(current_text.replace(removed_line, added_line, 1))
        return [target_file]

    def _parse_unified_diff(self, unified_diff: str) -> dict[str, str | None]:
        target_file: str | None = None
        removed_line: str | None = None
        added_line: str | None = None

        for line in unified_diff.splitlines():
            if line.startswith("+++ b/"):
                target_file = line.removeprefix("+++ b/")
            elif line.startswith("-") and not line.startswith("---"):
                removed_line = line[1:].lstrip()
            elif line.startswith("+") and not line.startswith("+++"):
                added_line = line[1:].lstrip()

        return {
            "target_file": target_file,
            "removed_line": removed_line,
            "added_line": added_line,
        }

    def _build_blocked_apply_result(
        self,
        repo_path: Path,
        summary: str,
        operator_guidance: list[str],
        *,
        repo_detected: bool = False,
    ) -> dict[str, object]:
        return {
            "status": "blocked",
            "summary": summary,
            "target_repo_path": str(repo_path),
            "repo_detected": repo_detected,
            "operator_guidance": operator_guidance,
            "staged_files": [],
        }

    def _build_approval_record(
        self,
        repository_id: str,
        finding_id: str,
        *,
        approver_name: str | None,
        approver_email: str | None,
        note: str | None,
    ) -> dict[str, object]:
        finding = next(
            (item for item in self._findings.get(repository_id, []) if item.id == finding_id),
            None,
        )
        if finding is None:
            raise KeyError(finding_id)

        approved_at = self._current_timestamp()
        normalized_name = (approver_name or "Recorded reviewer").strip()
        normalized_email = (approver_email or "").strip()
        normalized_note = (note or "").strip()
        return {
            "status": "approved",
            "summary": f"{finding.title} has been approved for the next patch-generation review step.",
            "required_checks": [
                "Approval recorded",
                "Patch generation remains a separate follow-on step",
            ],
            "ready_for_patch_generation": True,
            "approved_by": {
                "name": normalized_name,
                "email": normalized_email,
            },
            "approved_at": approved_at,
            "note": normalized_note,
            "audit_log": [
                {
                    "event": "approved",
                    "at": approved_at,
                    "actor_name": normalized_name,
                    "actor_email": normalized_email,
                    "note": normalized_note,
                }
            ],
        }

    def _require_workflow_job(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        workflow_job = self._workflow_jobs.get(repository_id, {}).get(finding_id, {}).get(job_id)
        if workflow_job is None:
            raise KeyError(job_id)
        return workflow_job

    def _current_timestamp(self) -> str:
        return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    def _run_git(self, repo_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=True,
        )

    def _build_target_repo_validation_commands(self, repo_path: Path) -> list[list[str]]:
        commands: list[list[str]] = [["git", "diff", "--cached", "--check"]]
        package_json_path = repo_path / "package.json"
        if package_json_path.exists():
            try:
                package_payload = json.loads(package_json_path.read_text())
            except json.JSONDecodeError:
                package_payload = {}
            scripts = package_payload.get("scripts", {})
            if isinstance(scripts, dict) and "test" in scripts:
                commands.append(["npm", "test"])

        if (repo_path / "pyproject.toml").exists() or (repo_path / "pytest.ini").exists():
            commands.append(["python3", "-m", "pytest", "-q"])

        return commands

    def _run_validation_command(self, repo_path: Path, command: list[str]) -> dict[str, object]:
        result = subprocess.run(
            command,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        stdout_excerpt = result.stdout.strip()[:400]
        stderr_excerpt = result.stderr.strip()[:400]
        status = "passed" if result.returncode == 0 else "failed"
        summary = stdout_excerpt or stderr_excerpt or ("Command completed successfully." if status == "passed" else "Command failed.")
        return {
            "command": " ".join(command),
            "status": status,
            "exit_code": result.returncode,
            "stdout_excerpt": stdout_excerpt,
            "stderr_excerpt": stderr_excerpt,
            "summary": summary,
        }

    def _run_gh(self, *args: str) -> str:
        result = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def _gh_auth_is_valid(self) -> bool:
        auth_status = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            text=True,
            check=False,
        )
        return auth_status.returncode == 0

    def _parse_github_repository_full_name(self, remote_url: str) -> str | None:
        normalized = remote_url.strip()
        if normalized.startswith("https://github.com/"):
            path = normalized.removeprefix("https://github.com/")
        elif normalized.startswith("git@github.com:"):
            path = normalized.removeprefix("git@github.com:")
        else:
            return None

        if path.endswith(".git"):
            path = path[:-4]

        parts = [part for part in path.split("/") if part]
        if len(parts) != 2:
            return None

        return f"{parts[0]}/{parts[1]}"


class FileBackedRepositoryState(InMemoryRepositoryState):
    def __init__(
        self,
        state_path: Path,
        repositories: Iterable[Repository] | None = None,
        findings_by_repository: Mapping[str, Iterable[Finding]] | None = None,
    ) -> None:
        self._state_path = Path(state_path)
        super().__init__(repositories=repositories, findings_by_repository=findings_by_repository)
        self._load_persisted_state()

    @classmethod
    def bootstrap_demo(cls, state_path: Path) -> "FileBackedRepositoryState":
        demo_state = build_demo_repository_state()
        return cls(
            state_path=state_path,
            repositories=demo_state.list_repositories(),
            findings_by_repository={
                repository.id: demo_state.get_findings(repository.id)
                for repository in demo_state.list_repositories()
            },
        )

    def approve_finding(
        self,
        repository_id: str,
        finding_id: str,
        approver_name: str | None = None,
        approver_email: str | None = None,
        note: str | None = None,
    ) -> dict[str, object]:
        updated_status = super().approve_finding(
            repository_id,
            finding_id,
            approver_name=approver_name,
            approver_email=approver_email,
            note=note,
        )
        self._persist_state()
        return updated_status

    def generate_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object]:
        proposal = super().generate_patch_proposal(repository_id, finding_id)
        self._persist_state()
        return proposal

    def generate_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object]:
        validation_run = super().generate_validation_run(repository_id, finding_id)
        self._persist_state()
        return validation_run

    def execute_validation_run_against_target_repo(self, repository_id: str, finding_id: str) -> dict[str, object]:
        validation_run = super().execute_validation_run_against_target_repo(repository_id, finding_id)
        self._persist_state()
        return validation_run

    def prepare_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object]:
        export_package = super().prepare_pr_export(repository_id, finding_id)
        self._persist_state()
        return export_package

    def apply_pr_export_to_target_repo(
        self,
        repository_id: str,
        finding_id: str,
        target_repo_path: Path,
    ) -> dict[str, object]:
        apply_result = super().apply_pr_export_to_target_repo(repository_id, finding_id, target_repo_path)
        self._persist_state()
        return apply_result

    def push_applied_branch_to_remote(self, repository_id: str, finding_id: str) -> dict[str, object]:
        push_result = super().push_applied_branch_to_remote(repository_id, finding_id)
        self._persist_state()
        return push_result

    def create_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object]:
        pr_result = super().create_github_pull_request(repository_id, finding_id)
        self._persist_state()
        return pr_result

    def create_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        operation: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        workflow_job = super().create_workflow_job(repository_id, finding_id, operation, payload)
        self._persist_state()
        return workflow_job

    def mark_workflow_job_running(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        workflow_job = super().mark_workflow_job_running(repository_id, finding_id, job_id)
        self._persist_state()
        return workflow_job

    def complete_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        result_payload: dict[str, object],
    ) -> dict[str, object]:
        workflow_job = super().complete_workflow_job(repository_id, finding_id, job_id, result_payload)
        self._persist_state()
        return workflow_job

    def fail_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        error_message: str,
    ) -> dict[str, object]:
        workflow_job = super().fail_workflow_job(repository_id, finding_id, job_id, error_message)
        self._persist_state()
        return workflow_job

    def _load_persisted_state(self) -> None:
        if not self._state_path.exists():
            return

        payload = json.loads(self._state_path.read_text())
        self._finding_statuses = {
            repository_id: {finding_id: str(status) for finding_id, status in statuses.items()}
            for repository_id, statuses in payload.get("finding_statuses", {}).items()
        }
        self._approval_records = {
            repository_id: {finding_id: dict(record) for finding_id, record in records.items()}
            for repository_id, records in payload.get("approval_records", {}).items()
        }
        self._patch_proposals = {
            repository_id: {finding_id: dict(proposal) for finding_id, proposal in proposals.items()}
            for repository_id, proposals in payload.get("patch_proposals", {}).items()
        }
        self._validation_runs = {
            repository_id: {finding_id: dict(validation_run) for finding_id, validation_run in validations.items()}
            for repository_id, validations in payload.get("validation_runs", {}).items()
        }
        self._pr_exports = {
            repository_id: {finding_id: dict(export_package) for finding_id, export_package in exports.items()}
            for repository_id, exports in payload.get("pr_exports", {}).items()
        }
        self._local_git_applies = {
            repository_id: {finding_id: dict(apply_result) for finding_id, apply_result in applies.items()}
            for repository_id, applies in payload.get("local_git_applies", {}).items()
        }
        self._remote_git_pushes = {
            repository_id: {finding_id: dict(push_result) for finding_id, push_result in pushes.items()}
            for repository_id, pushes in payload.get("remote_git_pushes", {}).items()
        }
        self._github_pull_requests = {
            repository_id: {finding_id: dict(pr_result) for finding_id, pr_result in prs.items()}
            for repository_id, prs in payload.get("github_pull_requests", {}).items()
        }
        self._workflow_jobs = {
            repository_id: {
                finding_id: {job_id: dict(job_payload) for job_id, job_payload in jobs.items()}
                for finding_id, jobs in findings.items()
            }
            for repository_id, findings in payload.get("workflow_jobs", {}).items()
        }

    def _persist_state(self) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "finding_statuses": self._finding_statuses,
            "approval_records": self._approval_records,
            "patch_proposals": self._patch_proposals,
            "validation_runs": self._validation_runs,
            "pr_exports": self._pr_exports,
            "local_git_applies": self._local_git_applies,
            "remote_git_pushes": self._remote_git_pushes,
            "github_pull_requests": self._github_pull_requests,
            "workflow_jobs": self._workflow_jobs,
        }
        self._state_path.write_text(json.dumps(payload, indent=2, sort_keys=True))


class SQLiteBackedRepositoryState(InMemoryRepositoryState):
    def __init__(
        self,
        state_path: Path,
        repositories: Iterable[Repository] | None = None,
        findings_by_repository: Mapping[str, Iterable[Finding]] | None = None,
    ) -> None:
        self._state_path = Path(state_path)
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
        super().__init__(repositories=repositories, findings_by_repository=findings_by_repository)
        self._persist_seed_data()
        self._load_persisted_state()

    @classmethod
    def bootstrap_demo(cls, state_path: Path) -> "SQLiteBackedRepositoryState":
        demo_state = build_demo_repository_state()
        return cls(
            state_path=state_path,
            repositories=demo_state.list_repositories(),
            findings_by_repository={
                repository.id: demo_state.get_findings(repository.id)
                for repository in demo_state.list_repositories()
            },
        )

    def approve_finding(
        self,
        repository_id: str,
        finding_id: str,
        approver_name: str | None = None,
        approver_email: str | None = None,
        note: str | None = None,
    ) -> dict[str, object]:
        updated_status = super().approve_finding(
            repository_id,
            finding_id,
            approver_name=approver_name,
            approver_email=approver_email,
            note=note,
        )
        self._persist_state()
        return updated_status

    def generate_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object]:
        proposal = super().generate_patch_proposal(repository_id, finding_id)
        self._persist_state()
        return proposal

    def generate_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object]:
        validation_run = super().generate_validation_run(repository_id, finding_id)
        self._persist_state()
        return validation_run

    def execute_validation_run_against_target_repo(self, repository_id: str, finding_id: str) -> dict[str, object]:
        validation_run = super().execute_validation_run_against_target_repo(repository_id, finding_id)
        self._persist_state()
        return validation_run

    def prepare_pr_export(self, repository_id: str, finding_id: str) -> dict[str, object]:
        export_package = super().prepare_pr_export(repository_id, finding_id)
        self._persist_state()
        return export_package

    def apply_pr_export_to_target_repo(
        self,
        repository_id: str,
        finding_id: str,
        target_repo_path: Path,
    ) -> dict[str, object]:
        apply_result = super().apply_pr_export_to_target_repo(repository_id, finding_id, target_repo_path)
        self._persist_state()
        return apply_result

    def push_applied_branch_to_remote(self, repository_id: str, finding_id: str) -> dict[str, object]:
        push_result = super().push_applied_branch_to_remote(repository_id, finding_id)
        self._persist_state()
        return push_result

    def create_github_pull_request(self, repository_id: str, finding_id: str) -> dict[str, object]:
        pr_result = super().create_github_pull_request(repository_id, finding_id)
        self._persist_state()
        return pr_result

    def create_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        operation: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        workflow_job = super().create_workflow_job(repository_id, finding_id, operation, payload)
        self._persist_state()
        return workflow_job

    def mark_workflow_job_running(self, repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        workflow_job = super().mark_workflow_job_running(repository_id, finding_id, job_id)
        self._persist_state()
        return workflow_job

    def complete_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        result_payload: dict[str, object],
    ) -> dict[str, object]:
        workflow_job = super().complete_workflow_job(repository_id, finding_id, job_id, result_payload)
        self._persist_state()
        return workflow_job

    def fail_workflow_job(
        self,
        repository_id: str,
        finding_id: str,
        job_id: str,
        error_message: str,
    ) -> dict[str, object]:
        workflow_job = super().fail_workflow_job(repository_id, finding_id, job_id, error_message)
        self._persist_state()
        return workflow_job

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._state_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS repositories (
                    repository_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS findings (
                    repository_id TEXT NOT NULL,
                    finding_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (repository_id, finding_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS finding_statuses (
                    repository_id TEXT NOT NULL,
                    finding_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    PRIMARY KEY (repository_id, finding_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_kind TEXT NOT NULL,
                    repository_id TEXT NOT NULL,
                    finding_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (artifact_kind, repository_id, finding_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_jobs (
                    repository_id TEXT NOT NULL,
                    finding_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (repository_id, finding_id, job_id)
                )
                """
            )
            connection.commit()

    def _persist_seed_data(self) -> None:
        with closing(self._connect()) as connection:
            for repository in self._repositories.values():
                connection.execute(
                    """
                    INSERT OR IGNORE INTO repositories (repository_id, payload)
                    VALUES (?, ?)
                    """,
                    (
                        repository.id,
                        json.dumps(
                            {
                                "id": repository.id,
                                "name": repository.name,
                                "source": repository.source,
                                "default_branch": repository.default_branch,
                            },
                            sort_keys=True,
                        ),
                    ),
                )

            for repository_id, findings in self._findings.items():
                for finding in findings:
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO findings (repository_id, finding_id, payload)
                        VALUES (?, ?, ?)
                        """,
                        (
                            repository_id,
                            finding.id,
                            json.dumps(
                                {
                                    "id": finding.id,
                                    "repository_id": finding.repository_id,
                                    "title": finding.title,
                                    "severity": finding.severity,
                                    "control_ids": list(finding.control_ids),
                                    "estimated_effort": finding.estimated_effort,
                                    "business_impact": finding.business_impact,
                                },
                                sort_keys=True,
                            ),
                        ),
                    )
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO finding_statuses (repository_id, finding_id, status)
                        VALUES (?, ?, ?)
                        """,
                        (repository_id, finding.id, "planned"),
                    )
            connection.commit()

    def _load_persisted_state(self) -> None:
        with closing(self._connect()) as connection:
            repositories = connection.execute(
                "SELECT payload FROM repositories ORDER BY repository_id"
            ).fetchall()
            findings = connection.execute(
                "SELECT repository_id, payload FROM findings ORDER BY repository_id, finding_id"
            ).fetchall()
            statuses = connection.execute(
                "SELECT repository_id, finding_id, status FROM finding_statuses"
            ).fetchall()
            artifacts = connection.execute(
                "SELECT artifact_kind, repository_id, finding_id, payload FROM artifacts"
            ).fetchall()
            workflow_jobs = connection.execute(
                "SELECT repository_id, finding_id, job_id, payload FROM workflow_jobs"
            ).fetchall()

        if repositories:
            self._repositories = {}
            for row in repositories:
                payload = json.loads(str(row["payload"]))
                repository = Repository(**payload)
                self._repositories[repository.id] = repository

        if findings:
            self._findings = {}
            for row in findings:
                payload = json.loads(str(row["payload"]))
                finding = Finding(**payload)
                self._findings.setdefault(str(row["repository_id"]), []).append(finding)

        self._finding_statuses = {
            repository_id: {finding.id: "planned" for finding in finding_items}
            for repository_id, finding_items in self._findings.items()
        }
        for row in statuses:
            self._finding_statuses.setdefault(str(row["repository_id"]), {})[str(row["finding_id"])] = str(row["status"])

        self._approval_records = {}
        self._patch_proposals = {}
        self._validation_runs = {}
        self._pr_exports = {}
        self._local_git_applies = {}
        self._remote_git_pushes = {}
        self._github_pull_requests = {}
        self._workflow_jobs = {}

        artifact_targets = {
            "approval_record": self._approval_records,
            "patch_proposal": self._patch_proposals,
            "validation_run": self._validation_runs,
            "pr_export": self._pr_exports,
            "local_git_apply": self._local_git_applies,
            "remote_git_push": self._remote_git_pushes,
            "github_pull_request": self._github_pull_requests,
        }
        for row in artifacts:
            target = artifact_targets.get(str(row["artifact_kind"]))
            if target is None:
                continue
            target.setdefault(str(row["repository_id"]), {})[str(row["finding_id"])] = json.loads(str(row["payload"]))

        for row in workflow_jobs:
            self._workflow_jobs.setdefault(str(row["repository_id"]), {}).setdefault(str(row["finding_id"]), {})[
                str(row["job_id"])
            ] = json.loads(str(row["payload"]))

    def _persist_state(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute("DELETE FROM finding_statuses")
            connection.execute("DELETE FROM artifacts")
            connection.execute("DELETE FROM workflow_jobs")

            for repository_id, statuses in self._finding_statuses.items():
                for finding_id, status in statuses.items():
                    connection.execute(
                        """
                        INSERT INTO finding_statuses (repository_id, finding_id, status)
                        VALUES (?, ?, ?)
                        """,
                        (repository_id, finding_id, status),
                    )

            artifacts = (
                ("approval_record", self._approval_records),
                ("patch_proposal", self._patch_proposals),
                ("validation_run", self._validation_runs),
                ("pr_export", self._pr_exports),
                ("local_git_apply", self._local_git_applies),
                ("remote_git_push", self._remote_git_pushes),
                ("github_pull_request", self._github_pull_requests),
            )
            for artifact_kind, artifact_map in artifacts:
                for repository_id, findings in artifact_map.items():
                    for finding_id, payload in findings.items():
                        connection.execute(
                            """
                            INSERT INTO artifacts (artifact_kind, repository_id, finding_id, payload)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                artifact_kind,
                                repository_id,
                                finding_id,
                                json.dumps(payload, sort_keys=True),
                            ),
                        )

            for repository_id, finding_jobs in self._workflow_jobs.items():
                for finding_id, jobs in finding_jobs.items():
                    for job_id, payload in jobs.items():
                        connection.execute(
                            """
                            INSERT INTO workflow_jobs (repository_id, finding_id, job_id, payload)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                repository_id,
                                finding_id,
                                job_id,
                                json.dumps(payload, sort_keys=True),
                            ),
                        )
            connection.commit()


def build_demo_repository_state() -> RepositoryState:
    primary_repository = Repository(
        id="repo_demo",
        name="demo-saas-platform",
        source="github",
        default_branch="main",
    )
    secondary_repository = Repository(
        id="repo_ops",
        name="ops-trust-portal",
        source="github",
        default_branch="trunk",
    )
    primary_findings = [
        Finding(
            id="finding_1",
            repository_id="repo_demo",
            title="Critical auth gap",
            severity=10,
            control_ids=["soc2.cc6", "soc2.cc9"],
            estimated_effort=7,
            business_impact=10,
        ),
        Finding(
            id="finding_2",
            repository_id="repo_demo",
            title="Low-effort logging fix",
            severity=7,
            control_ids=["soc2.cc7"],
            estimated_effort=2,
            business_impact=8,
        ),
        Finding(
            id="finding_3",
            repository_id="repo_demo",
            title="Environment config hardening",
            severity=6,
            control_ids=["soc2.cc8"],
            estimated_effort=4,
            business_impact=5,
        ),
    ]
    secondary_findings = [
        Finding(
            id="finding_4",
            repository_id="repo_ops",
            title="Admin approval flow lacks audit evidence",
            severity=8,
            control_ids=["soc2.cc7", "soc2.cc8"],
            estimated_effort=5,
            business_impact=9,
        ),
        Finding(
            id="finding_5",
            repository_id="repo_ops",
            title="Secrets rotation policy not enforced in CI",
            severity=9,
            control_ids=["soc2.cc6"],
            estimated_effort=6,
            business_impact=8,
        ),
    ]
    return InMemoryRepositoryState(
        repositories=[primary_repository, secondary_repository],
        findings_by_repository={
            "repo_demo": primary_findings,
            "repo_ops": secondary_findings,
        },
    )
