"""Runs one graph action in its own process, so a test can prove resume after a restart.

Usage: python graph_runner.py <url> <dsn> <reports_dir> start <statement> <invoices>
       python graph_runner.py <url> <dsn> <reports_dir> resume <run_id>
Prints one JSON line: {"run_id", "status", "interrupted", "items"}.
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import date
from pathlib import Path

import supplied_data as sd

from app import database
from app.graph.checkpointing import open_checkpointer
from app.graph.nodes import GraphContext
from app.services.audit_run import resume_run, start_run


def main(argv: list[str]) -> None:
    url, dsn, reports, action = argv[:4]
    engine = database.create_db_engine(url)
    ctx = GraphContext(
        engine=engine,
        reports_dir=Path(reports),
        accounting_entries=sd.ACCOUNTING,
        vendor_master=["UNKNOWN CONSULTING"],
    )
    with open_checkpointer(dsn) as saver:
        if action == "start":
            out = start_run(
                ctx, saver, statement=Path(argv[4]), invoices=Path(argv[5]),
                period_start=date(2026, 4, 1), period_end=date(2026, 4, 30),
            )  # fmt: skip
        else:
            out = resume_run(ctx, saver, uuid.UUID(argv[4]))
    engine.dispose()
    print(json.dumps({"run_id": str(out.run_id), "status": out.status,
                      "interrupted": out.interrupted, "items": out.pending_items}))  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1:])
