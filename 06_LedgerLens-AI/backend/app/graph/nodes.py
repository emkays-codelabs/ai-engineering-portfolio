"""The 14 canonical nodes (docs/LLD.md section 4.1). Each opens its own short transaction.

Nodes are idempotent: a node replayed after a crash cannot duplicate rows (LLD section 10.2).
Agents and tools do the work; a node only moves identifiers and counters through the state.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from langgraph.errors import GraphBubbleUp
from langgraph.types import interrupt
from sqlalchemy.engine import Engine

from app.agents import auditra, sentrix, taxora
from app.config import Settings
from app.database import session_scope
from app.domain.duplicates import DuplicateParams
from app.domain.matching import MatchParams, retry_params
from app.domain.validators import validate_invoice_total, validate_statement_balance
from app.extraction.errors import ExtractionError
from app.extraction.upload import validate_upload
from app.graph.retry_policy import extraction_strategy, has_progress, retry_verdict
from app.graph.state import RunState
from app.llm import build_llm_client
from app.repositories import documents as doc_repo
from app.repositories import events as event_repo
from app.repositories import exceptions as exception_repo
from app.repositories import reviews as review_repo
from app.repositories import runs as run_repo
from app.repositories import validation_issues as issue_repo
from app.schemas.findings import ValidationIssue
from app.schemas.records import AccountingEntry, BankTransaction, Invoice, StatementHeader
from app.tools.audit_report import generate_audit_report
from app.tools.bank_statement import read_bank_statement
from app.tools.database_loader import load_records_to_db
from app.tools.invoice_extraction import extract_invoice_data
from app.tools.transaction_matching import STRATEGIES as MATCH_STRATEGIES
from app.tools.transaction_matching import match_transactions

log = logging.getLogger(__name__)

Node = Callable[[RunState], dict[str, Any]]


@dataclass(frozen=True)
class GraphContext:
    """Everything a node needs that is not run state: connections, bounds and reference data."""

    engine: Engine
    max_extraction_repairs: int = 2
    max_reconciliation_retries: int = 2
    max_reviewer_investigations: int = 1
    max_upload_bytes: int = 10 * 1024 * 1024
    tax_tolerance: Decimal = Decimal("0.01")
    amount_tolerance: Decimal = Decimal("0.00")
    min_confidence_auto: Decimal = Decimal("0.90")
    unusual_multiple: int = 5
    duplicate_params: DuplicateParams = field(default_factory=DuplicateParams)
    high_risk_severities: tuple[str, ...] = ("HIGH",)
    reports_dir: Path = Path("reports")
    accounting_entries: Sequence[AccountingEntry] = ()
    vendor_master: Sequence[str] = ()
    llm: Any | None = None  # an `LLMClient`, or None for templated text only

    @classmethod
    def from_settings(cls, engine: Engine, s: Settings, **overrides: Any) -> GraphContext:
        overrides.setdefault("llm", build_llm_client(s))
        return cls(
            engine=engine,
            max_extraction_repairs=s.max_extraction_repairs,
            max_reconciliation_retries=s.max_reconciliation_retries,
            max_reviewer_investigations=s.max_reviewer_investigations,
            max_upload_bytes=s.max_upload_mb * 1024 * 1024,
            tax_tolerance=s.tax_tolerance_inr,
            amount_tolerance=s.amount_tolerance_inr,
            min_confidence_auto=Decimal(str(s.min_confidence_auto)),
            unusual_multiple=s.unusual_amount_multiple,
            duplicate_params=DuplicateParams(s.duplicate_close_days, s.duplicate_lookback_days),
            high_risk_severities=tuple(s.high_risk_severities),
            reports_dir=s.reports_dir,
            **overrides,
        )


def _run_id(state: RunState) -> uuid.UUID:
    return uuid.UUID(state["run_id"])


def _period(state: RunState) -> tuple[date, date]:
    return date.fromisoformat(state["period_start"]), date.fromisoformat(state["period_end"])


def _dump(model: Any) -> Any:
    return model.model_dump(mode="json")


def _extracted_records(state: RunState):
    ex = state.get("extracted", {})
    st = ex.get("statement", {})
    header = StatementHeader.model_validate(st["header"]) if st.get("header") else None
    txns = [BankTransaction.model_validate(t) for t in st.get("transactions", [])]
    invoices = [Invoice.model_validate(i) for i in ex.get("invoices", {}).get("invoices", [])]
    return header, txns, invoices


def instrument(ctx: GraphContext, name: str, fn: Node, *, success_event: bool = True) -> Node:
    """Record a workflow event per node and turn an unexpected error into a FAILED run.

    A graph interrupt is not an error and passes through untouched.
    """

    def wrapped(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        try:
            out = fn(state)
        except GraphBubbleUp:
            raise
        except Exception as exc:  # noqa: BLE001 - any node failure is terminal for the run
            code = getattr(exc, "code", "NODE_FAILED")
            log.error("node %s failed: %s", name, type(exc).__name__)
            with session_scope(ctx.engine) as s:
                event_repo.record_event(
                    s, run_id=run_id, node=name, status="FAILED", detail={"code": code}
                )
            if name == "completion_node":
                _force_failed(ctx, run_id)  # nothing after this node can set the status
            return {"error": {"node": name, "code": str(code), "message": str(exc)[:300]}}
        if success_event:
            with session_scope(ctx.engine) as s:
                event_repo.record_event(s, run_id=run_id, node=name, status="SUCCEEDED")
        return out

    return wrapped


def _force_failed(ctx: GraphContext, run_id: uuid.UUID) -> None:
    try:
        with session_scope(ctx.engine) as s:
            run_repo.set_status(s, run_id, "FAILED")
    except Exception:  # noqa: BLE001 - already failing; the original error is what we report
        log.error("could not mark run %s FAILED", run_id)


def build_nodes(ctx: GraphContext) -> dict[str, Node]:
    def intake_node(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        with session_scope(ctx.engine) as s:
            for doc_type, key in (("BANK_STATEMENT", "statement"), ("VENDOR_INVOICES", "invoices")):
                info = validate_upload(Path(state["files"][key]), ctx.max_upload_bytes)
                doc = doc_repo.register_document(
                    s, sha256=info.sha256, doc_type=doc_type, file_name=info.file_name,
                    page_count=None,
                )  # fmt: skip
                doc_repo.link_document_to_run(s, run_id, doc.source_document_id)
            run_repo.set_status(s, run_id, "RUNNING")
        return {"status": "RUNNING", "repair_attempts": 0, "reconciliation_attempts": 0,
                "reviewer_investigations": 0, "decisions_consumed": 0, "last_result_hash": None,
                "retry_log": [], "extraction_strategy_log": [], "corrected": False}  # fmt: skip

    def extraction_node(state: RunState) -> dict[str, Any]:
        strategy = extraction_strategy(state.get("repair_attempts", 0))
        stmt = read_bank_statement(Path(state["files"]["statement"]), strategy)
        inv = extract_invoice_data(Path(state["files"]["invoices"]), strategy)
        log_entry = {"attempt": state.get("repair_attempts", 0), "strategy": strategy}
        return {
            "extracted": {
                "statement": {
                    "header": _dump(stmt.header) if stmt.header else None,
                    "transactions": [_dump(t) for t in stmt.transactions],
                    "issues": [_dump(i) for i in stmt.issues],
                },
                "invoices": {
                    "invoices": [_dump(i) for i in inv.invoices],
                    "issues": [_dump(i) for i in inv.issues],
                },
            },
            "extraction_strategy_log": [*state.get("extraction_strategy_log", []), log_entry],
        }

    def validation_node(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        ex = state["extracted"]
        header, txns, invoices = _extracted_records(state)
        issues = [ValidationIssue.model_validate(i) for i in ex["statement"]["issues"]]
        issues += [ValidationIssue.model_validate(i) for i in ex["invoices"]["issues"]]
        if header is not None and txns:
            issues += validate_statement_balance(header, txns)
        for invoice in invoices:
            issues += validate_invoice_total(invoice, ctx.tax_tolerance)
        errors = [i for i in issues if i.severity == "ERROR"]
        with session_scope(ctx.engine) as s:
            for i in issues:
                issue_repo.record_issue(
                    s, run_id=run_id, code=i.code, severity=i.severity, message=i.message,
                    record_ref=i.record_ref,
                )  # fmt: skip
        signature = sorted([i.code, i.record_ref or ""] for i in errors)
        return {
            "validation_errors": len(errors),
            "issue_signature": signature,
            "progress": has_progress(signature, state.get("issue_signature")),
        }

    def repair_node(state: RunState) -> dict[str, Any]:
        n = state.get("repair_attempts", 0) + 1
        return {"repair_attempts": n}  # the next extraction uses the next strategy

    def database_load_node(state: RunState) -> dict[str, Any]:
        header, txns, invoices = _extracted_records(state)
        if header is None:
            raise ExtractionError("EXTRACTION_INCOMPLETE", "statement header missing")
        with session_scope(ctx.engine) as s:
            docs = {d.doc_type: d.source_document_id
                    for d in doc_repo.list_run_documents(s, _run_id(state))}  # fmt: skip
            loaded = load_records_to_db(
                s, header=header, transactions=txns, invoices=invoices,
                accounting_entries=ctx.accounting_entries, vendor_master=ctx.vendor_master,
                statement_document_id=docs.get("BANK_STATEMENT"),
                invoices_document_id=docs.get("VENDOR_INVOICES"),
            )  # fmt: skip
        if loaded.conflicts:
            # Records already stored with other content, or from another document, are not this
            # run's records. Carrying on would reconcile a fragment and report it as complete.
            with session_scope(ctx.engine) as s:
                for key in loaded.conflicts[:20]:
                    issue_repo.record_issue(
                        s, run_id=_run_id(state), code="RECORD_CONFLICT", severity="ERROR",
                        message="record already stored with different content or from another "
                        "document; it was not loaded", record_ref=key,
                    )  # fmt: skip
            raise ExtractionError(
                "RECORD_CONFLICT", f"{len(loaded.conflicts)} record(s) conflict with stored data"
            )
        return {}

    def reconciliation_node(state: RunState) -> dict[str, Any]:
        n = state.get("reconciliation_attempts", 0)
        with session_scope(ctx.engine) as s:
            result = match_transactions(
                s, _run_id(state), n, retry_params(n, MatchParams()),
                previous_hash=state.get("last_result_hash"),
                max_retries=ctx.max_reconciliation_retries,
                min_confidence_auto=ctx.min_confidence_auto,
            )  # fmt: skip
        return {"current_hash": result.result_hash, "unresolved_count": len(result.unresolved)}

    def retry_decision_node(state: RunState) -> dict[str, Any]:
        n = state.get("reconciliation_attempts", 0)
        verdict = retry_verdict(
            attempt_no=n,
            unresolved_count=state.get("unresolved_count", 0),
            max_retries=ctx.max_reconciliation_retries,
            current_hash=state["current_hash"],
            previous_hash=state.get("last_result_hash"),
        )
        entry = {"attempt": n, "strategy": MATCH_STRATEGIES.get(n, MATCH_STRATEGIES[2]),
                 "outcome": verdict.outcome, "result_hash": state["current_hash"]}  # fmt: skip
        return {
            "retry": verdict.retry,
            "retry_outcome": verdict.outcome,
            "last_result_hash": state["current_hash"],
            "retry_log": [*state.get("retry_log", []), entry],
        }

    def investigation_node(state: RunState) -> dict[str, Any]:
        # The next attempt runs the cascade again with CHANGED parameters (retry_params).
        return {"reconciliation_attempts": state.get("reconciliation_attempts", 0) + 1,
                "review_outcome": None}  # fmt: skip

    def tax_analysis_node(state: RunState) -> dict[str, Any]:
        start, end = _period(state)
        with session_scope(ctx.engine) as s:
            taxora.analyze(s, _run_id(state), start, end, tolerance=ctx.tax_tolerance)
        return {}

    def anomaly_analysis_node(state: RunState) -> dict[str, Any]:
        start, end = _period(state)
        with session_scope(ctx.engine) as s:
            sentrix.analyze(
                s, _run_id(state), start, end, duplicate_params=ctx.duplicate_params,
                unusual_multiple=ctx.unusual_multiple, tolerance=ctx.amount_tolerance,
            )  # fmt: skip
        return {}

    def audit_review_node(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        with session_scope(ctx.engine) as s:
            result = auditra.review(s, run_id)
            gap_ids = {g.exception_id for g in result.gaps}
            items: list[dict[str, Any]] = [
                {"item_type": "EXCEPTION", "exception_id": e.exception_id}
                for e in result.findings
                if e.status == "UNDER_REVIEW"
                and (e.severity in ctx.high_risk_severities or e.exception_id in gap_ids)
            ]
            items += [
                {"item_type": "MATCH_CANDIDATE", "match_id": m} for m in result.pending_match_ids
            ]
            ids = [e.exception_id for e in result.findings]
        return {"exception_ids": ids, "pending_review_items": items,
                "requires_gate": result.requires_gate}  # fmt: skip

    def human_review_node(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        extraction = bool(state.get("validation_errors"))
        items = (
            [{"item_type": "EXTRACTION_FAILURE", "files": sorted(state["files"].values())}]
            if extraction
            else state.get("pending_review_items", [])
        )
        consumed = state.get("decisions_consumed", 0)
        # This node re-executes from the top on every resume. The first entry of a gate records
        # the pause; a re-entry (the last event of this node is already INTERRUPTED) must not,
        # and must not hand the run back to WAITING_FOR_REVIEW while it is being resumed.
        with session_scope(ctx.engine) as s:
            last = [e for e in event_repo.list_events(s, run_id) if e.node == "human_review_node"]
            reentry = bool(last) and last[-1].status == "INTERRUPTED"
            if not reentry:
                run_repo.set_status(s, run_id, "WAITING_FOR_REVIEW")
                event_repo.record_event(
                    s, run_id=run_id, node="human_review_node", status="INTERRUPTED",
                    detail={"items": len(items), "kind": "EXTRACTION" if extraction else "AUDIT"},
                )  # fmt: skip
        repeat = False
        while True:
            if repeat:  # decisions are incomplete: the run pauses again, so it waits again
                with session_scope(ctx.engine) as s:
                    run_repo.set_status(s, run_id, "WAITING_FOR_REVIEW")
            repeat = True
            interrupt({"run_id": state["run_id"], "kind": "EXTRACTION" if extraction else "AUDIT",
                       "items": items})  # fmt: skip
            with session_scope(ctx.engine) as s:
                new = review_repo.list_decisions(s, run_id)[consumed:]
            new = [d for d in new if _belongs_to_gate(extraction, d)]
            if _review_complete(extraction, items, new):
                break
        update = _consume_decisions(state, new, ctx)
        with session_scope(ctx.engine) as s:
            if run_repo.get_run(s, run_id).status in {"WAITING_FOR_REVIEW", "RUNNING"}:
                run_repo.set_status(s, run_id, "RUNNING")
                event_repo.record_event(
                    s, run_id=run_id, node="human_review_node", status="RESUMED",
                    detail={"decisions": len(new), "outcome": update["review_outcome"]},
                )  # fmt: skip
            update["decisions_consumed"] = len(review_repo.list_decisions(s, run_id))
        return update

    def report_generation_node(state: RunState) -> dict[str, Any]:
        with session_scope(ctx.engine) as s:
            artifacts = generate_audit_report(
                s, _run_id(state), out_dir=ctx.reports_dir, llm=ctx.llm
            )
            ids = [a.artifact_id for a in artifacts]
        return {"report_artifacts": ids}

    def completion_node(state: RunState) -> dict[str, Any]:
        run_id = _run_id(state)
        failed = bool(state.get("error")) or state.get("review_outcome") == "ABORT"
        with session_scope(ctx.engine) as s:
            if failed:
                status = "FAILED"
            else:
                open_items = [
                    e for e in exception_repo.list_exceptions_for_run(s, run_id)
                    if e.status in {"OPEN", "UNDER_REVIEW"}
                ]  # fmt: skip
                status = "COMPLETED_WITH_OPEN_ITEMS" if open_items else "COMPLETED"
            run_repo.set_status(s, run_id, status)
            event_status = "FAILED" if failed else "SUCCEEDED"
            err = state.get("error")
            reason = (
                (err or {}).get("code", "NODE_FAILED")
                if err
                else ("REVIEWER_ABORT" if failed else None)
            )
            event_repo.record_event(
                s, run_id=run_id, node="completion_node", status=event_status,
                detail={"status": status, "reason": reason},
            )  # fmt: skip
        return {"status": status}

    nodes: dict[str, Node] = {
        "intake_node": intake_node,
        "extraction_node": extraction_node,
        "validation_node": validation_node,
        "repair_node": repair_node,
        "database_load_node": database_load_node,
        "reconciliation_node": reconciliation_node,
        "retry_decision_node": retry_decision_node,
        "investigation_node": investigation_node,
        "tax_analysis_node": tax_analysis_node,
        "anomaly_analysis_node": anomaly_analysis_node,
        "audit_review_node": audit_review_node,
        "human_review_node": human_review_node,
        "report_generation_node": report_generation_node,
        "completion_node": completion_node,
    }
    # These two record their own events (INTERRUPTED/RESUMED, the final status).
    own_events = {"completion_node", "human_review_node"}
    return {
        name: instrument(ctx, name, fn, success_event=name not in own_events)
        for name, fn in nodes.items()
    }


def _belongs_to_gate(extraction: bool, d: Any) -> bool:
    """A decision counts only at the gate it was meant for (ABORT counts at either)."""
    if d.decision == "ABORT":
        return True
    return (d.review_item_type == "EXTRACTION_FAILURE") == extraction


def _review_complete(extraction: bool, items: list[dict[str, Any]], new: list[Any]) -> bool:
    if any(d.decision == "ABORT" for d in new):
        return True
    if extraction:
        return any(d.review_item_type == "EXTRACTION_FAILURE" for d in new)
    decided = {
        ("EXCEPTION", d.exception_id) if d.review_item_type == "EXCEPTION"
        else ("MATCH_CANDIDATE", (d.payload or {}).get("match_id"))
        for d in new
    }  # fmt: skip
    wanted = {
        ("EXCEPTION", i["exception_id"]) if i["item_type"] == "EXCEPTION"
        else ("MATCH_CANDIDATE", i["match_id"])
        for i in items
    }  # fmt: skip
    return wanted <= decided


def _consume_decisions(state: RunState, new: list[Any], ctx: GraphContext) -> dict[str, Any]:
    """Turn the new decisions into one routing outcome (LLD 4.2 order: abort, correct, more)."""
    if any(d.decision == "ABORT" for d in new):
        return {"review_outcome": "ABORT"}
    corrections = [d for d in new if d.decision == "CORRECT"]
    if corrections:
        extracted = dict(state["extracted"])
        for d in corrections:
            payload = d.payload or {}
            if "statement" in payload:
                extracted["statement"] = {**payload["statement"], "issues": []}
            if "invoices" in payload:
                extracted["invoices"] = {"invoices": payload["invoices"], "issues": []}
        return {"review_outcome": "CORRECT", "extracted": extracted, "corrected": True}
    wants_more = any(d.decision == "REQUEST_MORE_EVIDENCE" for d in new)
    used = state.get("reviewer_investigations", 0)
    widest = len(MATCH_STRATEGIES) - 1  # the last parameter set; a further pass would be identical
    if (
        wants_more
        and used < ctx.max_reviewer_investigations
        and state.get("reconciliation_attempts", 0) < widest
    ):
        return {"review_outcome": "INVESTIGATE", "reviewer_investigations": used + 1}
    return {"review_outcome": "REPORT"}
