"""Typed results of the deterministic rules. These carry evidence ids, never LLM prose."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Money, NonNegativeMoney
from app.schemas.enums import ExceptionType, InvoiceState, MatchType, ReviewStatus, Severity


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class MatchDecision(_Frozen):
    """One cascade outcome for one transaction (one row of `reconciliation_matches`)."""

    transaction_id: str
    invoice_id: str | None
    matched_amount: NonNegativeMoney
    match_type: MatchType
    confidence: Decimal = Field(ge=0, le=1)
    rationale: str
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED
    raises: ExceptionType | None = None  # exception type this outcome implies, if any


class InvoicePosition(_Frozen):
    invoice_id: str
    total: NonNegativeMoney
    paid: NonNegativeMoney
    surplus: NonNegativeMoney
    outstanding: NonNegativeMoney
    state: InvoiceState


class DuplicateCandidate(_Frozen):
    invoice_reference: str
    original_transaction_id: str
    surplus_transaction_id: str
    amount: NonNegativeMoney
    days_apart: int = Field(ge=0)
    score: Decimal
    severity: Severity
    reversal_found: bool
    signals: tuple[str, ...]


class TaxDifference(_Frozen):
    invoice_id: str
    entry_key: str
    invoice_tax: NonNegativeMoney
    booked_tax: NonNegativeMoney
    difference: Money  # signed: invoice tax minus booked tax
    total_difference: Money  # signed: invoice total minus booked total
    is_mismatch: bool


class ValidationIssue(_Frozen):
    code: str
    message: str
    record_ref: str | None = None
    severity: Literal["WARNING", "ERROR"] = "ERROR"


class SourceLink(_Frozen):
    """One source record behind a finding (`exception_sources` row)."""

    source_type: Literal["BANK_TRANSACTION", "INVOICE", "ACCOUNTING_ENTRY"]
    source_id: str
    role: str = "EVIDENCE"


class ExceptionFinding(_Frozen):
    """A deterministic finding, not yet persisted. Evidence holds ids and decimal strings only."""

    exception_type: ExceptionType
    severity: Severity
    amount: Money | None
    explanation: str
    sources: tuple[SourceLink, ...]
    related_transaction_id: str | None = None
    related_invoice_id: str | None = None
    evidence: dict[str, Any] = Field(default_factory=dict)
    # Ids that identify the LOGICAL finding for its fingerprint; default: every source id. A
    # finding whose evidence can grow (more payments, more candidates) names its subject only.
    subject_ids: tuple[str, ...] | None = None

    @property
    def fingerprint_ids(self) -> list[str]:
        return list(self.subject_ids) if self.subject_ids else [s.source_id for s in self.sources]


class PeriodRef(_Frozen):
    period_start: date
    period_end: date
