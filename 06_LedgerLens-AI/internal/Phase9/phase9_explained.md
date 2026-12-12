# Phase 9 explained: the optional AI helper, kept on a short leash

**In one sentence:** the system can ask an AI model to reword findings, but every word the model returns is checked by plain code, and the system works fully without any model.

## The story
An AI model is good at writing sentences and bad at being trusted with money. So the design gives it one small job: turning a finding into a readable paragraph. Before that paragraph is used, a checker confirms:
1. It is the right shape (not broken text).
2. Every number in it already exists in the stored finding. A model cannot invent "777,777 rupees".
3. Every reference (invoice or transaction id) is one the finding really cites.

If any check fails, or no model is switched on, the report uses the plain template. The report says which one was used.

## Honest status of the AI provider
The only things confirmed about the provider are the web address, the key name, and image generation. Chat, reading scanned pages and PDFs were not verified, so the adapter for them deliberately refuses to run. The system therefore uses its templates. Turning it on later is a small, recorded change.

## For tests
A fake model gives fixed answers, including deliberately bad ones (broken text, wrong totals, values not on the page, invented numbers). No network and no key are needed.

## What was proved
227 tests pass. Bad model output is rejected in every case tried; a clean invoice run finishes with no human review and no model call; the supplied data produces eight findings whether the model text is accepted or falls back.
