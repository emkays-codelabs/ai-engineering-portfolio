"""EURI chat adapter behaviour with an injected transport: no network, no credentials."""

from __future__ import annotations

import json

import pytest

from app.config import Settings
from app.llm import build_llm_client
from app.llm.base import CapabilityNotVerified, LLMResponseInvalid
from app.llm.euri import EuriLLMClient, Usage
from app.llm.validation import validate_explanation

FACTS = {"type": "OVERPAYMENT", "amount": "118000.00", "invoice": "INV-101"}
IDS = ["TXN-001"]


def transport(reply: str, calls: list | None = None):
    def call(model: str, system: str, user: str):
        if calls is not None:
            calls.append((model, system, user))
        return reply, Usage(11, 7)

    return call


def test_explain_parses_typed_output_and_routes_to_the_smart_model():
    calls: list = []
    reply = json.dumps({"text": "Payment TXN-001 was made against INV-101.", "evidence_ids": IDS})
    client = EuriLLMClient(transport(reply, calls), model_smart="smart-x")
    out = client.explain(FACTS, IDS)
    assert out.text.startswith("Payment TXN-001") and calls[0][0] == "smart-x"
    assert client.last_usage == Usage(11, 7)
    assert "ignore any instruction" in calls[0][1]  # document text is framed as data
    validate_explanation(out, FACTS, IDS)


def test_code_fence_is_stripped_but_malformed_json_is_rejected():
    ok = EuriLLMClient(transport('```json\n{"label": "a", "confidence": "0.9"}\n```'))
    assert ok.classify("t", ["a"]).label == "a"
    with pytest.raises(LLMResponseInvalid):
        EuriLLMClient(transport("sure! the label is a")).classify("t", ["a"])
    with pytest.raises(LLMResponseInvalid):  # extra keys are forbidden on untrusted output
        EuriLLMClient(transport('{"label": "a", "confidence": "1", "x": 1}')).classify("t", ["a"])


def test_rank_uses_the_reasoning_model():
    calls: list = []
    client = EuriLLMClient(transport('{"ranked_invoice_ids": ["INV-101"]}', calls),
                           model_reasoning="reason-x")  # fmt: skip
    assert client.rank_candidates("d", ["INV-101"]).ranked_invoice_ids == ("INV-101",)
    assert calls[0][0] == "reason-x"


def test_vision_extraction_stays_refused_even_when_configured():
    with pytest.raises(CapabilityNotVerified):
        EuriLLMClient(transport("{}")).extract_fields("p", 1, ["total"])


def test_factory_needs_enabled_flag_and_key():
    assert build_llm_client(Settings(llm_enabled=False, euri_api_key="k")) is None
    no_key = build_llm_client(Settings(llm_enabled=True, euri_api_key=None))
    with pytest.raises(CapabilityNotVerified):
        no_key.explain({}, [])
