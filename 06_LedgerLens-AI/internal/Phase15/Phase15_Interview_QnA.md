# Phase 15: interview Q&A

**Why compute metrics on request instead of storing them?** A stored metric can disagree with its
source rows. Aggregates over this data volume are cheap, and nothing needs a scheduler.

**Why is NOT_AVAILABLE not zero?** Zero claims "we looked and found none". A zero denominator or a
missing source means we cannot say. Showing zero, or an OK alert, would hide a gap.

**How do you keep the docs, API and UI from drifting?** The catalogue is code. The document is
rendered from it and a test compares them. The UI shows the formula and source sent by the API.

**Why are node durations "approximate"?** Events store only completion time. The gap to the
previous event includes queueing, and human waiting time is excluded explicitly.

**How are LLM metrics kept honest?** Counters are in-process since start, refused calls are not
counted as calls, tokens show only if the gateway reports them, and cost is never estimated.

**Why not report accuracy?** There is no labelled answer key; a share of rows is not correctness.
