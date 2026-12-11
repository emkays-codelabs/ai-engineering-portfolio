"""Upload validation (docs/LLD.md section 9, FILE_INVALID). Runs before any extraction."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.extraction.errors import ExtractionError

PDF_MAGIC = b"%PDF-"
ALLOWED_SUFFIXES = {".pdf"}


@dataclass(frozen=True)
class UploadInfo:
    path: Path
    file_name: str
    size_bytes: int
    sha256: str


def validate_upload(path: Path, max_bytes: int) -> UploadInfo:
    """Accept a readable, non-empty `.pdf` that starts with `%PDF-` and is within `max_bytes`.

    The extension is not trusted on its own: the first bytes must be the PDF signature. Errors
    name the rule that failed, never the file contents.
    """
    path = Path(path)
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ExtractionError("FILE_INVALID", "only .pdf files are accepted")
    if not path.is_file():
        raise ExtractionError("FILE_INVALID", "the file does not exist")
    size = path.stat().st_size
    if size == 0:
        raise ExtractionError("FILE_INVALID", "the file is empty")
    if size > max_bytes:
        raise ExtractionError("FILE_INVALID", f"the file is larger than {max_bytes} bytes")
    with path.open("rb") as handle:
        head = handle.read(1024)
    if PDF_MAGIC not in head:
        raise ExtractionError("FILE_INVALID", "the file is not a PDF (missing %PDF- signature)")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return UploadInfo(path=path, file_name=path.name, size_bytes=size, sha256=digest)
