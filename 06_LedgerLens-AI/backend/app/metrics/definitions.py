"""The metric catalogue: one definition per metric. `docs/METRIC_CATALOGUE.md` mirrors this file
(a test keeps them in step)."""

from __future__ import annotations

from dataclasses import dataclass

# kind: DB = computed from PostgreSQL; PROCESS = in-process counters since start;
# UNAVAILABLE = needs data the system does not capture; PROPOSED = defined, built in a later part.
EVAL = "EVAL"  # computed by the evaluation harness on a labelled synthetic set (ADR-18)
DB, PROCESS, UNAVAILABLE, PROPOSED = "DB", "PROCESS", "UNAVAILABLE", "PROPOSED"

WORKFLOW = "workflow"
RECON = "reconciliation"
DOCS = "documents"
FINDINGS = "findings"
ACTIONS = "actions"
EXPOSURE = "exposure"
LLM = "llm"
QUALITY = "quality"
CATEGORIES = (WORKFLOW, RECON, DOCS, FINDINGS, ACTIONS, EXPOSURE, LLM, QUALITY)


@dataclass(frozen=True)
class Definition:
    id: str
    name: str
    category: str
    kind: str
    unit: str  # count | ratio | seconds | hours | inr | text
    formula: str
    source: str
    note: str = ""


def _d(*a: str) -> Definition:
    return Definition(*a)


CATALOGUE: tuple[Definition, ...] = (
    _d("run.total", "Audit runs", WORKFLOW, DB, "count", "count(audit_runs)", "audit_runs"),
    _d(
        "run.success_rate",
        "Run success rate",
        WORKFLOW,
        DB,
        "ratio",
        "(COMPLETED + COMPLETED_WITH_OPEN_ITEMS) / runs in a terminal status",
        "audit_runs.status",
        "Runs still in progress are excluded from the denominator.",
    ),
    _d("run.failed", "Failed runs", WORKFLOW, DB, "count", "count(status = FAILED)", "audit_runs"),
    _d(
        "run.duration_avg_s",
        "Average run duration",
        WORKFLOW,
        DB,
        "seconds",
        "mean(completed_at - created_at)",
        "audit_runs",
        "Includes time spent waiting for a human reviewer.",
    ),
    _d(
        "node.duration_avg_s",
        "Average node duration",
        WORKFLOW,
        DB,
        "seconds",
        "mean gap between a node's completion event and the previous event",
        "workflow_events",
        "APPROXIMATE: events carry only a completion time. Human waits excluded.",
    ),
    _d(
        "node.failures",
        "Node failures",
        WORKFLOW,
        DB,
        "count",
        "count(event status = FAILED)",
        "workflow_events",
    ),
    _d(
        "run.interruptions",
        "Human-review interruptions",
        WORKFLOW,
        DB,
        "count",
        "count(event status = INTERRUPTED)",
        "workflow_events",
    ),
    _d(
        "recon.retry_rate",
        "Reconciliation retry rate",
        RECON,
        DB,
        "ratio",
        "runs with more than one attempt / runs with any attempt",
        "reconciliation_runs",
    ),
    _d(
        "recon.no_progress",
        "No-progress retries",
        RECON,
        DB,
        "count",
        "count(outcome = NO_PROGRESS)",
        "reconciliation_runs",
    ),
    _d(
        "recon.exhausted",
        "Exhausted retries",
        RECON,
        DB,
        "count",
        "count(outcome = EXHAUSTED)",
        "reconciliation_runs",
    ),
    _d(
        "match.auto_rate",
        "Counted-match share",
        RECON,
        DB,
        "ratio",
        "matches of type EXACT_REF_AMOUNT, PARTIAL_REF or REF_SURPLUS / all matches (last attempt)",
        "reconciliation_matches",
        "A share of rows, not an accuracy: no ground truth is stored.",
    ),
    _d(
        "match.in_review",
        "Matches awaiting review",
        RECON,
        DB,
        "count",
        "count(review_status != NOT_REQUIRED) (last attempt)",
        "reconciliation_matches",
    ),
    _d(
        "match.mix",
        "Match type mix",
        RECON,
        DB,
        "count",
        "count by match_type (last attempt)",
        "reconciliation_matches",
    ),
    _d(
        "doc.total",
        "Source documents",
        DOCS,
        DB,
        "count",
        "count(source_documents)",
        "source_documents",
        "Documents are registered once per hash, across all runs.",
    ),
    _d(
        "doc.page_coverage",
        "Page count recorded",
        DOCS,
        DB,
        "ratio",
        "documents with page_count / documents",
        "source_documents",
    ),
    _d(
        "val.issues",
        "Validation issues",
        DOCS,
        DB,
        "count",
        "count(validation_issues)",
        "validation_issues",
    ),
    _d(
        "val.unresolved",
        "Unresolved validation issues",
        DOCS,
        DB,
        "count",
        "count(resolved = false)",
        "validation_issues",
    ),
    _d(
        "find.total",
        "Findings",
        FINDINGS,
        DB,
        "count",
        "count(audit_exceptions)",
        "audit_exceptions",
    ),
    _d(
        "find.open",
        "Open findings",
        FINDINGS,
        DB,
        "count",
        "count(status = OPEN)",
        "audit_exceptions",
    ),
    _d(
        "find.open_high",
        "Open HIGH findings",
        FINDINGS,
        DB,
        "count",
        "count(status = OPEN and severity = HIGH)",
        "audit_exceptions",
    ),
    _d(
        "find.by_type",
        "Findings by type",
        FINDINGS,
        DB,
        "count",
        "count by exception_type",
        "audit_exceptions",
    ),
    _d(
        "find.provenance",
        "Evidence provenance completeness",
        FINDINGS,
        DB,
        "ratio",
        "findings with at least one evidence source / findings",
        "exception_sources",
    ),
    _d(
        "review.decisions",
        "Review decisions",
        FINDINGS,
        DB,
        "count",
        "count(review_decisions)",
        "review_decisions",
    ),
    _d(
        "review.latency_avg_h",
        "Average time to first decision",
        FINDINGS,
        DB,
        "hours",
        "mean(first decision - finding created)",
        "review_decisions",
    ),
    _d(
        "review.oldest_open_h",
        "Oldest unreviewed open finding",
        FINDINGS,
        DB,
        "hours",
        "max(now - created_at) over open findings with no decision",
        "audit_exceptions",
    ),
    _d(
        "action.total",
        "Tracked actions",
        ACTIONS,
        DB,
        "count",
        "count(finding_actions)",
        "finding_actions",
        "For a run: actions on the findings that run saw (findings are shared by fingerprint).",
    ),
    _d(
        "action.completion_rate",
        "Action completion rate",
        ACTIONS,
        DB,
        "ratio",
        "COMPLETED / (all - CANCELLED - NOT_APPLICABLE)",
        "finding_actions",
    ),
    _d(
        "exp.payment_side",
        "Payment-side exposure",
        EXPOSURE,
        DB,
        "inr",
        "overpayment surplus + unmatched debits + uncovered duplicate amount",
        "ADR-15 model",
        "Per run only; computed once from invoice positions, never by summing findings.",
    ),
    _d(
        "exp.outstanding",
        "Outstanding invoice balance",
        EXPOSURE,
        DB,
        "inr",
        "sum of unpaid invoice balances",
        "ADR-15 model",
        "Per run only.",
    ),
    _d(
        "exp.tax_variance",
        "Tax variance",
        EXPOSURE,
        DB,
        "inr",
        "sum of tax variances",
        "ADR-15 model",
        "Per run only.",
    ),
    _d(
        "llm.calls",
        "Model calls",
        LLM,
        PROCESS,
        "count",
        "calls that reached the gateway",
        "in-process counter",
        "Since process start. Refused calls are not counted.",
    ),
    _d(
        "llm.failure_rate",
        "Model failure rate",
        LLM,
        PROCESS,
        "ratio",
        "failed calls / calls",
        "in-process counter",
    ),
    _d(
        "llm.latency_avg_ms",
        "Average model latency",
        LLM,
        PROCESS,
        "count",
        "total ms / calls",
        "in-process counter",
    ),
    _d(
        "llm.tokens",
        "Model tokens",
        LLM,
        PROCESS,
        "count",
        "prompt + completion tokens as reported by the gateway",
        "in-process counter",
        "NOT_AVAILABLE until the gateway returns usage.",
    ),
    _d(
        "llm.cost",
        "Model cost",
        LLM,
        UNAVAILABLE,
        "text",
        "not computed",
        "none",
        "No verified EURI pricing; no cost is estimated.",
    ),
    _d(
        "qual.tool_invocations",
        "Tool invocation counts",
        QUALITY,
        UNAVAILABLE,
        "count",
        "not captured",
        "none",
        "Requires new event capture.",
    ),
    _d(
        "qual.extraction_method",
        "Extraction method mix",
        QUALITY,
        UNAVAILABLE,
        "count",
        "not captured",
        "none",
        "Requires recording PyMuPDF vs pdfplumber per page.",
    ),
    _d(
        "qual.field_accuracy",
        "Field-level extraction accuracy",
        QUALITY,
        UNAVAILABLE,
        "ratio",
        "needs labelled ground truth",
        "none",
        "No labelled answer key is stored, so accuracy cannot be measured.",
    ),
    _d(
        "qual.false_match_rate",
        "False-match rate",
        QUALITY,
        UNAVAILABLE,
        "ratio",
        "needs labelled ground truth",
        "none",
        "Needs reviewer-confirmed match outcomes to compare against.",
    ),
    _d(
        "qual.vendor_similarity",
        "Vendor-name similarity F1 (synthetic set)",
        QUALITY,
        EVAL,
        "ratio",
        "F1 of precision and recall on a labelled synthetic set at the matching threshold",
        "evaluation harness, dataset vendor-name-pairs",
        "Measures the scorer on invented, hand-labelled pairs only, not real vendor data. "
        "Precision, recall and the confusion matrix are in the breakdown.",
    ),
)

BY_ID = {d.id: d for d in CATALOGUE}
assert len(BY_ID) == len(CATALOGUE), "duplicate metric id"
