"""SQLAlchemy 2 models for the 17 business tables of docs/LLD.md Appendix A.

The Alembic baseline (`alembic/sql/0001_baseline.sql`) is the schema authority and owns the CHECK
constraints and indexes. These models describe the same tables for typed access;
`tests/integration/test_persistence.py` fails if a column drifts.
Money is `NUMERIC(18,2)` in PostgreSQL and `Decimal` in Python.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

Money = Numeric(18, 2)
_NOW = func.now()


class Base(DeclarativeBase):
    pass


def _id() -> Mapped[int]:
    return mapped_column(BigInteger, primary_key=True, autoincrement=True)


class AuditRun(Base):
    __tablename__ = "audit_runs"
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    thread_id: Mapped[str] = mapped_column(Text, unique=True)
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Text, server_default="CREATED")
    input_fingerprint: Mapped[str] = mapped_column(Text)
    config_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SourceDocument(Base):
    __tablename__ = "source_documents"
    source_document_id: Mapped[int] = _id()
    sha256: Mapped[str] = mapped_column(CHAR(64), unique=True)
    doc_type: Mapped[str] = mapped_column(Text)
    file_name: Mapped[str] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class AuditRunDocument(Base):
    __tablename__ = "audit_run_documents"
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("audit_runs.run_id"), primary_key=True
    )
    source_document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("source_documents.source_document_id"), primary_key=True
    )


class Vendor(Base):
    __tablename__ = "vendors"
    vendor_id: Mapped[int] = _id()
    vendor_name: Mapped[str] = mapped_column(Text, unique=True)
    normalized_name: Mapped[str] = mapped_column(Text)


class Invoice(Base):
    __tablename__ = "invoices"
    invoice_id: Mapped[str] = mapped_column(Text, primary_key=True)
    vendor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("vendors.vendor_id"))
    invoice_date: Mapped[date] = mapped_column(Date)
    taxable_value: Mapped[Decimal] = mapped_column(Money)
    cgst: Mapped[Decimal] = mapped_column(Money)
    sgst: Mapped[Decimal] = mapped_column(Money)
    total_amount: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(CHAR(3), server_default="INR")
    source_document_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("source_documents.source_document_id")
    )
    source_file: Mapped[str] = mapped_column(
        Text, server_default="03_Synthetic_Vendor_Invoices.pdf"
    )
    source_page: Mapped[int | None] = mapped_column(Integer)
    source_record_key: Mapped[str] = mapped_column(Text, unique=True)
    record_hash: Mapped[str | None] = mapped_column(CHAR(64))
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class BankStatement(Base):
    __tablename__ = "bank_statements"
    statement_id: Mapped[int] = _id()
    source_document_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("source_documents.source_document_id"), unique=True
    )
    account_ref: Mapped[str] = mapped_column(Text)
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    opening_balance: Mapped[Decimal] = mapped_column(Money)
    closing_balance: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(CHAR(3), server_default="INR")


class BankTransaction(Base):
    __tablename__ = "bank_transactions"
    transaction_id: Mapped[str] = mapped_column(Text, primary_key=True)
    statement_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("bank_statements.statement_id")
    )
    transaction_date: Mapped[date] = mapped_column(Date)
    mode: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    invoice_reference: Mapped[str | None] = mapped_column(Text)
    direction: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Money)
    bank_reference: Mapped[str | None] = mapped_column(Text, unique=True)
    txn_category: Mapped[str | None] = mapped_column(Text)
    source_document_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("source_documents.source_document_id")
    )
    source_file: Mapped[str] = mapped_column(Text, server_default="02_Synthetic_Bank_Statement.pdf")
    source_page: Mapped[int | None] = mapped_column(Integer)
    source_record_key: Mapped[str] = mapped_column(Text, unique=True)
    record_hash: Mapped[str | None] = mapped_column(CHAR(64))
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class AccountingEntry(Base):
    __tablename__ = "accounting_entries"
    entry_id: Mapped[int] = _id()
    invoice_id: Mapped[str | None] = mapped_column(Text, ForeignKey("invoices.invoice_id"))
    vendor_name: Mapped[str] = mapped_column(Text)
    booked_total: Mapped[Decimal] = mapped_column(Money)
    booked_tax: Mapped[Decimal] = mapped_column(Money)
    entry_date: Mapped[date] = mapped_column(Date)
    source_record_key: Mapped[str] = mapped_column(Text, unique=True)


class ReconciliationRun(Base):
    __tablename__ = "reconciliation_runs"
    reconciliation_run_id: Mapped[int] = _id()
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    attempt_no: Mapped[int] = mapped_column(Integer)
    strategy: Mapped[str] = mapped_column(Text)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'"))
    result_hash: Mapped[str] = mapped_column(CHAR(64))
    unresolved_count: Mapped[int] = mapped_column(Integer, server_default="0")
    outcome: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ReconciliationMatch(Base):
    __tablename__ = "reconciliation_matches"
    match_id: Mapped[int] = _id()
    reconciliation_run_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("reconciliation_runs.reconciliation_run_id")
    )
    transaction_id: Mapped[str] = mapped_column(
        Text, ForeignKey("bank_transactions.transaction_id")
    )
    invoice_id: Mapped[str | None] = mapped_column(Text, ForeignKey("invoices.invoice_id"))
    matched_amount: Mapped[Decimal] = mapped_column(Money)
    match_type: Mapped[str] = mapped_column(Text)
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    rationale: Mapped[str] = mapped_column(Text)
    review_status: Mapped[str] = mapped_column(Text, server_default="NOT_REQUIRED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class AuditException(Base):
    __tablename__ = "audit_exceptions"
    exception_id: Mapped[int] = _id()
    fingerprint: Mapped[str] = mapped_column(CHAR(64), unique=True)
    exception_type: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(Text)
    related_transaction_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("bank_transactions.transaction_id")
    )
    related_invoice_id: Mapped[str | None] = mapped_column(Text, ForeignKey("invoices.invoice_id"))
    amount: Mapped[Decimal | None] = mapped_column(Money)
    explanation: Mapped[str] = mapped_column(Text)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'"))
    status: Mapped[str] = mapped_column(Text, server_default="OPEN")
    first_seen_run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    last_seen_run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ExceptionSource(Base):
    __tablename__ = "exception_sources"
    exception_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("audit_exceptions.exception_id"), primary_key=True
    )
    source_type: Mapped[str] = mapped_column(Text, primary_key=True)
    source_id: Mapped[str] = mapped_column(Text, primary_key=True)
    role: Mapped[str] = mapped_column(Text, server_default="EVIDENCE")


class ExceptionHistory(Base):
    __tablename__ = "exception_history"
    history_id: Mapped[int] = _id()
    exception_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("audit_exceptions.exception_id")
    )
    event_type: Mapped[str] = mapped_column(Text)
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)
    run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ReviewDecision(Base):
    __tablename__ = "review_decisions"
    review_decision_id: Mapped[int] = _id()
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    exception_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("audit_exceptions.exception_id")
    )
    review_item_type: Mapped[str] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(Text)
    reviewer: Mapped[str] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ValidationIssue(Base):
    __tablename__ = "validation_issues"
    issue_id: Mapped[int] = _id()
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    source_document_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("source_documents.source_document_id")
    )
    source_page: Mapped[int | None] = mapped_column(Integer)
    record_ref: Mapped[str | None] = mapped_column(Text)
    code: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(Text)
    message: Mapped[str] = mapped_column(Text)
    resolved: Mapped[bool] = mapped_column(Boolean, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class ReportArtifact(Base):
    __tablename__ = "report_artifacts"
    artifact_id: Mapped[int] = _id()
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    format: Mapped[str] = mapped_column(Text)
    file_path: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(CHAR(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"
    event_id: Mapped[int] = _id()
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("audit_runs.run_id"))
    node: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class FindingAction(Base):
    """Follow-up work on a finding. Its status never changes the finding's status (ADR-15)."""

    __tablename__ = "finding_actions"
    action_id: Mapped[int] = _id()
    exception_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("audit_exceptions.exception_id")
    )
    action_description: Mapped[str] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(Text)
    owner_role: Mapped[str | None] = mapped_column(Text)
    required_evidence: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="NOT_STARTED")
    due_date: Mapped[date | None] = mapped_column(Date)
    created_by: Mapped[str] = mapped_column(Text)
    updated_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)


class FindingActionEvent(Base):
    __tablename__ = "finding_action_events"
    event_id: Mapped[int] = _id()
    action_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("finding_actions.action_id"))
    event_type: Mapped[str] = mapped_column(Text)
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=_NOW)
