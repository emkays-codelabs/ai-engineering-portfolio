"""Usage and latency logging around any `LLMClient`. Logs method, outcome and time only.

Prompts, page text, model output and keys are never logged (CLAUDE.md section 9).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Sequence
from typing import Any

from app.llm.stats import STATS

log = logging.getLogger("app.llm")


class LoggedLLMClient:
    def __init__(self, inner: Any) -> None:
        self._inner = inner

    def _call(self, name: str, *args: Any) -> Any:
        started = time.perf_counter()
        outcome = "ok"
        try:
            return getattr(self._inner, name)(*args)
        except Exception as exc:
            outcome = getattr(exc, "code", type(exc).__name__)
            raise
        finally:
            ms = int((time.perf_counter() - started) * 1000)
            log.info("llm call=%s outcome=%s ms=%d", name, outcome, ms)
            STATS.record(name, outcome, ms, getattr(self._inner, "last_usage", None))

    def extract_fields(self, page_text: str, page: int, wanted: Sequence[str]):
        return self._call("extract_fields", page_text, page, wanted)

    def classify(self, text: str, labels: Sequence[str]):
        return self._call("classify", text, labels)

    def rank_candidates(self, description: str, invoice_ids: Sequence[str]):
        return self._call("rank_candidates", description, invoice_ids)

    def explain(self, facts: dict[str, str], evidence_ids: Sequence[str]):
        return self._call("explain", facts, evidence_ids)
