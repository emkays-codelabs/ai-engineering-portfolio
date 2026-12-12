# Phase 6 Explained: Checking the Tax Figures

*Read aloud in about three minutes. No technical background needed.*

## The one-sentence version

Phase 6 compares the tax printed on each invoice with the tax written in the company's accounting books, and flags any difference, down to the paisa.

## An everyday picture

Take a supplier's invoice and the entry the accountant made in the ledger. Do the two agree? Invoice INV-106 says the tax is 9,000 (4,500 CGST plus 4,500 SGST). The books say 8,000. Someone under-recorded the tax by 1,000. This phase finds exactly that kind of gap.

## What we built

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| The calculator | `calculate_tax_difference`: invoice tax minus booked tax, using exact decimals | No rounding error, and the sign tells you which side is higher |
| The sanity check | Taxable value plus CGST plus SGST must equal the total | Catches misread or altered invoices |
| The warning | If CGST and SGST differ, it is noted as a warning, not an error | Sometimes legitimate, so it is a reason to look, nothing more |
| The finding | A TAX_MISMATCH exception that lists the invoice and the accounting entry | Anyone can open both and verify |

## Three ideas worth remembering

1. **Exact arithmetic.** All tax figures use exact decimals, never approximate numbers.
2. **Six tie, one differs.** On the supplied data six invoices match the books and only INV-106 differs, by exactly 1,000.00.
3. **The numbers come from code, not AI.** A language model could later word the explanation, but it can never supply a figure.

## How we know it works

The tests assert the exact 1,000.00 difference, that the other six tie, that a negative difference keeps its sign, and that a rerun creates no second finding. We deliberately loosened the tolerance in the code once; three tests failed; we restored it.

## In one line for the board

"Phase 6 is the tax cross-check: it compares each invoice's tax with the books and reports, with proof, the one invoice where they disagree by 1,000."
