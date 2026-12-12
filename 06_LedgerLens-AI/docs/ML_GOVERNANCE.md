# ML and NLP governance

Status: living document (ADR-11), reflects ADR-18. Scope today: string similarity only. No model is
trained, no embeddings or vector search are used (CLAUDE.md section 11), and the only LLM provider is
EURI behind `LLMClient` (ADR-16).

## What is in use
| Component | Kind | Role | Can it decide? |
|---|---|---|---|
| RapidFuzz scorer (`domain/similarity.py`) | deterministic string algorithm | nominates a vendor-name candidate | No: a fuzzy match is always a review candidate |
| EURI chat adapter | LLM | rewords already-validated facts | No: output is validated; failures fall back to templates |

## Controls
1. **Nothing confirms by score.** A similarity or model output never confirms a match, resolves a
   finding or changes an amount, severity or status.
2. **Provenance.** Every fuzzy nomination records score, algorithm and confidence band.
3. **Evaluation before trust.** `backend/app/evaluation/` reports precision, recall, F1 and the
   confusion matrix with the dataset name, version and origin. Too little data gives
   INSUFFICIENT_DATA, not a number.
4. **Honest labelling.** The only labelled set is synthetic and hand-made; its result is shown as a
   synthetic-set result. The supplied sample is too small to evaluate anything.
5. **Versioning.** A labelled case changes only by bumping the dataset version. The scorer is named in
   every report (`rapidfuzz max(ratio, token_sort_ratio)`).
6. **Human review stays the gate** for every material exception (ADR-10).

## Known weaknesses (from the current evaluation)
- Look-alike distinct vendors can score above the threshold (3 of 11 in the set).
- Legal-suffix variants such as "Private Limited" can score below it (3 of 6).
  Mitigation proposed, not built: normalise legal suffixes, after an oracle review.

## Owner scope decision (12 December 2026)
| Capability | Decision |
|---|---|
| Deterministic anomaly detection | Keep |
| RapidFuzz | Keep |
| Isolation Forest | Deferred |
| scikit-learn | Not installed |
| ML evaluation framework | Future scope (the harness built in ADR-18 stays) |
| Model training on the synthetic sample | Not permitted |

Reason: the deterministic detection is sufficient at this stage, and an experimental model cannot be
meaningfully evaluated on the supplied synthetic data. A large dependency is not justified for it.

## Future scope (needs an owner decision and an ADR)
- Isolation Forest advisory anomaly score (scikit-learn) is deferred. If it is revisited it must be
  off by default, advisory only, never alter a finding, show feature explanations and an
  "unvalidated" label, and be evaluated on real, reviewer-confirmed data first.
- Drift monitoring on score distributions once real data exists.
- Real, reviewer-confirmed labels to replace the synthetic set.
