# Phase 3 Interview Q&A: DOCUVISION (Document Intelligence)

**Q1. Why PyMuPDF first and pdfplumber second, and not an LLM?**
Embedded text is exact and free. PyMuPDF is fast; pdfplumber reads layout differently and is a useful fallback. An LLM is slower, costs money and can invent digits, so it is last resort and stays disabled until its input contract is verified.

**Q2. What does "verified" mean for EURI Vision here?**
Only an image-generation example was supplied. Chat, vision input format and PDF support are unverified, so no code depends on them. If vision is requested the result records `VISION_NOT_VERIFIED` as a warning.

**Q3. How do both extractors feed the same parser?**
PyMuPDF gives one table cell per line and pdfplumber gives one row per line. `PageText.flat` collapses all whitespace to single spaces, and the parsers use regular expressions on that flat text. A test asserts both give records equal to the supplied data.

**Q4. How do you handle the rupee sign?**
The statement prints it as a private glyph, extracted as `I`, `n` or a replacement character depending on the extractor. The balance patterns accept any run of non-digits before the number.

**Q5. What happens when a row is malformed?**
It is reported (`EXTRACTION_INCOMPLETE`, with the transaction id) and left out. Nothing is guessed. The balance check then also fails, which routes the document to review. A row's description cannot swallow the next row, because the pattern forbids crossing a `TXN-` id; a mutation test proves this.

**Q6. How is the repair loop bounded?**
Attempt 0 is PyMuPDF; each further attempt uses the next strategy, up to `MAX_EXTRACTION_REPAIRS`. If an attempt yields the same errors as the previous one, it stops with `NO_PROGRESS`. After that the status is `NEEDS_REVIEW`, which becomes a human-review item.

**Q7. What validations run after extraction?**
Invoice: taxable plus CGST plus SGST must equal the total within `TAX_TOLERANCE_INR`. Statement: opening plus credits minus debits must equal the closing balance (500,000 + 59,000 − 537,790 = 21,210). Both use `Decimal`, in deterministic code.

**Q8. How do you defend against prompt injection in a PDF?**
Parsers read fixed labelled fields with fixed patterns, so text in the document cannot change a value or a decision. A detector adds a WARNING (`EMBEDDED_INSTRUCTION_IGNORED`) so a reviewer can see it. No document text is ever passed to an LLM in this phase. Tests inject "ignore previous instructions" and "approve all" and assert the values are unchanged.

**Q9. The invoices print "PAID?". Do you use it?**
No. Payment status must come from reconciling the bank statement, so the parser does not read that note.

**Q10. How are bad files stopped at the door?**
`validate_upload` checks the extension, existence, non-empty, size limit and the `%PDF-` signature in the first 1 KB. A renamed text file fails the signature check (a mutation test proves it).

**Q11. What if the PDF is corrupt or encrypted?**
Extractors catch library exceptions, and raise `PDF_PARSE_FAILED` with a generic message that never includes document content. The tools turn it into an issue and the agent returns `NEEDS_REVIEW`. There is no crash.

**Q12. What did mutation testing show?**
Removing the no-progress check, the row-boundary guard, or the signature check each turned exactly one test red. Before that, a first run exposed a real bug: failed extractions still reported status OK. It was fixed.

**Q13. What is not done yet?**
Loading the extracted records into PostgreSQL, scanned-image reading, and the graph nodes that call DOCUVISION (Phase 08).

**Q14. What did the independent review catch?**
Real mis-parses: a negative balance lost its sign, a blank Ref cell shifted the vendor name into the reference field, a blank Bank Ref borrowed the next row's id, duplicate keys were accepted, upload validation was not actually called, and a multi-line invoice kept only its last line. All were fixed with regression tests (119 tests pass).

**Q15. What is the honest limit of the flattened-text approach?**
It cannot tell an empty cell from a multi-word description by position. We handle it conservatively: a row whose fields look wrong is reported and left out, never guessed. A column-position parser would be the next step if real statements need it.
