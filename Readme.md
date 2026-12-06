<p align="center">
  <img src="assets/saffronyxai-engineering-lab.png" alt="SaffronyxAI Engineering Lab" width="650">
</p>

An engineering portfolio of end-to-end AI systems built by **Mahesh Kumar**,
Founder & CEO of **SaffronyxAI.in** — spanning AI architecture, Generative
AI, agentic systems, APIs, automation, evaluation, testing, and
production-oriented deployment.

![Maintained by](https://img.shields.io/badge/maintained%20by-Mahesh%20Kumar-blue)
![Company](https://img.shields.io/badge/company-SaffronyxAI.in-orange)
![License](https://img.shields.io/badge/license-Proprietary-lightgrey)

---

## About SaffronyxAI.in

SaffronyxAI.in engineers practical, production-oriented AI systems that
turn real business problems into deployable intelligent products.

The work spans the full engineering lifecycle — from requirements and
problem definition through architecture, implementation, testing,
evaluation, deployment, and operational reliability.

Core areas include:

- AI & GenAI architecture
- Agentic AI systems
- RAG and AI copilots
- Backend and API engineering
- AI automation
- Evaluation and testing
- Production-oriented deployment
- Forward Deployment Engineering

---

## 📂 Projects

| # | Project | Description |
|---|---|---|
| 01 | **[AI Customer Support Resolution Platform](01_ai-support-fde-case-study)** | A Forward Deployment Engineering case study covering client discovery, problem definition, solution architecture, a rule-based intent-classification MVP, automated testing, and a phased deployment strategy. |
| 02 | **[NEXORA AI Support Copilot](02_NEXORA-AI-Customer-Support-Automation-Platform)** | An end-to-end AI customer-support automation platform combining RAG, an agent copilot, intelligent ticketing with automated assignment, and an administrative console — built with FastAPI and Next.js, backed by Supabase/pgvector, with comprehensive automated testing. |
| 03 | **[AgentFlow](03_AgentFlow)** | A multi-architecture AI agent orchestration platform implementing Simple, Tool-Using, Router, ReAct, and Planning agents. An LLM-based classifier automatically selects the appropriate architecture for each query. Built with FastAPI and React, with extensible tool integration, execution tracing, automated benchmarking, and measured latency, cost, and tool-call metrics. |
| 04 | **[Secure Authentication API](04_Secure-Authentication-API)** | A JWT authentication service implementing the parts most tutorials skip — refresh-token rotation with reuse-rejection, server-side-only RBAC (no client-side self-assigned roles), and a documented token-transport security decision (access token in the response body, refresh token in an HttpOnly cookie). Built with FastAPI and React, test-first (101 automated tests), and verified live via a Dockerized PostgreSQL deployment. |
| 05 | **[CloudDesk](05_CloudDesk)** | An autonomous customer-support and resolution platform in which a team of six specialist AI agents, orchestrated by LangGraph, investigates each ticket and proposes a resolution. Policy cases (disputes, deletions, security, data loss) are escalated by tested rules rather than model probability, and anything touching money or accounts waits for recorded human approval. *In development* — phase 1 of 13 (runtime skeleton). |
| 06 | **[LedgerLens AI](06_LedgerLens-AI)** | An agentic financial-audit and reconciliation platform: six agents orchestrated by a 14-node LangGraph workflow ingest a bank statement and vendor invoices, reconcile payments in PostgreSQL with deterministic `Decimal` arithmetic, and report overpayments, duplicate-payment candidates, partial payments, unmatched debits and tax differences with page-level evidence. A matching cascade is kept separate from a bounded retry, and material exceptions wait for recorded human approval. *In development* — frozen design documents, architecture decision records and an initialised uv project; no audit logic implemented yet. |

More projects will be added as they are completed.

---

## Engineering Philosophy

The objective is not simply to demonstrate AI capabilities.

Each project is designed to demonstrate the engineering discipline
required to move an AI system from problem definition → architecture →
working MVP → evaluation → testing → deployment.

Where performance metrics are presented, they are based on measured
system behavior rather than fabricated benchmarks or claims.

---

## Copyright & Ownership

© 2026 SaffronyxAI.in. All Rights Reserved.

All projects in this repository are original work created by
**Mahesh Kumar, Founder & CEO of SaffronyxAI.in**.

Unauthorized copying, reproduction, modification, redistribution, or
commercial use of this material, in whole or in part, is prohibited without
prior written permission from SaffronyxAI.in.

**Author:** Mahesh Kumar
**Role:** Founder & CEO
**Company:** SaffronyxAI.in
