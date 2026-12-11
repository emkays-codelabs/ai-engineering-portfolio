# Phase 0: System Design Evolution (Foundation)

## Starting point: nothing but a folder

```mermaid
flowchart LR
  Dev[Developer] --> Repo[Empty repository]
```

## Step 1: a project skeleton

`pyproject.toml`, `uv.lock`, a `backend/app` package with one module per layer (`domain`, `agents`, `graph`, `repositories`, `services`, `schemas`), and a `tests` folder.

```mermaid
flowchart TB
  CLI[cli] --> Services[services]
  Services --> Graph[graph]
  Graph --> Agents[agents]
  Agents --> Tools[tools]
  Tools --> Domain[domain]
  Tools --> Repos[repositories]
```

Lower layers never import upper layers. `domain/` holds financial logic and imports no agents, graph or LLM code.

## Step 2: configuration and logging

```mermaid
flowchart LR
  Env[".env (git-ignored)"] --> Config["config.py (the only place that reads the environment)"]
  Config --> App[Application code]
  App --> Log[Structured logging]
```

## End of phase

```mermaid
flowchart LR
  Dev[Developer] -->|uv run| App[backend/app]
  App --> PG[(PostgreSQL in Docker)]
  Tests[pytest + ruff] --> App
  Tests --> TestDB[(ledgerlens_test)]
  Web[React demo page] -. demo data only .-> Dev
```
