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

    formats: list[Literal["csv", "pdf", "xlsx"]] = Field(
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
    reference_loaded: bool = Field(
        description="Vendor master and accounting entries are loaded (tax checks need them)"
    )


ActionStatus = Literal[
    "NOT_STARTED", "IN_PROGRESS", "WAITING_FOR_EVIDENCE", "AWAITING_APPROVAL",
    "BLOCKED", "COMPLETED", "CANCELLED", "NOT_APPLICABLE",
]  # fmt: skip


class ActionIn(BaseModel):
    """A follow-up action on a finding. Blank owner, role, evidence or date means not recorded."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1, max_length=2000)
    recorded_by: str = Field(min_length=1, max_length=120, description="Recorded name; no login")
    owner: str | None = Field(default=None, max_length=120)
    owner_role: str | None = Field(default=None, max_length=120)
    required_evidence: str | None = Field(default=None, max_length=2000)
    due_date: date | None = None


class ActionPatch(BaseModel):
    """Only the fields sent change. Status here never changes the finding's own status."""

    model_config = ConfigDict(extra="forbid")

    recorded_by: str = Field(min_length=1, max_length=120)
    status: ActionStatus | None = None
    comment: str | None = Field(default=None, max_length=2000)
    description: str | None = Field(default=None, max_length=2000)
    owner: str | None = Field(default=None, max_length=120)
    owner_role: str | None = Field(default=None, max_length=120)
    required_evidence: str | None = Field(default=None, max_length=2000)
    due_date: date | None = None


class ActionView(_Out):
    action_id: int
    exception_id: int
    description: str
    owner: str | None
    owner_role: str | None
    required_evidence: str | None
    status: str
    due_date: str | None
    created_by: str
    updated_by: str
    updated_at: str


class MetricView(_Out):
    id: str
    name: str
    category: str
    kind: str  # DB | PROCESS | EVAL | UNAVAILABLE | PROPOSED
    unit: str  # count | ratio | seconds | hours | inr | text
    status: Literal["AVAILABLE", "NOT_AVAILABLE", "PROPOSED"]
    value: str | None  # decimal string; null when not available (never a silent zero)
    numerator: str | None
    denominator: str | None
    breakdown: list[tuple[str, str]]
    note: str
    formula: str
    source: str


class AlertView(_Out):
    id: str
    metric_id: str
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    state: Literal["OK", "FIRING", "UNKNOWN"]
    message: str
    threshold: str


class MetricsResponse(_Out):
    generated_at: str
    scope: str  # "all runs" or a run id
    metrics: list[MetricView]
    alerts: list[AlertView]
