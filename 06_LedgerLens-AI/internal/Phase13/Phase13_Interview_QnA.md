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
EURI is unverified (needs a key); the engine is global per database; per-run reads match on file name; there is no login by design. All are in one table in the tracker.
