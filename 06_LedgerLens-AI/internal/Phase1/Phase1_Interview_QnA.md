# Phase 1 Interview Q&A: Database and Persistence

**Q1. Why PostgreSQL and not SQLite?**
Audit data needs real constraints, `NUMERIC(18,2)` money, transactions, triggers and the LangGraph PostgreSQL checkpointer. SQLite behaves differently, so tests on it would not prove production behaviour. The project rule forbids it.

**Q2. Why `NUMERIC(18,2)` and `Decimal` for money?**
Binary floats cannot represent most decimal fractions exactly, so sums drift. `NUMERIC` and Python `Decimal` are exact. A CHECK constraint also rejects negative amounts.

**Q3. What is idempotency and how did you implement it?**
Running a load twice gives the same state. Every source row has a unique `source_record_key` and inserts use `ON CONFLICT DO NOTHING`. Exceptions have a fingerprint `sha256(type | sorted source ids | period_start | period_end)`. I ran the seed twice and the counts matched.

**Q4. What happens if the same key arrives with different content?**
`find_conflicts` compares content on every unique column and returns the conflict. The row is never overwritten silently.

**Q5. Why Alembic, and why execute a SQL file inside the migration?**
Schema changes must be versioned and repeatable. The baseline runs the approved LLD DDL verbatim, so the code and the documentation cannot drift. Downgrade drops tables child-first; I tested upgrade, downgrade, upgrade.

**Q6. How do you protect the audit trail?**
Revision 0002 adds triggers that raise an `integrity_constraint_violation` on UPDATE or DELETE of `review_decisions` and `exception_history`. Even buggy application code cannot erase a decision.

**Q7. Why keep checkpoint tables in a separate schema?**
They are workflow plumbing, not business data. A `langgraph` schema has its own lifecycle, and `drop_checkpoint_schema` requires `confirm=True`.

**Q8. Why must SQL live only in `repositories/`?**
One place to review, test and secure data access. The domain layer stays pure and testable.

**Q9. What does "latest attempt wins" mean?**
Each reconciliation retry writes its own match rows. Downstream rules read only the highest attempt number. Otherwise INV-101 would be counted twice (472,000 instead of 236,000). `latest_matches` implements it, and a mutation check proved the test can fail.

**Q10. How did you test the database layer?**
27 integration tests on a real `ledgerlens_test` database, rebuilt per test module through Alembic. A guard refuses to run unless the database name ends in `_test`. Session tests run inside a rolled-back savepoint so they do not leak rows.

**Q11. What bugs did the review find that you fixed?**
A replay could reset a reviewer's ACCEPTED/REJECTED match status (now a `CASE` keeps it), closed exceptions' evidence could change (now frozen), and source provenance fields were optional (now required).

**Q12. What is still open?**
D-09: the LLD DDL defaults `source_file` to the seed PDF names. It needs an owner decision. There is no Alembic offline mode, and the compose `DATABASE_URL` needs a URL-safe password.

**Q13. How do you keep secrets safe?**
`.env` is git-ignored, the password has no default in Compose, `.env.example` holds placeholders only, and secrets are never logged.

**Q14. Why bind Postgres to 127.0.0.1?**
There is no login system by design (ADR-10). The database and the API are reachable only from the local machine.
