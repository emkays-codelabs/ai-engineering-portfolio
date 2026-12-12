# LedgerLens AI — User Guide

By Saffronyx.in · Designing Intelligent Systems That Last.

This guide is for the person who uses the web app: an accountant, auditor or reviewer. It explains what to click, what each page shows, and what the colours and words mean. It does not cover installation (see the root `README.md`) or the internals (see `docs/HLD.md` and `docs/LLD.md`).

## 1. What LedgerLens does

You give it two PDFs: a **bank statement** and a file of **vendor invoices**. It reads them, checks the arithmetic, matches each bank payment to an invoice, and lists the **findings**: overpayments, duplicate-payment candidates, partial payments, unpaid invoices, unmatched payments and tax differences. You then record a decision on each finding, and it produces an evidence-backed report.

What it never does:

- It never moves money, starts a refund or edits your ledger. A decision only changes the status of a finding.
- It never lets an AI model decide a match or close a finding. Amounts, matching and tax differences are computed by fixed rules and the database. Only a person closes a finding.
- It never changes a source document.

## 2. Start the app

1. Start the stack (`docker compose up -d --build`, see the root `README.md`) or the API and the web app separately.
2. Open the web app: http://127.0.0.1:8080/ (Docker) or http://127.0.0.1:5173/ (development server).
3. On the sign-in page, type your **reviewer name** and continue. There is no password: the name is stored with every decision you make. Use your real name, because it cannot be edited later.

## 3. The normal journey

| Step | Where | What you do |
|---|---|---|
| 1 | **Upload & Documents** | Press **Upload documents** (**Start audit** on Audit Runs opens the same dialog). Choose the bank statement PDF and the vendor invoices PDF. Check the period. Press **Start run**. |
| 2 | **Audit Runs** | Watch the status. It changes from *Created* to *Running* to *Waiting for review*. This takes a few seconds to a minute. |
| 3 | **Reconciliation**, **Anomalies**, **Tax Intelligence**, **Audit Findings** | Read what was found. These pages only show data. |
| 4 | **Human Review** | For every item in the queue, press **Approve**, **Reject** or **Request more evidence**. Add a comment. |
| 5 | **Audit Runs** | When every item has a decision, press **Continue run**. The status becomes *Completed*. |
| 6 | **Reports** | Press the generate button and download the PDF, Excel workbook and CSV. |

The supplied sample files are in the `material/` folder: `02_Synthetic_Bank_Statement.pdf` (statement) and `03_Synthetic_Vendor_Invoices.pdf` (invoices). With them you should see **12 transactions, 7 invoices and 8 findings**.

## 4. Page by page

The side menu follows the workflow: *Overview*, then **1 Ingest** (Upload & Documents, Audit Runs), **2 Analyse** (Reconciliation, Anomalies, Tax Intelligence), **3 Review** (Audit Findings, Human Review), **4 Report** (Reports), and *System* (Settings). Upload & Documents is where files go in; Audit Runs is the history and control panel for the runs those uploads create.

Every page has a **How to use this page** box under its title. It says what the page does, what to do there and what to do next. You can fold it away.

### Dashboard
Summary of the selected run: status, how many transactions matched, how many findings exist and how many are still open, and a chart of findings by type. All figures come from the server.

### Audit Runs
The list of all runs, newest first. Click a row to **select** it: every other page then shows that run. **Start audit** opens the upload dialog. **Continue run** appears when a run is *Waiting for review*; press it after you have recorded your decisions.

If you upload exactly the same files with the same period again, you get the earlier finished run back instead of a new one. Tick **Run again even if an identical run is finished** to force a new run.

### Upload & Documents
**Upload documents** opens the same dialog as Audit Runs. The table lists the files the selected run read (type, pages, content fingerprint). Below it, **Validation issues** lists problems found while reading, such as a statement whose closing balance does not equal opening plus credits minus debits. Rules for uploads: PDF only, under the size limit (10 MB by default), and the file must open. A file name that Windows reserves (`CON`, `NUL`, `COM1` and so on) is refused.

### Reconciliation
Every bank transaction with the invoice it was matched to, the match type and the amount. Matching uses the vendor, the invoice reference, the direction (debit or credit), the date tolerance and the amount together. An amount alone never makes a match. A suggested match that is only a guess is shown as a candidate and is never confirmed automatically.

### Anomalies
Three kinds of finding: unmatched bank debits, duplicate-payment candidates and overpayments. Use the tabs to filter and click a row for the details and the recommended investigation. A *candidate* is a reason to look, not a conclusion of fraud.

### Metrics & Observability
Under **System**. It shows how the audit workflow is performing, calculated from the database each time you open or refresh it. Choose **Selected run** or **All runs**. Read the **Alerts** first: *Needs attention* means a limit was crossed, *OK* means it was not, *No data* means there is nothing to judge yet (never read it as healthy). Each card shows a value and a badge: *Measured* (calculated now), *Not available* (no data, or the system does not capture it) or *Planned*. A dash means no data, never zero. Open **What this means** on a card to see how it is worked out and where the numbers come from. Percentages are shares of records, not accuracy; a card marked *Scored on an invented test set* measures a method on made-up examples and says nothing about your vendors; step times are approximate; model counts cover this server session; cost is never estimated; alert limits are starting values.

### Tax Intelligence
The GST on each invoice compared with the tax booked in the accounting entry. A row marked **Tax mismatch** shows the difference. The sample data has one: INV-106, 9,000.00 on the invoice against 8,000.00 booked, a difference of 1,000.00. If this page is empty, the accounting entries were not loaded (see *Settings*).

### Audit Findings
The full list of findings with severity, financial impact, status and evidence. Search or filter, then press the **Evidence** button on a row to see the source files and pages behind it.

### Human Review
The queue of things only a person can decide. For a finding: read the system finding, the financial impact and the evidence, then choose

- **Approve** — you accept the finding as stated.
- **Reject** — you dismiss it.
- **Request more evidence** — it returns to open and the system looks again with wider parameters, within a fixed limit.

A confirmation box asks for your name and an optional comment. The decision is stored with your name and the time and **cannot be edited or deleted**.

If reading a document failed validation and the automatic repair did not fix it, an **EXTRACTION_FAILURE** item appears with the reasons. Then you can **Submit correction** (paste the corrected records as JSON; every record is checked against the same rules as an extracted one and nothing invalid is stored) or **Abort run**.

Decisions are accepted only while the run is *Waiting for review*.

### Reports
**Generate** creates a CSV and a PDF for the selected run, including the decisions people made and the source of every finding. File names contain a content fingerprint, and an existing report is never overwritten. Text written by an AI model, if that is switched on, is labelled as such and never replaces the deterministic finding.

### Settings
Read-only. Shows the tolerances, retry limits and switches the backend runs with, including `reference_loaded` (whether the vendor list and accounting entries were loaded; tax checks need them). To change a value, edit the environment file and restart the API.

## 5. Words you will see

| Word | Meaning |
|---|---|
| Run | One execution of the workflow on one statement and one set of invoices. |
| Finding | A problem or doubt the rules found, with its evidence. Stored as an *exception*. |
| Overpayment | More was paid than the invoice total. |
| Duplicate payment candidate | Two payments that look like the same invoice paid twice. A reason to check, not proof. |
| Partial payment | Less was paid than the invoice total; the outstanding balance is shown. |
| Unmatched bank debit | A payment out of the account with no invoice behind it. |
| Unpaid invoice | An invoice with no payment. |
| Tax mismatch | Invoice GST differs from the tax booked. |
| Candidate match | A possible invoice for a payment, never confirmed automatically. |
| Waiting for review | The run is paused until you decide. Your decisions are kept safely, even if the app restarts. |

Run statuses: *Created*, *Running*, *Waiting for review*, *Completed*, *Completed with open items* and *Failed*. Severities are *High*, *Medium* and *Low*. All amounts are in INR with Indian digit grouping (for example ₹1,18,000.00).

## 6. When something goes wrong

| What you see | What it means and what to do |
|---|---|
| "The API is not reachable" | The backend is not running. Start it (`ledgerlens serve` or `docker compose up`). |
| "only PDF files are accepted" | The file is not a PDF or has the wrong type. Choose a real PDF. |
| "file is larger than …" | Over the size limit. Use a smaller file. |
| A validation issue and an extraction-failure item | The numbers in the document do not add up or a field is missing. Correct the records or abort. |
| A run shows *Failed* | Something stopped it: an aborted extraction, an error, or the API was restarted while it ran. Start a new run. Nothing was changed in your source files. |
| "a resume of this run is already in progress" | Someone already pressed Continue run. Wait a moment and refresh. |
| "run is …, not waiting for review" | The run is not paused, so it cannot take decisions or be continued. |
| Tax Intelligence is empty | No accounting entries were loaded. Check `reference_loaded` in Settings. |

## 7. Good to know

- **Privacy.** The app runs on your own machine (`127.0.0.1`). Documents are stored in the local database and the local data folder. Nothing is sent to an outside AI service unless an administrator switches that on.
- **No login.** The reviewer name is a label, not security. Do not expose the app to a network. Roles and two-person approval are future scope.
- **Scanned PDFs** (pictures of pages, no text) are not read yet. The run reports incomplete extraction.
- **Evidence everywhere.** Every finding points to the source file and page it came from.
- **Keyboard.** All pages work with the keyboard. Dialogs keep focus inside until you close them with *Escape* or the buttons.

## 8. Quick reference: the sample data

| Finding | Expected |
|---|---|
| INV-101 | Paid twice (₹1,18,000.00 each): overpayment ₹1,18,000.00 |
| INV-102 | Paid twice (₹23,600.00 each): overpayment ₹23,600.00 and a duplicate-payment candidate |
| INV-103 | Partial payment ₹59,000.00 of ₹1,18,000.00: outstanding ₹59,000.00 |
| INV-107 | Unpaid: ₹29,500.00 |
| INV-106 | Tax difference ₹1,000.00 (9,000.00 on the invoice, 8,000.00 booked) |
| TXN-008 | Unmatched consulting payment; not matched to INV-105 just because the amounts are equal |
| TXN-004 | A customer receipt (credit), not an invoice payment |

## Reports (PDF, Excel, CSV) and follow-up actions

On **Reports**, press the generate button for a PDF (read it top to bottom: summary, charts, AI interpretation, findings, decisions needed), an Excel workbook (six sheets: filter findings, trace evidence, see invoices, manage actions) and a CSV. Amounts are shown per category; they are not added into one loss figure, because findings can describe the same money. The AI interpretation is labelled and never replaces a reviewer's decision. In **Audit Findings**, open a finding's evidence to record a follow-up action (what, who, evidence needed). Anything nobody recorded reads *Not assigned* or *Not recorded*. Finishing an action does not resolve the finding.
