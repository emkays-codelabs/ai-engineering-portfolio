AUTONOMOUS FINANCIAL AUDIT & RECONCILIATION AGENT — STARTER PACK

FILES
01_Assignment_Brief.pdf
  Full project brief, requirements, LangGraph expectations, acceptance criteria and rubric.
02_Synthetic_Bank_Statement.pdf
  Fictional statement with 12 transactions.
03_Synthetic_Vendor_Invoices.pdf
  Seven fictional invoice documents, one invoice per page.
04_database_schema_and_seed.sql
  SQLite-compatible schema and seed data for bank transactions, invoices and accounting entries.

SUGGESTED IMPLEMENTATION
1. Create a Python environment and install: langgraph, langchain, pydantic, pymupdf (or pdfplumber), sqlalchemy, pandas, reportlab.
2. Create a SQLite database and execute 04_database_schema_and_seed.sql.
3. Implement PDF extraction tools for the statement and invoice bundle. For the first milestone, compare extracted rows with the seed data; then test OCR/noisy inputs as an extension.
4. Implement matching and exception detection with SQL/Python, not free-form LLM arithmetic.
5. Build a LangGraph StateGraph with nodes for intake, extraction, validation, database loading, reconciliation, exception analysis, human review and report generation.
6. Add checkpointing, conditional routing, bounded retries, and an interrupt/resume human approval step.
7. Produce a traceable report. Every finding should include source IDs and a rationale.

DATASET CASES PLANTED
- Duplicate-looking payment: same invoice reference and amount appears more than once.
- Partial payment: one payment is less than the invoice total.
- Unmatched bank debit: payment with no invoice reference / matching invoice.
- Unpaid invoice: invoice with no corresponding bank debit.
- Tax mismatch: invoice GST components differ from booked tax in accounting entries.
- Non-invoice bank items: customer receipt, GST payment and bank charge should be categorized separately.

IMPORTANT
All data is fabricated for learning. Names, addresses, GSTIN-like strings, account reference and transactions are fictional and invalid as real financial evidence.
