"""Typer entry point (optional utility, ADR-10): db, run, status, review, resume, report."""

import json
import uuid
from datetime import date
from pathlib import Path

import typer

from app.config import get_settings
from app.database import create_db_engine, session_scope, to_libpq_dsn
from app.graph.checkpointing import open_checkpointer
from app.graph.nodes import GraphContext
from app.llm import build_llm_client
from app.repositories import reviews as review_repo
from app.schemas.records import AccountingEntry
from app.services import audit_run
from app.services import review as review_service
from app.services.db_admin import seed_database, upgrade_database
from app.tools.audit_report import generate_audit_report

app = typer.Typer(help="LedgerLens AI - autonomous financial audit.")
db_app = typer.Typer(help="Database commands.")
review_app = typer.Typer(help="Human review commands.")
app.add_typer(db_app, name="db")
app.add_typer(review_app, name="review")


@app.callback()
def main() -> None:
    """LedgerLens AI command line interface."""


@db_app.command("upgrade")
def db_upgrade() -> None:
    """Apply migrations and create the checkpoint tables."""
    upgrade_database(get_settings().database_url.get_secret_value())
    typer.echo("Database is at the latest revision; checkpoint tables are ready.")


@db_app.command("seed")
def db_seed() -> None:
    """Load the supplied seed data (idempotent)."""
    counts = seed_database(get_settings().database_url.get_secret_value())
    typer.echo("Seed loaded: " + ", ".join(f"{t}={n}" for t, n in counts.items()))


def _context(reference: Path | None) -> GraphContext:
    """Graph context from settings; `reference` is an optional JSON file with `vendor_master`
    (list of payee names) and `accounting_entries` (the booked entries to compare tax with)."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url.get_secret_value())
    extra: dict = {}
    if reference is not None:
        data = json.loads(reference.read_text(encoding="utf-8"))
        extra["vendor_master"] = list(data.get("vendor_master", []))
        extra["accounting_entries"] = [
            AccountingEntry.model_validate(e) for e in data.get("accounting_entries", [])
        ]
    return GraphContext.from_settings(engine, settings, **extra)


def _dsn() -> str:
    return to_libpq_dsn(get_settings().database_url.get_secret_value())


def _print(out: audit_run.RunOutcome) -> None:
    typer.echo(f"run_id: {out.run_id}")
    typer.echo(f"status: {out.status}")
    if out.reused:
        typer.echo("reused: an identical finished run already exists (use --force-new)")
    for item in out.pending_items:
        typer.echo(f"pending: {json.dumps(item)}")


@app.command("run")
def run(
    statement: Path = typer.Option(..., exists=True, dir_okay=False),
    invoices: Path = typer.Option(..., exists=True, dir_okay=False),
    period_start: str = typer.Option(...),
    period_end: str = typer.Option(...),
    reference: Path | None = typer.Option(None, exists=True, dir_okay=False),
    force_new: bool = typer.Option(False, "--force-new"),
) -> None:
    """Run the audit workflow until it finishes or waits for a reviewer."""
    ctx = _context(reference)
    try:
        with open_checkpointer(_dsn()) as saver:
            out = audit_run.start_run(
                ctx, saver, statement=statement, invoices=invoices,
                period_start=date.fromisoformat(period_start),
                period_end=date.fromisoformat(period_end), force_new=force_new,
            )  # fmt: skip
    finally:
        ctx.engine.dispose()
    _print(out)


@app.command("status")
def status(
    run_id: str,
    reference: Path | None = typer.Option(None, exists=True, dir_okay=False),
) -> None:
    """Show a run's status and its pending review items."""
    ctx = _context(reference)
    try:
        with open_checkpointer(_dsn()) as saver:
            _print(audit_run.run_status(ctx, saver, uuid.UUID(run_id)))
    finally:
        ctx.engine.dispose()


@app.command("resume")
def resume(
    run_id: str,
    reference: Path | None = typer.Option(None, exists=True, dir_okay=False),
) -> None:
    """Resume a waiting run. Pass the same --reference as `run` (reference data is not stored)."""
    ctx = _context(reference)
    try:
        with open_checkpointer(_dsn()) as saver:
            _print(audit_run.resume_run(ctx, saver, uuid.UUID(run_id)))
    except (LookupError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(1) from exc
    finally:
        ctx.engine.dispose()


@app.command("serve")
def serve(
    host: str | None = typer.Option(None, help="Defaults to API_HOST (127.0.0.1)"),
    port: int | None = typer.Option(None, help="Defaults to API_PORT (8000)"),
) -> None:
    """Start the REST API (loopback by default; there is no login)."""
    import uvicorn

    settings = get_settings()
    uvicorn.run("app.api.main:create_app", factory=True, host=host or settings.api_host,
                port=port or settings.api_port)  # fmt: skip


@review_app.command("list")
def review_list(run_id: str) -> None:
    """List what a reviewer can decide."""
    engine = create_db_engine(get_settings().database_url.get_secret_value())
    try:
        with session_scope(engine) as s:
            for item in review_service.list_review_items(s, uuid.UUID(run_id)):
                typer.echo(json.dumps(item))
            for d in review_repo.list_decisions(s, uuid.UUID(run_id)):
                typer.echo(f"decided: {d.review_item_type} {d.decision} by {d.reviewer}")
    finally:
        engine.dispose()


@review_app.command("submit")
def review_submit(
    run_id: str,
    item: str = typer.Option(
        ..., help="EXCEPTION:<id>, MATCH_CANDIDATE:<id> or EXTRACTION_FAILURE"
    ),
    decision: str = typer.Option(...),
    reviewer: str = typer.Option(..., help="Recorded identity; not an access control"),
    comment: str | None = typer.Option(None),
    payload: Path | None = typer.Option(None, exists=True, dir_okay=False),
) -> None:
    """Record a human decision (it changes workflow state only, never ledger data)."""
    kind, _, ident = item.partition(":")
    engine = create_db_engine(get_settings().database_url.get_secret_value())
    try:
        with session_scope(engine) as s:
            review_service.submit_decision(
                s, run_id=uuid.UUID(run_id), item_type=kind, decision=decision, reviewer=reviewer,
                exception_id=int(ident) if kind == "EXCEPTION" and ident else None,
                match_id=int(ident) if kind == "MATCH_CANDIDATE" and ident else None,
                comment=comment,
                payload=json.loads(payload.read_text(encoding="utf-8")) if payload else None,
            )  # fmt: skip
    except (LookupError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(1) from exc
    finally:
        engine.dispose()
    typer.echo("decision recorded")


@app.command("report")
def report(run_id: str, format: str = typer.Option("csv,pdf", "--format")) -> None:
    """Write the audit report files for a run."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url.get_secret_value())
    try:
        with session_scope(engine) as s:
            artifacts = generate_audit_report(
                s, uuid.UUID(run_id), formats=tuple(f.strip() for f in format.split(",")),
                out_dir=settings.reports_dir, llm=build_llm_client(settings),
            )  # fmt: skip
            for a in artifacts:
                typer.echo(f"{a.format}: {a.file_path} sha256={a.sha256}")
    except (LookupError, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(1) from exc
    finally:
        engine.dispose()
