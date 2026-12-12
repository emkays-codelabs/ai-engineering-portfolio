"""`.env.example` must document every setting the code reads, and hold placeholders only."""

from __future__ import annotations

from pathlib import Path

from app.config import Settings

EXAMPLE = Path(__file__).resolve().parents[2] / ".env.example"


def test_every_setting_is_documented_in_env_example():
    text = EXAMPLE.read_text(encoding="utf-8").lower()
    missing = [name for name in Settings.model_fields if name not in text]
    assert missing == []


def test_env_example_holds_placeholders_only():
    text = EXAMPLE.read_text(encoding="utf-8")
    assert "replace-with" in text
    for line in text.splitlines():
        if line.startswith("EURI_API_KEY="):
            assert line.split("=", 1)[1].startswith("replace-with")
