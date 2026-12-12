# Phase 12 explained: the screens people actually use

**The problem.** The audit engine and its API existed, but a finance reviewer cannot use an API. The prototype screens from earlier looked right but showed pretend data and pretend approvals.

**What changed.** The screens now talk to the real system. You upload a bank statement and the invoices, the audit runs, and the eight findings appear with the files and pages they came from. A reviewer types their name, reads the evidence and approves, rejects or asks for more evidence. The decision is stored permanently with the name and time. When every required decision is in, the run continues and CSV and PDF reports can be downloaded.

**What the screens refuse to do.** They never calculate money. Every amount arrives as text from the server and is only formatted for display. There is no payment or refund button anywhere. There is no password: the name is a record, not a proof, and this is stated on the entry screen.

**How we keep the pages honest.** An automated test lists every request the screens can make and checks that each one exists in the server's published contract. Another test fails if the contract changes and the screens are not updated. Another scans the code for money arithmetic. We also fixed a real bug found by a test: typing in the confirmation box lost focus after each letter.

**What is still open.** Lint needs an older TypeScript version; the screens show status and counts, not a step-by-step progress view; the logo master file has not been supplied.
