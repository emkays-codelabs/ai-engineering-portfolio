# Phase 3: Infrastructure Evolution

Phase 3 added **no new containers, ports or networks**. Extraction is in-process Python reading a local file.

```mermaid
flowchart LR
  subgraph host
    CLI[Python app / tests] -->|reads| PDFs["material/*.pdf, ./data"]
  end
  CLI -->|"127.0.0.1:5433 (later phases load records)"| PG[(ledgerlens-postgres)]
```

Points that matter for the Docker wiring:

- **No network is needed to read documents.** PyMuPDF and pdfplumber work offline. EURI Vision (a network call) stays disabled (`EURI_VISION_ENABLED=false`).
- **Files enter through bind mounts.** In the opt-in `backend` Compose profile, `./data` is mounted at `/app/data` and `./reports` at `/app/reports`, so a PDF dropped in `./data` is visible inside the container.
- **New setting:** `MAX_UPLOAD_MB` (default 10), documented in `.env.example`.
- **Image dependencies:** `pymupdf` and `pdfplumber` are pure wheels, so the `python:3.12-slim` image needs no extra system packages.
- **Tests** generate their own PDFs in a temp folder with reportlab; nothing is written to `material/`.
