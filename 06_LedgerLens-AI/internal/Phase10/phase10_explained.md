# Phase 10 explained: proving it works end to end

**In one sentence:** the whole product was run on the supplied bank statement and invoices, and the results were compared, line by line, with the answer key.

## The answer key
The brief lists exactly eight problems that a good audit must find: two overpayments, two duplicate-payment candidates, one partial payment, one unexplained bank debit, one unpaid invoice, one tax difference. It also lists what must **not** be flagged, for example a customer receipt that happens to equal an invoice amount.

## What the test does
It starts the real workflow on the real PDFs, lets it stop for a person, records a reviewer's decisions, resumes, and then checks:
1. Exactly eight findings, with the right type, amount, severity and source records.
2. None of the "must not flag" items appears.
3. Every one of the 12 bank lines has the expected match type.
4. Running again with a forced new run still gives exactly eight findings, no duplicates.
5. Both reports (CSV and PDF) exist and every finding lists its sources and any human decision.
6. A damaged PDF does not crash the system: it asks a person.
7. A clean data set finishes by itself with no human step.

## Numbers
261 automated tests pass; the code is 96 % covered by tests. Every one of the 27 designed tests has a recorded result.

## Honest limits
The demonstration used the test database, not the everyday one. A fresh-computer install check and the web screens come in later phases.
