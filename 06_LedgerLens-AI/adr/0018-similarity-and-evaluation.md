# ADR-18: RapidFuzz similarity and an evaluation harness (Part C, first slice)

Status: Accepted (owner approval "proceed to Part C" and "All approved", 12 Dec 2026)

## Decision
- `domain/similarity.py` scores names with RapidFuzz: the larger of `fuzz.ratio` and
  `fuzz.token_sort_ratio`, as a `Decimal` rounded to 3 places. Each fuzzy nomination now records
  its score, algorithm and a confidence band (HIGH >= 0.95, MEDIUM >= threshold, LOW) in the match
  rationale. A score only nominates a candidate for human review; it never confirms a match.
  The oracle is unchanged (all findings and amounts identical).
- `backend/app/evaluation/` scores a scorer against labelled pairs: confusion matrix, precision,
  recall, F1, per-scenario results, the list of wrong cases, dataset name and version, algorithm and
  threshold. With fewer than 30 cases or fewer than 10 per class it reports INSUFFICIENT_DATA and no
  rate. A zero denominator is None. The supplied 12-transaction sample has no labelled name pairs,
  so it is INSUFFICIENT_DATA by construction.
- The labelled set `vendor-name-pairs` `synthetic-v1` is invented and hand-labelled (43 pairs, with
  hard negatives on purpose). Its result is shown as metric `qual.vendor_similarity`, marked as a
  synthetic-set result, never as accuracy on real data.
- No model is trained. spaCy stays deferred.

## Not done (needs a decision)
- **C4 Isolation Forest** (scikit-learn): **deferred by owner decision, 12 Dec 2026.** scikit-learn is not installed. The existing deterministic anomaly detection is sufficient at this stage, and an experimental model cannot be meaningfully evaluated on the supplied synthetic data. Training on the synthetic sample is not permitted. The evaluation harness stays as a separate planned capability; revisit only with real labelled data and a new ADR.
- Normalising legal suffixes (Pvt Ltd, Private Limited) before scoring would fix the weakest
  scenario found (recall on `legal_suffix`: 3 of 6), but it changes production matching and needs an
  oracle review, so it is a recommendation, not a change.
- Drift monitoring and real labelled data: future scope.

## Result (12 Dec 2026, threshold 0.85, 43 pairs)
precision 0.8571, recall 0.8571, F1 0.8571 (tp 18, fp 3, tn 19, fn 3). Errors: three look-alike
distinct vendors scored as the same, and three legal-suffix variants missed.
