# Phase 15 explained: metrics and observability (ADR-17)

**Why.** Part A showed what is wrong with the books. Part B shows how well the *system* is doing:
did runs finish, how often matching needed a second pass, does every finding keep its evidence,
how much is at stake. The risk was inventing numbers, so the design is built around honesty.

**The one rule.** No data is never zero. A ratio over nothing, or a metric the system does not
capture, is `NOT_AVAILABLE` (null, a dash on screen). An alert on missing data is `UNKNOWN`, not
healthy. A real count of zero stays zero.

**How it works.** `repositories/metrics.py` reads counts and timestamps (the only metric SQL).
`metrics/calculations.py` does pure arithmetic. `metrics/collector.py` shapes results against
`metrics/definitions.py`, the catalogue of 40 metrics, each with a formula and a source.
`metrics/alerts.py` compares them to thresholds from `config.py`. The API serves them, the
frontend page explains each one from the API's own fields, and the PDF and XLSX carry a metrics
section built from the same calculation.

**What is not measured.** Accuracy and false-match rate (no answer key), tool and extraction-method
counts (not recorded), cost (no verified pricing), tokens (only if the gateway reports usage).
They are listed as Not available with the reason, not hidden.

**EURI.** The chat adapter (ADR-16) was added in the same part. It is built and unit tested with a
fake transport; the live call has not run because no key reached the app.

**Test result.** 344 backend and 130 frontend tests passed.
