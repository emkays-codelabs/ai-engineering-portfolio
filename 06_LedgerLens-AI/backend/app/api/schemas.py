"""Request and response models of the REST API. Every amount is a decimal string, never a float.

Nothing here computes: the API returns what the services stored (docs/API_CONTRACT.md).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Money = str  # decimal string with two places, e.g. "118000.00"


class _Out(BaseModel):
    model_config = ConfigDict(extra="ignore")


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class Health(_Out):
    status: Literal["ok"]
    database: Literal["ok", "unavailable"]


class RunView(_Out):
    run_id: str
    status: str
    period_start: date
    period_end: date
    created_at: str
    completed_at: str | None = None


class RunCounts(_Out):
    transactions: int
    matched: int
    unmatched: int
    findings: int
    open_findings: int
    findings_by_type: dict[str, int]


class RunSummary(RunView):
    counts: RunCounts


class RunCreated(_Out):
    run_id: str
    status: str
    reused: bool = False


class DocumentView(_Out):
    document_id: int
    doc_type: str
    file_name: str
    sha256: str
    page_count: int | None = None


class IssueView(_Out):
    code: str
    severity: str
    message: str
    record_ref: str | None = None
    source_page: int | None = None


class DocumentsResponse(_Out):
    documents: list[DocumentView]
    validation_issues: list[IssueView]


class MatchView(_Out):
    invoice_id: str | None = None
    match_type: str
    matched_amount: Money
    confidence: str
    review_status: str
    rationale: str


class TransactionView(_Out):
    transaction_id: str
    date: date
    mode: str
    description: str
    invoice_reference: str | None = None
    direction: str
    amount: Money
    category: str | None = None
    source_file: str
    source_page: int | None = None
    matches: list[MatchView]


class TaxView(_Out):
    invoice_id: str
    entry_key: str
    invoice_tax: Money
    booked_tax: Money
    difference: Money
    total_difference: Money
    is_mismatch: bool


class SourceView(_Out):
    source_type: str
    source_id: str
    file: str
    page: int | None = None


class FindingView(_Out):
    exception_id: int
    exception_type: str
    severity: str
    status: str
    amount: Money
    related_invoice: str
    related_transaction: str
    narrative: str
    narrative_source: str
    follow_up: str
    sources: list[SourceView]
    decisions: list[str]
    evidence_complete: bool


class ReviewItemView(_Out):
    item: str
    type: str
    status: str
    severity: str | None = None
    amount: Money | None = None


class DecisionView(_Out):
    decision_id: int
    item_type: str
    decision: str
    reviewer: str
    comment: str | None = None
    exception_id: int | None = None
    created_at: str


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item: str = Field(description="EXCEPTION:<id>, MATCH_CANDIDATE:<id> or EXTRACTION_FAILURE")
    decision: Literal["APPROVE", "REJECT", "REQUEST_MORE_EVIDENCE", "CORRECT", "ABORT"]
    reviewer: str = Field(min_length=1, max_length=120, description="Recorded name; no login")
    comment: str | None = Field(default=None, max_length=2000)
    payload: dict[str, Any] | None = None

    @field_validator("reviewer")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reviewer must not be blank")
        return value


class DecisionOut(_Out):
    decision_id: int
    exception_status: str | None = None


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formats: list[Literal["csv", "pdf"]] = Field(
        default_factory=lambda: ["csv", "pdf"], min_length=1
    )


class ReportView(_Out):
    artifact_id: int
    format: str
    sha256: str
    created_at: str
    download_url: str


class SettingsView(_Out):
    thresholds: dict[str, str]
    llm_enabled: bool
    euri_vision_enabled: bool
