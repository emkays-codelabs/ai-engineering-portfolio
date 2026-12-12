# Phase 2 Interview Q&A: Schemas and the Financial Domain

**Q1. Why put the rules in plain code and not in an LLM prompt?**
Money matching must be deterministic and testable. The same input must give the same answer. AI later explains findings; it never confirms a match or computes an amount.

**Q2. How do you prevent float errors?**
`to_money` accepts only `Decimal`, `int` or `str`, rejects `float`, `bool`, NaN and more than two decimal places, and enforces the `NUMERIC(18,2)` range. An AST test scans `domain/` and `schemas/` and fails on any float, except `similarity.py`, where `difflib` returns a ratio that is converted to `Decimal` at once.

**Q3. Why is "match on amount alone" forbidden? Show an example.**
TXN-008 pays 35,400 to UNKNOWN CONSULTING, the same amount as INV-105 from NORTHSTAR LOGISTICS. A matcher using amount would pair them. Ours requires vendor identity, reference, direction and a date window, so TXN-008 stays `UNMATCHED`.

**Q4. Explain the matching cascade.**
One deterministic pass per transaction: category first, then reference plus vendor (exact, partial or surplus), then vendor plus amount plus date window, then a single fuzzy candidate, then unmatched. Weak matches are `pending`, never confirmed.

**Q5. How is the retry different from the cascade?**
The cascade is one pass. A retry re-runs it with changed parameters (date window 5 to 10 to 15, similarity 0.85 to 0.80). `result_hash` over the unresolved set detects no progress. On the supplied data attempt 1 gives the same hash, so the loop ends with `NO_PROGRESS`. Human review is a routing outcome, not a retry.

**Q6. How does it compute overpayment?**
For each invoice it sums payments of type EXACT, PARTIAL and REF_SURPLUS from the latest attempt. Surplus equals paid minus total. INV-101: 236,000 paid on 118,000 gives 118,000 surplus. Pending candidates are not counted as paid.

**Q7. How is a duplicate candidate scored?**
Base 0.50, plus 0.20 for the same amount, 0.20 within three days, 0.10 for the same mode, minus 0.40 if a later reversal exists. Severity: HIGH if close, MEDIUM within the 30-day lookback, LOW with a reversal. It is a candidate, not fraud.

**Q8. What did code review change?**
`INV101` (a reference missing the dash) became a fuzzy candidate instead of a window match, as test T-08 requires. A total variance now counts as a tax mismatch. A credit before the repeat payment no longer counts as its reversal. The duplicate lookback is now measured from the predecessor payment.

**Q9. How do you know your tests can fail?**
I broke three rules on purpose (vendor guard, counting pending as paid, ignoring the lookback). Each turned a test red, then I restored the original files byte for byte.

**Q10. What is the oracle?**
The eight expected findings in LLD section 14. The domain rules reproduce INV-101 (118,000), INV-102 (23,600), INV-103 (59,000 outstanding), INV-107 (29,500 unpaid), INV-106 (1,000 tax difference) and TXN-008 unmatched. The end-to-end oracle test (T-24) comes in Phase 10.

**Q11. How did you keep the fixture honest?**
`supplied_data.py` holds the supplied values, and an integration test compares it field by field with the seeded database.

**Q12. What is unresolved?**
Stage 3 uses absolute days, so a payment shortly before the invoice date also qualifies. Duplicate weights and confidence values are the LLD defaults and are not calibrated. `MatchDecision` has no `attempt_no`, so the caller must pass only the latest attempt.
