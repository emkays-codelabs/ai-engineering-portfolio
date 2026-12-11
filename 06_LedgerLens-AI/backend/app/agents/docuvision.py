"""DOCUVISION: document intelligence (docs/LLD.md sections 3 and 9).

Cycle 1 (bounded repair): attempt 0 PyMuPDF, attempt 1 pdfplumber. Each attempt is validated by
deterministic code. The loop stops when validation passes, when `max_repairs` is reached, or when
an attempt makes no progress (same issues as the one before). EURI Vision is attempt 2 but stays
disabled until Phase 09 verifies its input contract. An LLM never supplies a value here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from pathlib import Path

from app.domain.validators import validate_invoice_total, validate_statement_balance
from app.extraction import pdfplumber_extractor, pymupdf_extractor
from app.extraction.errors import ExtractionError
from app.schemas.findings import ValidationIssue
from app.schemas.records import BankTransaction, Invoice, StatementHeader
from app.services.ingestion import validate_upload
from app.tools.bank_statement import read_bank_statement
from app.tools.invoice_extraction import extract_invoice_data

STRATEGIES = (pymupdf_extractor.NAME, pdfplumber_extractor.NAME)


class DocType(StrEnum):
    BANK_STATEMENT = "BANK_STATEMENT"
    INVOICE = "INVOICE"


class ExtractionStatus(StrEnum):
    OK = "OK"
    NEEDS_REVIEW = "NEEDS_REVIEW"  # routes to human_review_node as EXTRACTION_FAILURE


@dataclass(frozen=True)
class Attempt:
    number: int
    strategy: str
    error_codes: tuple[str, ...]
    records: int


@dataclass
class ExtractionResult:
    doc_type: DocType
    source_file: str
    status: ExtractionStatus
    header: StatementHeader | None = None
    transactions: list[BankTransaction] = field(default_factory=list)
    invoices: list[Invoice] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)
    attempts: list[Attempt] = field(default_factory=list)
    stop_reason: str = "VALIDATED"


def _errors(issues: list[ValidationIssue]) -> list[ValidationIssue]:
    return [i for i in issues if i.severity == "ERROR"]


def _signature(issues: list[ValidationIssue]) -> tuple[tuple[str, str], ...]:
    return tuple(sorted((i.code, i.record_ref or "") for i in _errors(issues)))


def _run_once(path: Path, doc_type: DocType, strategy: str, tax_tol: Decimal) -> ExtractionResult:
    if doc_type is DocType.BANK_STATEMENT:
        parsed = read_bank_statement(path, strategy)
        issues = list(parsed.issues)
        if parsed.header is not None and parsed.transactions:
            issues += validate_statement_balance(parsed.header, parsed.transactions)
        return ExtractionResult(
            doc_type, path.name, ExtractionStatus.OK, parsed.header, parsed.transactions,
            [], issues,
        )  # fmt: skip
    inv = extract_invoice_data(path, strategy)
    issues = list(inv.issues)
    for invoice in inv.invoices:
        issues += validate_invoice_total(invoice, tax_tol)
    return ExtractionResult(
        doc_type, path.name, ExtractionStatus.OK, None, [], inv.invoices, issues
    )


def extract_document(
    path: Path,
    doc_type: DocType,
    *,
    max_repairs: int = 2,
    tax_tolerance: Decimal = Decimal("0.01"),
    vision_enabled: bool = False,
    max_upload_bytes: int = 10 * 1024 * 1024,
) -> ExtractionResult:
    """Extract, validate and (boundedly) repair one document. Never raises on a bad PDF."""
    if max_repairs < 0:
        raise ValueError("max_repairs must be >= 0")
    path = Path(path)
    try:
        validate_upload(path, max_upload_bytes)
    except ExtractionError as exc:
        issue = ValidationIssue(code=exc.code, message=exc.message, record_ref=path.name)
        return ExtractionResult(
            doc_type,
            path.name,
            ExtractionStatus.NEEDS_REVIEW,
            issues=[issue],
            stop_reason="FILE_INVALID",
        )
    attempts: list[Attempt] = []
    previous: tuple[tuple[str, str], ...] | None = None
    result = ExtractionResult(doc_type, path.name, ExtractionStatus.NEEDS_REVIEW)
    # Attempt 0 is the first read; each further attempt is a repair, so the bound is 1 + repairs.
    plan = list(STRATEGIES)[: 1 + max_repairs]
    validated = False
    stop_reason = "EXHAUSTED"
    for number, strategy in enumerate(plan):
        result = _run_once(path, doc_type, strategy, tax_tolerance)
        errors = _errors(result.issues)
        attempts.append(
            Attempt(
                number, strategy, tuple(sorted({i.code for i in errors})),
                len(result.transactions) + len(result.invoices),
            )
        )  # fmt: skip
        if not errors:
            validated, stop_reason = True, "VALIDATED"
            break
        signature = _signature(result.issues)
        if signature == previous:
            stop_reason = "NO_PROGRESS"
            break
        previous = signature
    result.stop_reason = stop_reason
    result.status = ExtractionStatus.OK if validated else ExtractionStatus.NEEDS_REVIEW
    if not validated and vision_enabled:
        result.issues.append(
            ValidationIssue(
                code="VISION_NOT_VERIFIED",
                message="EURI Vision input contract is unverified; vision was not attempted",
                severity="WARNING",
            )
        )
    result.attempts = attempts
    return result
