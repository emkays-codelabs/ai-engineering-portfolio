"""Fallback extraction with pdfplumber (docs/LLD.md section 9, attempt 1)."""

from __future__ import annotations

from pathlib import Path

import pdfplumber

from app.extraction.errors import ExtractionError
from app.extraction.pages import PageText

NAME = "pdfplumber"


def extract_pages(path: Path) -> list[PageText]:
    try:
        with pdfplumber.open(path) as pdf:
            if not pdf.pages:
                raise ExtractionError("PDF_PARSE_FAILED", "the PDF has no pages")
            return [PageText(i + 1, p.extract_text() or "", NAME) for i, p in enumerate(pdf.pages)]
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError("PDF_PARSE_FAILED", f"{NAME} could not read the file") from exc
