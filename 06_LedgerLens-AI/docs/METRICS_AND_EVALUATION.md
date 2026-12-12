# Metrics and evaluation

Status: living document (ADR-11), reflects ADR-17. The full list of metrics, formulas and sources
is [METRIC_CATALOGUE.md](METRIC_CATALOGUE.md), generated from the code.

## Principles
1. **Computed, not stored.** Every value is calculated from PostgreSQL rows when requested.
2. **No data is not zero.** A zero denominator or missing source gives NOT_AVAILABLE; alerts on it
   are UNKNOWN. A real count of zero stays zero.
3. **Deterministic.** `metrics/calculations.py` is pure; the same facts give the same numbers.
4. **Money is exact.** Exposure comes from the ADR-15 model and is a decimal string.
5. **Honest about gaps.** What is not captured is listed as Not available, with the reason.

## What is measured
Workflow reliability, reconciliation behaviour (retry rate, no-progress, counted-match share),
document and validation counts, findings and review backlog, evidence provenance completeness,
follow-up actions, per-run exposure, and EURI model calls since server start.

## What is not measured (and why)
| Metric | Reason |
|---|---|
| Field-level extraction accuracy | no labelled answer key is stored |
| False-match rate | needs reviewer-confirmed match outcomes |
| Tool invocation counts, extraction method mix | not recorded by the workflow today |
| Model cost | no verified EURI pricing; never estimated |
| Model tokens | shown only if the gateway returns usage |
| Accuracy on real vendor data | only a synthetic, hand-labelled set exists; its F1 is shown as `qual.vendor_similarity` (kind EVAL) and labelled as such (ADR-18) |

## Interpretation limits
- "Counted-match share" is a share of match rows, not a correctness score.
- Node durations are approximate: events hold completion times only; human waits are excluded.
- The supplied sample is small and synthetic; rates over a handful of runs are not statistics.
- Alert thresholds are starting values, not tuned.
