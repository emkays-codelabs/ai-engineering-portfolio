"""Primary extraction: embedded text with PyMuPDF (docs/LLD.md section 9, attempt 0)."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from app.extraction.errors import ExtractionError
from app.extraction.pages import PageText

NAME = "pymupdf"


def extract_pages(path: Path) -> list[PageText]:
    """Return the text of every page. Raises `ExtractionError("PDF_PARSE_FAILED")` on any
    unreadable, encrypted or empty document; the error never contains document text."""
    try:
        with pymupdf.open(path) as doc:
            if doc.needs_pass:
                raise ExtractionError("PDF_PARSE_FAILED", "the PDF is encrypted")
            if doc.page_count == 0:
                raise ExtractionError("PDF_PARSE_FAILED", "the PDF has no pages")
            return [PageText(i + 1, page.get_text(), NAME) for i, page in enumerate(doc)]
    except ExtractionError:
        raise
    except Exception as exc:  # pymupdf raises several unrelated types for corrupt files
        raise ExtractionError("PDF_PARSE_FAILED", f"{NAME} could not read the file") from exc
