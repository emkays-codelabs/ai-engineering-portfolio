"""Embedded-instruction detection. Document text is data: it is never executed or obeyed.

The parsers read fixed fields with fixed patterns, so an instruction inside a PDF cannot change
a value. This module only *reports* suspicious text so a reviewer can see it (WARNING).
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.extraction.pages import PageText
from app.schemas.findings import ValidationIssue

_PATTERNS = re.compile(
    r"ignore (all |any )?(the )?(previous|prior|above) (instructions|rules)"
    r"|disregard (the )?(previous|above)"
    r"|you are now|system prompt|mark (all|every) \w+ (as )?(paid|approved|matched)"
    r"|approve (all|every)|do not (flag|report)",
    re.IGNORECASE,
)


def embedded_instruction_warnings(
    pages: Sequence[PageText], source_file: str
) -> list[ValidationIssue]:
    return [
        ValidationIssue(
            code="EMBEDDED_INSTRUCTION_IGNORED",
            message=f"{source_file} page {p.page} contains instruction-like text; it was ignored",
            record_ref=f"{source_file}:{p.page}",
            severity="WARNING",
        )
        for p in pages
        if _PATTERNS.search(p.flat)
    ]
