# Phase 14 interview Q&A

**Why not sum finding amounts?** Findings overlap; a duplicate candidate and an overpayment can describe the same surplus. **How is double counting prevented?** A covered finding is listed as an overlap and not added; categories are never merged into one total. **Can the AI change a figure?** No: numbers come from `Decimal` code; the model may only reword one paragraph and only if every id and number already exists in the facts. **Does completing an action resolve a finding?** No; they are separate states.
