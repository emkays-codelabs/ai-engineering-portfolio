"""Templated narratives and follow-up text. Built from structured fields only: no LLM needed.

Wording is deliberately cautious: duplicates are "candidates", nothing is called fraud, and every
sentence is derived from stored values (docs/LLD.md sections 7 and 11).
"""

from __future__ import annotations

import logging
import threading
import weakref
from typing import Any

from app.llm.base import CapabilityNotVerified, LLMResponseInvalid
from app.llm.validation import validate_explanation

log = logging.getLogger(__name__)

_FOLLOW_UP = {
    "OVERPAYMENT": "Ask the vendor about a refund or credit note. The system does not initiate it.",
    "DUPLICATE_PAYMENT_CANDIDATE": "Confirm with the vendor whether both payments were intended.",
    "PARTIAL_PAYMENT": "Confirm the payment schedule and follow up on the outstanding balance.",
    "UNPAID_INVOICE": "Confirm the due date and whether payment is scheduled.",
    "UNMATCHED_BANK_DEBIT": "Identify the payee and obtain the supporting invoice or approval.",
    "TAX_MISMATCH": "Ask accounting to correct the booked tax or explain the difference.",
    "AMOUNT_MISMATCH": "Compare the payment with the invoice and confirm the intended amount.",
    "AMBIGUOUS_MATCH_CANDIDATE": "Decide which invoice, if any, the payment settles.",
    "UNKNOWN_VENDOR": "Verify the payee against the approved vendor list.",
    "SUSPICIOUS_TRANSACTION": "Review the transaction against its supporting documents.",
}
DISCLAIMER = "This is a finding for human review, not a conclusion."
_DEFAULT_FOLLOW_UP = "Review the cited source records and record a decision."


def follow_up(exception_type: str) -> str:
    return _FOLLOW_UP.get(exception_type, _DEFAULT_FOLLOW_UP)


def narrative(
    *,
    exception_type: str,
    severity: str,
    amount: str | None,
    explanation: str,
    source_ids: list[str],
) -> str:
    """One deterministic paragraph for a finding."""
    label = exception_type.replace("_", " ").lower()
    money = f" involving INR {amount}" if amount is not None else ""
    refs = ", ".join(source_ids) if source_ids else "no source records"
    return (
        f"{severity.title()}-severity {label}{money}. {explanation} "
        f"Source records: {refs}. {DISCLAIMER}"
    )


# A validated model narrative depends only on the facts, so it is remembered per client: GET
# /findings and repeated report requests must not call the provider every time. The cache lives
# and dies with the client object. Failures are not cached (they may be transient). Bounded.
_CACHE_LIMIT = 512
_cache_lock = threading.Lock()
_caches: weakref.WeakKeyDictionary[Any, dict[tuple, str]] = weakref.WeakKeyDictionary()


def narrative_with_llm(
    client: Any | None,
    *,
    exception_type: str,
    severity: str,
    amount: str | None,
    explanation: str,
    source_ids: list[str],
) -> tuple[str, str]:
    """`(text, source)`; `source` is "LLM" only if the model text passed every guardrail.

    Any refusal, invalid response or error falls back to the template, so the workflow never
    depends on a model (LLM_ENABLED=false is the default).
    """
    template = narrative(
        exception_type=exception_type, severity=severity, amount=amount,
        explanation=explanation, source_ids=source_ids,
    )  # fmt: skip
    if client is None:
        return template, "TEMPLATE"
    facts = {"type": exception_type, "severity": severity, "explanation": explanation,
             "sources": ", ".join(source_ids)}  # fmt: skip
    if amount is not None:
        facts["amount"] = amount
    key = (tuple(sorted(facts.items())), tuple(source_ids))
    try:
        with _cache_lock:
            cache = _caches.setdefault(client, {})
    except TypeError:  # a client that cannot be weakly referenced is simply not cached
        cache = {}
    cached = cache.get(key)
    if cached is not None:
        return cached, "LLM"
    try:
        result = client.explain(facts, source_ids)
        validate_explanation(result, facts, source_ids)
    except (LLMResponseInvalid, CapabilityNotVerified) as exc:
        log.info("narrative falls back to the template: %s", getattr(exc, "code", "ERROR"))
        return template, "TEMPLATE"
    except Exception as exc:  # noqa: BLE001 - a provider fault must never fail the report
        log.warning("narrative falls back to the template: %s", type(exc).__name__)
        return template, "TEMPLATE"
    text = f"{result.text} {DISCLAIMER}"
    with _cache_lock:  # GET /findings runs in a thread pool
        if len(cache) >= _CACHE_LIMIT:
            cache.pop(next(iter(cache)), None)
        cache[key] = text
    return text, "LLM"


def validated_explanation(
    client: Any, facts: dict[str, str], evidence_ids: list[str]
) -> str | None:
    """A model's wording for `facts` if it passes every guardrail, else None (caller falls back).

    Cached per client and facts like the finding narratives, so repeated reports do not call the
    provider again. Failures are not cached.
    """
    key = (tuple(sorted(facts.items())), tuple(evidence_ids), "overview")
    try:
        with _cache_lock:
            cache = _caches.setdefault(client, {})
    except TypeError:
        cache = {}
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        text = validate_explanation(client.explain(facts, evidence_ids), facts, evidence_ids).text
    except (LLMResponseInvalid, CapabilityNotVerified) as exc:
        log.info("overview falls back to the deterministic text: %s", getattr(exc, "code", "ERROR"))
        return None
    except Exception as exc:  # noqa: BLE001 - a provider fault must never fail the report
        log.warning("overview falls back to the deterministic text: %s", type(exc).__name__)
        return None
    with _cache_lock:
        if len(cache) >= _CACHE_LIMIT:
            cache.pop(next(iter(cache)), None)
        cache[key] = text
    return text


def model_label(client: Any | None) -> str:
    """Which model wrote an LLM narrative (for audit); empty for templated text."""
    return "" if client is None else str(getattr(client, "model_id", "unknown"))
