"""Typed results of the `LLMClient` methods. All of it is untrusted until validated."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _Untrusted(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ExtractionCandidates(_Untrusted):
    """Field values proposed from a page; each must be found on that page before it is used."""

    page: int = Field(ge=1)
    fields: dict[str, str]  # raw strings: money is parsed and validated by deterministic code


class Classification(_Untrusted):
    label: str
    confidence: str  # a decimal string; advisory only


class RankedCandidates(_Untrusted):
    """An advisory order of candidate invoice ids. It never confirms a match."""

    ranked_invoice_ids: tuple[str, ...]


class Explanation(_Untrusted):
    """Narrative text grounded in stored evidence ids; it contains no authoritative numbers."""

    text: str
    evidence_ids: tuple[str, ...] = ()
