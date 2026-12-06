"""Settings: environment only, no default database URL, secrets masked, Decimal tolerances."""

from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.config import Settings


def make(**env: str) -> Settings:
    return Settings(_env_file=None, **env)  # type: ignore[call-arg]


def test_missing_database_url_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        make()


def test_defaults_follow_lld_section_2(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:5433/db")
    s = make()
    assert s.amount_tolerance_inr == Decimal("0.00")
    assert s.tax_tolerance_inr == Decimal("0.01")
    assert isinstance(s.tax_tolerance_inr, Decimal)
    assert s.date_window_days == 5
    assert s.retry_date_windows == [10, 15]
    assert s.max_extraction_repairs == 2
    assert s.max_reconciliation_retries == 2
    assert s.llm_enabled is False
    assert s.euri_vision_enabled is False


def test_secrets_are_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:topsecret@127.0.0.1:5433/db")
    monkeypatch.setenv("EURI_API_KEY", "sk-secret-value")
    s = make()
    text = repr(s) + str(s) + s.model_dump_json()
    assert "topsecret" not in text
    assert "sk-secret-value" not in text
    assert s.database_url.get_secret_value().endswith("/db")


def test_environment_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:5433/db")
    monkeypatch.setenv("DATE_WINDOW_DAYS", "7")
    monkeypatch.setenv("TAX_TOLERANCE_INR", "0.05")
    s = make()
    assert s.date_window_days == 7
    assert s.tax_tolerance_inr == Decimal("0.05")
