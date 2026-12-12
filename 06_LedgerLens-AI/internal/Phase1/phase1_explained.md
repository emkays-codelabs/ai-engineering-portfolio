# Phase 1 Explained: The Filing Cabinet That Never Loses Anything

*Read aloud in about five minutes. No technical background needed.*

## The one-sentence version

Before the system can find mistakes in a company's payments, it needs a safe place to keep every bank record and every invoice, and a promise that nothing in that place is ever silently changed or duplicated. Phase 1 builds that place.

## An everyday picture

Think of an accountant's office. There is a **filing cabinet** (the database). Every drawer has a label and a strict rule about what may go inside. There is a **clerk** (the repository code) who is the only person allowed to open the drawers. And there is a **logbook** that can be written in but never erased (the history tables).

## What we built, piece by piece

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| The filing cabinet | A PostgreSQL database with 17 tables (vendors, invoices, bank transactions, matches, exceptions, review decisions and so on) | One trusted home for all financial data |
| The blueprint of the cabinet | A "migration" (Alembic): a script that builds the cabinet from nothing, the same way every time | Anyone can rebuild the exact same cabinet on a new machine |
| The sample documents | A "seed": the 7 supplied invoices, 12 bank transactions and 7 accounting entries, loaded exactly as given | We always test against the same real-looking data, and we never alter it to make a test pass |
| The clerk | "Repositories": small programs that are the only code allowed to talk to the database | If something goes wrong with data, there is only one place to look |
| The "no duplicates" stamp | Idempotency: every record gets a unique key, so loading the same file twice changes nothing | Running the system again never creates double entries |
| The logbook nobody can erase | Database triggers that refuse to change or delete review decisions and exception history | A reviewer's decision stays on the record forever, which is what an auditor needs |
| The bookmark | Checkpoint tables, kept in a separate area | If the system pauses to wait for a human, it can resume later exactly where it stopped |
| The money rule | Every amount is stored as an exact decimal with two places (never a rounded approximate number) | 118,000.00 is always exactly 118,000.00 |

## Three ideas worth remembering

1. **Re-running is safe.** We ran the seed loader twice. Both times it reported the same counts: 8 vendors, 7 invoices, 12 transactions. A second run adds nothing.
2. **The database defends itself.** Even if our own code had a bug, the database refuses a negative amount, a direction other than debit or credit, or an invoice whose total does not add up.
3. **Evidence travels with every record.** Each row remembers which file and which page it came from, so any finding can be traced back to the original document.

## How we know it works

- 45 automated tests passed at the end of this phase, including 27 that run against a real PostgreSQL database (not a toy substitute).
- We deliberately broke the code three times to check the tests would notice. They did, and we restored the code each time.
- An independent review agent read the work and found 16 issues. We fixed all but one (D-09), which needs the owner's decision.

## What this phase does not do

It does not read PDFs, match payments to invoices, or find fraud. Those come in later phases. Phase 1 only guarantees that the data they will use is stored safely.

## In one line for the board

"Phase 1 is the vault: a database that stores every financial record once, keeps its source, protects past decisions from being erased, and can be rebuilt identically at any time."
