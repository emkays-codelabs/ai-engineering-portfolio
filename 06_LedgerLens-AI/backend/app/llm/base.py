"""The project-owned LLM interface. Provider code lives behind it (CLAUDE.md section 6).

Every method returns a typed, UNTRUSTED object. Callers pass it through `llm.validation` before
it may influence anything. A model never confirms a match, resolves a finding or sets an amount.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel, ValidationError

from app.schemas.llm import Classification, Explanation, ExtractionCandidates, RankedCandidates


class LLMResponseInvalid(Exception):
    """A model response failed schema, arithmetic or evidence validation (LLM_RESPONSE_INVALID)."""

    code = "LLM_RESPONSE_INVALID"


class CapabilityNotVerified(Exception):
    """The provider capability has not been verified, so it is deliberately not integrated."""

    code = "CAPABILITY_NOT_VERIFIED"


def parse_response[T: BaseModel](model: type[T], raw: str) -> T:
    """Parse provider text into a typed object; any defect becomes `LLMResponseInvalid`."""
    try:
        return model.model_validate_json(raw)
    except ValidationError as exc:
        raise LLMResponseInvalid(f"response is not valid {model.__name__} JSON") from exc


class LLMClient(Protocol):
    """What the workflow may ask of a model. All outputs are advisory until validated."""

    def extract_fields(
        self, page_text: str, page: int, wanted: Sequence[str]
    ) -> ExtractionCandidates: ...

    def classify(self, text: str, labels: Sequence[str]) -> Classification: ...

    def rank_candidates(self, description: str, invoice_ids: Sequence[str]) -> RankedCandidates: ...

    def explain(self, facts: dict[str, str], evidence_ids: Sequence[str]) -> Explanation: ...
