"""Validation issues. A rerun records an issue once (key: run, document, page, record, code)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ValidationIssue

SEVERITIES = {"WARNING", "ERROR"}


def record_issue(
    session: Session,
    *,
    run_id: uuid.UUID,
    code: str,
    severity: str,
    message: str,
    source_document_id: int | None = None,
    source_page: int | None = None,
    record_ref: str | None = None,
) -> tuple[ValidationIssue, bool]:
    """Insert the issue unless the same one exists; returns `(issue, created)`."""
    if severity not in SEVERITIES:
        raise ValueError(f"invalid severity {severity!r}")
    stmt = select(ValidationIssue).where(
        ValidationIssue.run_id == run_id,
        ValidationIssue.code == code,
        ValidationIssue.source_document_id.is_not_distinct_from(source_document_id),
        ValidationIssue.source_page.is_not_distinct_from(source_page),
        ValidationIssue.record_ref.is_not_distinct_from(record_ref),
    )
    existing = session.execute(stmt).scalars().first()
    if existing is not None:
        return existing, False
    issue = ValidationIssue(
        run_id=run_id,
        code=code,
        severity=severity,
        message=message,
        source_document_id=source_document_id,
        source_page=source_page,
        record_ref=record_ref,
    )
    session.add(issue)
    session.flush()
    return issue, True


def list_issues(session: Session, run_id: uuid.UUID) -> list[ValidationIssue]:
    stmt = select(ValidationIssue).where(ValidationIssue.run_id == run_id)
    return list(session.execute(stmt.order_by(ValidationIssue.issue_id)).scalars())
