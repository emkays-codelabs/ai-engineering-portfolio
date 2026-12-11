"""Baseline schema: docs/LLD.md Appendix A (17 tables, 12 indexes, `langgraph` schema).

The DDL is kept verbatim in alembic/sql/0001_baseline.sql so it can be diffed against the LLD.
Downgrade drops the business tables only; the library-managed `langgraph` schema is left alone.
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[1] / "sql" / "0001_baseline.sql"

_TABLES_CHILD_FIRST = [
    "workflow_events", "report_artifacts", "validation_issues", "review_decisions",
    "exception_history", "exception_sources", "audit_exceptions", "reconciliation_matches",
    "reconciliation_runs", "accounting_entries", "bank_transactions", "bank_statements",
    "invoices", "vendors", "audit_run_documents", "source_documents", "audit_runs",
]  # fmt: skip


def upgrade() -> None:
    op.get_bind().exec_driver_sql(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    for table in _TABLES_CHILD_FIRST:
        op.execute(f"DROP TABLE IF EXISTS {table}")
