"""The /api/v1 routes. Thin: validate input, call a service, shape the response."""

from __future__ import annotations

import gc
import logging
import re
import uuid
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy import text

from app.api.deps import AppState, get_state
from app.api.errors import ApiError
from app.api.schemas import (
    ActionIn,
    ActionPatch,
    ActionView,
    DecisionIn,
    DecisionOut,
    DecisionView,
    DocumentsResponse,
    ErrorResponse,
    FindingView,
    Health,
    MetricsResponse,
    ReportIn,
    ReportView,
    ReviewItemView,
    RunCreated,
    RunSummary,
    RunView,
    SettingsView,
    TaxView,
    TransactionView,
)
from app.database import session_scope
from app.extraction.errors import ExtractionError
from app.extraction.upload import check_readable_pdf, validate_upload
from app.graph.checkpointing import open_checkpointer
from app.metrics import alerts as metric_alerts
from app.metrics import prometheus as metric_prometheus
from app.metrics.collector import collect_metrics
from app.reporting.data import build_report_data
from app.repositories import actions as action_repo
from app.repositories import exceptions as exception_repo
from app.repositories import report_artifacts as artifact_repo
from app.repositories import reviews as review_repo
from app.repositories import runs as run_repo
from app.services import actions as action_service
from app.services import audit_run, queries
from app.services.review import list_review_items, submit_decision
from app.tools.audit_report import generate_audit_report

log = logging.getLogger(__name__)
health_router = APIRouter(tags=["health"])
router = APIRouter(prefix="/api/v1")
State = Annotated[AppState, Depends(get_state)]
ERRORS = {
    404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
}

_SAFE = re.compile(r"[^A-Za-z0-9._ -]")
_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                 *(f"LPT{i}" for i in range(1, 10))}  # fmt: skip
_PDF_TYPES = {"application/pdf", "application/x-pdf"}
_MEDIA = {
    "CSV": "text/csv",
    "PDF": "application/pdf",
    "XLSX": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def _run_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise ApiError(404, "NOT_FOUND", "run not found") from exc


def _safe_name(name: str | None) -> str:
    base = _SAFE.sub("_", Path(name or "").name).strip(" .")
    if base.split(".")[0].rstrip(" ").upper() in _DEVICE_NAMES:
        raise ApiError(415, "FILE_INVALID", "that file name is reserved on Windows")
    return base or "upload.pdf"


def _discard(path: Path) -> None:
    """Remove a rejected upload. A parser may still hold the handle on Windows, so release it and
    retry once; a leftover file in the private upload folder is harmless, a crash is not."""
    for _ in range(2):
        try:
            path.unlink(missing_ok=True)
            return
        except OSError:
            gc.collect()


def _save_upload(upload: UploadFile, folder: Path, max_bytes: int) -> Path:
    """Validate and store one PDF: extension, MIME type, size, signature, then it must open."""
    name = _safe_name(upload.filename)
    if not name.lower().endswith(".pdf") or upload.content_type not in _PDF_TYPES:
        raise ApiError(415, "FILE_INVALID", "only PDF files are accepted")
    path = folder / name
    size = 0
    with path.open("wb") as out:
        while chunk := upload.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                _discard(path)
                raise ApiError(413, "FILE_TOO_LARGE", f"file is larger than {max_bytes} bytes")
            out.write(chunk)
    try:
        validate_upload(path, max_bytes)
        check_readable_pdf(path)
    except ExtractionError as exc:
        _discard(path)
        raise ApiError(422, exc.code, exc.message) from exc
    return path


@health_router.get("/health", response_model=Health)
def health(state: State) -> Health:
    try:
        with session_scope(state.ctx.engine) as s:
            s.execute(text("SELECT 1"))
        return Health(status="ok", database="ok")
    except Exception:  # noqa: BLE001 - report, do not crash the probe
        return Health(status="ok", database="unavailable")


@router.get("/settings", response_model=SettingsView, tags=["settings"])
def read_settings(state: State) -> SettingsView:
    s = state.settings
    return SettingsView(
        thresholds={
            "amount_tolerance_inr": str(s.amount_tolerance_inr),
            "tax_tolerance_inr": str(s.tax_tolerance_inr),
            "date_window_days": str(s.date_window_days),
            "max_extraction_repairs": str(s.max_extraction_repairs),
            "max_reconciliation_retries": str(s.max_reconciliation_retries),
            "max_reviewer_investigations": str(s.max_reviewer_investigations),
            "high_risk_severities": ",".join(s.high_risk_severities),
        },
        llm_enabled=s.llm_enabled,
        euri_vision_enabled=s.euri_vision_enabled,
        reference_loaded=bool(state.ctx.vendor_master or state.ctx.accounting_entries),
    )


def _execute_in_background(
    state: AppState, run_id: uuid.UUID, files: audit_run.RunFiles, start: date, end: date
) -> None:
    try:
        with open_checkpointer(state.dsn) as saver:
            audit_run.execute_run(state.ctx, saver, run_id, files, start, end)
    except Exception as exc:  # noqa: BLE001 - infrastructure fault: the run must not stay RUNNING
        log.error("run %s failed outside the graph: %s", run_id, type(exc).__name__)
        _fail(state, run_id)


def _resume_in_background(state: AppState, run_id: uuid.UUID) -> None:
    try:
        with open_checkpointer(state.dsn) as saver:
            audit_run.resume_run(state.ctx, saver, run_id, claimed=True)
    except Exception as exc:  # noqa: BLE001
        log.error("resume of %s failed: %s", run_id, type(exc).__name__)
        # The service already settled a fault inside the graph run. A fault before that (the
        # checkpointer could not even be opened) leaves the claim in place: hand it back, because
        # the durable checkpoint is untouched. A no-op unless the run is still RUNNING.
        try:
            with session_scope(state.ctx.engine) as s:
                run_repo.release_resume_claim(s, run_id)
        except Exception:  # noqa: BLE001
            log.error("could not release the resume claim of %s", run_id)


def _fail(state: AppState, run_id: uuid.UUID) -> None:
    try:
        with session_scope(state.ctx.engine) as s:
            run_repo.set_status(s, run_id, "FAILED")
    except Exception:  # noqa: BLE001
        log.error("could not mark run %s FAILED", run_id)


@router.post("/runs", status_code=202, response_model=RunCreated, responses=ERRORS, tags=["runs"])
def create_run(
    state: State,
    background: BackgroundTasks,
    statement: Annotated[UploadFile, File(description="Bank statement PDF")],
    invoices: Annotated[UploadFile, File(description="Vendor invoices PDF")],
    period_start: Annotated[date, Form()],
    period_end: Annotated[date, Form()],
    force_new: Annotated[bool, Form()] = False,
) -> RunCreated:
    """Validate the two PDFs, create the run, and execute the workflow in the background."""
    if period_end < period_start:
        raise ApiError(422, "VALIDATION_ERROR", "period_end must not be before period_start")
    folder = state.upload_dir / uuid.uuid4().hex
    folder.mkdir(parents=True, exist_ok=True)
    limit = state.ctx.max_upload_bytes
    stmt_path = _save_upload(statement, folder, limit)
    try:
        inv_path = _save_upload(invoices, folder, limit)
    except ApiError:
        stmt_path.unlink(missing_ok=True)
        raise
    if stmt_path == inv_path:
        raise ApiError(422, "VALIDATION_ERROR", "the two files must have different names")
    files = audit_run.RunFiles(stmt_path, inv_path)
    prepared = audit_run.prepare_run(
        state.ctx, files, period_start, period_end, force_new=force_new
    )
    if not prepared.reused:
        background.add_task(
            _execute_in_background, state, prepared.run_id, files, period_start, period_end
        )
    return RunCreated(run_id=str(prepared.run_id), status=prepared.status, reused=prepared.reused)


@router.get("/runs", response_model=list[RunView], tags=["runs"])
def list_runs(state: State) -> list[dict]:
    with session_scope(state.ctx.engine) as s:
        return queries.list_runs(s)


@router.get("/runs/{run_id}", response_model=RunSummary, responses=ERRORS, tags=["runs"])
def get_run(run_id: str, state: State) -> dict:
    with session_scope(state.ctx.engine) as s:
        view = queries.run_summary(s, _run_uuid(run_id))
    if view is None:
        raise ApiError(404, "NOT_FOUND", "run not found")
    return view


@router.post(
    "/runs/{run_id}/resume",
    status_code=202,
    response_model=RunView,
    responses=ERRORS,
    tags=["runs"],
)
def resume_run(run_id: str, state: State, background: BackgroundTasks) -> dict:
    """Continue a run that waits for review. Decisions must be recorded first."""
    rid = _run_uuid(run_id)
    with session_scope(state.ctx.engine) as s:
        run = run_repo.get_run(s, rid)
        if run is None:
            raise ApiError(404, "NOT_FOUND", "run not found")
        if run.status != "WAITING_FOR_REVIEW":
            raise ApiError(409, "RULE_VIOLATION", f"run is {run.status}, not waiting for review")
        # The atomic claim is the lock, so it also holds across several API processes.
        if not run_repo.claim_for_resume(s, rid):
            raise ApiError(409, "RULE_VIOLATION", "a resume of this run is already in progress")
        view = queries.run_view(run_repo.get_run(s, rid))
    background.add_task(_resume_in_background, state, rid)
    return view


def _require_run(state: AppState, run_id: str) -> uuid.UUID:
    rid = _run_uuid(run_id)
    with session_scope(state.ctx.engine) as s:
        if run_repo.get_run(s, rid) is None:
            raise ApiError(404, "NOT_FOUND", "run not found")
    return rid


@router.get(
    "/runs/{run_id}/documents", response_model=DocumentsResponse, responses=ERRORS, tags=["data"]
)
def documents(run_id: str, state: State) -> dict:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return queries.documents_view(s, rid)


@router.get(
    "/runs/{run_id}/transactions",
    response_model=list[TransactionView],
    responses=ERRORS,
    tags=["data"],
)
def transactions(run_id: str, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return queries.transactions_view(s, rid)


@router.get(
    "/runs/{run_id}/tax-differences", response_model=list[TaxView], responses=ERRORS, tags=["data"]
)
def tax_differences(run_id: str, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return queries.tax_view(s, rid, state.settings.tax_tolerance_inr)


@router.get(
    "/runs/{run_id}/findings", response_model=list[FindingView], responses=ERRORS, tags=["data"]
)
def findings(
    run_id: str,
    state: State,
    severity: Annotated[str | None, Query()] = None,
    exception_type: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
) -> list[dict]:
    """Audit findings (exceptions) with evidence, narrative and any human decisions."""
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        data = build_report_data(s, rid, state.ctx.llm)
    out = []
    for f in data.findings:
        if severity and f.severity != severity:
            continue
        if exception_type and f.exception_type != exception_type:
            continue
        if status and f.status != status:
            continue
        out.append(
            {
                **{k: getattr(f, k) for k in (
                    "exception_id", "exception_type", "severity", "status", "amount",
                    "related_invoice", "related_transaction", "narrative", "narrative_source",
                    "follow_up", "evidence_complete")},
                "sources": [{"source_type": x.source_type, "source_id": x.source_id,
                             "file": x.file, "page": x.page} for x in f.sources],
                "decisions": list(f.decisions),
            }
        )  # fmt: skip
    return out


@router.get(
    "/runs/{run_id}/review-items",
    response_model=list[ReviewItemView],
    responses=ERRORS,
    tags=["review"],
)
def review_items(run_id: str, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return list_review_items(s, rid)


@router.get(
    "/runs/{run_id}/review-decisions",
    response_model=list[DecisionView],
    responses=ERRORS,
    tags=["review"],
)
def review_decisions(run_id: str, state: State) -> list[dict]:
    """The append-only decision history."""
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return [
            {"decision_id": d.review_decision_id, "item_type": d.review_item_type,
             "decision": d.decision, "reviewer": d.reviewer, "comment": d.comment,
             "exception_id": d.exception_id, "created_at": d.created_at.isoformat()}
            for d in review_repo.list_decisions(s, rid)
        ]  # fmt: skip


@router.post(
    "/runs/{run_id}/review-decisions",
    status_code=201,
    response_model=DecisionOut,
    responses=ERRORS,
    tags=["review"],
)
def submit_review_decision(run_id: str, body: DecisionIn, state: State) -> DecisionOut:
    """Record a human decision. It changes workflow state only; it never moves money."""
    rid = _require_run(state, run_id)
    kind, _, ident = body.item.partition(":")
    if kind not in {"EXCEPTION", "MATCH_CANDIDATE", "EXTRACTION_FAILURE"} or (
        kind != "EXTRACTION_FAILURE"
        and not (ident.isascii() and ident.isdigit() and len(ident) <= 9)
    ):
        raise ApiError(
            422,
            "VALIDATION_ERROR",
            "item must be EXCEPTION:<id>, MATCH_CANDIDATE:<id> or EXTRACTION_FAILURE",
        )
    with session_scope(state.ctx.engine) as s:
        row = submit_decision(
            s, run_id=rid, item_type=kind, decision=body.decision, reviewer=body.reviewer,
            exception_id=int(ident) if kind == "EXCEPTION" else None,
            match_id=int(ident) if kind == "MATCH_CANDIDATE" else None,
            comment=body.comment, payload=body.payload,
        )  # fmt: skip
        exc = exception_repo.get_exception(s, row.exception_id) if row.exception_id else None
        return DecisionOut(decision_id=row.review_decision_id,
                           exception_status=exc.status if exc else None)  # fmt: skip


def _report_view(a) -> dict:
    return {"artifact_id": a.artifact_id, "format": a.format, "sha256": a.sha256,
            "created_at": a.created_at.isoformat(),
            "download_url": f"/api/v1/reports/{a.artifact_id}/download"}  # fmt: skip


@router.get(
    "/runs/{run_id}/reports", response_model=list[ReportView], responses=ERRORS, tags=["reports"]
)
def list_reports(run_id: str, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        return [_report_view(a) for a in artifact_repo.list_artifacts(s, rid)]


@router.post(
    "/runs/{run_id}/reports",
    status_code=201,
    response_model=list[ReportView],
    responses=ERRORS,
    tags=["reports"],
)
def create_reports(run_id: str, body: ReportIn, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        arts = generate_audit_report(
            s, rid, formats=tuple(body.formats), out_dir=state.reports_dir, llm=state.ctx.llm
        )
        return [_report_view(a) for a in arts]


@router.get("/reports/{artifact_id}/download", responses=ERRORS, tags=["reports"])
def download_report(artifact_id: int, state: State) -> FileResponse:
    with session_scope(state.ctx.engine) as s:
        art = artifact_repo.get_artifact(s, artifact_id)
        if art is None:
            raise ApiError(404, "NOT_FOUND", "report not found")
        path, fmt = Path(art.file_path).resolve(), art.format
    root = state.reports_dir.resolve()
    if root not in path.parents or not path.is_file():
        raise ApiError(404, "NOT_FOUND", "report file is not available")
    return FileResponse(path, media_type=_MEDIA.get(fmt, "application/octet-stream"),
                        filename=path.name)  # fmt: skip


def _action_view(a) -> dict:
    return {"action_id": a.action_id, "exception_id": a.exception_id,
            "description": a.action_description, "owner": a.owner, "owner_role": a.owner_role,
            "required_evidence": a.required_evidence, "status": a.status,
            "due_date": a.due_date.isoformat() if a.due_date else None,
            "created_by": a.created_by, "updated_by": a.updated_by,
            "updated_at": a.updated_at.isoformat(timespec="seconds")}  # fmt: skip


@router.get(
    "/runs/{run_id}/actions", response_model=list[ActionView], responses=ERRORS, tags=["actions"]
)
def list_actions(run_id: str, state: State) -> list[dict]:
    rid = _require_run(state, run_id)
    with session_scope(state.ctx.engine) as s:
        ids = [e.exception_id for e in exception_repo.list_exceptions_for_run(s, rid)]
        return [_action_view(a) for a in action_repo.list_actions_for_run(s, ids)]


@router.post(
    "/findings/{exception_id}/actions",
    status_code=201,
    response_model=ActionView,
    responses=ERRORS,
    tags=["actions"],
)
def create_action(exception_id: int, body: ActionIn, state: State) -> dict:
    with session_scope(state.ctx.engine) as s:
        action = action_service.create_action(
            s, exception_id=exception_id, description=body.description, actor=body.recorded_by,
            owner=body.owner, owner_role=body.owner_role,
            required_evidence=body.required_evidence, due_date=body.due_date,
        )  # fmt: skip
        return _action_view(action)


@router.patch("/actions/{action_id}", response_model=ActionView, responses=ERRORS, tags=["actions"])
def update_action(action_id: int, body: ActionPatch, state: State) -> dict:
    sent = body.model_dump(exclude_unset=True)
    fields = {
        ("action_description" if k == "description" else k): v
        for k, v in sent.items()
        if k in ("description", "owner", "owner_role", "required_evidence", "due_date")
    }
    with session_scope(state.ctx.engine) as s:
        action = action_service.update_action(
            s, action_id, actor=body.recorded_by, status=body.status, comment=body.comment, **fields
        )
        return _action_view(action)


def _report_exposure(session, run_id: uuid.UUID):
    data = build_report_data(session, run_id)
    if data.exposure is None:
        raise ValueError("no exposure for this run")
    return data.exposure


def _metrics_for(state: AppState, run_id: str | None):
    rid = _run_uuid(run_id) if run_id else None
    with session_scope(state.ctx.engine) as s:
        if rid is not None and run_repo.get_run(s, rid) is None:
            raise ApiError(404, "NOT_FOUND", "run not found")
        return collect_metrics(s, rid, exposure_fn=_report_exposure)


@router.get("/metrics", response_model=MetricsResponse, responses=ERRORS, tags=["metrics"])
def get_metrics(state: State, run_id: str | None = None) -> dict:
    """Every catalogue metric, computed from PostgreSQL now. `run_id` scopes it to one run."""
    report = _metrics_for(state, run_id)
    alerts = metric_alerts.evaluate(report, state.settings)
    return {
        "generated_at": report.generated_at.isoformat(),
        "scope": report.scope,
        "metrics": [m.__dict__ for m in report.metrics],
        "alerts": [a.__dict__ for a in alerts],
    }


@router.get("/metrics/prometheus", response_class=PlainTextResponse, responses=ERRORS,
            tags=["metrics"])  # fmt: skip
def get_metrics_prometheus(state: State) -> str:
    """Prometheus text format. Disabled (404) unless METRICS_PROMETHEUS_ENABLED=true."""
    if not state.settings.metrics_prometheus_enabled:
        raise ApiError(404, "NOT_FOUND", "the Prometheus endpoint is disabled")
    return metric_prometheus.render(_metrics_for(state, None))
