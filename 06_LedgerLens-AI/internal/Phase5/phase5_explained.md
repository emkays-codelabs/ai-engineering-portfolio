# Phase 5 Explained: Spotting Problems, Without Crying Wolf

*Read aloud in about five minutes. No technical background needed.*

## The one-sentence version

Phase 5 looks at the matched payments and raises clear, evidence-backed findings (overpaid, paid twice, part-paid, unpaid, unknown payment), and it is careful never to call anything "fraud" on its own.

## An everyday picture

After the bookkeeper pairs payments with bills (Phase 4), a reviewer walks the desk with a checklist: "Was any bill paid more than once? Is anything half-paid? Is any bill unpaid? Is there a payment nobody can explain?" For each yes, they write a note that lists exactly which payment slips and which invoice are involved, so anyone can check the note against the originals.

## What we built, piece by piece

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| The checklist | `domain/anomalies.py`: pure rules that turn matches into findings | Same data, same findings, every time |
| The overpaid note | Overpayment finding: INV-101 paid 236,000 on a 118,000 bill, so 118,000 over | States the exact surplus |
| The "paid twice?" note | Duplicate-payment candidate with a score and the days between payments | Marked as a candidate to look at, explicitly "not a finding of fraud" |
| The half-paid note | Partial payment: INV-103 paid 59,000, 59,000 still owed | Shows both numbers |
| The unpaid note | Unpaid invoice: INV-107, 29,500 | Nothing paid against it |
| The "who is this?" note | Unmatched bank debit: TXN-008, 35,400 to a payee with no invoices | Lists the reasons it looks odd: no reference, vendor without invoices, amount equals someone else's invoice |
| The warning flags | Missing reference, repeated payment, unusual amount and similar | Reasons to look, never a verdict |
| The fingerprint | A unique ID built from the finding type, the records involved and the period | Running the check again never creates a second copy of the same finding |

## Three ideas worth remembering

1. **Evidence, not accusation.** Every finding lists its source records (which payment, which invoice, with roles like ORIGINAL and SURPLUS). Duplicates are described as candidates.
2. **No false alarms on normal items.** A customer receipt, a tax payment and a bank fee produce no findings. Seven findings come out of the supplied data and exactly those seven.
3. **A human's decision is never undone by the machine.** If a reviewer has closed a finding, a later run only adds a "this came up again" note. It never reopens or overwrites it.

## How we know it works

- On the supplied data the system raises exactly the expected seven findings for this phase (the eighth, the tax difference, is Phase 6).
- Re-running the analysis, or running it in a new run, creates no new rows.
- Source records are checked before and after: nothing is deleted or changed.
- We broke two rules on purpose (the flag rule and the fingerprint). Tests failed each time, then we restored the code.

## What this phase does not do

It does not check taxes (Phase 6), write the audit narrative (Phase 7), or ask a human to decide (Phase 8). It only opens findings.

## In one line for the board

"Phase 5 is the reviewer's checklist: it writes evidence-backed notes about overpaid, duplicated, part-paid, unpaid and unexplained payments, and never accuses anyone of fraud on its own."
