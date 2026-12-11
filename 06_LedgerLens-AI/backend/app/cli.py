"""Typer entry point (optional utility, ADR-10). Implemented so far: `db upgrade`, `db seed`."""

import typer

from app.config import get_settings
from app.services.db_admin import seed_database, upgrade_database

app = typer.Typer(help="LedgerLens AI - autonomous financial audit.")
db_app = typer.Typer(help="Database commands.")
app.add_typer(db_app, name="db")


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
