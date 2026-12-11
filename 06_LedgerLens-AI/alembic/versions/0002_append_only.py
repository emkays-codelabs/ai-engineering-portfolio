"""Append-only triggers on review_decisions and exception_history."""

from pathlib import Path

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[1] / "sql" / "0002_append_only.sql"


def upgrade() -> None:
    op.get_bind().exec_driver_sql(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS exception_history_append_only ON exception_history")
    op.execute("DROP TRIGGER IF EXISTS review_decisions_append_only ON review_decisions")
    op.execute("DROP FUNCTION IF EXISTS forbid_update_delete()")
