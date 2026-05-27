import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, os.path.abspath("apps/api/src"))

from etrp.domain.models import Finding, Repository
from etrp.services.repository_state import FileBackedRepositoryState, InMemoryRepositoryState, build_demo_repository_state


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

        updated_status = state.approve_finding("repo_demo", "finding_1")

        self.assertEqual(updated_status, "approved")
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
        self.assertEqual(state.get_finding_status("repo_demo", "finding_1"), "validated")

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


if __name__ == "__main__":
    unittest.main()
