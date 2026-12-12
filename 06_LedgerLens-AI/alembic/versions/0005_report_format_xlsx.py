"""Allow the XLSX report format (ADR-15). The baseline check allowed only CSV and PDF."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE report_artifacts DROP CONSTRAINT report_artifacts_format_check")
    op.execute(
        "ALTER TABLE report_artifacts ADD CONSTRAINT report_artifacts_format_check "
        "CHECK (format IN ('CSV','PDF','XLSX'))"
    )


def downgrade() -> None:
    op.execute("DELETE FROM report_artifacts WHERE format = 'XLSX'")
    op.execute("ALTER TABLE report_artifacts DROP CONSTRAINT report_artifacts_format_check")
    op.execute(
        "ALTER TABLE report_artifacts ADD CONSTRAINT report_artifacts_format_check "
        "CHECK (format IN ('CSV','PDF'))"
    )
