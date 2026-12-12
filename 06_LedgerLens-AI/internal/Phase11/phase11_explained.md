# Phase 11 explained: the front door of the system

**What was missing.** Until now the audit could only be driven from a developer's command line. A finance reviewer cannot use that. Phase 11 builds the "front door": a small web service that other programs, such as the Phase 12 screens, can talk to.

**What it does.** You send it two PDFs (the bank statement and the invoices) and a period. It checks them, starts the audit in the background and gives you a run number. You can then ask for the findings, the transactions, the tax differences and the items waiting for a human. A reviewer records a decision with their name. When all decisions are in, you ask the run to continue and download the CSV and PDF report.

**Why it can be trusted.**
- It calculates nothing. Every amount is read from the database and passed along as text, so `118000.00` can never become `117999.99999` through a rounding slip.
- It refuses bad files: the wrong type, too large, or damaged. No audit run is created for them.
- A reviewer name is mandatory. A decision cannot be overwritten or deleted.
- It listens only on the local machine and answers only the known web page origins. There is no login yet; that is declared future scope.
- It can never move money. There is no such endpoint.

**What was tested.** Twelve automated tests start the real service against a real PostgreSQL database, run the supplied documents, and check that exactly the eight expected findings appear. A deliberately broken safety check made a test fail, which proves the test can catch the problem.
