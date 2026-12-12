"""Application state shared by the routes (built once in `create_app`)."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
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
    # Runs whose resume is queued or executing in this process. The API is a single process
    # (ADR-10), so this closes the double-click race without a database lock.
    resuming: set = field(default_factory=set)
    resuming_lock: threading.Lock = field(default_factory=threading.Lock)


def get_state(request: Request) -> AppState:
    return request.app.state.ledgerlens
