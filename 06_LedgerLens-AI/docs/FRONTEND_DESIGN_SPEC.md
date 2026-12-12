# LedgerLens AI — Frontend Design System Specification

**Status:** Approved by the owner under ADR-10 (06 December 2026) for the Phase 12 frontend. Open design choices (F-03 to F-07) remain.
**Not part of the frozen baseline.** The six frozen documents in this folder (BRD, PRD, HLD, LLD, System Design, Final Tech Stack) are unchanged.

## 0. Scope and boundary

ADR-10 (06 December 2026) supersedes the CLI-first scope of ADR-08: the API is scheduled in Phase 11 and the frontend in Phase 12 of `PLAN.md`. This document is a **design specification**: it initialises no framework, installs no dependency and changes no backend architecture.

Before any screen can be built, the owner must decide (see section 14):
1. To schedule a frontend, with an ADR that supersedes or amends ADR-08 (**done**: ADR-10).
2. To add an application API, which the MVP does not have. The screens below cannot work without one. They must not read PostgreSQL directly.

Every screen shows data the system has computed. A screen never calculates a financial value, confirms a match, resolves an exception or approves a ledger change. Those remain deterministic code, PostgreSQL and recorded human decisions (ADR-01).

## 1. Design direction

A premium, modern enterprise financial-intelligence interface on a **light theme**. It should communicate financial accuracy, trust, transparency, auditability, intelligent automation and enterprise reliability. Visual reference: financial SaaS dashboards and professional accounting software.

Avoid: dark-mode-first design, excessive gradients, neon colours, heavy glassmorphism, oversized rounded cards, and decorative animation that competes with financial data.

## 2. Brand identity and logo

| Item | Value |
|---|---|
| Product | LedgerLens AI |
| Company attribution | By Saffronyx.in |
| Company tagline | Designing Intelligent Systems That Last. |
| Product descriptor | Autonomous Financial Intelligence & Audit Platform |

The tagline and the descriptor are separate strings and are never merged.

**Logo.** Use the real asset; never rebuild it from text or CSS. The source of truth is `assets/branding/` (details in `assets/branding/README.md`). A frontend copies the files into its own static folder at build time, so `/logo/...` below is the *served* path, not a second master.

| Use | Asset | Public path |
|---|---|---|
| Sidebar header, login, report cover (light surface) | Primary logo | `/logo/ledgerlens-logo.png` |
| Surface that cannot show transparency | Light variant | `/logo/ledgerlens-logo-light.png` |
| Dark surface (for example a navy footer) | Dark variant | `/logo/ledgerlens-logo-dark.png` |
| Collapsed sidebar, avatar, small spaces | Icon | `/logo/ledgerlens-icon.png` |
| Browser tab | Favicon | `/logo/favicon.png` |

Rules: do not stretch, recolour, crop or add effects. Keep clear space around the logo of at least the height of the symbol's top bar. Minimum width: 140 px for the horizontal logo, 24 px for the icon. Place "By Saffronyx.in" in text beside or below the logo in the footer, not inside the logo image. Known limits: the source is a raster PNG, there is no SVG master, no `.ico` and no multi-size icon set. A vector master is an owner request (section 14).

## 3. Colour tokens

### 3.1 Brand

| Token | Hex | Usage |
|---|---|---|
| `--ll-navy` | `#0B1F3A` | Primary text, headings |
| `--ll-deep-blue` | `#123B63` | Navigation and primary actions |
| `--ll-teal` | `#00A88F` | Highlights, positive indicators, chart series |
| `--ll-white` | `#FFFFFF` | Main surfaces |

### 3.2 Light UI

| Token | Hex | Usage |
|---|---|---|
| `--ll-bg` | `#F5F8FC` | Application background |
| `--ll-surface` | `#FFFFFF` | Cards and panels |
| `--ll-surface-2` | `#EDF3F9` | Secondary sections |
| `--ll-border` | `#DFE7F0` | Dividers and card borders |
| `--ll-text` | `#172B4D` | Main text |
| `--ll-text-2` | `#64748B` | Supporting text |
| `--ll-text-muted` | `#94A3B8` | Hints, disabled, decorative metadata only |

### 3.3 Status

| Status | Hex | Label and icon (required) | Usage |
|---|---|---|---|
| Success | `#15803D` | check-circle, "Reconciled" / "Verified" | Reconciled, verified |
| Warning | `#D97706` | alert-triangle, "Needs attention" | Requires attention |
| Danger | `#DC2626` | x-octagon, "Critical" | Critical exceptions |
| Information | `#2563EB` | info, "Info" | Informational |
| Neutral | `#64748B` | circle-dash, "Pending" / "Unclassified" | Pending, unclassified |

Colour is never the only signal: every status has a text label and an icon.

### 3.4 Contrast check and required adjustments

Ratios computed on 06 December 2026 with the WCAG relative-luminance formula. AA needs 4.5:1 for normal text, 3:1 for large text (18.66 px bold or 24 px) and for UI components and graphics.

| Pair | Ratio | Result |
|---|---|---|
| Navy on white | 16.52 | Pass |
| Text on white | 14.10 | Pass |
| White on Deep Blue | 11.47 | Pass |
| Text secondary `#64748B` on white | 4.76 | Pass |
| Text secondary on App background `#F5F8FC` | 4.47 | **Fails** (just) |
| Text muted `#94A3B8` on white | 2.56 | **Fails** for text |
| Teal `#00A88F` on white | 3.00 | **Fails** for text; passes for graphics and large text |
| White on Teal | 3.00 | **Fails** for button text |
| Navy on Teal | 5.50 | Pass |
| Success on white | 5.02 | Pass |
| Warning `#D97706` on white | 3.19 | **Fails** for text |
| Danger on white | 4.83 | Pass |
| Information on white | 5.17 | Pass |
| Border `#DFE7F0` on white | 1.25 | Decorative divider only; a control border must use a stronger token |

Proposed text-safe tokens (derived, pending approval; the brand hex values above stay unchanged):

| Token | Hex | Ratio | Use |
|---|---|---|---|
| `--ll-teal-text` | `#007A68` | 5.27 on white, 4.95 on bg | Teal text and links |
| `--ll-warning-text` | `#B45309` | 5.02 on white | Warning text |
| `--ll-text-2-on-bg` | `#566579` | 5.58 on bg | Supporting text on the app background |
| Text on a teal fill | `#0B1F3A` (navy) | 5.50 | Teal buttons and badges |
| `--ll-control-border` | `#8A9AB0` | 2.87 (needs ≥ 3:1; darken before use) | Inputs and checkboxes |

Text Muted `#94A3B8` is never used for information a user needs. Metadata uses Text Secondary.

## 4. Typography

| Role | Font | Fallback |
|---|---|---|
| UI | Inter | system-ui, Segoe UI, Roboto, sans-serif |
| Identifiers and technical metadata | JetBrains Mono | ui-monospace, Consolas, monospace |

Self-host both fonts (an offline enterprise tool must not depend on a font CDN). Both are open-licence fonts; confirm licences at implementation.

| Element | Size and weight |
|---|---|
| Page title | 28–32 px, semibold |
| Section heading | 20–24 px, semibold |
| Card heading | 16–18 px, semibold |
| Body | 14–16 px, regular |
| Metadata | 12–13 px |
| Financial values | 20–28 px, semibold |

Financial amounts use tabular numerals (`font-variant-numeric: tabular-nums`), are right-aligned in tables, carry the currency (INR, `₹`) and two decimals, and use Indian digit grouping (`1,18,000.00`) or a single consistent grouping chosen by the owner (section 14). Transaction and invoice identifiers (`TXN-001`, `INV-101`) use JetBrains Mono. Debits and credits are labelled in words as well as sign; they are never interchangeable.

## 5. Application layout

**Sidebar** (white, subtle right border `--ll-border`, navy labels, Deep Blue for the selected item with a left marker and label, not colour alone):
logo, Overview, Audit Runs, Documents, Reconciliation, Anomalies, Tax Intelligence, Audit Findings, Reports, Human Review, Settings.

**Top bar:** breadcrumbs, current workspace, notifications, user profile, and the primary action where relevant (for example "Start audit").

**Workspace:** `--ll-bg` background, white cards, an 8-px spacing scale (4, 8, 12, 16, 24, 32, 48), a 12-column grid, one `h1` per page.

| Breakpoint | Layout |
|---|---|
| ≥ 1200 px (desktop) | Sidebar 240 px fixed; content up to 1440 px |
| 768–1199 px (tablet) | Sidebar collapses to the icon rail (the logo icon replaces the full logo) |
| < 768 px (mobile) | Sidebar becomes a drawer behind a menu button; tables become stacked rows or scroll horizontally inside their card |

### 5.1 Page hierarchy

```
Overview
Audit Runs
├── Start audit (upload statement and invoices)
└── Run detail (workflow status, history, timeline)
Documents
└── Document detail (source preview, extracted fields)
Reconciliation
Anomalies
Tax Intelligence
Audit Findings
└── Finding detail (evidence panel)
Reports
Human Review
└── Review item (evidence, explanation, decision)
Settings
```

The CLI commands in `docs/LLD.md` §13 map to these screens: `run` → Audit Runs, `status` → Run detail, `review list` / `review submit` → Human Review, `resume` → Run detail, `report` → Reports.

## 6. Overview dashboard

Executive view of one selected audit run or period.

**KPI cards:** Total Transactions, Matched Transactions, Unmatched Transactions, Duplicate Payments (candidates), Overpayments, Tax Discrepancies, Open Audit Exceptions.

**Charts:** reconciliation overview (stacked bar by status), matched versus unmatched (bar), exception distribution (donut), financial discrepancy trend (line), audit run history (bar or table).

**Recent audit activity table:** run ID, period, status badge, exceptions, started, reviewer.

**Data rule:** do not invent figures. Any demonstration data is labelled "Sample data" in a visible banner. For the supplied dataset the reference values are the oracle in `docs/LLD.md` §14 (12 transactions, exactly eight exceptions). A "duplicate payment" is a *candidate* until reviewed; the UI never calls it fraud.

## 7. Module screens

Every screen defines its loading, empty and error states (section 9).

### 7.1 Audit Runs
Start an audit workflow; upload the bank statement and invoices (PDF only; extension, MIME type and size are validated server-side, `docs/LLD.md` §16); show ingestion progress and workflow status (the 14-node graph state, `WAITING_FOR_REVIEW`, `COMPLETED`, `FAILED`); execution history with timeline.

### 7.2 Documents
Listing with document type, extraction status, validation status; source preview with page number; extracted financial fields beside the evidence (file, page, location). Validation failures show the specific rule (for example "taxable + CGST + SGST ≠ total").

### 7.3 Reconciliation
Bank transactions, invoice references, match strategy (`EXACT_REF_AMOUNT`, `PARTIAL_REF`, `REF_SURPLUS`, `VENDOR_AMOUNT_WINDOW`, `FUZZY_CANDIDATE`, `NON_INVOICE`, `UNMATCHED`), matched amount, outstanding balance, duplicate-payment indicators, and an unmatched-transaction queue. A `FUZZY_CANDIDATE` is shown as "Candidate — needs human acceptance", never as a confirmed match. An LLM suggestion is labelled "AI suggestion (unverified)" and is visually distinct from deterministic results.

### 7.4 Anomaly Intelligence
Suspicious transactions, duplicate candidates (with the day gap and confidence band), overpayments, unusual patterns, and an evidence and investigation panel.

### 7.5 Tax Intelligence
Invoice GST, accounting GST, CGST and SGST breakdown, discrepancy amount, tax reconciliation status. The difference is the stored deterministic value (for example INV-106: 1,000.00).

### 7.6 Audit Findings
Finding ID, severity, exception category, financial impact, evidence references (transaction, invoice, file, page), review status, recommended investigation. Filter by severity, category and status.

### 7.7 Human Review
Pending exceptions; source evidence; agent explanation (labelled as generated text) beside the deterministic findings; actions Approve, Reject, Request more evidence, Correct and Abort, matching `LLD.md` §13. Each action opens a confirmation dialog that states what will be recorded. The reviewer identity, decision, timestamp and comment are captured and shown afterwards in an append-only history. Approving never moves money and never edits source records.

### 7.8 Reports
Audit summary, reconciliation report, duplicate and overpayment report, tax discrepancy report; CSV, PDF and XLSX export (ADR-15), and follow-up actions on a finding. Each finding in a report lists its source IDs (T-27).

### 7.8a Metrics & Observability (ADR-17, System group)
Route `/metrics`. A "How to read this page" box, a scope switch (selected run or all runs), an alerts list (Needs attention, OK or No data) and cards grouped as Workflow, Reconciliation, Documents and validation, Findings and review, Follow-up actions, Exposure, AI model use, Quality and accuracy. Each card shows the value formatted by unit from the server string (ratios as a percentage by string arithmetic, a dash when there is no value), a status badge (Measured, Not available, Planned), numerator and denominator, breakdown chips, the note, and a "What this means" disclosure with the formula, source and id. The text comes from `GET /api/v1/metrics`, so it cannot drift from the code.

### 7.9 Settings
Read-only display of the active thresholds (`docs/LLD.md` §2) and the LLM switches. Editing thresholds is not in scope without an ADR, because the configuration hash feeds `audit_runs.config_hash`.

## 8. Reusable components

| Component | Guidance |
|---|---|
| Card | White, 10–14 px radius (default 12), 1 px `--ll-border`, shadow `0 1px 2px rgba(11,31,58,0.06)`, 16–24 px padding |
| KPI card | Label, large tabular value, optional delta with text ("up 2"), source link; no figure without a source run |
| Data table | Sticky header, sortable columns (`aria-sort`), filters, right-aligned financial columns, row-level status badge, keyboard-navigable rows, pagination |
| Filter panel | Collapsible; visible active-filter chips; reset |
| Search input | Labelled; clear button; searches IDs and vendor names |
| Status badge | Icon + text + colour; fixed vocabulary from section 3.3 |
| Severity indicator | LOW / MEDIUM / HIGH with icon and text |
| Amount display | Tabular, right-aligned, `₹`, two decimals, debit/credit word |
| Timeline | Vertical; node name, time, status; failures expandable |
| Evidence panel | File, page, extracted value, source excerpt; link to the source preview |
| Confirmation dialog | Focus trapped; states the action and its effect; default focus on Cancel; explicit confirm label (for example "Approve exception EXC-…") |
| Empty state | Plain explanation and the next action |
| Loading state | Skeleton or spinner with `aria-busy`; no fake values |
| Error state | What failed, whether data is safe, retry; never a success look-alike |

## 9. Data visualisation

Bar charts for comparisons, donut for exception distribution, line for trends, stacked bars for reconciliation status. Navy `#0B1F3A` and teal `#00A88F` are the primary series; amber and red appear only for meaningful warnings and exceptions. No 3D, no decorative effects. Every chart has a title, axis labels, units (₹), a legend, a text summary and a data table alternative; series are distinguishable without colour (pattern or direct label). Teal and Deep Blue (`#123B63`) are near in lightness, so adjacent series also need a marker or label.

## 10. Interaction and accessibility (target WCAG 2.2 AA)

- Responsive desktop, tablet and mobile.
- Everything operable by keyboard; logical focus order; skip-to-content link.
- Visible focus: 2 px outline in Deep Blue with a 2 px offset, at least 3:1 against adjacent colours; focus not obscured by sticky headers (WCAG 2.2 SC 2.4.11).
- Hover, selected, disabled and focus states are distinct and not colour-only.
- Target size at least 24 × 24 px (SC 2.5.8); 44 px on touch.
- Dragging is never required (SC 2.5.7); upload offers a file picker.
- Consistent form validation: inline message tied to the field, error summary, no loss of entered data (SC 3.3.7, 3.3.8).
- Confirmation before every consequential review action; no misleading success state; failures are announced (`role="alert"`).
- Respect `prefers-reduced-motion`; no motion needed to understand data.
- Text can be resized to 200 % and reflowed at 320 px.
- Contrast per section 3.4.

## 11. Content and tone

Plain, precise, evidence-first. Use "candidate" and "needs review", not "fraud". State the source ("from TXN-002, page 1"). Show who approved what and when. Do not display AI text as fact.

## 12. Future implementation notes (not decided)

No framework is chosen. When the owner approves a frontend, record the choice in an ADR. Likely needs: an API layer over the existing services, authentication (the MVP has none; `--reviewer` is a recorded name, not access control), file-upload handling, and a test strategy (component, accessibility and end-to-end). None of this exists or is scheduled.

## 13. Relationship to other documents

| Document | Relationship |
|---|---|
| `docs/BRD.md`, `PRD.md`, `HLD.md`, `LLD.md`, `System_Design.md`, `Final_Tech_Stack.md` | Frozen; this spec does not alter them. CLI-first remains the MVP. |
| `adr/0008-cli-first-mvp.md` | A frontend needs an ADR that supersedes or amends it. |
| `assets/branding/README.md` | Asset files (source of truth) and brand palette. |
| `PLAN.md` | A frontend phase would be added only after approval. |

## 14. Decisions needed from the owner

| # | Decision |
|---|---|
| F-01 | **Resolved:** ADR-10 schedules the frontend (Phase 12). |
| F-02 | **Resolved:** API in Phase 11; access control is a recorded reviewer name, no login (ADR-10). |
| F-03 | **Resolved (owner, 07 Dec 2026):** approved. Approve the derived text-safe colour tokens in section 3.4, or choose different ones. The brand hex values are unchanged. |
| F-04 | **Resolved (owner, 07 Dec 2026):** Indian grouping. Digit grouping: Indian (`1,18,000.00`) or international (`118,000.00`). |
| F-05 | Supply a vector (SVG) logo master, an `.ico` favicon and an icon size set. |
| F-06 | **Resolved (owner, 07 Dec 2026):** confirmed. Confirm self-hosted Inter and JetBrains Mono. |
| F-07 | **Resolved (owner, 07 Dec 2026):** confirmed. Confirm the settings screen stays read-only. |
