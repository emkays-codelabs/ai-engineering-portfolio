"""Deterministic `LLMClient` for tests: no network, no credentials (CLAUDE.md section 6).

`mode` selects a canned behaviour, including deliberately invalid ones for the failure tests.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.llm.base import parse_response
from app.schemas.llm import Classification, Explanation, ExtractionCandidates, RankedCandidates

MODES = {"valid", "invalid_json", "inconsistent_totals", "absent_value", "invented_number"}


class FakeLLMClient:
    model_id = "fake-1"

    def __init__(self, mode: str = "valid") -> None:
        if mode not in MODES:
            raise ValueError(f"unknown fake mode {mode!r}")
        self.mode = mode
        self.calls: list[str] = []

    def extract_fields(
        self, page_text: str, page: int, wanted: Sequence[str]
    ) -> ExtractionCandidates:
        self.calls.append("extract_fields")
        if self.mode == "invalid_json":
            return parse_response(ExtractionCandidates, '{"page": 1, "fields": ')
        if self.mode == "inconsistent_totals":
            fields = {"taxable_value": "100000.00", "cgst": "9000.00", "sgst": "9000.00",
                      "total": "119000.00"}  # fmt: skip
            return ExtractionCandidates(page=page, fields=fields)
        if self.mode == "absent_value":
            return ExtractionCandidates(page=page, fields={"total": "987654.32"})
        # valid: echo the first wanted field's value only if it is on the page
        return ExtractionCandidates(page=page, fields={})

    def classify(self, text: str, labels: Sequence[str]) -> Classification:
        self.calls.append("classify")
        return Classification(label=labels[0], confidence="0.60")

    def rank_candidates(self, description: str, invoice_ids: Sequence[str]) -> RankedCandidates:
        self.calls.append("rank_candidates")
        return RankedCandidates(ranked_invoice_ids=tuple(sorted(invoice_ids)))

    def explain(self, facts: dict[str, str], evidence_ids: Sequence[str]) -> Explanation:
        self.calls.append("explain")
        if self.mode == "invalid_json":
            return parse_response(Explanation, "not json")
        if self.mode == "invented_number":
            return Explanation(text="TXN-001: the difference is 777777.77 rupees.", evidence_ids=())
        amount = f" amount {facts['amount']}" if "amount" in facts else ""
        text = (
            f"Stored finding {facts.get('type', 'unknown')} severity "
            f"{facts.get('severity', 'unknown')}{amount}; sources {', '.join(evidence_ids)}."
        )
        return Explanation(text=text, evidence_ids=tuple(evidence_ids))
