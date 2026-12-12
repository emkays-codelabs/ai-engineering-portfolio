# Phase 5 Interview Q&A: SENTRIX (Fraud and Anomaly)

**Q1. Why is a duplicate payment a "candidate" and not fraud?**
Two equal payments can be a re-sent payment, a corrected payment or an error. The system only has evidence of repetition. Calling it fraud without investigation would be a false accusation. The explanation says "not a finding of fraud", and no fraud exception type exists.

**Q2. How is a duplicate scored?**
Base 0.50, plus 0.20 for the same amount, 0.20 for being within three days, 0.10 for the same payment mode, minus 0.40 if a later reversal exists. HIGH if close, MEDIUM within the 30-day lookback, LOW with a reversal. INV-102 (same day) is HIGH; INV-101 (16 days) is MEDIUM. The weights are uncalibrated defaults and say so.

**Q3. What are the suspicion flags?**
`MISSING_REFERENCE`, `VENDOR_WITHOUT_INVOICES`, `AMOUNT_EQUALS_UNRELATED_INVOICE`, `REPEATED_PAYMENT`, `UNUSUAL_AMOUNT`, `UNKNOWN_VENDOR`. They explain why a transaction deserves a look. `AMOUNT_EQUALS_UNRELATED_INVOICE` fires only when the reference is also unusable; otherwise any coincidence of amounts would flag a clean payment (a test caught this).

**Q4. When does `SUSPICIOUS_TRANSACTION` appear?**
Only when a transaction has flags and no other exception already explains it. On the supplied data it appears nowhere, matching the expected absences.

**Q5. How do you prevent duplicate exceptions across reruns?**
A fingerprint `sha256(type | sorted source ids | period_start | period_end)` is unique in the database. The same finding hashes to the same value, so `ON CONFLICT DO NOTHING` makes the rerun a no-op. A test runs analysis twice in one run and in a new run: still seven rows.

**Q6. What if a reviewer already resolved an exception?**
The system never changes status. A later run adds a `RECURRENCE_FLAGGED` history entry only. A test resolves one and checks the status stays RESOLVED.

**Q7. Why seven exceptions and not eight?**
The eighth is the tax mismatch on INV-106, which belongs to TAXORA (Phase 6). The SENTRIX seven are: two overpayments, two duplicate candidates, one partial payment, one unmatched debit, one unpaid invoice.

**Q8. Why are the sources important?**
Each finding links all its source records with roles (ORIGINAL and SURPLUS for duplicates). A reviewer can trace any note back to the documents.

**Q9. Does SENTRIX change any financial data?**
No. A test snapshots the transactions and invoices before and after analysis and asserts equality. SENTRIX has no payment, refund or ledger tool.

**Q10. How does it read matches?**
Only from the latest reconciliation attempt, to avoid double counting older attempts.

**Q11. What is `AMOUNT_MISMATCH` versus `AMBIGUOUS_MATCH_CANDIDATE`?**
Both come from a pending fuzzy candidate. If the reference names the invoice and the vendor agrees but the amount is too large, it is an amount mismatch. Otherwise (a reference one edit off, or the wrong vendor) it is ambiguous. In both cases nothing is matched until a human decides.

**Q12. Is an LLM used?**
No. Rules are deterministic. A later phase may add an LLM explanation, validated against the evidence, but it never decides.
