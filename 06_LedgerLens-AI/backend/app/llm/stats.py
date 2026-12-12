"""In-process LLM call counters (since process start). Counts, outcomes, latency and the token
counts the gateway reported. Nothing about prompts or outputs is kept."""

from __future__ import annotations

import threading
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class LlmSnapshot:
    calls: int
    failures: int
    refused: int  # capability not verified / not configured: no call left the process
    total_ms: int
    prompt_tokens: int | None  # None when the gateway never reported usage
    completion_tokens: int | None
    by_method: dict[str, int]


class LlmStats:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._calls = 0
            self._failures = 0
            self._refused = 0
            self._ms = 0
            self._pt: int | None = None
            self._ct: int | None = None
            self._methods: Counter[str] = Counter()

    def record(self, method: str, outcome: str, ms: int, usage: object | None = None) -> None:
        with self._lock:
            if outcome == "CAPABILITY_NOT_VERIFIED":
                self._refused += 1
                return
            self._calls += 1
            self._ms += ms
            self._methods[method] += 1
            if outcome != "ok":
                self._failures += 1
            pt = getattr(usage, "prompt_tokens", None)
            ct = getattr(usage, "completion_tokens", None)
            if pt is not None:
                self._pt = (self._pt or 0) + pt
            if ct is not None:
                self._ct = (self._ct or 0) + ct

    def snapshot(self) -> LlmSnapshot:
        with self._lock:
            return LlmSnapshot(self._calls, self._failures, self._refused, self._ms,
                               self._pt, self._ct, dict(self._methods))  # fmt: skip


STATS = LlmStats()
