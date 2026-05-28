import hmac
import logging
from contextvars import ContextVar
from pathlib import Path
from threading import Thread
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .config import Settings
from .domain.models import PriorityMode
from .api import (
    build_ranking_payload,
    build_readiness_payload,
    build_repository_list_payload,
    build_repository_summary_payload,
)
from .services.prioritization_service import PrioritizationService
from .services.readiness_service import ReadinessService
from .services.repository_state import (
    FileBackedRepositoryState,
    RepositoryState,
    SQLiteBackedRepositoryState,
    build_demo_repository_state,
)


class LocalGitApplyRequest(BaseModel):
    target_repo_path: str


class ApprovalRequest(BaseModel):
    approver_name: str | None = None
    approver_email: str | None = None
    note: str | None = None


class WorkflowJobRequest(BaseModel):
    operation: str
    target_repo_path: str | None = None


def build_app_metadata(settings: Settings) -> dict[str, str]:
    return {
        "name": settings.app_name,
        "environment": settings.environment,
        "api_base_path": settings.api_base_path,
        "auth_header_name": settings.auth_header_name,
        "auth_required": str(settings.auth_required).lower(),
    }


def create_app(
    settings: Settings | None = None,
    state: RepositoryState | None = None,
    prioritization_service: PrioritizationService | None = None,
    readiness_service: ReadinessService | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    if state is None:
        if settings.persistence_backend == "file":
            state = FileBackedRepositoryState.bootstrap_demo(settings.state_store_path)
        else:
            state = SQLiteBackedRepositoryState.bootstrap_demo(settings.state_store_path)
    prioritization_service = prioritization_service or PrioritizationService()
    readiness_service = readiness_service or ReadinessService()

    app = FastAPI(title=settings.app_name)
    logger = logging.getLogger("etrp.api")
    request_id_context: ContextVar[str] = ContextVar("request_id", default="")

    def _request_id() -> str:
        request_id = request_id_context.get().strip()
        return request_id or "unknown-request"

    def _security_headers() -> dict[str, str]:
        return {
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
        }

    def _error_response(status_code: int, detail: str, error_code: str) -> JSONResponse:
        return JSONResponse(
            status_code=status_code,
            content={
                "detail": detail,
                "error_code": error_code,
                "request_id": _request_id(),
            },
            headers={
                "X-Request-ID": _request_id(),
                **_security_headers(),
            },
        )

    def _authorize_request(request: Request) -> JSONResponse | None:
        if not request.url.path.startswith(settings.api_base_path):
            return None
        if request.url.path == f"{settings.api_base_path}/health":
            return None
        if not settings.auth_required:
            return None

        provided_key = request.headers.get(settings.auth_header_name)
        if provided_key is None:
            return _error_response(401, "API key is required for this environment.", "auth_required")
        if not hmac.compare_digest(provided_key, settings.api_key or ""):
            return _error_response(403, "API key is not valid for this environment.", "auth_invalid")
        return None

    @app.middleware("http")
    async def request_hardening_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", f"req_{uuid4().hex[:12]}")
        request_id_context.set(request_id)
        started_at = perf_counter()

        auth_response = _authorize_request(request)
        if auth_response is not None:
            return auth_response

        try:
            response = await call_next(request)
        except HTTPException as exc:
            response = _error_response(
                exc.status_code,
                str(exc.detail),
                "not_found" if exc.status_code == 404 else "http_error",
            )
        except Exception:
            logger.exception("Unhandled API error", extra={"request_id": request_id, "path": request.url.path})
            response = _error_response(500, "Internal server error", "internal_error")

        duration_ms = round((perf_counter() - started_at) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        for header_name, header_value in _security_headers().items():
            response.headers.setdefault(header_name, header_value)
        logger.info(
            "api_request_complete",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return _error_response(
            exc.status_code,
            str(exc.detail),
            "not_found" if exc.status_code == 404 else "http_error",
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled API error", extra={"request_id": _request_id(), "path": request.url.path})
        return _error_response(500, "Internal server error", "internal_error")

    def _workflow_job_snapshot(job: dict[str, object]) -> dict[str, object]:
        return {
            "job_id": job["job_id"],
            "operation": job["operation"],
            "status": job["status"],
            "created_at": job["created_at"],
            "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
            "result_summary": job.get("result_summary", ""),
        }

    def _run_workflow_job(
        repository_id: str,
        finding_id: str,
        job_id: str,
        operation: str,
        payload: dict[str, object],
    ) -> None:
        try:
            state.mark_workflow_job_running(repository_id, finding_id, job_id)
            if operation == "target_repo_validation":
                result_payload = state.execute_validation_run_against_target_repo(repository_id, finding_id)
            elif operation == "local_git_apply":
                target_repo_path = str(payload.get("target_repo_path", "")).strip()
                if target_repo_path == "":
                    raise ValueError("Target repo path is required for local git apply jobs")
                result_payload = state.apply_pr_export_to_target_repo(repository_id, finding_id, Path(target_repo_path))
            elif operation == "remote_git_push":
                result_payload = state.push_applied_branch_to_remote(repository_id, finding_id)
            elif operation == "github_pull_request":
                result_payload = state.create_github_pull_request(repository_id, finding_id)
            else:
                raise ValueError(f"Unsupported workflow job operation: {operation}")

            state.complete_workflow_job(repository_id, finding_id, job_id, result_payload)
        except Exception as exc:
            state.fail_workflow_job(repository_id, finding_id, job_id, str(exc))

    def attach_patch_proposals(repository_id: str, ranked_items: list[dict[str, object]]) -> list[dict[str, object]]:
        enriched_items: list[dict[str, object]] = []
        for item in ranked_items:
            patch_proposal = state.get_patch_proposal(repository_id, str(item["finding_id"]))
            validation_run = state.get_validation_run(repository_id, str(item["finding_id"]))
            pr_export = state.get_pr_export(repository_id, str(item["finding_id"]))
            local_git_apply = state.get_local_git_apply(repository_id, str(item["finding_id"]))
            remote_git_push = state.get_remote_git_push(repository_id, str(item["finding_id"]))
            github_pull_request = state.get_github_pull_request(repository_id, str(item["finding_id"]))
            latest_workflow_job = state.get_latest_workflow_job(repository_id, str(item["finding_id"]))
            if patch_proposal is None:
                if validation_run is None:
                    if pr_export is None:
                        if local_git_apply is None:
                            if remote_git_push is None:
                                if github_pull_request is None:
                                    enriched_item = dict(item)
                                    if latest_workflow_job is not None:
                                        enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                                    enriched_items.append(enriched_item)
                                else:
                                    enriched_item = {
                                        **item,
                                        "github_pull_request": github_pull_request,
                                    }
                                    if latest_workflow_job is not None:
                                        enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                                    enriched_items.append(enriched_item)
                            else:
                                enriched_item = {
                                    **item,
                                    "remote_git_push": remote_git_push,
                                }
                                if github_pull_request is not None:
                                    enriched_item["github_pull_request"] = github_pull_request
                                if latest_workflow_job is not None:
                                    enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                                enriched_items.append(enriched_item)
                        else:
                            enriched_item = {
                                **item,
                                "local_git_apply": local_git_apply,
                            }
                            if remote_git_push is not None:
                                enriched_item["remote_git_push"] = remote_git_push
                            if github_pull_request is not None:
                                enriched_item["github_pull_request"] = github_pull_request
                            if latest_workflow_job is not None:
                                enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                            enriched_items.append(enriched_item)
                    else:
                        enriched_item = {
                            **item,
                            "pr_export": pr_export,
                        }
                        if local_git_apply is not None:
                            enriched_item["local_git_apply"] = local_git_apply
                        if remote_git_push is not None:
                            enriched_item["remote_git_push"] = remote_git_push
                        if github_pull_request is not None:
                            enriched_item["github_pull_request"] = github_pull_request
                        if latest_workflow_job is not None:
                            enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                        enriched_items.append(enriched_item)
                else:
                    enriched_item = {
                        **item,
                        "validation_run": validation_run,
                    }
                    if pr_export is not None:
                        enriched_item["pr_export"] = pr_export
                    if local_git_apply is not None:
                        enriched_item["local_git_apply"] = local_git_apply
                    if remote_git_push is not None:
                        enriched_item["remote_git_push"] = remote_git_push
                    if github_pull_request is not None:
                        enriched_item["github_pull_request"] = github_pull_request
                    if latest_workflow_job is not None:
                        enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)
                    enriched_items.append(enriched_item)
                continue

            enriched_item: dict[str, object] = {
                **item,
                "patch_proposal": patch_proposal,
            }
            if validation_run is not None:
                enriched_item["validation_run"] = validation_run
            if pr_export is not None:
                enriched_item["pr_export"] = pr_export
            if local_git_apply is not None:
                enriched_item["local_git_apply"] = local_git_apply
            if remote_git_push is not None:
                enriched_item["remote_git_push"] = remote_git_push
            if github_pull_request is not None:
                enriched_item["github_pull_request"] = github_pull_request
            if latest_workflow_job is not None:
                enriched_item["latest_workflow_job"] = _workflow_job_snapshot(latest_workflow_job)

            enriched_items.append(enriched_item)

        return enriched_items

    @app.get(f"{settings.api_base_path}/repositories")
    def list_repositories() -> list[dict[str, str]]:
        return build_repository_list_payload(state.list_repositories())

    @app.get(f"{settings.api_base_path}/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "environment": settings.environment,
            "auth_required": settings.auth_required,
            "request_id": _request_id(),
        }

    @app.get(f"{settings.api_base_path}/repositories/{{repository_id}}/summary")
    def repository_summary(repository_id: str) -> dict[str, object]:
        try:
            repository = state.get_repository(repository_id)
            findings = state.get_findings(repository_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Repository not found") from exc

        readiness = readiness_service.compute_readiness(repository_id, findings)
        approval_statuses = {
            finding.id: state.get_finding_status(repository_id, finding.id)
            for finding in findings
        }
        approval_records = {
            finding.id: state.get_approval_record(repository_id, finding.id)
            for finding in findings
            if state.get_approval_record(repository_id, finding.id) is not None
        }
        ranked_items = prioritization_service.rank_findings(
            findings,
            PriorityMode.DEFAULT,
            approval_statuses=approval_statuses,
            approval_records=approval_records,
        )
        ranked_items = attach_patch_proposals(repository_id, ranked_items)
        return build_repository_summary_payload(
            repository,
            readiness,
            findings,
            ranked_items=ranked_items,
            approval_statuses=approval_statuses,
        )

    @app.get(f"{settings.api_base_path}/repositories/{{repository_id}}/ranking")
    def repository_ranking(repository_id: str, mode: str = PriorityMode.DEFAULT.value) -> dict[str, object]:
        try:
            findings = state.get_findings(repository_id)
            priority_mode = PriorityMode(mode)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Repository not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid priority mode") from exc

        approval_statuses = {
            finding.id: state.get_finding_status(repository_id, finding.id)
            for finding in findings
        }
        approval_records = {
            finding.id: state.get_approval_record(repository_id, finding.id)
            for finding in findings
            if state.get_approval_record(repository_id, finding.id) is not None
        }
        ranked_items = prioritization_service.rank_findings(
            findings,
            priority_mode,
            approval_statuses=approval_statuses,
            approval_records=approval_records,
        )
        ranked_items = attach_patch_proposals(repository_id, ranked_items)
        return build_ranking_payload(repository_id, priority_mode.value, ranked_items)

    @app.get(f"{settings.api_base_path}/repositories/{{repository_id}}/readiness")
    def repository_readiness(repository_id: str) -> dict[str, object]:
        try:
            findings = state.get_findings(repository_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Repository not found") from exc

        readiness = readiness_service.compute_readiness(repository_id, findings)
        return build_readiness_payload(readiness)

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/approve")
    def approve_finding(
        repository_id: str,
        finding_id: str,
        request: ApprovalRequest | None = None,
    ) -> dict[str, object]:
        try:
            findings = state.get_findings(repository_id)
            approval_record = state.approve_finding(
                repository_id,
                finding_id,
                approver_name=None if request is None else request.approver_name,
                approver_email=None if request is None else request.approver_email,
                note=None if request is None else request.note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc

        finding = next((item for item in findings if item.id == finding_id), None)
        if finding is None:
            raise HTTPException(status_code=404, detail="Finding not found")

        ranked_item = prioritization_service.rank_findings(
            [finding],
            PriorityMode.DEFAULT,
            approval_statuses={finding.id: state.get_finding_status(repository_id, finding.id)},
            approval_records={finding.id: approval_record},
        )[0]
        return {
            "finding_id": finding_id,
            "approval": ranked_item["approval"],
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/patch-proposal")
    def generate_patch_proposal(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            patch_proposal = state.generate_patch_proposal(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "patch_proposal": patch_proposal,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/validation-run")
    def generate_validation_run(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            validation_run = state.generate_validation_run(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "validation_run": validation_run,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/validation-run/execute")
    def execute_validation_run_against_target_repo(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            validation_run = state.execute_validation_run_against_target_repo(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "validation_run": validation_run,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/pr-export")
    def prepare_pr_export(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            pr_export = state.prepare_pr_export(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "pr_export": pr_export,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/local-git-apply")
    def apply_pr_export_to_target_repo(
        repository_id: str,
        finding_id: str,
        request: LocalGitApplyRequest,
    ) -> dict[str, object]:
        try:
            local_git_apply = state.apply_pr_export_to_target_repo(
                repository_id,
                finding_id,
                request.target_repo_path,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "local_git_apply": local_git_apply,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/remote-git-push")
    def push_applied_branch_to_remote(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            remote_git_push = state.push_applied_branch_to_remote(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "remote_git_push": remote_git_push,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/github-pr")
    def create_github_pull_request(repository_id: str, finding_id: str) -> dict[str, object]:
        try:
            github_pull_request = state.create_github_pull_request(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        return {
            "finding_id": finding_id,
            "github_pull_request": github_pull_request,
        }

    @app.post(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/jobs")
    def create_workflow_job(repository_id: str, finding_id: str, request: WorkflowJobRequest) -> dict[str, object]:
        try:
            state.get_finding_status(repository_id, finding_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc

        payload: dict[str, object] = {}
        if request.target_repo_path is not None:
            payload["target_repo_path"] = request.target_repo_path

        workflow_job = state.create_workflow_job(repository_id, finding_id, request.operation, payload)
        Thread(
            target=_run_workflow_job,
            args=(repository_id, finding_id, str(workflow_job["job_id"]), request.operation, payload),
            daemon=True,
        ).start()
        return {
            "job": _workflow_job_snapshot(workflow_job),
        }

    @app.get(f"{settings.api_base_path}/repositories/{{repository_id}}/findings/{{finding_id}}/jobs/{{job_id}}")
    def get_workflow_job(repository_id: str, finding_id: str, job_id: str) -> dict[str, object]:
        try:
            workflow_job = state.get_workflow_job(repository_id, finding_id, job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Finding not found") from exc

        if workflow_job is None:
            raise HTTPException(status_code=404, detail="Workflow job not found")

        return {
            "job": _workflow_job_snapshot(workflow_job),
        }

    return app


app = create_app()
