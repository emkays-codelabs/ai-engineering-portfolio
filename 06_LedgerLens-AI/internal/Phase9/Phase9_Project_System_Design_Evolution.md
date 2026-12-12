# Phase 9: System Design Evolution

New: `llm/{base,validation,fake,euri,logged}.py`, `extraction/vision.py` (refuses), `reporting/narrative.narrative_with_llm`, `GraphContext.llm`.

```mermaid
flowchart LR
  F[Stored finding facts] --> N[narrative_with_llm]
  N -->|client is None or LLM_ENABLED=false| T[Template text]
  N -->|client.explain| M{Model}
  M -->|FakeLLMClient in tests| V
  M -->|EuriLLMClient: refuses, unverified| T
  M --> V[validate_explanation: schema, ids, numbers from facts]
  V -->|valid| L[Model text, source LLM]
  V -->|LLM_RESPONSE_INVALID| T
  L --> R[CSV/PDF report with narrative_source]
  T --> R
```

## Guardrails (pure functions in `llm/validation.py`)
| Output | Checks |
|---|---|
| Extraction candidates | same page; only asked fields; value text is on the page; amounts parse with `Decimal`; taxable + CGST + SGST = total |
| Classification | label in the allowed set; confidence a decimal in 0..1 |
| Ranking | only the given candidate ids, no repeats (advisory, never confirms a match) |
| Explanation | evidence ids and any id in the text are known; every number in the text is in the facts |

## Decisions
- Provider code stays behind a project-owned interface (`LLMClient`); the EURI adapter exists only as a refusal (ADR-14).
- `LoggedLLMClient` logs method, outcome and latency, never content.
- Reports record `narrative_source` (TEMPLATE or LLM) so a reader knows what they are reading.
