"""Source documents (registered once per content hash) and their link to a run."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import AuditRunDocument, SourceDocument


def register_document(
    session: Session, *, sha256: str, doc_type: str, file_name: str, page_count: int | None
) -> SourceDocument:
    """Register a file once; the same content hash returns the existing row."""
    session.execute(
        pg_insert(SourceDocument)
        .values(sha256=sha256, doc_type=doc_type, file_name=file_name, page_count=page_count)
        .on_conflict_do_nothing(index_elements=["sha256"])
    )
    return session.execute(
        select(SourceDocument).where(SourceDocument.sha256 == sha256)
    ).scalar_one()


def list_run_documents(session: Session, run_id: uuid.UUID) -> list[SourceDocument]:
    stmt = (
        select(SourceDocument)
        .join(
            AuditRunDocument,
            AuditRunDocument.source_document_id == SourceDocument.source_document_id,
        )
        .where(AuditRunDocument.run_id == run_id)
        .order_by(SourceDocument.source_document_id)
    )
    return list(session.execute(stmt).scalars())


def run_document_ids(session: Session, run_id: uuid.UUID) -> list[int]:
    """Ids of the documents attached to a run. Empty for a run with none (direct service use)."""
    stmt = select(AuditRunDocument.source_document_id).where(AuditRunDocument.run_id == run_id)
    return list(session.execute(stmt).scalars())


def link_document_to_run(session: Session, run_id: uuid.UUID, source_document_id: int) -> None:
    session.execute(
        pg_insert(AuditRunDocument)
        .values(run_id=run_id, source_document_id=source_document_id)
        .on_conflict_do_nothing()
    )
