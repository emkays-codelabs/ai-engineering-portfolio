"""FastAPI application factory. Binds to loopback by default; there is no login (ADR-10)."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import errors
from app.api.deps import AppState
from app.api.routes import health_router, router
from app.config import Settings, get_settings
from app.database import create_db_engine, to_libpq_dsn
from app.graph.nodes import GraphContext

VERSION = "1.0.0"


def build_context(settings: Settings) -> GraphContext:
    """Graph context from settings plus the optional reference file (vendor master, entries)."""
    import json

    from app.schemas.records import AccountingEntry

    engine = create_db_engine(settings.database_url.get_secret_value())
    extra: dict = {}
    if settings.reference_file is not None:
        data = json.loads(settings.reference_file.read_text(encoding="utf-8"))
        extra["vendor_master"] = list(data.get("vendor_master", []))
        extra["accounting_entries"] = [
            AccountingEntry.model_validate(e) for e in data.get("accounting_entries", [])
        ]
    return GraphContext.from_settings(engine, settings, **extra)


def create_app(
    settings: Settings | None = None, ctx: GraphContext | None = None, dsn: str | None = None
) -> FastAPI:
    settings = settings or get_settings()
    ctx = ctx or build_context(settings)
    dsn = dsn or to_libpq_dsn(settings.database_url.get_secret_value())
    upload_dir = settings.data_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    reports_dir = ctx.reports_dir
    reports_dir.mkdir(parents=True, exist_ok=True)

    app = FastAPI(
        title="LedgerLens AI API",
        version=VERSION,
        description="Financial audit and reconciliation. Money values are decimal strings. "
        "Reviewer identity is a recorded name, not a login.",
    )
    app.state.ledgerlens = AppState(settings, ctx, dsn, upload_dir, reports_dir)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api_cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    allowed_hosts = {"127.0.0.1", "localhost", "testserver"}

    @app.middleware("http")
    async def _guard(request: Request, call_next):
        # No login exists, so a web page the user happens to open must not be able to drive the
        # API: refuse a foreign Origin on any state-changing request, and a foreign Host
        # (DNS rebinding) on every request.
        host = request.headers.get("host", "").rsplit(":", 1)[0].strip("[]")
        origin = request.headers.get("origin")
        unsafe = request.method not in {"GET", "HEAD", "OPTIONS"}
        if host not in allowed_hosts or (
            unsafe and origin is not None and origin not in settings.api_cors_origins
        ):
            return errors.json_error(403, "FORBIDDEN", "request origin or host not allowed")
        return await call_next(request)

    @app.middleware("http")
    async def _headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    errors.install(app)
    app.include_router(health_router)
    app.include_router(router)
    return app
