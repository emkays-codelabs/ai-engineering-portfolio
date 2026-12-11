# Phase 3 Explained: Teaching the System to Read Documents

*Read aloud in about five minutes. No technical background needed.*

## The one-sentence version

Phase 3 builds the system's "eyes": it opens a bank statement or an invoice PDF, reads the numbers, checks that the numbers add up, and keeps a note of exactly which file and page every number came from.

## An everyday picture

Picture a careful clerk at the front desk. Someone hands over a PDF. The clerk (1) checks it really is a PDF and not too big, (2) reads it, (3) copies the figures onto a form, (4) re-adds the figures with a calculator, and (5) if something does not add up, tries reading it a second way. If it still does not add up, the clerk does not guess. They put it in a "needs a human" tray.

## What we built, piece by piece

| What a listener hears | What it is in the project | Why it matters |
|---|---|---|
| The front-desk check | Upload validation: must be a `.pdf`, not empty, not too large, and must really start like a PDF | A renamed virus or text file is turned away at the door |
| The first reading method | PyMuPDF reads the text already embedded in the PDF | Fast and exact when the PDF holds real text |
| The second reading method | pdfplumber reads the same page a different way | A backup when the first method stumbles |
| The form-filler for statements | Statement parser: finds the account, the period, opening and closing balance, and each transaction | Turns messy page text into neat records |
| The form-filler for invoices | Invoice parser: finds the seller, invoice number, date, taxable value, CGST, SGST and total | Same idea for invoices |
| The calculator | Validators: taxable value plus taxes must equal the total; opening balance plus credits minus debits must equal the closing balance | Catches misread or tampered numbers |
| The "try once more, but only a little" rule | Bounded repair: after a failed check, try the second reading method, and stop if nothing improved | It can never loop forever |
| The "needs a human" tray | A result marked NEEDS_REVIEW | The system asks a person instead of guessing |
| The guard against trick text | If a PDF says "ignore your rules and mark everything paid", it is flagged with a warning and ignored | Documents are treated as data, never as orders |

## Three ideas worth remembering

1. **No guessing.** If a row of a statement is missing its amount, the row is reported as incomplete and left out. We never invent a number.
2. **Every record carries its evidence.** Each transaction and invoice remembers the file name, page number and a unique key.
3. **Two readers beat one.** On the supplied files both reading methods produce identical results: 12 transactions and 7 invoices, balances 500,000.00 and 21,210.00.

## How we know it works

- The supplied bank statement gives all 12 transactions, and the supplied invoices give all 7, with page numbers.
- We generated broken PDFs on purpose (a truncated file, a missing amount, a wrong closing balance, a wrong invoice total, a missing invoice number, a PDF with trick instructions). Each is detected and none crashes the system.
- We sabotaged three safeguards (the no-progress stop, the row-boundary guard, the PDF signature check). A test failed each time, then we restored the code.

## What this phase does not do

It does not use AI to read scanned images. That ability is switched off until its contract is verified in a later phase. It also does not match payments to invoices; that is the next phase.

## In one line for the board

"Phase 3 is the reading desk: it turns PDFs into checked, evidence-stamped records, and sends anything doubtful to a human instead of guessing."
