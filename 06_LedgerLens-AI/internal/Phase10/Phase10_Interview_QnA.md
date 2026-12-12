# Phase 10 Interview Q&A: validation and demonstration

**Q1. How do you know the system finds the right problems?**
An oracle test runs the real workflow on the supplied files and compares the stored findings with the expected eight: type, subject, amount, severity and source records, plus the three flags on the unmatched debit and the list of things that must not be flagged.

**Q2. Isn't hardcoding the expected answer cheating?**
The expected values live only in the test. Production code has no invoice or transaction ids; it derives findings from rules. Changing a rule (for example the tax tolerance) turns the oracle red, which a mutation check confirmed.

**Q3. What about idempotency?**
A forced new run leaves exactly eight findings and no duplicate source rows; same inputs without force return the finished run.

**Q4. What happens on bad input?**
A damaged PDF goes to human review as an extraction failure and loads nothing; a non-PDF is rejected before a run exists; a node failure marks the run FAILED with an event.

**Q5. Where does the reference data come from?**
The PDFs do not contain the vendor master or the booked tax entries. `reference.json` holds them, equal to the supplied seed, and a test asserts that equality.

**Q6. What is not yet proven?**
A clean-checkout install, the REST API, the web screens and the security checklist (Phases 11-13).

**Q7. Coverage?**
96 % of `backend/app`; every designed test T-01 to T-27 has a recorded result in the LLD.
