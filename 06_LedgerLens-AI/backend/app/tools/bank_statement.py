"""Tool `read_bank_statement(file_path)` (docs/LLD.md section 12): read-only extraction."""

from __future__ import annotations

from pathlib import Path

from app.extraction import pdfplumber_extractor, pymupdf_extractor
from app.extraction.errors import ExtractionError
from app.extraction.pages import PageText, source_name
from app.extraction.safety import embedded_instruction_warnings
from app.extraction.statement_parser import ParsedStatement, parse_statement
from app.schemas.findings import ValidationIssue

EXTRACTORS = {
    pymupdf_extractor.NAME: pymupdf_extractor.extract_pages,
    pdfplumber_extractor.NAME: pdfplumber_extractor.extract_pages,
}


def read_pages(path: Path, strategy: str) -> list[PageText]:
    try:
        return EXTRACTORS[strategy](path)
    except KeyError as exc:
        raise ValueError(f"unknown extraction strategy: {strategy}") from exc


def read_bank_statement(path: Path, strategy: str = pymupdf_extractor.NAME) -> ParsedStatement:
    """Header and transactions with file, page and record key. Never writes anything.

    An unreadable PDF returns an empty result with one `PDF_PARSE_FAILED` issue (no crash).
    """
    path = Path(path)
    try:
        pages = read_pages(path, strategy)
    except ExtractionError as exc:
        return ParsedStatement(
            None,
            [],
            [ValidationIssue(code=exc.code, message=exc.message, record_ref=source_name(path))],
        )
    result = parse_statement(pages, source_name(path))
    result.issues.extend(embedded_instruction_warnings(pages, source_name(path)))
    return result
