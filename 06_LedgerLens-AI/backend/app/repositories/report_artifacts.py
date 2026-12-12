"""Report artifacts: one row per (run, format, content hash)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import ReportArtifact


def register_artifact(
    session: Session, *, run_id: uuid.UUID, format: str, file_path: str, sha256: str
) -> ReportArtifact:
    session.execute(
        pg_insert(ReportArtifact)
        .values(run_id=run_id, format=format, file_path=file_path, sha256=sha256)
        .on_conflict_do_nothing(index_elements=["run_id", "format", "sha256"])
    )
    return session.execute(
        select(ReportArtifact).where(
            ReportArtifact.run_id == run_id,
            ReportArtifact.format == format,
            ReportArtifact.sha256 == sha256,
        )
    ).scalar_one()


def list_artifacts(session: Session, run_id: uuid.UUID) -> list[ReportArtifact]:
    stmt = select(ReportArtifact).where(ReportArtifact.run_id == run_id)
    return list(session.execute(stmt.order_by(ReportArtifact.artifact_id)).scalars())


def get_artifact(session: Session, artifact_id: int) -> ReportArtifact | None:
    return session.get(ReportArtifact, artifact_id)
