# Phase 7 Interview Q&A: AUDITRA and reporting

**Q1. How do you make sure a finding is never closed without a human?**
Only `apply_decision` changes a finding to RESOLVED or DISMISSED, and it takes a stored review decision with a reviewer name. The review service records the decision first, in an append-only table, then applies it. The finding must also be UNDER_REVIEW. Tests try a CORRECT decision, a decision on an OPEN finding and a blank reviewer; all are refused.

**Q2. Why can't the report change anything?**
`generate_audit_report` only reads. A test compares every finding's status before and after generation.

**Q3. How is evidence traced?**
Each finding has source rows (transaction, invoice, accounting entry). AUDITRA checks each exists and carries file and page; the report prints `TXN-001 (file, page 1)`. A missing page is reported as a gap.

**Q4. How do you keep reports reproducible?**
Money is carried as text, never float; ReportLab runs with `invariant=1`; the file hash is stored and a re-run adds no new row.

**Q5. What if the LLM is off?**
The narrative is a template over stored fields. Phase 9 may add an LLM rewrite, but it can only reword; facts come from the database.

**Q6. Why queue every open finding, not only the HIGH ones?**
The lifecycle requires UNDER_REVIEW before a decision. The gate (a workflow interrupt) is still triggered only by HIGH findings or pending match candidates (`requires_gate`).

**Q7. What did the mutation check show?**
Removing the "only UNDER_REVIEW can be decided" guard, or mapping APPROVE to the wrong status, turned the lifecycle test red. The originals were restored byte for byte.
