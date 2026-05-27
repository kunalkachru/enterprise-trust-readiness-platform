import json
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Protocol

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

    def approve_finding(self, repository_id: str, finding_id: str) -> str:
        ...

    def generate_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_patch_proposal(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
        ...

    def generate_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object]:
        ...

    def get_validation_run(self, repository_id: str, finding_id: str) -> dict[str, object] | None:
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
        self._patch_proposals: dict[str, dict[str, dict[str, object]]] = {}
        self._validation_runs: dict[str, dict[str, dict[str, object]]] = {}
        self._pr_exports: dict[str, dict[str, dict[str, object]]] = {}
        self._local_git_applies: dict[str, dict[str, dict[str, object]]] = {}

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

    def approve_finding(self, repository_id: str, finding_id: str) -> str:
        current_status = self.get_finding_status(repository_id, finding_id)

        if not can_transition("finding", current_status, "approved"):
            return current_status

        self._finding_statuses.setdefault(repository_id, {})[finding_id] = "approved"
        return "approved"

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

        validation_run = {
            "finding_id": finding_id,
            "status": "success",
            "summary": "Validation checks passed for the generated patch proposal.",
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

    def _run_git(self, repo_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=True,
        )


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

    def approve_finding(self, repository_id: str, finding_id: str) -> str:
        updated_status = super().approve_finding(repository_id, finding_id)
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

    def _load_persisted_state(self) -> None:
        if not self._state_path.exists():
            return

        payload = json.loads(self._state_path.read_text())
        self._finding_statuses = {
            repository_id: {finding_id: str(status) for finding_id, status in statuses.items()}
            for repository_id, statuses in payload.get("finding_statuses", {}).items()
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

    def _persist_state(self) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "finding_statuses": self._finding_statuses,
            "patch_proposals": self._patch_proposals,
            "validation_runs": self._validation_runs,
            "pr_exports": self._pr_exports,
            "local_git_applies": self._local_git_applies,
        }
        self._state_path.write_text(json.dumps(payload, indent=2, sort_keys=True))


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
