# Phase 2 Explained: The Rulebook of the Auditor

*Read aloud in about five minutes. No technical background needed.*

## The one-sentence version

Phase 2 teaches the system the auditor's rules (what counts as a match, an overpayment, a duplicate or a tax error) as plain, testable code, with no artificial intelligence guessing at money.

## An everyday picture

Imagine a new auditor on day one. Before they touch a single bank statement, you hand them a **rulebook**: "A payment only matches an invoice if the vendor, the reference and the amount all agree. Never match on amount alone. A receipt is not a bill." Phase 2 writes that rulebook, and then checks it against the 12 sample transactions where we already know the right answers.

## What we built, piece by piece

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| Forms with strict fields | "Schemas": typed definitions of a transaction, an invoice and a statement | Bad data is rejected at the door, with a clear reason |
| Exact money | A money helper that refuses decimals with more than two places and refuses approximate numbers | No rounding error ever touches a rupee |
| Sorting the mail | The categorizer: a receipt, a tax payment or a bank fee is put in its own category | These are normal items, so they are not raised as problems |
| The matching ladder | The cascade: try the strongest evidence first (reference plus vendor plus amount), then weaker evidence, and stop at "unmatched" | Amount alone never matches. The odd 35,400 consulting payment is not tied to the unrelated 35,400 invoice |
| "Maybe" is not "yes" | Weak matches are marked as candidates waiting for a human | The system never confirms an uncertain match by itself |
| A limited second try | The retry rules: widen the date window a little, up to a fixed limit, and stop if nothing changed | It cannot loop forever and it never repeats identical work |
| The paid-versus-owed calculator | The invoice position: how much was paid, how much is left, how much was overpaid | Produces 118,000 overpaid on INV-101 and 59,000 still owed on INV-103 |
| The twin-payment detector | Duplicate candidate scoring | Flags two same-day payments of 23,600 as a candidate, not as proven fraud |
| The tax checker | Compares the tax on the invoice with the tax booked in accounts | Finds the 1,000 difference on INV-106 |
| The arithmetic checks | Does taxable value plus taxes equal the total? Does opening balance plus credits minus debits equal the closing balance? | Catches broken documents before they cause confusion |

## Three ideas worth remembering

1. **The rulebook is code, not a chatbot.** All money arithmetic and matching is deterministic: the same input always gives the same answer. AI is kept for later phases, for explaining, never for deciding.
2. **We test against known answers.** The assignment tells us the eight expected findings. The rules reproduce them: 118,000 overpaid, 23,600 overpaid, 59,000 outstanding, 29,500 unpaid, a 1,000 tax difference, and one unmatched debit.
3. **Tests that cannot fail are useless.** We broke three rules on purpose (the vendor check, the pending-match rule and the duplicate lookback). Each time a test turned red, then we restored the code.

## What the independent review found

A review agent read the code and caught real issues, for example a payment reference typed as `INV101` (missing the dash) was wrongly treated as a likely match when it should be sent to a human, and a tax check ignored a wrong total. All were fixed and covered by new tests.

## How we know it works

83 automated tests pass, and code-style checks are clean.

## What this phase does not do

It does not read PDFs or save results to the database yet. It is the rulebook; the next phases hire the staff who apply it.

## In one line for the board

"Phase 2 is the auditor's rulebook, written as exact, repeatable code and proven against the answers we already know."
