"""`generate_audit_report`: write the CSV, PDF and XLSX reports and register them (LLD section 12).

Read-only for findings: report generation never changes an exception's status.
"""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ReportArtifact
from app.reporting.csv_report import write_csv
from app.reporting.data import build_report_data
from app.reporting.pdf_report import write_pdf
from app.reporting.xlsx_report import write_xlsx
from app.repositories import report_artifacts as artifact_repo

_WRITERS = {"csv": write_csv, "pdf": write_pdf, "xlsx": write_xlsx}


def generate_audit_report(
    session: Session,
    run_id: uuid.UUID,
    *,
    formats: tuple[str, ...] = ("csv", "pdf"),
    out_dir: Path | None = None,
    llm: Any | None = None,
) -> list[ReportArtifact]:
    unknown = set(formats) - set(_WRITERS)
    if unknown:
        raise ValueError(f"unsupported report format(s): {sorted(unknown)}")
    data = build_report_data(session, run_id, llm)
    base = (out_dir or get_settings().reports_dir) / str(run_id)
    artifacts = []
    for fmt in formats:
        draft = _WRITERS[fmt](data, base / f"audit_report.{fmt}.tmp")
        digest = hashlib.sha256(draft.read_bytes()).hexdigest()
        # The name carries the content hash: a later report never overwrites an earlier one, so
        # every registered sha256 still matches a file on disk.
        path = base / f"audit_report_{digest[:12]}.{fmt}"
        draft.replace(path)
        artifacts.append(
            artifact_repo.register_artifact(
                session, run_id=run_id, format=fmt.upper(), file_path=str(path), sha256=digest
            )
        )
    return artifacts
