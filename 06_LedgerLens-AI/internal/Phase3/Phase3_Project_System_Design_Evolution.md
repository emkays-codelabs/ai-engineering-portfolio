# Phase 3: System Design Evolution (DOCUVISION, Document Intelligence)

## Starting point: PDFs in a folder, nothing reads them

```mermaid
flowchart LR
  PDF[PDF file] --> Q["?"]
```

## Step 1: accept or reject the file

```mermaid
flowchart LR
  F[File] --> V{"services/ingestion.validate_upload"}
  V -->|".pdf, non-empty, within MAX_UPLOAD_MB, %PDF- signature"| OK["UploadInfo: name, size, sha256"]
  V -->|otherwise| E["FILE_INVALID"]
```

## Step 2: two extractors behind one shape

```mermaid
flowchart LR
  OK --> P1["pymupdf_extractor (attempt 0)"]
  OK --> P2["pdfplumber_extractor (attempt 1)"]
  P1 --> Pages["PageText(page, text, extractor)"]
  P2 --> Pages
  P1 -. unreadable .-> Err["PDF_PARSE_FAILED"]
  P2 -. unreadable .-> Err
```

PyMuPDF puts each table cell on its own line; pdfplumber puts each row on one line. `PageText.flat` collapses whitespace so both feed the same parsers.

## Step 3: parsers produce typed, evidence-carrying records

```mermaid
flowchart TB
  Pages --> SP[statement_parser]
  Pages --> IP[invoice_parser]
  Pages --> Safe["safety: embedded-instruction WARNING"]
  SP --> H[StatementHeader] 
  SP --> T["BankTransaction (file, page, record key)"]
  IP --> I["Invoice (file, page, record key)"]
```

## Step 4: tools

```mermaid
flowchart LR
  A[DOCUVISION agent] --> T1["read_bank_statement(path)"]
  A --> T2["extract_invoice_data(path)"]
  T1 --> Ext[extractors + parsers]
  T2 --> Ext
```

Both tools are read-only: they never write to the database.

## Step 5: validate and boundedly repair

```mermaid
flowchart TD
  S["attempt 0: PyMuPDF"] --> V{"deterministic validators pass?"}
  V -->|yes| OK[OK]
  V -->|no| N{"same errors as last attempt, or bound reached?"}
  N -->|no| R["attempt 1: pdfplumber"] --> V
  N -->|yes| H["NEEDS_REVIEW → human_review_node (EXTRACTION_FAILURE)"]
```

The bound is `MAX_EXTRACTION_REPAIRS` (default 2), but only two strategies exist today, so at most two attempts run. Attempt 2 (EURI Vision) is not attempted; `VISION_NOT_VERIFIED` is recorded as a warning when it was requested.

## End of phase

```mermaid
flowchart LR
  Upload[validate_upload] --> DV[DOCUVISION extract_document]
  DV --> Res["ExtractionResult: records, issues, attempts, status"]
  Res -. Phase 04 loads into DB .-> DB[(PostgreSQL)]
```
