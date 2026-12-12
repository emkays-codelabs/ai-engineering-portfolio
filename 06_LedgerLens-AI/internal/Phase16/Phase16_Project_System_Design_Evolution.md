# Phase 16: system design evolution

`domain/similarity.py` (RapidFuzz) -> `matching.py` stage 4 (candidate + provenance) -> human review.
`evaluation/harness.py` + `datasets.py` -> metric `qual.vendor_similarity` (kind EVAL) -> Metrics page.
The harness is pure and sits outside `domain/` imports of agents, graph or LLM. The float stays
confined to `similarity.py`, which the no-float guard already allows.
