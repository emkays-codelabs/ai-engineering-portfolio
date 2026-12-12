# Phase 11 Interview Q&A: the REST API

**Q1. Why return money as strings?**
JSON numbers are floats in most clients. `"118000.00"` survives every hop unchanged and the frontend only displays it.

**Q2. The workflow takes time. How does the API cope?**
`POST /runs` validates, inserts the run and returns `202` with the id; the graph runs in a background task in the same process. No queue or worker was added (ADR-10, scope control).

**Q3. What if the server restarts mid-run?**
The run is checkpointed in PostgreSQL, so a waiting run can be resumed. A run that was executing when the process died is not auto-restarted; this is listed as not closed.

**Q4. How are uploads protected?**
Extension, MIME type, size cap, a PDF signature check and a real parse. Names are sanitised and files are stored in a private per-run folder. Rejected files create no run.

**Q5. Who can approve a finding?**
Anyone who can reach the local API, but a non-blank reviewer name is required and stored with a timestamp in an append-only table. Login and roles are future scope.

**Q6. How did you prove the download is safe?**
A test points a stored report path outside the reports folder and expects `404`; removing the confinement check made that test fail.

**Q7. What is known to be weak?**
Two simultaneous resume calls on one run could race; there is no authentication; no rate limiting. All are recorded.
