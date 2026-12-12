"""EURI adapter: deliberately NOT integrated.

Confirmed only: OpenAI SDK, base URL `https://api.euron.one/api/v1/euri`, `EURI_API_KEY` and
`images.generate`. Chat completion, vision input, PDF input, JSON mode, model ids, limits and
pricing are unverified (docs/Final_Tech_Stack.md section 5; ADR-14), so every method refuses.
Callers treat the refusal like a disabled model and use the templated text.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NoReturn

from app.llm.base import CapabilityNotVerified
from app.schemas.llm import Classification, Explanation, ExtractionCandidates, RankedCandidates


class EuriLLMClient:
    model_id = "euri-unverified"

    def _refuse(self, capability: str) -> NoReturn:
        raise CapabilityNotVerified(f"EURI {capability} is unverified and not integrated")

    def extract_fields(
        self, page_text: str, page: int, wanted: Sequence[str]
    ) -> ExtractionCandidates:
        self._refuse("vision/chat extraction")

    def classify(self, text: str, labels: Sequence[str]) -> Classification:
        self._refuse("chat classification")

    def rank_candidates(self, description: str, invoice_ids: Sequence[str]) -> RankedCandidates:
        self._refuse("reasoning ranking")

    def explain(self, facts: dict[str, str], evidence_ids: Sequence[str]) -> Explanation:
        self._refuse("chat explanation")
