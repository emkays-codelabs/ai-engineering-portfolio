"""LLM layer: `LLMClient` interface, validation guardrails, a fake for tests, and a refusing EURI
adapter until its capabilities are verified (ADR-14)."""

from __future__ import annotations

from app.config import Settings
from app.llm.base import LLMClient
from app.llm.euri import EuriLLMClient
from app.llm.logged import LoggedLLMClient


def build_llm_client(settings: Settings) -> LLMClient | None:
    """None when `LLM_ENABLED=false`: the workflow then uses templated text only."""
    return LoggedLLMClient(EuriLLMClient()) if settings.llm_enabled else None
