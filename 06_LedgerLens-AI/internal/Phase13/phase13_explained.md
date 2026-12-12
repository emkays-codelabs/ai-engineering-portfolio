# Phase 13 explained: proving the whole product

**The question.** Each piece worked on its own. Does the whole product work the way a reviewer would use it, and is it safe to hand to someone?

**What we did.**
1. **A robot reviewer.** A real browser is driven by a script: it enters a name, uploads the two supplied PDFs, waits for the audit, checks that the eight expected findings and the one-thousand-rupee tax difference appear, approves all eight, continues the run, and downloads the CSV and PDF reports. The script starts its own copy of the system and its own database, so it never touches your data. When we deliberately broke a rule, the robot noticed.
2. **A security checklist that runs by itself.** No secret-looking text is stored in the project; the real settings file is never committed; every network port is open to this computer only; there is no code that could move money; an unexpected error shows a generic message and never leaks internals; an uploaded file cannot be written outside its folder.
3. **Dependency audits.** One Python library (orjson) has four published advisories and no fixed version yet; the web libraries have none. This is recorded.
4. **One command to run the demo.** `docker compose up -d --build` starts the database, applies the database setup, and starts the API and the web app. We ran the full demo through those containers.

**What is not closed, said plainly.** The AI provider (EURI) has not been tested because that needs your key. The vector logo was not supplied. The matching engine looks across all stored records, so uploading a second, different data set next to the first could mix findings. Everything not closed is in one table in `TASK_TRACKER.md`.


## What changed in the closing round

The open items from the first Phase 13 report were closed: the engine and the pages now look only at the records of the run you are viewing; two people pressing Resume at once cannot both win; a temporary database fault no longer kills a run that is only waiting for you; a crash no longer leaves a run showing Running forever; and an extraction failure can now be corrected or aborted in the web app instead of the command line.
