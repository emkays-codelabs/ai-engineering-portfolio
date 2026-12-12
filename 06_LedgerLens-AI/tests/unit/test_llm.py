"""T-21: model output is untrusted. Invalid JSON, inconsistent totals and absent values fail."""

from __future__ import annotations

import logging

import pytest

from app.llm.base import CapabilityNotVerified, LLMResponseInvalid, parse_response
from app.llm.euri import EuriLLMClient
from app.llm.fake import FakeLLMClient
from app.llm.logged import LoggedLLMClient
from app.llm.validation import (
    validate_classification,
    validate_explanation,
    validate_extraction,
    validate_ranking,
)
from app.reporting.narrative import narrative_with_llm
from app.schemas.llm import Classification, Explanation, ExtractionCandidates, RankedCandidates

PAGE = "Invoice INV-101 Taxable value 100,000.00 CGST 9,000.00 SGST 9,000.00 Total 118,000.00"
WANTED = ["taxable_value", "cgst", "sgst", "total"]
GOOD = {"taxable_value": "100000.00", "cgst": "9000.00", "sgst": "9000.00", "total": "118000.00"}
FACTS = {"type": "OVERPAYMENT", "amount": "118000.00", "sources": "TXN-001, TXN-010, INV-101"}
IDS = ["TXN-001", "TXN-010", "INV-101"]


def test_invalid_json_is_rejected():
    with pytest.raises(LLMResponseInvalid) as e:
        FakeLLMClient("invalid_json").extract_fields(PAGE, 1, WANTED)
    assert e.value.code == "LLM_RESPONSE_INVALID"
    with pytest.raises(LLMResponseInvalid):
        parse_response(Explanation, '{"text": 5}')


def test_values_on_the_page_with_consistent_totals_pass():
    out = validate_extraction(ExtractionCandidates(page=1, fields=GOOD), PAGE, 1, WANTED)
    assert out["total"] == "118000.00"


def test_inconsistent_totals_are_rejected():
    got = FakeLLMClient("inconsistent_totals").extract_fields(PAGE, 1, WANTED)
    page = PAGE.replace("118,000.00", "119,000.00")  # the value is on the page, the sum is wrong
    with pytest.raises(LLMResponseInvalid, match="does not equal"):
        validate_extraction(got, page, 1, WANTED)


def test_a_value_absent_from_the_page_is_rejected():
    got = FakeLLMClient("absent_value").extract_fields(PAGE, 1, WANTED)
    with pytest.raises(LLMResponseInvalid, match="not present"):
        validate_extraction(got, PAGE, 1, WANTED)


def test_wrong_page_unknown_field_and_bad_amount_are_rejected():
    with pytest.raises(LLMResponseInvalid, match="page"):
        validate_extraction(ExtractionCandidates(page=2, fields=GOOD), PAGE, 1, WANTED)
    with pytest.raises(LLMResponseInvalid, match="not asked"):
        validate_extraction(ExtractionCandidates(page=1, fields={"vendor": "x"}), PAGE, 1, WANTED)
    with pytest.raises(LLMResponseInvalid, match="valid amount"):
        validate_extraction(ExtractionCandidates(page=1, fields={"total": "1.234"}),
                            "total 1.234", 1, WANTED)  # fmt: skip


def test_classification_and_ranking_guards():
    assert validate_classification(Classification(label="A", confidence="0.5"), ["A", "B"])
    for bad in (Classification(label="C", confidence="0.5"),
                Classification(label="A", confidence="1.5"),
                Classification(label="A", confidence="high")):  # fmt: skip
        with pytest.raises(LLMResponseInvalid):
            validate_classification(bad, ["A", "B"])
    assert validate_ranking(RankedCandidates(ranked_invoice_ids=("B", "A")), ["A", "B"]) == (
        "B",
        "A",
    )
    for bad in (("A", "A"), ("A", "Z")):
        with pytest.raises(LLMResponseInvalid):
            validate_ranking(RankedCandidates(ranked_invoice_ids=bad), ["A", "B"])


def test_explanation_may_not_invent_numbers_or_ids():
    ok = FakeLLMClient().explain(FACTS, IDS)
    assert validate_explanation(ok, FACTS, IDS)
    with pytest.raises(LLMResponseInvalid, match="numbers"):
        validate_explanation(FakeLLMClient("invented_number").explain(FACTS, IDS), FACTS, IDS)
    with pytest.raises(LLMResponseInvalid, match="evidence id"):
        validate_explanation(Explanation(text="x", evidence_ids=("TXN-999",)), FACTS, IDS)
    with pytest.raises(LLMResponseInvalid, match="unknown id"):
        validate_explanation(Explanation(text="See TXN-999 and TXN-001."), FACTS, IDS)
    with pytest.raises(LLMResponseInvalid, match="empty"):
        validate_explanation(Explanation(text=" "), FACTS, IDS)


def test_euri_adapter_refuses_every_unverified_capability():
    client = EuriLLMClient()
    for call in (lambda: client.extract_fields("p", 1, ["a"]), lambda: client.classify("t", ["a"]),
                 lambda: client.rank_candidates("d", ["a"]), lambda: client.explain({}, [])):  # fmt: skip
        with pytest.raises(CapabilityNotVerified):
            call()


def fields(client):
    return dict(client=client, exception_type="OVERPAYMENT", severity="HIGH", amount="118000.00",
                explanation="Two payments of 118000.00 for INV-101.", source_ids=IDS)  # fmt: skip


def test_narrative_uses_the_model_only_when_validated():
    text, src = narrative_with_llm(**fields(FakeLLMClient()))
    assert src == "LLM" and text.endswith("not a conclusion.")
    for client in (
        FakeLLMClient("invented_number"),
        FakeLLMClient("invalid_json"),
        EuriLLMClient(),
        None,
    ):
        text, src = narrative_with_llm(**fields(client))
        assert src == "TEMPLATE" and "not a conclusion" in text


def test_logging_records_method_outcome_and_time_but_never_content(caplog):
    client = LoggedLLMClient(FakeLLMClient())
    with caplog.at_level(logging.INFO, logger="app.llm"):
        client.explain({"secret": "TOP-SECRET-VALUE"}, [])
        with pytest.raises(CapabilityNotVerified):
            LoggedLLMClient(EuriLLMClient()).classify("TOP-SECRET-VALUE", ["a"])
    log = caplog.text
    assert "call=explain outcome=ok" in log and "CAPABILITY_NOT_VERIFIED" in log
    assert "TOP-SECRET-VALUE" not in log


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("Fraud confirmed for TXN-001. Refund issued.", "conclusion"),
        ("TXN-001 was matched and approved.", "conclusion"),
        ("No source is named here.", "cites none"),
        ("See INV-10 for details.", "unknown id"),  # a prefix of a real id is not that id
        ("See V-101 for details.", "unknown id"),
        ("TXN-001 shows one lakh eighteen thousand.", "number words"),
        ("TXN-001 shows 18000.00 as paid.", "numbers"),  # inside 118000.00, not equal to it
    ],
)
def test_explanation_guardrail_holes_are_closed(text, message):
    with pytest.raises(LLMResponseInvalid, match=message):
        validate_explanation(Explanation(text=text, evidence_ids=("TXN-001",)), FACTS, IDS)


def test_extraction_values_must_match_whole_number_tokens():
    with pytest.raises(LLMResponseInvalid, match="not present"):
        validate_extraction(ExtractionCandidates(page=1, fields={"total": "18000.00"}),
                            PAGE, 1, WANTED)  # fmt: skip
    assert validate_extraction(ExtractionCandidates(page=1, fields={"total": "118000.00"}),
                               PAGE, 1, WANTED)  # fmt: skip


@pytest.mark.parametrize("confidence", ["NaN", "Infinity", "-0.1", ""])
def test_confidence_edge_values_are_invalid_not_crashes(confidence):
    with pytest.raises(LLMResponseInvalid):
        validate_classification(Classification(label="A", confidence=confidence), ["A"])


def test_a_provider_fault_falls_back_to_the_template():
    class Broken:
        model_id = "broken"

        def explain(self, facts, evidence_ids):
            raise TimeoutError("provider timeout")

    text, src = narrative_with_llm(**fields(Broken()))
    assert src == "TEMPLATE" and "not a conclusion" in text


def test_settings_build_the_right_client(monkeypatch):
    from app.config import get_settings
    from app.llm import build_llm_client

    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@127.0.0.1:5433/x")
    monkeypatch.setenv("LLM_ENABLED", "false")
    get_settings.cache_clear()
    assert build_llm_client(get_settings()) is None
    monkeypatch.setenv("LLM_ENABLED", "true")
    get_settings.cache_clear()
    client = build_llm_client(get_settings())
    assert client is not None
    with pytest.raises(CapabilityNotVerified):
        client.explain({}, [])  # enabled but unverified: callers fall back
    get_settings.cache_clear()
