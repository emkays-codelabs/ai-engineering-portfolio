# Phase 16 explained: similarity and evaluation (ADR-18)

**Why.** Vendor names in payments rarely match the invoice exactly. A scorer nominates a candidate;
a person decides. The risk is trusting a score, so the work is about provenance and measurement.

**What changed.** RapidFuzz now scores names (character order and word order). Each fuzzy nomination
records the score, the algorithm and a confidence band. A new evaluation harness measures the scorer
on labelled pairs and reports precision, recall, F1 and a confusion matrix. With too little data it
says INSUFFICIENT_DATA instead of printing a number.

**What it found.** On 43 invented, hand-labelled pairs at 0.85: precision and recall both 0.8571.
It misses some "Private Limited" variants and over-matches some look-alike vendors. That is a
property of this set, not of real data, and it is shown that way.

**What did not change.** Nothing confirms by score. The oracle findings are identical. No model is
trained and scikit-learn is not added.
