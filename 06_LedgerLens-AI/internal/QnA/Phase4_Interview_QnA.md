# Phase 4 Interview Q&A: RECONEX (Reconciliation)

**Q1. Why is the matching deterministic code and not an LLM?**
Money matching must be repeatable and explainable. The same data must give the same answer. An LLM could invent a match. AI is for later explanation only.

**Q2. Walk me through the cascade.**
Categorize first (receipt, GST, fee, vendor payment). For vendor payments: reference plus vendor plus remaining balance gives exact, partial or surplus. A reference one edit away (INV101) is a pending candidate. No reference: vendor plus amount plus date window gives a pending window match. A single similar vendor is a candidate. Else unmatched.

**Q3. What is the difference between the cascade and the retry?**
The cascade is one pass. The retry is a separate pass with changed parameters (date window 5, then 10, then 15 with a lower similarity). Never repeat an identical operation and call it a retry.

**Q4. How do you stop the retry?**
`decide_retry` stops on RESOLVED (nothing unresolved), NO_PROGRESS (same `result_hash` as the previous attempt) or EXHAUSTED (bound reached). On the supplied data the loop ends after one retry with NO_PROGRESS.

**Q5. What is `result_hash`?**
A SHA-256 of the sorted `(transaction_id, match_type, invoice_id)` of the unresolved set. Equal hashes mean the retry changed nothing.

**Q6. What does "latest attempt wins" prevent?**
Double counting. Each attempt rewrites all match rows. If you summed all attempts, INV-101 would show 472,000 paid instead of 236,000. `latest_matches` returns only the highest attempt, and a test asserts 24 rows stored but 12 read.

**Q7. How do you keep reruns safe?**
Source records have unique keys. Attempts are unique by `(run_id, attempt_no)`, and matches by `(attempt, transaction, COALESCE(invoice,''))` with `ON CONFLICT`. A test reruns reconciliation and the row count is unchanged. A reviewer's ACCEPTED or REJECTED status survives replays.

**Q8. Why isn't TXN-008 matched to INV-105 even though both are 35,400?**
Different vendor and no usable reference. The vendor guard and the "amount alone never matches" rule prevent it. A mutation test that removes the vendor guard turns a test red.

**Q9. Why is a credit never matched?**
TXN-004 is a credit, so it is categorized as a customer receipt and written as NON_INVOICE. Direction is not interchangeable.

**Q10. What happens to a fuzzy candidate?**
It is saved with `review_status = PENDING` and a confidence of at most 0.70. It is not counted as paid, and nothing accepts it automatically. The human review phase decides.

**Q11. What bug did Phase 4 uncover in earlier work?**
The match upsert used a bound parameter inside `COALESCE(invoice_id, ...)` and PostgreSQL could not match it to the unique expression index. Earlier tests never exercised that path. It is fixed with a literal `''`, and the full reconciliation tests now cover it.

**Q12. Where is the vendor master?**
In the `vendors` table. A payee in the master is a vendor payment even with no invoice (UNKNOWN CONSULTING), which is how TXN-008 stays unmatched with a clear reason instead of being hidden as "other".

**Q13. What is not in this phase?**
Exceptions (overpayment, duplicate, unmatched debit), tax review, human review and reports. Those are Phases 05 to 08.
