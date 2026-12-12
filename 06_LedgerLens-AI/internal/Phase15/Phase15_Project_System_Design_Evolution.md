# Phase 15: system design evolution

Before: run data in PostgreSQL; reports (Part A) computed exposure and findings; the UI showed
run results. After: a read-only metrics path beside the report path, sharing PostgreSQL.

```
PostgreSQL -> repositories/metrics.py -> calculations (pure) -> collector -> API -> Metrics page
                                                          \-> reporting/data.py -> PDF, XLSX
llm/stats.py (in-process EURI counters) -> calculations
```

Decisions: compute on request (nothing stored, so no drift); isolate each metric group so one
failure leaves the rest; report only clock-free metrics so report bytes stay reproducible; one
calculation feeds API, PDF and XLSX; the catalogue document is generated from the code and a
test fails on any difference. No new agent, no new dependency, no new table.
