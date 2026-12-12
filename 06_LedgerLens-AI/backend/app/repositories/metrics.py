"""Read-only aggregate queries for the metrics package. All metric SQL lives here."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.models import (
    AuditException,
    AuditRun,
    ExceptionSource,
    FindingAction,
    ReconciliationMatch,
    ReconciliationRun,
    ReviewDecision,
    SourceDocument,
    ValidationIssue,
    WorkflowEvent,
)


@dataclass(frozen=True)
class RawFacts:
    """Plain counts and timestamps from PostgreSQL. No arithmetic or rates live here."""

    now: datetime
    run_status: dict[str, int] = field(default_factory=dict)
    run_durations_s: list[float] = field(default_factory=list)
    events: list[tuple[str, str, str, datetime]] = field(default_factory=list)  # run,node,status,ts
    recon_attempts: dict[str, int] = field(default_factory=dict)  # run -> max attempt_no
    recon_outcomes: dict[str, int] = field(default_factory=dict)
    match_types: dict[str, int] = field(default_factory=dict)  # last attempt per run only
    matches_in_review: int = 0
    issues_total: int = 0
    issues_unresolved: int = 0
    docs_total: int = 0
    docs_with_pages: int = 0
    exc_by_status: dict[str, int] = field(default_factory=dict)
    exc_by_type: dict[str, int] = field(default_factory=dict)
    exc_open_by_severity: dict[str, int] = field(default_factory=dict)
    exc_with_sources: int = 0
    decisions_total: int = 0
    first_decision_hours: list[float] = field(default_factory=list)
    open_ages_hours: list[float] = field(default_factory=list)  # unreviewed OPEN findings
    actions_by_status: dict[str, int] = field(default_factory=dict)


def _counts(session: Session, col, *where) -> dict[str, int]:
    stmt = select(col, func.count()).group_by(col)
    for w in where:
        stmt = stmt.where(w)
    return {str(k): int(n) for k, n in session.execute(stmt).all()}


def collect(session: Session, run_id: uuid.UUID | None = None) -> RawFacts:
    """Facts for one run, or for every run when `run_id` is None."""
    now = session.execute(select(func.now())).scalar_one()
    run_f = AuditRun.run_id == run_id if run_id else True
    ev_f = WorkflowEvent.run_id == run_id if run_id else True
    rr_f = ReconciliationRun.run_id == run_id if run_id else True
    # exceptions are shared across runs by fingerprint: scope by first/last seen
    ex_f = (
        (AuditException.first_seen_run_id == run_id) | (AuditException.last_seen_run_id == run_id)
        if run_id
        else True
    )
    run_status = _counts(session, AuditRun.status, run_f)
    durations = [
        (done - start).total_seconds()
        for start, done in session.execute(
            select(AuditRun.created_at, AuditRun.completed_at).where(
                run_f, AuditRun.completed_at.is_not(None)
            )
        ).all()
    ]
    events = [
        (str(r), n, s, t)
        for r, n, s, t in session.execute(
            select(WorkflowEvent.run_id, WorkflowEvent.node, WorkflowEvent.status,
                   WorkflowEvent.created_at).where(ev_f)
            .order_by(WorkflowEvent.run_id, WorkflowEvent.created_at, WorkflowEvent.event_id)
        ).all()
    ]  # fmt: skip
    attempts = {
        str(r): int(n)
        for r, n in session.execute(
            select(ReconciliationRun.run_id, func.max(ReconciliationRun.attempt_no))
            .where(rr_f).group_by(ReconciliationRun.run_id)
        ).all()
    }  # fmt: skip
    newest = (
        select(ReconciliationRun.run_id, func.max(ReconciliationRun.attempt_no))
        .where(rr_f).group_by(ReconciliationRun.run_id)
    )  # fmt: skip
    last = select(ReconciliationRun.reconciliation_run_id).where(
        tuple_(ReconciliationRun.run_id, ReconciliationRun.attempt_no).in_(newest)
    )
    match_in = ReconciliationMatch.reconciliation_run_id.in_(last)
    in_review = session.execute(
        select(func.count()).where(match_in, ReconciliationMatch.review_status != "NOT_REQUIRED")
    ).scalar_one()
    iss_f = ValidationIssue.run_id == run_id if run_id else True
    issues = session.execute(
        select(func.count(), func.count().filter(ValidationIssue.resolved.is_(False)))
        .select_from(ValidationIssue)
        .where(iss_f)
    ).one()
    docs = session.execute(
        select(func.count(), func.count(SourceDocument.page_count)).select_from(SourceDocument)
    ).one()  # documents are registered globally by hash, not per run
    open_rows = session.execute(
        select(AuditException.exception_id, AuditException.created_at).where(
            ex_f, AuditException.status == "OPEN"
        )
    ).all()
    reviewed = {
        i
        for (i,) in session.execute(
            select(ReviewDecision.exception_id).where(ReviewDecision.exception_id.is_not(None))
        ).all()
    }
    first = session.execute(
        select(AuditException.created_at, func.min(ReviewDecision.created_at))
        .join(ReviewDecision, ReviewDecision.exception_id == AuditException.exception_id)
        .where(ex_f).group_by(AuditException.exception_id, AuditException.created_at)
    ).all()  # fmt: skip
    with_src = session.execute(
        select(func.count(func.distinct(ExceptionSource.exception_id)))
        .join(AuditException, AuditException.exception_id == ExceptionSource.exception_id)
        .where(ex_f)
    ).scalar_one()
    dec_f = ReviewDecision.run_id == run_id if run_id else True
    return RawFacts(
        now=now,
        run_status=run_status,
        run_durations_s=durations,
        events=events,
        recon_attempts=attempts,
        recon_outcomes=_counts(session, ReconciliationRun.outcome, rr_f),
        match_types=_counts(session, ReconciliationMatch.match_type, match_in),
        matches_in_review=int(in_review),
        issues_total=int(issues[0]),
        issues_unresolved=int(issues[1]),
        docs_total=int(docs[0]),
        docs_with_pages=int(docs[1]),
        exc_by_status=_counts(session, AuditException.status, ex_f),
        exc_by_type=_counts(session, AuditException.exception_type, ex_f),
        exc_open_by_severity=_counts(
            session, AuditException.severity, ex_f, AuditException.status == "OPEN"
        ),
        exc_with_sources=int(with_src),
        decisions_total=int(
            session.execute(
                select(func.count()).select_from(ReviewDecision).where(dec_f)
            ).scalar_one()
        ),
        first_decision_hours=[(d - c).total_seconds() / 3600 for c, d in first],
        open_ages_hours=[
            (now - c).total_seconds() / 3600 for i, c in open_rows if i not in reviewed
        ],
        actions_by_status=_counts(
            session,
            FindingAction.status,
            FindingAction.exception_id.in_(select(AuditException.exception_id).where(ex_f)),
        ),
    )
