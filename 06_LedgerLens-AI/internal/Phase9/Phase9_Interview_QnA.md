# Phase 9 Interview Q&A: the LLM layer

**Q1. Where is the model allowed to act?**
Only to reword a finding (narrative), and in the interface to propose field candidates, a label or a candidate order. All outputs are advisory and validated; none can confirm a match, resolve a finding or set an amount.

**Q2. How do you stop a model inventing a figure?**
`validate_explanation` extracts every number from the text (after removing known ids) and rejects any that is not in the stored facts. A fake mode "invented_number" proves it.

**Q3. What about extraction?**
Candidates must be on the same page, text-present, parse as `Decimal`, and add up (taxable + CGST + SGST = total). Wrong sums, absent values and malformed JSON are rejected (T-21).

**Q4. Does the system need the AI?**
No. With `LLM_ENABLED=false` (the default) templates are used; the full pipeline completes (T-20). A refused or invalid model result also falls back.

**Q5. Why is the EURI adapter a refusal?**
Chat, vision and PDF input were never verified, and CLAUDE.md forbids integrating unverified capabilities. ADR-14 records how to integrate once verified.

**Q6. What do you log?**
Method, outcome code and milliseconds. Never prompts, page text, output or keys; a test asserts a secret string is absent from logs.

**Q7. Mutation checks?**
Removing the explanation validation, and removing the page check, each turned tests red; originals were restored byte for byte.
