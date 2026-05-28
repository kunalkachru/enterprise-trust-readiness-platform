import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.models import Finding, Repository
from etrp.services.repository_state import (
    FileBackedRepositoryState,
    InMemoryRepositoryState,
    SQLiteBackedRepositoryState,
    build_demo_repository_state,
)


class RepositoryStateTests(unittest.TestCase):
    def _init_committed_repo(self, repo_path: Path) -> Path:
        subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
        subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
        source_path = repo_path / "src"
        source_path.mkdir()
        (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
        (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
        subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
        subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
        return source_path

    def test_seed_repository_exposes_findings_and_summary_inputs(self) -> None:
        state = build_demo_repository_state()

        repositories = state.list_repositories()
        repository = state.get_repository("repo_demo")
        findings = state.get_findings("repo_demo")
        secondary_repository = state.get_repository("repo_ops")
        secondary_findings = state.get_findings("repo_ops")

        self.assertEqual(len(repositories), 2)
        self.assertEqual(repository.id, "repo_demo")
        self.assertEqual(repository.name, "demo-saas-platform")
        self.assertGreaterEqual(len(findings), 3)
        self.assertEqual(secondary_repository.default_branch, "trunk")
        self.assertGreaterEqual(len(secondary_findings), 2)

    def test_in_memory_state_supports_explicit_seed_data_and_copy_safe_reads(self) -> None:
        repository = Repository(
            id="repo_seeded",
            name="seeded-repo",
            source="upload",
            default_branch="trunk",
        )
        finding = Finding(
            id="finding_seeded",
            repository_id="repo_seeded",
            title="Seeded gap",
            severity=8,
            control_ids=["soc2.cc1"],
            estimated_effort=3,
            business_impact=9,
        )
        state = InMemoryRepositoryState(
            repositories=[repository],
            findings_by_repository={"repo_seeded": [finding]},
        )

        repositories = state.list_repositories()
        findings = state.get_findings("repo_seeded")
        repositories[0] = replace(repositories[0], name="mutated")
        findings.append(
            Finding(
                id="finding_mutated",
                repository_id="repo_seeded",
                title="Mutated gap",
                severity=1,
                control_ids=[],
                estimated_effort=1,
                business_impact=1,
            )
        )

        self.assertEqual(state.get_repository("repo_seeded").name, "seeded-repo")
        self.assertEqual(len(state.get_findings("repo_seeded")), 1)

    def test_in_memory_state_tracks_finding_approval_status(self) -> None:
        state = build_demo_repository_state()

        self.assertEqual(state.get_finding_status("repo_demo", "finding_1"), "planned")

        updated_status = state.approve_finding(
            "repo_demo",
            "finding_1",
            approver_name="Kunal Kachru",
            approver_email="kunalkachru23@gmail.com",
            note="Reviewed for ownership, rollback, and evidence impact.",
        )

        self.assertEqual(updated_status["status"], "approved")
        self.assertEqual(updated_status["approved_by"]["name"], "Kunal Kachru")
        self.assertEqual(updated_status["approved_by"]["email"], "kunalkachru23@gmail.com")
        self.assertIn("ownership", updated_status["note"].lower())
        self.assertEqual(updated_status["audit_log"][0]["event"], "approved")
        self.assertEqual(state.get_finding_status("repo_demo", "finding_1"), "approved")

    def test_in_memory_state_generates_patch_proposal_after_approval(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")

        proposal = state.generate_patch_proposal("repo_demo", "finding_1")

        self.assertEqual(proposal["finding_id"], "finding_1")
        self.assertEqual(proposal["status"], "generated")
        self.assertIn("diff --git", proposal["unified_diff"])
        self.assertEqual(state.get_finding_status("repo_demo", "finding_1"), "patch_generated")

    def test_in_memory_state_generates_validation_run_after_patch_generation(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")

        validation_run = state.generate_validation_run("repo_demo", "finding_1")

        self.assertEqual(validation_run["finding_id"], "finding_1")
        self.assertEqual(validation_run["status"], "success")
        self.assertEqual(validation_run["checks"][0]["status"], "passed")
        self.assertEqual(validation_run["execution_mode"], "proposal_review")
        self.assertEqual(validation_run["history"][0]["execution_mode"], "proposal_review")
        self.assertEqual(state.get_finding_status("repo_demo", "finding_1"), "validated")

    def test_in_memory_state_executes_target_repo_validation_after_local_apply(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            (repo_path / "package.json").write_text(
                '{"name":"target-repo","private":true,"scripts":{"test":"node -e \\"console.log(\\\'repo validation ok\\\')\\""}}\n'
            )
            subprocess.run(["git", "add", "package.json"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "add package test"], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            validation_run = state.execute_validation_run_against_target_repo("repo_demo", "finding_1")

            self.assertEqual(validation_run["status"], "success")
            self.assertEqual(validation_run["execution_mode"], "target_repo")
            self.assertEqual(validation_run["target_repo_path"], str(repo_path))
            self.assertEqual(validation_run["command_results"][0]["status"], "passed")
            self.assertGreaterEqual(len(validation_run["history"]), 2)

    def test_in_memory_state_blocks_target_repo_validation_without_local_apply(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")

        validation_run = state.execute_validation_run_against_target_repo("repo_demo", "finding_1")

        self.assertEqual(validation_run["status"], "blocked")
        self.assertIn("local git apply", validation_run["summary"].lower())
        self.assertEqual(validation_run["execution_mode"], "target_repo")

    def test_in_memory_state_appends_target_repo_validation_history_on_rerun(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            (repo_path / "package.json").write_text(
                '{"name":"target-repo","private":true,"scripts":{"test":"node -e \\"console.log(\\\'repo validation ok\\\')\\""}}\n'
            )
            subprocess.run(["git", "add", "package.json"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "add package test"], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            first_run = state.execute_validation_run_against_target_repo("repo_demo", "finding_1")
            second_run = state.execute_validation_run_against_target_repo("repo_demo", "finding_1")

            self.assertEqual(first_run["status"], "success")
            self.assertEqual(second_run["status"], "success")
            self.assertGreaterEqual(len(second_run["history"]), 3)

    def test_in_memory_state_tracks_async_workflow_job_lifecycle(self) -> None:
        state = build_demo_repository_state()

        queued_job = state.create_workflow_job("repo_demo", "finding_1", "target_repo_validation")
        running_job = state.mark_workflow_job_running("repo_demo", "finding_1", str(queued_job["job_id"]))
        completed_job = state.complete_workflow_job(
            "repo_demo",
            "finding_1",
            str(queued_job["job_id"]),
            {"summary": "Repository validation checks passed against the staged target repository."},
        )

        self.assertEqual(queued_job["status"], "queued")
        self.assertEqual(running_job["status"], "running")
        self.assertEqual(completed_job["status"], "completed")
        self.assertIn("Repository validation checks passed", completed_job["result_summary"])
        self.assertEqual(state.get_latest_workflow_job("repo_demo", "finding_1")["job_id"], queued_job["job_id"])

    def test_in_memory_state_prepares_pr_export_after_validation(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")

        export_package = state.prepare_pr_export("repo_demo", "finding_1")

        self.assertEqual(export_package["finding_id"], "finding_1")
        self.assertEqual(export_package["status"], "prepared")
        self.assertIn("branch_name", export_package)
        self.assertIn("pr_body", export_package)
        self.assertIn("unified_diff", export_package)

    def test_in_memory_state_blocks_local_git_apply_when_target_path_is_not_a_repo(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", Path(temp_dir))

        self.assertEqual(apply_result["status"], "blocked")
        self.assertIn("not a git repository", apply_result["summary"].lower())
        self.assertFalse(apply_result["repo_detected"])
        self.assertEqual(apply_result["target_repo_path"], temp_dir)

    def test_in_memory_state_applies_pr_export_to_real_git_repo_and_stages_changes(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            source_path = self._init_committed_repo(repo_path)

            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            git_status = subprocess.run(
                ["git", "status", "--short"],
                cwd=repo_path,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertEqual(apply_result["status"], "staged")
            self.assertTrue(apply_result["repo_detected"])
            self.assertEqual(apply_result["branch_name"], "codex/finding-auth-sso")
            self.assertEqual(apply_result["branch_status"], "created")
            self.assertIn("src/auth.ts", apply_result["staged_files"])
            self.assertIn("Review the staged changes", apply_result["operator_guidance"][0])
            self.assertIn("src/auth.ts", git_status.stdout)
            self.assertEqual((source_path / "auth.ts").read_text(), "enforceSsoPolicy();\n")

    def test_in_memory_state_blocks_local_git_apply_for_dirty_working_tree(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            source_path = self._init_committed_repo(repo_path)
            (source_path / "auth.ts").write_text("locally edited without commit\n")

            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            self.assertEqual(apply_result["status"], "blocked")
            self.assertIn("uncommitted changes", apply_result["summary"].lower())
            self.assertIn("commit or stash", apply_result["operator_guidance"][0].lower())

    def test_in_memory_state_reports_when_existing_export_branch_is_reused(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            source_path = self._init_committed_repo(repo_path)
            subprocess.run(["git", "checkout", "-b", "codex/finding-auth-sso"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "checkout", "-b", "temp-branch"], cwd=repo_path, check=True, capture_output=True, text=True)

            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            self.assertEqual(apply_result["status"], "staged")
            self.assertEqual(apply_result["branch_status"], "switched")
            self.assertEqual((source_path / "auth.ts").read_text(), "enforceSsoPolicy();\n")

    def test_in_memory_state_blocks_when_target_repo_is_missing_expected_patch_file(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)

            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            self.assertEqual(apply_result["status"], "blocked")
            self.assertIn("missing expected files", apply_result["summary"].lower())
            self.assertIn("src/auth.ts", apply_result["operator_guidance"][0])

    def test_in_memory_state_blocks_when_patch_preflight_no_longer_matches_target_contents(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            source_path = self._init_committed_repo(repo_path)
            (source_path / "auth.ts").write_text("something completely different\n")
            subprocess.run(["git", "add", "src/auth.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "drift target file"], cwd=repo_path, check=True, capture_output=True, text=True)

            apply_result = state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            self.assertEqual(apply_result["status"], "blocked")
            self.assertIn("no longer matches", apply_result["summary"].lower())
            self.assertIn("refresh the patch proposal", apply_result["operator_guidance"][0].lower())

    def test_file_backed_state_persists_generated_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"

            first_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")

            second_state = FileBackedRepositoryState.bootstrap_demo(state_path)

            self.assertEqual(second_state.get_finding_status("repo_demo", "finding_1"), "validated")
            self.assertEqual(second_state.get_patch_proposal("repo_demo", "finding_1")["status"], "generated")
            self.assertEqual(second_state.get_validation_run("repo_demo", "finding_1")["status"], "success")
            self.assertEqual(second_state.get_pr_export("repo_demo", "finding_1")["status"], "prepared")

    def test_file_backed_state_persists_local_git_apply_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)

            first_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")
            first_state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            second_state = FileBackedRepositoryState.bootstrap_demo(state_path)

            self.assertEqual(second_state.get_local_git_apply("repo_demo", "finding_1")["status"], "staged")
            self.assertEqual(
                second_state.get_local_git_apply("repo_demo", "finding_1")["target_repo_path"],
                str(repo_path),
            )

    def test_file_backed_state_persists_workflow_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"

            first_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            queued_job = first_state.create_workflow_job("repo_demo", "finding_1", "remote_git_push")
            first_state.mark_workflow_job_running("repo_demo", "finding_1", str(queued_job["job_id"]))
            first_state.complete_workflow_job(
                "repo_demo",
                "finding_1",
                str(queued_job["job_id"]),
                {"summary": "The reviewed branch has been committed locally and pushed to the configured remote."},
            )

            second_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            latest_job = second_state.get_latest_workflow_job("repo_demo", "finding_1")

            self.assertIsNotNone(latest_job)
            self.assertEqual(latest_job["status"], "completed")
            self.assertEqual(latest_job["operation"], "remote_git_push")

    def test_in_memory_state_blocks_remote_push_when_no_remote_is_configured(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            push_result = state.push_applied_branch_to_remote("repo_demo", "finding_1")

            self.assertEqual(push_result["status"], "blocked")
            self.assertIn("no remote named", push_result["summary"].lower())
            self.assertIn("configure a git remote", push_result["operator_guidance"][0].lower())

    def test_in_memory_state_commits_and_pushes_applied_branch_to_remote(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            remote_path = Path(temp_dir) / "remote.git"
            subprocess.run(["git", "init", "--bare", str(remote_path)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)

            push_result = state.push_applied_branch_to_remote("repo_demo", "finding_1")
            remote_refs = subprocess.run(
                ["git", "ls-remote", "--heads", str(remote_path)],
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertEqual(push_result["status"], "pushed")
            self.assertEqual(push_result["remote_name"], "origin")
            self.assertEqual(push_result["branch_name"], "codex/finding-auth-sso")
            self.assertIn("codex/finding-auth-sso", remote_refs.stdout)
            self.assertIn("pr_title", push_result)

    def test_file_backed_state_persists_remote_push_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            remote_path = Path(temp_dir) / "remote.git"
            subprocess.run(["git", "init", "--bare", str(remote_path)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo_path, check=True, capture_output=True, text=True)

            first_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")
            first_state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            first_state.push_applied_branch_to_remote("repo_demo", "finding_1")

            second_state = FileBackedRepositoryState.bootstrap_demo(state_path)

            self.assertEqual(second_state.get_remote_git_push("repo_demo", "finding_1")["status"], "pushed")

    def test_file_backed_state_persists_approval_identity_and_audit_log(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"

            first_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding(
                "repo_demo",
                "finding_1",
                approver_name="Kunal Kachru",
                approver_email="kunalkachru23@gmail.com",
                note="Approved after reviewing evidence and rollback scope.",
            )

            second_state = FileBackedRepositoryState.bootstrap_demo(state_path)
            approval_record = second_state.get_approval_record("repo_demo", "finding_1")

            self.assertIsNotNone(approval_record)
            self.assertEqual(approval_record["approved_by"]["email"], "kunalkachru23@gmail.com")
            self.assertEqual(approval_record["audit_log"][0]["event"], "approved")

    def test_sqlite_backed_state_persists_generated_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.sqlite3"

            first_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")

            second_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)

            self.assertEqual(second_state.get_finding_status("repo_demo", "finding_1"), "validated")
            self.assertEqual(second_state.get_patch_proposal("repo_demo", "finding_1")["status"], "generated")
            self.assertEqual(second_state.get_validation_run("repo_demo", "finding_1")["status"], "success")
            self.assertEqual(second_state.get_pr_export("repo_demo", "finding_1")["status"], "prepared")

    def test_sqlite_backed_state_persists_target_repo_validation_history(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.sqlite3"
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            (repo_path / "package.json").write_text(
                '{"name":"target-repo","private":true,"scripts":{"test":"node -e \\"console.log(\\\'repo validation ok\\\')\\""}}\n'
            )
            subprocess.run(["git", "add", "package.json"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "add package test"], cwd=repo_path, check=True, capture_output=True, text=True)

            first_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")
            first_state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            first_state.execute_validation_run_against_target_repo("repo_demo", "finding_1")

            second_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            validation_run = second_state.get_validation_run("repo_demo", "finding_1")

            self.assertEqual(validation_run["execution_mode"], "target_repo")
            self.assertGreaterEqual(len(validation_run["history"]), 2)

    def test_sqlite_backed_state_persists_workflow_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.sqlite3"

            first_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            queued_job = first_state.create_workflow_job("repo_demo", "finding_1", "github_pull_request")
            first_state.mark_workflow_job_running("repo_demo", "finding_1", str(queued_job["job_id"]))
            first_state.fail_workflow_job(
                "repo_demo",
                "finding_1",
                str(queued_job["job_id"]),
                "GitHub PR creation is blocked because gh authentication is not valid.",
            )

            second_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            latest_job = second_state.get_latest_workflow_job("repo_demo", "finding_1")

            self.assertIsNotNone(latest_job)
            self.assertEqual(latest_job["status"], "failed")
            self.assertEqual(latest_job["operation"], "github_pull_request")

    def test_sqlite_backed_state_persists_remote_and_github_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.sqlite3"

            first_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding("repo_demo", "finding_1")
            first_state.generate_patch_proposal("repo_demo", "finding_1")
            first_state.generate_validation_run("repo_demo", "finding_1")
            first_state.prepare_pr_export("repo_demo", "finding_1")
            first_state._remote_git_pushes.setdefault("repo_demo", {})["finding_1"] = {
                "status": "pushed",
                "remote_name": "origin",
                "remote_url": "https://github.com/example/trust-platform.git",
                "branch_name": "codex/finding-auth-sso",
                "pr_title": "Route privileged admin traffic through SSO",
                "pr_body": "Summary body",
            }
            first_state._persist_state()
            first_state._github_pull_requests.setdefault("repo_demo", {})["finding_1"] = {
                "status": "opened",
                "repository_full_name": "example/trust-platform",
                "branch_name": "codex/finding-auth-sso",
                "base_branch": "main",
                "pr_title": "Route privileged admin traffic through SSO",
                "pr_body": "Summary body",
                "pr_number": 42,
                "pr_url": "https://github.com/example/trust-platform/pull/42",
                "operator_guidance": ["Continue review in GitHub."],
            }
            first_state._persist_state()

            second_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)

            self.assertEqual(second_state.get_remote_git_push("repo_demo", "finding_1")["status"], "pushed")
            self.assertEqual(second_state.get_github_pull_request("repo_demo", "finding_1")["status"], "opened")

    def test_sqlite_backed_state_persists_approval_identity_and_audit_log(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.sqlite3"

            first_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            first_state.approve_finding(
                "repo_demo",
                "finding_1",
                approver_name="Kunal Kachru",
                approver_email="kunalkachru23@gmail.com",
                note="Approved after reviewing evidence and rollback scope.",
            )

            second_state = SQLiteBackedRepositoryState.bootstrap_demo(state_path)
            approval_record = second_state.get_approval_record("repo_demo", "finding_1")

            self.assertIsNotNone(approval_record)
            self.assertEqual(approval_record["approved_by"]["name"], "Kunal Kachru")
            self.assertEqual(approval_record["audit_log"][0]["event"], "approved")

    def test_in_memory_state_blocks_github_pr_creation_for_non_github_remote(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            remote_path = Path(temp_dir) / "remote.git"
            subprocess.run(["git", "init", "--bare", str(remote_path)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            state.push_applied_branch_to_remote("repo_demo", "finding_1")

            pr_result = state.create_github_pull_request("repo_demo", "finding_1")

            self.assertEqual(pr_result["status"], "blocked")
            self.assertIn("not a github remote", pr_result["summary"].lower())

    def test_in_memory_state_blocks_github_pr_creation_when_gh_auth_is_invalid(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/trust-platform.git"], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            state._remote_git_pushes.setdefault("repo_demo", {})["finding_1"] = {
                "status": "pushed",
                "remote_name": "origin",
                "remote_url": "https://github.com/example/trust-platform.git",
                "branch_name": "codex/finding-auth-sso",
                "pr_title": "Route privileged admin traffic through SSO",
                "pr_body": "Summary body",
            }

            with patch.object(state, "_gh_auth_is_valid", return_value=False):
                pr_result = state.create_github_pull_request("repo_demo", "finding_1")

            self.assertEqual(pr_result["status"], "blocked")
            self.assertIn("gh authentication", pr_result["summary"].lower())

    def test_in_memory_state_creates_github_pull_request_when_remote_and_auth_are_ready(self) -> None:
        state = build_demo_repository_state()
        state.approve_finding("repo_demo", "finding_1")
        state.generate_patch_proposal("repo_demo", "finding_1")
        state.generate_validation_run("repo_demo", "finding_1")
        state.prepare_pr_export("repo_demo", "finding_1")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            self._init_committed_repo(repo_path)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/trust-platform.git"], cwd=repo_path, check=True, capture_output=True, text=True)
            state.apply_pr_export_to_target_repo("repo_demo", "finding_1", repo_path)
            state._remote_git_pushes.setdefault("repo_demo", {})["finding_1"] = {
                "status": "pushed",
                "remote_name": "origin",
                "remote_url": "https://github.com/example/trust-platform.git",
                "branch_name": "codex/finding-auth-sso",
                "pr_title": "Route privileged admin traffic through SSO",
                "pr_body": "Summary body",
            }

            with patch.object(state, "_gh_auth_is_valid", return_value=True), patch.object(
                state,
                "_run_gh",
                return_value='{"number":42,"url":"https://github.com/example/trust-platform/pull/42"}',
            ):
                pr_result = state.create_github_pull_request("repo_demo", "finding_1")

            self.assertEqual(pr_result["status"], "opened")
            self.assertEqual(pr_result["repository_full_name"], "example/trust-platform")
            self.assertEqual(pr_result["pr_number"], 42)
            self.assertIn("/pull/42", pr_result["pr_url"])


if __name__ == "__main__":
    unittest.main()
