# Phase 0 Explained: Setting Up the Workshop

*Read aloud in about three minutes. No technical background needed.*

## The one-sentence version

Before building anything, we set up the workshop: tools, safety checks, a place to run the database, and a way to test our work automatically.

## What we built

| What a listener hears | What it is | Why it matters |
|---|---|---|
| The tool shelf | A Python project managed with `uv` (Python 3.12) | Everyone gets the same tools and versions |
| The settings sheet | One configuration file that reads settings (passwords, thresholds) from the environment | No secret is ever written into the code |
| The diary | Structured logging | When something goes wrong, there is a clear trail |
| The database room | PostgreSQL running in Docker | One command starts the same database anywhere |
| The practice room | A separate test database | Tests can never damage real data |
| The inspector | Automated tests and a style checker | Mistakes are caught in seconds |
| The demo storefront | A first React web page (demo data only) | The owner can see the direction of the product early |

## In one line for the board

"Phase 0 is the workshop: safe settings, a repeatable database, and automatic checks, so every later phase starts on solid ground."
