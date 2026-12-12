"""Application settings. The only module that reads the environment (CLAUDE.md section 9).

Defaults for thresholds follow docs/LLD.md section 2 and are uncalibrated.
"""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables and an optional `.env` file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # Database. No default: a missing URL must fail loudly, never fall back to a guess.
    database_url: SecretStr
    test_database_url: SecretStr | None = None

    # LLM layer (EURI behaviour is unverified; both switches stay off by default).
    llm_enabled: bool = False
    euri_vision_enabled: bool = False
    euri_api_key: SecretStr | None = None
    euri_base_url: str = "https://api.euron.one/api/v1/euri"
    euri_model_vision: str = "euri-vision"
    euri_model_smart: str = "euri-chat-smart"
    euri_model_reasoning: str = "euri-reasoning"
    euri_model_fast: str = "euri-chat-fast"

    # Paths and logging.
    data_dir: Path = Path("data")
    reports_dir: Path = Path("reports")
    log_level: str = "INFO"
    # Reference data (vendor master, booked entries) as JSON; see seed_data/reference.json.
    reference_file: Path | None = None

    # HTTP API (ADR-10): loopback by default; browser origins allowed to call it.
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    api_cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:8080",
            "http://127.0.0.1:5173",
            "http://localhost:8080",
            "http://localhost:5173",
        ]
    )

    # Thresholds (docs/LLD.md section 2). Money tolerances are Decimal, never float.
    amount_tolerance_inr: Decimal = Decimal("0.00")
    tax_tolerance_inr: Decimal = Decimal("0.01")
    date_window_days: int = 5
    retry_date_windows: list[int] = Field(default_factory=lambda: [10, 15])
    fuzzy_min_similarity: float = 0.85
    min_confidence_auto: float = 0.90
    max_extraction_repairs: int = 2
    max_upload_mb: int = 10
    max_reconciliation_retries: int = 2
    max_reviewer_investigations: int = 1
    duplicate_close_days: int = 3
    duplicate_lookback_days: int = 30
    unusual_amount_multiple: int = 5
    # Metrics and alerts (ADR-17). Thresholds are uncalibrated defaults, not tuned on real data.
    metrics_prometheus_enabled: bool = False
    alert_min_run_success_rate: Decimal = Decimal("0.80")
    alert_max_open_high_findings: int = 0
    alert_max_review_wait_hours: int = 72
    alert_max_llm_failure_rate: Decimal = Decimal("0.20")
    alert_min_provenance: Decimal = Decimal("1.00")
    high_risk_severities: list[str] = Field(default_factory=lambda: ["HIGH"])


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings, built once. Tests call `get_settings.cache_clear()`."""
    return Settings()  # type: ignore[call-arg]  # database_url comes from the environment
