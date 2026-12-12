# Phase 8 explained: the conductor (NEXUS)

**In one sentence:** one supervisor runs the whole audit as a fixed 14-step workflow, can pause for a human, and can pick up again later, even after the computer was switched off.

## The story
Think of an audit as an assembly line with 14 stations: take in the files, read them, check them, load them into the database, match payments to invoices, look for tax and payment problems, review the findings, ask a person, write the report, close the run.

Two stations can loop back, and each loop has a hard limit:
1. **Re-reading a document.** If a file fails its checks, the system tries a different reading method once. If the problem is unchanged, it stops trying and asks a person. It does not repeat the same thing hoping for a different result.
2. **Re-matching payments.** If some payments are unmatched, the system tries again with a wider date window. If the second try finds nothing new, it stops. On the supplied data this is exactly what happens.

## Asking a person
When there is a serious finding, the line stops and saves its place in the database. The program can then exit. A reviewer records their decision with their name. A new program start reads the saved place and carries on. A test starts the run in one process and finishes it in another to prove this.

## What a person can do
Approve, reject, ask for one more look, correct a failed extraction, or abort. Only these decisions close a finding. An abort ends the run as failed and writes no report.

## Safety
The conductor never pays anyone, never changes the source records, and never decides a match itself. If any step breaks, the run is marked failed and the reason is logged.

## What was proved
202 tests pass, including: the graph has exactly 14 nodes and only the allowed connections; the supplied data stops after one retry with no progress; a restart in the middle of a review resumes correctly; a clean fixture finishes without asking anyone.
