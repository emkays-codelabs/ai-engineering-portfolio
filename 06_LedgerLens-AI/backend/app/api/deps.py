"""Application state shared by the routes (built once in `create_app`)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import Request

from app.config import Settings
from app.graph.nodes import GraphContext


@dataclass(frozen=True)
class AppState:
    settings: Settings
    ctx: GraphContext
    dsn: str  # libpq DSN for the checkpointer connection
    upload_dir: Path
    reports_dir: Path


def get_state(request: Request) -> AppState:
    return request.app.state.ledgerlens
