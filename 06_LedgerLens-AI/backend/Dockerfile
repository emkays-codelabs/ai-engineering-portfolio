# LedgerLens AI backend image (Python 3.12, uv). Build context is the repository root.
# The image runs the `ledgerlens` CLI; compose starts `serve` (the REST API) and `db upgrade`.
FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
WORKDIR /app

# Dependencies first: this layer is cached until pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code, migrations and (read-only) assets.
COPY backend ./backend
COPY alembic.ini ./
COPY alembic ./alembic
RUN uv sync --frozen --no-dev

# Run as an unprivileged user; data and reports are mounted volumes.
RUN useradd --create-home --uid 10001 ledgerlens \
    && mkdir -p /app/data /app/reports && chown ledgerlens /app/data /app/reports
USER ledgerlens
ENV PATH="/opt/venv/bin:$PATH"

ENTRYPOINT ["ledgerlens"]
CMD ["--help"]
EXPOSE 8000
