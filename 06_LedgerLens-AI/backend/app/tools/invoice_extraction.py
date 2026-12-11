"""Tool `extract_invoice_data(file_path)` (docs/LLD.md section 12): read-only extraction."""

from __future__ import annotations

from pathlib import Path

from app.extraction import pymupdf_extractor
from app.extraction.errors import ExtractionError
from app.extraction.invoice_parser import ParsedInvoices, parse_invoices
from app.extraction.pages import source_name
from app.extraction.safety import embedded_instruction_warnings
from app.schemas.findings import ValidationIssue
from app.tools.bank_statement import read_pages


def extract_invoice_data(path: Path, strategy: str = pymupdf_extractor.NAME) -> ParsedInvoices:
    """One invoice per page, with source file, page and record key. Never writes anything."""
    path = Path(path)
    try:
        pages = read_pages(path, strategy)
    except ExtractionError as exc:
        return ParsedInvoices(
            [],
            issues=[
                ValidationIssue(code=exc.code, message=exc.message, record_ref=source_name(path))
            ],
        )
    result = parse_invoices(pages, source_name(path))
    result.issues.extend(embedded_instruction_warnings(pages, source_name(path)))
    return result
