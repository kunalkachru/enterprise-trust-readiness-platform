import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.abspath("apps/api/src"))

from fastapi.testclient import TestClient

from etrp.app import create_app
from etrp.api import build_ranking_payload, build_readiness_payload, build_repository_summary_payload
from etrp.config import Settings
from etrp.domain.models import Finding, ReadinessSnapshot, Repository
from etrp.services.repository_state import FileBackedRepositoryState, build_demo_repository_state


class ApiContractTests(unittest.TestCase):
    def test_health_endpoint_exposes_hardening_metadata_without_auth(self) -> None:
        client = TestClient(
            create_app(
                settings=Settings(
                    environment="production",
                    api_key="secret-token",
                ),
                state=build_demo_repository_state(),
            )
        )

        health_response = client.get("/api/health")

        self.assertEqual(health_response.status_code, 200)
        payload = health_response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["environment"], "production")
        self.assertTrue(payload["auth_required"])
        self.assertIn("request_id", payload)
        self.assertIn("X-Request-ID", health_response.headers)
        self.assertEqual(health_response.headers["X-Content-Type-Options"], "nosniff")

    def test_repository_summary_payload_includes_dashboard_contract(self) -> None:
        repository = Repository(
            id="repo_1",
            name="demo-repo",
            source="github",
            default_branch="main",
        )
        readiness = ReadinessSnapshot(
            repository_id="repo_1",
            hero_score=82,
            security_posture=80,
            control_coverage=76,
            backlog_health=88,
            evidence_readiness=70,
        )
        findings = [
            Finding(
                id="finding_1",
                repository_id="repo_1",
                title="Critical auth gap",
                severity=10,
                control_ids=["soc2.cc6"],
                estimated_effort=7,
                business_impact=10,
            )
        ]

        payload = build_repository_summary_payload(repository, readiness, findings)

        self.assertEqual(payload["repository"]["id"], "repo_1")
        self.assertEqual(payload["readiness"]["hero_score"], 82)
        self.assertEqual(payload["scorecard"]["security_posture"], 80)
        self.assertEqual(payload["top_blockers"][0]["id"], "finding_1")
        self.assertEqual(payload["prioritized_queue_preview"][0]["title"], "Critical auth gap")
        self.assertEqual(payload["prioritized_queue_preview"][0]["severity"], 10)
        self.assertEqual(payload["prioritized_queue_preview"][0]["control_context"]["framework"], "SOC 2")
        self.assertIn("review_required", payload["prioritized_queue_preview"][0]["remediation_summary"]["status"])
        self.assertIn("plan_detail", payload["prioritized_queue_preview"][0]["remediation_summary"])
        self.assertIn("approval_notes", payload["prioritized_queue_preview"][0]["remediation_summary"]["plan_detail"])
        self.assertIn("approval", payload["prioritized_queue_preview"][0])
        self.assertFalse(payload["prioritized_queue_preview"][0]["approval"]["ready_for_patch_generation"])
        self.assertGreaterEqual(payload["recommended_next_actions"][0]["projected_score_lift"], 1)

    def test_readiness_and_ranking_payloads_include_explainable_structure(self) -> None:
        readiness = ReadinessSnapshot(
            repository_id="repo_1",
            hero_score=78,
            security_posture=73,
            control_coverage=75,
            backlog_health=80,
            evidence_readiness=69,
        )
        findings = [
            Finding(
                id="finding_1",
                repository_id="repo_1",
                title="Critical auth gap",
                severity=10,
                control_ids=["soc2.cc6", "soc2.cc7"],
                estimated_effort=7,
                business_impact=10,
            )
        ]

        readiness_payload = build_readiness_payload(readiness)
        ranking_payload = build_ranking_payload(
            repository_id="repo_1",
            mode="default",
            ranked_items=[
                {
                    "finding_id": "finding_1",
                    "title": "Critical auth gap",
                    "score": 56,
                    "severity": 10,
                    "business_impact": 10,
                    "estimated_effort": 7,
                    "control_count": 2,
                    "rank_reason": "Blocks multiple controls with high trust impact.",
                    "control_context": {
                        "framework": "SOC 2",
                        "control_ids": ["soc2.cc6", "soc2.cc7"],
                        "summary": "Touches two SOC 2 engineering controls.",
                    },
                    "remediation_summary": {
                        "status": "review_required",
                        "summary": "Review the auth remediation plan before approving patch generation.",
                        "expected_outcome": "Reduce trust exposure across two mapped controls.",
                        "review_notes": "Confirm owner coverage and approval gates first.",
                        "plan_detail": {
                            "objective": "Route privileged access through the central identity boundary.",
                            "affected_control_context": "Impacts SOC 2 access control and auditability coverage.",
                            "scope_boundaries": "Limit this approval slice to admin entry points and audit hooks only.",
                            "expected_outcome": "Reduce trust exposure across two mapped controls.",
                            "approval_notes": "Confirm rollback ownership and evidence updates before approval.",
                            "implementation_cautions": "Avoid widening into user-session redesign or rollout automation.",
                        },
                    },
                    "approval": {
                        "status": "awaiting_approval",
                        "summary": "The remediation plan is ready for explicit reviewer approval.",
                        "required_checks": [
                            "Control owner alignment confirmed",
                            "Rollback path documented",
                            "Evidence update expectations captured",
                        ],
                        "ready_for_patch_generation": False,
                        "approved_by": None,
                        "approved_at": None,
                        "note": "",
                        "audit_log": [],
                    },
                }
            ],
        )

        self.assertEqual(readiness_payload["scorecard"]["control_coverage"], 75)
        self.assertEqual(readiness_payload["framework_views"][0]["framework"], "SOC 2")
        self.assertEqual(ranking_payload["items"][0]["title"], "Critical auth gap")
        self.assertEqual(ranking_payload["items"][0]["control_count"], 2)
        self.assertEqual(ranking_payload["items"][0]["control_context"]["control_ids"], ["soc2.cc6", "soc2.cc7"])
        self.assertIn("expected_outcome", ranking_payload["items"][0]["remediation_summary"])
        self.assertIn("plan_detail", ranking_payload["items"][0]["remediation_summary"])
        self.assertEqual(
            ranking_payload["items"][0]["remediation_summary"]["plan_detail"]["implementation_cautions"],
            "Avoid widening into user-session redesign or rollout automation.",
        )
        self.assertEqual(ranking_payload["items"][0]["approval"]["status"], "awaiting_approval")
        self.assertEqual(len(ranking_payload["items"][0]["approval"]["required_checks"]), 3)
        self.assertIsNone(ranking_payload["items"][0]["approval"]["approved_by"])
        self.assertIn("rank_reason", ranking_payload["items"][0])

    def test_http_endpoints_expose_summary_ranking_and_readiness(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        repositories_response = client.get("/api/repositories")
        summary_response = client.get("/api/repositories/repo_demo/summary")
        ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=bandwidth_first")
        readiness_response = client.get("/api/repositories/repo_demo/readiness")
        secondary_readiness_response = client.get("/api/repositories/repo_ops/readiness")

        self.assertEqual(repositories_response.status_code, 200)
        self.assertEqual(summary_response.status_code, 200)
        self.assertEqual(ranking_response.status_code, 200)
        self.assertEqual(readiness_response.status_code, 200)
        self.assertEqual(secondary_readiness_response.status_code, 200)

        repositories_payload = repositories_response.json()
        summary_payload = summary_response.json()
        ranking_payload = ranking_response.json()
        readiness_payload = readiness_response.json()
        secondary_readiness_payload = secondary_readiness_response.json()

        self.assertEqual(repositories_payload[0]["id"], "repo_demo")
        self.assertEqual(repositories_payload[1]["id"], "repo_ops")
        self.assertEqual(summary_payload["repository"]["id"], "repo_demo")
        self.assertIn("recommended_next_actions", summary_payload)
        self.assertEqual(ranking_payload["mode"], "bandwidth_first")
        self.assertIn("control_context", ranking_payload["items"][0])
        self.assertIn("remediation_summary", ranking_payload["items"][0])
        self.assertIn("approval", ranking_payload["items"][0])
        self.assertIn("rank_reason", ranking_payload["items"][0])
        self.assertIn("scorecard", readiness_payload)
        self.assertIn("framework_views", readiness_payload)
        self.assertEqual(secondary_readiness_payload["repository_id"], "repo_ops")

    def test_api_key_auth_blocks_protected_endpoints_without_valid_header(self) -> None:
        client = TestClient(
            create_app(
                settings=Settings(
                    environment="production",
                    api_key="secret-token",
                ),
                state=build_demo_repository_state(),
            )
        )

        unauthorized_response = client.get("/api/repositories")
        forbidden_response = client.get(
            "/api/repositories",
            headers={"X-ETRP-API-Key": "wrong-token"},
        )
        authorized_response = client.get(
            "/api/repositories",
            headers={"X-ETRP-API-Key": "secret-token"},
        )

        self.assertEqual(unauthorized_response.status_code, 401)
        self.assertEqual(unauthorized_response.json()["error_code"], "auth_required")
        self.assertIn("request_id", unauthorized_response.json())
        self.assertEqual(forbidden_response.status_code, 403)
        self.assertEqual(forbidden_response.json()["error_code"], "auth_invalid")
        self.assertEqual(authorized_response.status_code, 200)

    def test_not_found_errors_return_standardized_payload_and_request_headers(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        response = client.get("/api/repositories/not_real/readiness")

        self.assertEqual(response.status_code, 404)
        payload = response.json()
        self.assertEqual(payload["error_code"], "not_found")
        self.assertIn("request_id", payload)
        self.assertEqual(response.headers["X-Request-ID"], payload["request_id"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_http_approval_endpoint_updates_finding_review_state(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        approval_response = client.post(
            "/api/repositories/repo_demo/findings/finding_1/approve",
            json={
                "approver_name": "Kunal Kachru",
                "approver_email": "kunalkachru23@gmail.com",
                "note": "Reviewed for ownership, rollback, and evidence impact.",
            },
        )
        ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(approval_response.status_code, 200)
        approval_payload = approval_response.json()
        self.assertEqual(approval_payload["finding_id"], "finding_1")
        self.assertEqual(approval_payload["approval"]["status"], "approved")
        self.assertTrue(approval_payload["approval"]["ready_for_patch_generation"])
        self.assertEqual(approval_payload["approval"]["approved_by"]["email"], "kunalkachru23@gmail.com")
        self.assertIn("ownership", approval_payload["approval"]["note"].lower())
        self.assertEqual(approval_payload["approval"]["audit_log"][0]["event"], "approved")

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["approval"]["status"], "approved")
        self.assertTrue(updated_item["approval"]["ready_for_patch_generation"])
        self.assertEqual(updated_item["approval"]["approved_by"]["name"], "Kunal Kachru")

    def test_http_patch_proposal_endpoint_returns_reviewable_diff_after_approval(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        patch_response = client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(patch_response.status_code, 200)
        patch_payload = patch_response.json()
        self.assertEqual(patch_payload["finding_id"], "finding_1")
        self.assertEqual(patch_payload["patch_proposal"]["status"], "generated")
        self.assertIn("unified_diff", patch_payload["patch_proposal"])
        self.assertIn("touched_files", patch_payload["patch_proposal"])

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["patch_proposal"]["status"], "generated")
        self.assertIn("risk_notes", updated_item["patch_proposal"])

    def test_http_validation_endpoint_returns_reviewable_validation_results(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        validation_response = client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(validation_response.status_code, 200)
        validation_payload = validation_response.json()
        self.assertEqual(validation_payload["finding_id"], "finding_1")
        self.assertEqual(validation_payload["validation_run"]["status"], "success")
        self.assertEqual(validation_payload["validation_run"]["checks"][0]["status"], "passed")
        self.assertEqual(validation_payload["validation_run"]["execution_mode"], "proposal_review")

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["validation_run"]["status"], "success")
        self.assertIn("summary", updated_item["validation_run"])

    def test_http_target_repo_validation_endpoint_executes_real_repo_checks(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post(
            "/api/repositories/repo_demo/findings/finding_1/approve",
            json={
                "approver_name": "Kunal Kachru",
                "approver_email": "kunalkachru23@gmail.com",
                "note": "Approved for executed validation.",
            },
        )
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            (repo_path / "package.json").write_text(
                '{"name":"target-repo","private":true,"scripts":{"test":"node -e \\"console.log(\\\'repo validation ok\\\')\\""}}\n'
            )
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts", "package.json"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
            client.post("/api/repositories/repo_demo/findings/finding_1/local-git-apply", json={"target_repo_path": str(repo_path)})

            validation_response = client.post("/api/repositories/repo_demo/findings/finding_1/validation-run/execute")
            ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(validation_response.status_code, 200)
        validation_payload = validation_response.json()
        self.assertEqual(validation_payload["validation_run"]["status"], "success")
        self.assertEqual(validation_payload["validation_run"]["execution_mode"], "target_repo")
        self.assertEqual(validation_payload["validation_run"]["command_results"][0]["status"], "passed")

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["validation_run"]["execution_mode"], "target_repo")
        self.assertGreaterEqual(len(updated_item["validation_run"]["history"]), 2)

    def test_http_workflow_job_endpoint_queues_and_completes_local_git_apply(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)

            queue_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/jobs",
                json={"operation": "local_git_apply", "target_repo_path": str(repo_path)},
            )

            self.assertEqual(queue_response.status_code, 200)
            queued_job = queue_response.json()["job"]
            self.assertEqual(queued_job["status"], "queued")

            final_job = queued_job
            for _ in range(40):
                poll_response = client.get(f"/api/repositories/repo_demo/findings/finding_1/jobs/{queued_job['job_id']}")
                self.assertEqual(poll_response.status_code, 200)
                final_job = poll_response.json()["job"]
                if final_job["status"] in {"completed", "failed"}:
                    break
                time.sleep(0.05)

            ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(final_job["status"], "completed")
        self.assertEqual(final_job["operation"], "local_git_apply")
        self.assertIn("applied and staged", final_job["result_summary"].lower())

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["latest_workflow_job"]["status"], "completed")
        self.assertEqual(updated_item["latest_workflow_job"]["operation"], "local_git_apply")

    def test_http_pr_export_endpoint_returns_reviewable_export_package(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        export_response = client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")
        ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

        self.assertEqual(export_response.status_code, 200)
        export_payload = export_response.json()
        self.assertEqual(export_payload["finding_id"], "finding_1")
        self.assertEqual(export_payload["pr_export"]["status"], "prepared")
        self.assertIn("branch_name", export_payload["pr_export"])
        self.assertIn("pr_title", export_payload["pr_export"])

        ranking_payload = ranking_response.json()
        updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
        self.assertEqual(updated_item["pr_export"]["status"], "prepared")
        self.assertIn("pr_body", updated_item["pr_export"])

    def test_http_local_git_apply_endpoint_returns_blocked_status_for_non_repo_target(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            apply_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": temp_dir},
            )

        self.assertEqual(apply_response.status_code, 200)
        apply_payload = apply_response.json()
        self.assertEqual(apply_payload["finding_id"], "finding_1")
        self.assertEqual(apply_payload["local_git_apply"]["status"], "blocked")
        self.assertFalse(apply_payload["local_git_apply"]["repo_detected"])

    def test_http_local_git_apply_endpoint_applies_and_stages_against_real_git_repo(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)

            apply_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": str(repo_path)},
            )
            ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

            self.assertEqual(apply_response.status_code, 200)
            apply_payload = apply_response.json()
            self.assertEqual(apply_payload["local_git_apply"]["status"], "staged")
            self.assertTrue(apply_payload["local_git_apply"]["repo_detected"])
            self.assertEqual(apply_payload["local_git_apply"]["branch_status"], "created")
            self.assertIn("src/auth.ts", apply_payload["local_git_apply"]["staged_files"])

            ranking_payload = ranking_response.json()
            updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
            self.assertEqual(updated_item["local_git_apply"]["status"], "staged")
            self.assertEqual((source_path / "auth.ts").read_text(), "enforceSsoPolicy();\n")

    def test_http_local_git_apply_endpoint_returns_blocked_status_for_dirty_repo(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
            (source_path / "auth.ts").write_text("dirty change\n")

            apply_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": str(repo_path)},
            )

        self.assertEqual(apply_response.status_code, 200)
        apply_payload = apply_response.json()
        self.assertEqual(apply_payload["local_git_apply"]["status"], "blocked")
        self.assertIn("uncommitted changes", apply_payload["local_git_apply"]["summary"].lower())

    def test_http_remote_push_endpoint_returns_blocked_status_without_remote(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
            client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": str(repo_path)},
            )

            push_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/remote-git-push",
            )

        self.assertEqual(push_response.status_code, 200)
        push_payload = push_response.json()
        self.assertEqual(push_payload["remote_git_push"]["status"], "blocked")
        self.assertIn("no remote named", push_payload["remote_git_push"]["summary"].lower())

    def test_http_remote_push_endpoint_commits_and_pushes_to_configured_remote(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            remote_path = Path(temp_dir) / "remote.git"
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", "--bare", str(remote_path)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo_path, check=True, capture_output=True, text=True)
            client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": str(repo_path)},
            )

            push_response = client.post(
                "/api/repositories/repo_demo/findings/finding_1/remote-git-push",
            )
            ranking_response = client.get("/api/repositories/repo_demo/ranking?mode=default")

            self.assertEqual(push_response.status_code, 200)
            push_payload = push_response.json()
            self.assertEqual(push_payload["remote_git_push"]["status"], "pushed")
            self.assertEqual(push_payload["remote_git_push"]["remote_name"], "origin")
            self.assertIn("pr_title", push_payload["remote_git_push"])

            ranking_payload = ranking_response.json()
            updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
            self.assertEqual(updated_item["remote_git_push"]["status"], "pushed")

    def test_http_github_pr_endpoint_returns_blocked_status_for_non_github_remote(self) -> None:
        client = TestClient(create_app(state=build_demo_repository_state()))

        client.post("/api/repositories/repo_demo/findings/finding_1/approve")
        client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
        client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
        client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")

        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "target-repo"
            repo_path.mkdir()
            remote_path = Path(temp_dir) / "remote.git"
            import subprocess

            subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=repo_path, check=True, capture_output=True, text=True)
            source_path = repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", "--bare", str(remote_path)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote_path)], cwd=repo_path, check=True, capture_output=True, text=True)
            client.post("/api/repositories/repo_demo/findings/finding_1/local-git-apply", json={"target_repo_path": str(repo_path)})
            client.post("/api/repositories/repo_demo/findings/finding_1/remote-git-push")

            pr_response = client.post("/api/repositories/repo_demo/findings/finding_1/github-pr")

        self.assertEqual(pr_response.status_code, 200)
        pr_payload = pr_response.json()
        self.assertEqual(pr_payload["github_pull_request"]["status"], "blocked")
        self.assertIn("not a github remote", pr_payload["github_pull_request"]["summary"].lower())

    def test_default_app_state_persists_review_flow_across_app_reloads(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "state-store.json"
            settings = Settings(state_store_path=state_path)

            first_client = TestClient(create_app(settings=settings))
            first_client.post(
                "/api/repositories/repo_demo/findings/finding_1/approve",
                json={
                    "approver_name": "Kunal Kachru",
                    "approver_email": "kunalkachru23@gmail.com",
                    "note": "Approved after reviewing evidence and rollback scope.",
                },
            )
            first_client.post("/api/repositories/repo_demo/findings/finding_1/patch-proposal")
            first_client.post("/api/repositories/repo_demo/findings/finding_1/validation-run")
            first_client.post("/api/repositories/repo_demo/findings/finding_1/pr-export")
            target_repo_path = Path(temp_dir) / "target-repo"
            target_repo_path.mkdir()
            import subprocess

            subprocess.run(["git", "init"], cwd=target_repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.name", "Codex Tester"], cwd=target_repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "config", "user.email", "codex@example.com"], cwd=target_repo_path, check=True, capture_output=True, text=True)
            source_path = target_repo_path / "src"
            source_path.mkdir()
            (source_path / "auth.ts").write_text("bypassAdminAuth();\n")
            (source_path / "admin-routes.ts").write_text("export const adminRoutes = [];\n")
            subprocess.run(["git", "add", "src/auth.ts", "src/admin-routes.ts"], cwd=target_repo_path, check=True, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", "seed repo"], cwd=target_repo_path, check=True, capture_output=True, text=True)
            first_client.post(
                "/api/repositories/repo_demo/findings/finding_1/local-git-apply",
                json={"target_repo_path": str(target_repo_path)},
            )

            second_client = TestClient(create_app(settings=settings))
            ranking_response = second_client.get("/api/repositories/repo_demo/ranking?mode=default")

            self.assertEqual(ranking_response.status_code, 200)
            ranking_payload = ranking_response.json()
            updated_item = next(item for item in ranking_payload["items"] if item["finding_id"] == "finding_1")
            self.assertEqual(updated_item["approval"]["status"], "approved")
            self.assertEqual(updated_item["approval"]["approved_by"]["email"], "kunalkachru23@gmail.com")
            self.assertEqual(updated_item["approval"]["audit_log"][0]["event"], "approved")
            self.assertEqual(updated_item["patch_proposal"]["status"], "generated")
            self.assertEqual(updated_item["validation_run"]["status"], "success")
            self.assertEqual(updated_item["pr_export"]["status"], "prepared")
            self.assertEqual(updated_item["local_git_apply"]["status"], "staged")


if __name__ == "__main__":
    unittest.main()
