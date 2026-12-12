# Metric catalogue

Generated from `backend/app/metrics/definitions.py` (ADR-17); regenerate with `uv run python -m app.metrics.catalogue_doc`. `tests/unit/test_metrics_docs.py` fails if this file and the code differ. The same text is shown on the Metrics & Observability page under "What this means".

Reading rules: a ratio with a zero denominator, and any metric without data, is reported as **NOT_AVAILABLE** (a dash in the UI), never as zero. Percentages are shares of stored rows, not accuracy. Money is a decimal string.

Kinds: **DB** = Computed from PostgreSQL; **PROCESS** = In-process counters (since server start); **UNAVAILABLE** = Not available: needs data the system does not capture; **EVAL** = Computed by the evaluation harness on a labelled synthetic set (not real data); **PROPOSED** = Proposed: built in a later part

## Workflow

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `run.total` | Audit runs | DB | count | count(audit_runs) | audit_runs |  |
| `run.success_rate` | Run success rate | DB | ratio | (COMPLETED + COMPLETED_WITH_OPEN_ITEMS) / runs in a terminal status | audit_runs.status | Runs still in progress are excluded from the denominator. |
| `run.failed` | Failed runs | DB | count | count(status = FAILED) | audit_runs |  |
| `run.duration_avg_s` | Average run duration | DB | seconds | mean(completed_at - created_at) | audit_runs | Includes time spent waiting for a human reviewer. |
| `node.duration_avg_s` | Average node duration | DB | seconds | mean gap between a node's completion event and the previous event | workflow_events | APPROXIMATE: events carry only a completion time. Human waits excluded. |
| `node.failures` | Node failures | DB | count | count(event status = FAILED) | workflow_events |  |
| `run.interruptions` | Human-review interruptions | DB | count | count(event status = INTERRUPTED) | workflow_events |  |

## Reconciliation

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `recon.retry_rate` | Reconciliation retry rate | DB | ratio | runs with more than one attempt / runs with any attempt | reconciliation_runs |  |
| `recon.no_progress` | No-progress retries | DB | count | count(outcome = NO_PROGRESS) | reconciliation_runs |  |
| `recon.exhausted` | Exhausted retries | DB | count | count(outcome = EXHAUSTED) | reconciliation_runs |  |
| `match.auto_rate` | Counted-match share | DB | ratio | matches of type EXACT_REF_AMOUNT, PARTIAL_REF or REF_SURPLUS / all matches (last attempt) | reconciliation_matches | A share of rows, not an accuracy: no ground truth is stored. |
| `match.in_review` | Matches awaiting review | DB | count | count(review_status != NOT_REQUIRED) (last attempt) | reconciliation_matches |  |
| `match.mix` | Match type mix | DB | count | count by match_type (last attempt) | reconciliation_matches |  |

## Documents and validation

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `doc.total` | Source documents | DB | count | count(source_documents) | source_documents | Documents are registered once per hash, across all runs. |
| `doc.page_coverage` | Page count recorded | DB | ratio | documents with page_count / documents | source_documents |  |
| `val.issues` | Validation issues | DB | count | count(validation_issues) | validation_issues |  |
| `val.unresolved` | Unresolved validation issues | DB | count | count(resolved = false) | validation_issues |  |

## Findings and review

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `find.total` | Findings | DB | count | count(audit_exceptions) | audit_exceptions |  |
| `find.open` | Open findings | DB | count | count(status = OPEN) | audit_exceptions |  |
| `find.open_high` | Open HIGH findings | DB | count | count(status = OPEN and severity = HIGH) | audit_exceptions |  |
| `find.by_type` | Findings by type | DB | count | count by exception_type | audit_exceptions |  |
| `find.provenance` | Evidence provenance completeness | DB | ratio | findings with at least one evidence source / findings | exception_sources |  |
| `review.decisions` | Review decisions | DB | count | count(review_decisions) | review_decisions |  |
| `review.latency_avg_h` | Average time to first decision | DB | hours | mean(first decision - finding created) | review_decisions |  |
| `review.oldest_open_h` | Oldest unreviewed open finding | DB | hours | max(now - created_at) over open findings with no decision | audit_exceptions |  |

## Follow-up actions

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `action.total` | Tracked actions | DB | count | count(finding_actions) | finding_actions | For a run: actions on the findings that run saw (findings are shared by fingerprint). |
| `action.completion_rate` | Action completion rate | DB | ratio | COMPLETED / (all - CANCELLED - NOT_APPLICABLE) | finding_actions |  |

## Exposure

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `exp.payment_side` | Payment-side exposure | DB | inr | overpayment surplus + unmatched debits + uncovered duplicate amount | ADR-15 model | Per run only; computed once from invoice positions, never by summing findings. |
| `exp.outstanding` | Outstanding invoice balance | DB | inr | sum of unpaid invoice balances | ADR-15 model | Per run only. |
| `exp.tax_variance` | Tax variance | DB | inr | sum of tax variances | ADR-15 model | Per run only. |

## AI model use

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `llm.calls` | Model calls | PROCESS | count | calls that reached the gateway | in-process counter | Since process start. Refused calls are not counted. |
| `llm.failure_rate` | Model failure rate | PROCESS | ratio | failed calls / calls | in-process counter |  |
| `llm.latency_avg_ms` | Average model latency | PROCESS | count | total ms / calls | in-process counter |  |
| `llm.tokens` | Model tokens | PROCESS | count | prompt + completion tokens as reported by the gateway | in-process counter | NOT_AVAILABLE until the gateway returns usage. |
| `llm.cost` | Model cost | UNAVAILABLE | text | not computed | none | No verified EURI pricing; no cost is estimated. |

## Quality and accuracy

| Id | Metric | Kind | Unit | How it is worked out | Source | Note |
|---|---|---|---|---|---|---|
| `qual.tool_invocations` | Tool invocation counts | UNAVAILABLE | count | not captured | none | Requires new event capture. |
| `qual.extraction_method` | Extraction method mix | UNAVAILABLE | count | not captured | none | Requires recording PyMuPDF vs pdfplumber per page. |
| `qual.field_accuracy` | Field-level extraction accuracy | UNAVAILABLE | ratio | needs labelled ground truth | none | No labelled answer key is stored, so accuracy cannot be measured. |
| `qual.false_match_rate` | False-match rate | UNAVAILABLE | ratio | needs labelled ground truth | none | Needs reviewer-confirmed match outcomes to compare against. |
| `qual.vendor_similarity` | Vendor-name similarity F1 (synthetic set) | EVAL | ratio | F1 of precision and recall on a labelled synthetic set at the matching threshold | evaluation harness, dataset vendor-name-pairs | Measures the scorer on invented, hand-labelled pairs only, not real vendor data. Precision, recall and the confusion matrix are in the breakdown. |
