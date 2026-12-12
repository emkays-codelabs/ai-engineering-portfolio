# Phase 10: System Design Evolution

No new component. This phase adds the oracle test, a reference-data file and the traceability record.

```mermaid
flowchart LR
  PDF["material/*.pdf"] --> RUN["ledgerlens run / start_run"]
  REF["seed_data/reference.json: vendor master + booked accounting entries"] --> RUN
  RUN --> G["14-node graph"]
  G --> DB[(PostgreSQL)]
  DB --> ORA{"T-24 oracle compare"}
  ORA -->|"8 findings, sources, flags, absences"| OK[pass]
  G -->|gate| H[Reviewer decisions]
  H --> G
  G --> REP["CSV + PDF reports"]
```

## Decisions
- **D-10 resolved in practice:** the PDFs omit UNKNOWN CONSULTING and the booked tax entries, so `backend/app/seed_data/reference.json` carries them, equal to the supplied seed (a test asserts equality). The file is passed with `--reference`.
- The oracle values live only in the test; production code discovers findings.
- Shared graph test helpers moved to `tests/integration/graph_support.py` and `conftest.py`.
