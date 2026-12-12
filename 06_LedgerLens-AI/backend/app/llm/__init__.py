"""LLM layer: `LLMClient` interface, validation guardrails, a fake for tests, and the EURI
chat adapter (ADR-14, ADR-16). EURI is the only provider."""

from __future__ import annotations

from app.config import Settings
from app.llm.base import LLMClient
from app.llm.euri import EuriLLMClient, openai_transport
from app.llm.logged import LoggedLLMClient


def build_llm_client(settings: Settings) -> LLMClient | None:
    """None when `LLM_ENABLED=false`; with no `EURI_API_KEY` the adapter refuses."""
    if not settings.llm_enabled:
        return None
    key = settings.euri_api_key.get_secret_value() if settings.euri_api_key else ""
    transport = openai_transport(key, settings.euri_base_url) if key else None
    return LoggedLLMClient(
        EuriLLMClient(
            transport,
            model_fast=settings.euri_model_fast,
            model_smart=settings.euri_model_smart,
            model_reasoning=settings.euri_model_reasoning,
        )
    )
