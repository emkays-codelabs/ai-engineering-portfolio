# Phase 4 Explained: Matching Payments to Invoices

*Read aloud in about five minutes. No technical background needed.*

## The one-sentence version

Phase 4 takes the invoices and the bank payments that Phase 3 read, stores them safely, and pairs each payment with the invoice it settles, without ever guessing.

## An everyday picture

Imagine a desk with a pile of bills and a bank statement. A careful bookkeeper goes down the statement one line at a time and asks, in order: "Is this a receipt or a bank fee? Then it is not a bill payment. Does the reference say INV-101, is the payee the vendor on INV-101, and is the amount what is still owed? Then match it. Is it less than what is owed? Then it is a part payment. Was the bill already paid in full? Then this payment is a surplus. Is the reference nearly right, like INV101 with the dash missing? Then I will not decide; a person must confirm. Nothing fits? Then it is unmatched."

## What we built, piece by piece

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| The loader | `load_records_to_db`: saves invoices, the statement and its transactions, keeping file and page | Loading twice adds nothing; a changed value is reported, never overwritten |
| The sorter | Categorization: receipts, tax payments and bank fees are set aside as "not an invoice payment" | They are normal, so they never become false alarms |
| One pass of matching | `match_transactions`: runs the matching ladder once and records it as "attempt 0" | The result is saved with its settings and a fingerprint |
| The careful second look | A limited retry with a wider date window (5 days, then 10) | If the second look finds nothing new, the system stops instead of repeating itself |
| The "latest look wins" rule | Only the newest attempt counts when adding up payments | Otherwise INV-101 would be counted twice (472,000 instead of 236,000) |
| The conductor | The RECONEX agent (`reconcile`): runs attempt 0, decides whether another is useful, and stops at a fixed limit | It never loops forever |
| The balance sheet per invoice | Positions: paid, overpaid, still owed | Shows INV-101 overpaid by 118,000 and INV-103 still owing 59,000 |

## Three ideas worth remembering

1. **Amount alone never matches.** TXN-008 pays 35,400 to a vendor with no invoices. Another invoice, INV-105, is also 35,400 but belongs to a different vendor. They are not paired.
2. **"Maybe" waits for a person.** A reference like `INV101` is saved as a candidate marked pending. The code never accepts it by itself.
3. **Retrying has rules.** A retry must change something (the date window). If the list of unsolved items is identical to last time, it stops with "no progress" and hands over to the later phases.

## How we know it works

- Starting from the real PDFs, the system loads 7 invoices and 12 transactions into a real PostgreSQL database and reproduces the expected answer table: 5 exact, 1 part payment, 2 surplus, 3 non-invoice, 1 unmatched.
- The retry stops after exactly one extra attempt, with the same fingerprint, so the run records "no progress".
- A rerun creates no duplicate rows.
- We broke three rules on purpose (the no-progress stop, the retry itself, the vendor check). Tests failed each time, then we restored the code.
- While testing we also found and fixed a hidden database-write bug from Phase 1 that earlier tests had not reached.

## What this phase does not do

It does not raise findings such as "overpayment" or "duplicate"; those are the next phases. It only decides who paid what.

## In one line for the board

"Phase 4 is the matching desk: it pairs payments with invoices by strict rules, marks anything doubtful for a human, and records every step so it can be repeated safely."
