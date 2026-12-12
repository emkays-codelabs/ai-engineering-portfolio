"""Start, resume and inspect audit runs (the service the CLI and later the API call).

The workflow is started here, in the caller's process. There is no worker, queue or broker.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from app.database import session_scope
from app.domain.idempotency import input_fingerprint, sha256_hex
from app.extraction.upload import validate_upload
from app.graph.builder import build_graph
from app.graph.nodes import GraphContext
from app.repositories import runs as run_repo


@dataclass
class RunOutcome:
    run_id: uuid.UUID
    status: str
    interrupted: bool = False
    pending_items: list[dict[str, Any]] = field(default_factory=list)
    reused: bool = False  # an identical finished run already existed and was returned


def _config_hash(ctx: GraphContext) -> str:
    bounds = {
        "repairs": ctx.max_extraction_repairs,
        "retries": ctx.max_reconciliation_retries,
        "investigations": ctx.max_reviewer_investigations,
        "tax_tolerance": str(ctx.tax_tolerance),
        "amount_tolerance": str(ctx.amount_tolerance),
        "min_confidence": str(ctx.min_confidence_auto),
        "unusual_multiple": ctx.unusual_multiple,
        "duplicates": [ctx.duplicate_params.close_days, ctx.duplicate_params.lookback_days],
        "high_risk": list(ctx.high_risk_severities),
        # Reference data changes the findings (tax, vendor categories), so it changes the run.
        "vendor_master": sorted(ctx.vendor_master),
        "accounting": sorted(e.model_dump_json() for e in ctx.accounting_entries),
    }
    return hashlib.sha256(json.dumps(bounds, sort_keys=True).encode()).hexdigest()


def _outcome(ctx: GraphContext, graph, run_id: uuid.UUID) -> RunOutcome:
    config = {"configurable": {"thread_id": str(run_id)}}
    snapshot = graph.get_state(config)
    interrupted = bool(snapshot.next)
    pending: list[dict[str, Any]] = []
    if interrupted:
        for task in snapshot.tasks:
            for itr in task.interrupts:
                pending = list(itr.value.get("items", []))
    with session_scope(ctx.engine) as s:
        run = run_repo.get_run(s, run_id)
        return RunOutcome(run_id, run.status, interrupted, pending)


def start_run(
    ctx: GraphContext,
    saver: PostgresSaver,
    *,
    statement: Path,
    invoices: Path,
    period_start: date,
    period_end: date,
    force_new: bool = False,
) -> RunOutcome:
    """Create a run and execute the graph until it ends or reaches the human-review gate.

    The same inputs and settings return the finished run unless `force_new` is set; reruns of the
    database stay safe either way (every write is idempotent).
    """
    hashes = [validate_upload(p, ctx.max_upload_bytes).sha256 for p in (statement, invoices)]
    fingerprint = sha256_hex(
        input_fingerprint(hashes, period_start, period_end) + _config_hash(ctx)
    )
    graph = build_graph(ctx, saver)
    with session_scope(ctx.engine) as s:
        existing = None if force_new else run_repo.find_completed_run(s, fingerprint)
        if existing is not None:
            return RunOutcome(existing.run_id, existing.status, reused=True)
        run = run_repo.create_run(
            s, period_start=period_start, period_end=period_end,
            input_fingerprint=fingerprint, config_hash=_config_hash(ctx),
        )  # fmt: skip
        run_id = run.run_id
    graph.invoke(
        {
            "run_id": str(run_id),
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "files": {"statement": str(statement), "invoices": str(invoices)},
        },
        {"configurable": {"thread_id": str(run_id)}},
    )
    return _outcome(ctx, graph, run_id)


def resume_run(ctx: GraphContext, saver: PostgresSaver, run_id: uuid.UUID) -> RunOutcome:
    """Continue a run that is waiting for review, from its PostgreSQL checkpoint."""
    with session_scope(ctx.engine) as s:
        run = run_repo.get_run(s, run_id)
        if run is None:
            raise LookupError(f"audit run {run_id} not found")
        if run.status != "WAITING_FOR_REVIEW":
            raise ValueError(f"run {run_id} is {run.status}; only a waiting run can be resumed")
    graph = build_graph(ctx, saver)
    graph.invoke(Command(resume="decisions-recorded"), {"configurable": {"thread_id": str(run_id)}})
    return _outcome(ctx, graph, run_id)


def run_status(ctx: GraphContext, saver: PostgresSaver, run_id: uuid.UUID) -> RunOutcome:
    return _outcome(ctx, build_graph(ctx, saver), run_id)
