# Phase 13 Interview Q&A: integration, security, delivery

**Q1. How do you know the product works end to end?**
A Playwright test drives Chromium through the reviewer journey against a real API and database and asserts the eight oracle findings, the tax difference, the decisions and the downloads. An HTTP-level test does the same without a browser.

**Q2. How do you know those tests can fail?**
We widened the tax tolerance through the environment; the finding disappeared and both journeys went red. Other mutations (path confinement, origin guard, scoping) did the same.

**Q3. What does the security checklist cover?**
Secrets in tracked files, ignored env files, loopback-only ports, API defaults, absence of payment code, generic 500 bodies and upload name confinement; plus `pip-audit` and `npm audit`.

**Q4. What did the audits find?**
Four advisories on orjson 3.13.0, a transitive dependency with no fixed release; zero for npm. It is recorded and re-checked when a fix exists.

**Q5. How is the demo started?**
`docker compose up -d --build`, then open 127.0.0.1:8080. Migrations run in a one-shot service before the API.

**Q6. What are the honest limits?**
EURI is unverified (needs a key); there is no login by design; the startup sweep assumes one API process; the vector logo and the seed-default decision (D-09) wait for the owner. All are in one table in the tracker. The engine and the reads used to be global or matched by file name; the closing round scoped both to the run by document id.


**Q7. How does the resume stay safe with more than one API process?**
The run row is the lock. `UPDATE audit_runs SET status='RUNNING' WHERE run_id=? AND status='WAITING_FOR_REVIEW'` changes one row for exactly one caller; everyone else gets zero rows and a 409. If the background resume then fails outside the graph, the code asks the checkpointer whether the run is still paused: if yes the claim is handed back (status returns to WAITING_FOR_REVIEW), if not the run is FAILED.
