# Phase 6 Interview Q&A: TAXORA (Tax Intelligence)

**Q1. How is the tax difference computed?**
`invoice_tax = cgst + sgst`; `difference = invoice_tax − booked_tax`, in `Decimal`. A total variance (`total_amount − booked_total`) is also checked. A mismatch is flagged when either exceeds `TAX_TOLERANCE_INR` (0.01).

**Q2. Why signed?**
The sign says which side is higher. +1,000 means the books under-record the tax. A test keeps a −1,000 case.

**Q3. What happens on the supplied data?**
INV-106: invoice tax 9,000.00, booked 8,000.00, difference 1,000.00, MEDIUM. The other six tie.

**Q4. Why is a CGST/SGST split difference only a warning?**
Rates can legitimately differ, so it is a reason to look, not an error. The hard check is taxable plus CGST plus SGST equals the total.

**Q5. Does an LLM compute any figure?**
No. An LLM may phrase an explanation later, but the numbers come from code and pass validation.

**Q6. What if an accounting entry has no matching invoice?**
It is ignored by the tax comparison (a test covers it). A missing-invoice entry is a different kind of finding for a later phase.

**Q7. How do you avoid duplicate findings?**
TAXORA uses the shared fingerprint upsert: `sha256(TAX_MISMATCH | INV-106, ACC:INV-106:… | period)`. Rerunning leaves one row.

**Q8. Why does the exception reference the accounting entry by key?**
The seed's entries are identified by `source_record_key`, which is stable. A database id could change on reload.
