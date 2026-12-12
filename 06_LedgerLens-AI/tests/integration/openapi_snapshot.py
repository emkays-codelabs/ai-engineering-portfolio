"""Write the API's OpenAPI document for the frontend contract test.

uv run python tests/integration/openapi_snapshot.py
"""

from __future__ import annotations

import json
from pathlib import Path

from app.api.main import create_app
from app.config import Settings

TARGET = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "openapi.json"


def current_spec() -> dict:
    from app.api.main import build_context

    settings = Settings(database_url="postgresql+psycopg://u:p@127.0.0.1:5433/none")
    return create_app(
        settings, build_context(settings), "postgresql://u:p@127.0.0.1:5433/none"
    ).openapi()


if __name__ == "__main__":
    TARGET.write_text(json.dumps(current_spec(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {TARGET}")
