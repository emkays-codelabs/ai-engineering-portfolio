"""Page text records shared by the extractors and the parsers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class PageText:
    """Text of one 1-based page and the extractor that produced it."""

    page: int
    text: str
    extractor: str

    @property
    def flat(self) -> str:
        """One line, single spaces: PyMuPDF puts each table cell on its own line, pdfplumber
        puts each row on one line; flattening makes the parsers independent of that difference."""
        return _SPACES.sub(" ", self.text).strip()


def source_name(path: Path) -> str:
    """The file name only (evidence), never the directory."""
    return path.name
