"""Guardrails: schema, `Decimal` arithmetic and source-evidence checks on model output.

Pure functions (no network, no database). Anything that fails raises `LLMResponseInvalid`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from decimal import Decimal, InvalidOperation

from app.domain.money import to_money
from app.llm.base import LLMResponseInvalid
from app.schemas.llm import Classification, Explanation, ExtractionCandidates, RankedCandidates

_MONEY_FIELDS = ("taxable_value", "cgst", "sgst", "total")
_ID = re.compile(r"\b[A-Z][A-Z0-9]*-[A-Za-z0-9-]+\b")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


_NUMBER_WORDS = re.compile(
    r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|"
    r"fifty|sixty|seventy|eighty|ninety|hundred|thousand|lakh|lakhs|crore|million|billion)\b",
    re.IGNORECASE,
)
_CONCLUSIONS = re.compile(
    r"\b(fraud\w*|confirmed|confirms|resolved|approved|approve|refund\w*|matched|reversed|"
    r"guilty|stolen|embezzle\w*)\b",
    re.IGNORECASE,
)


def _on_page(value: str, page_text: str) -> bool:
    """The value must appear as a whole token run, not inside a longer number."""
    flat = re.sub(r",", "", page_text)
    needle = re.sub(r"[\s,]+", "", value)
    if not needle:
        return False
    pattern = r"(?<![\d.])" + re.escape(needle) + r"(?![\d])"
    return re.search(pattern, flat) is not None or re.sub(r"\s+", " ", value).strip() in re.sub(
        r"\s+", " ", page_text
    )


def validate_extraction(
    result: ExtractionCandidates, page_text: str, page: int, wanted: Sequence[str]
) -> dict[str, str]:
    """Every proposed value must be on the page; totals must add up. Returns the checked fields."""
    if result.page != page:
        raise LLMResponseInvalid("model named a different page")
    unknown = set(result.fields) - set(wanted)
    if unknown:
        raise LLMResponseInvalid(
            f"model returned fields that were not asked for: {sorted(unknown)}"
        )
    for name, value in result.fields.items():
        if not value.strip() or not _on_page(value, page_text):
            raise LLMResponseInvalid(f"value for {name!r} is not present on page {page}")
    amounts: dict[str, Decimal] = {}
    for name in _MONEY_FIELDS:
        if name in result.fields:
            try:
                amounts[name] = to_money(result.fields[name].replace(",", ""))
            except (ValueError, InvalidOperation) as exc:
                raise LLMResponseInvalid(f"{name!r} is not a valid amount") from exc
    complete = all(k in amounts for k in _MONEY_FIELDS)
    if (
        complete
        and amounts["taxable_value"] + amounts["cgst"] + amounts["sgst"] != amounts["total"]
    ):
        raise LLMResponseInvalid("taxable value + CGST + SGST does not equal the total")
    return dict(result.fields)


def validate_classification(result: Classification, labels: Iterable[str]) -> Classification:
    if result.label not in set(labels):
        raise LLMResponseInvalid("label is not one of the allowed labels")
    try:
        confidence = Decimal(result.confidence)
        in_range = Decimal(0) <= confidence <= Decimal(1)  # NaN raises InvalidOperation here
    except InvalidOperation as exc:
        raise LLMResponseInvalid("confidence is not a decimal") from exc
    if not in_range:
        raise LLMResponseInvalid("confidence is outside 0..1")
    return result


def validate_ranking(result: RankedCandidates, candidate_ids: Iterable[str]) -> tuple[str, ...]:
    """A ranking may only reorder the candidates it was given; it cannot add or repeat one."""
    allowed = set(candidate_ids)
    ids = result.ranked_invoice_ids
    if len(set(ids)) != len(ids) or not set(ids) <= allowed:
        raise LLMResponseInvalid("ranking contains an unknown or repeated invoice id")
    return ids


def _numbers(text: str) -> set[str]:
    return {m.group().replace(",", "") for m in _NUMBER.finditer(_ID.sub(" ", text))}


def validate_explanation(
    result: Explanation, facts: dict[str, str], evidence_ids: Iterable[str]
) -> Explanation:
    """The narrative may cite only known ids, only numbers from the stored facts, must cite at
    least one finding source in its text, and may not state a conclusion."""
    allowed_ids = set(evidence_ids)
    fact_ids = set(_ID.findall(" ".join(facts.values()))) | allowed_ids
    text = result.text
    if not text.strip():
        raise LLMResponseInvalid("explanation is empty")
    if not set(result.evidence_ids) <= allowed_ids:
        raise LLMResponseInvalid("explanation cites an evidence id that is not in the finding")
    mentioned = set(_ID.findall(text))
    unknown = mentioned - fact_ids
    if unknown:
        raise LLMResponseInvalid(f"explanation mentions an unknown id {sorted(unknown)[0]!r}")
    if allowed_ids and not (mentioned & allowed_ids):
        raise LLMResponseInvalid("explanation cites none of the finding's source records")
    if _CONCLUSIONS.search(text):
        raise LLMResponseInvalid("explanation states a conclusion; only findings for review")
    if _NUMBER_WORDS.search(text):
        raise LLMResponseInvalid("explanation uses number words that cannot be checked")
    known: set[str] = set()
    for value in facts.values():
        known |= _numbers(value)
    extra = _numbers(text) - known
    if extra:
        raise LLMResponseInvalid(
            f"explanation contains numbers that are not in the facts: {sorted(extra)}"
        )
    return result
