"""Fill `source_document_id` on rows loaded before the engine was scoped per run.

A record is linked only when exactly one registered document of the right type carries its
`source_file`; an ambiguous name is left unlinked (such a row stays visible to runs without
attached documents only). No source value is changed.
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

_LINK = """
UPDATE {table} AS r
SET source_document_id = d.source_document_id
FROM source_documents AS d
WHERE r.source_document_id IS NULL
  AND d.file_name = r.source_file
  AND d.doc_type = '{doc_type}'
  AND (SELECT count(*) FROM source_documents x
       WHERE x.file_name = r.source_file AND x.doc_type = '{doc_type}') = 1
"""


def upgrade() -> None:
    op.execute(_LINK.format(table="bank_transactions", doc_type="BANK_STATEMENT"))
    op.execute(_LINK.format(table="invoices", doc_type="VENDOR_INVOICES"))


def downgrade() -> None:
    # The link is derived data; leaving it in place is harmless and a downgrade must not erase it.
    pass
