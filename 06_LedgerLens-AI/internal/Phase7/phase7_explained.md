# Phase 7 explained: the audit reviewer and the reports

**In one sentence:** after the system finds problems, it ranks them, checks that each one points to real evidence, puts them in a queue for a person, and writes a report that a human can read.

## The story
Imagine a clerk who has found eight odd items in the company's books. The clerk (AUDITRA) does four things.

1. **Sorts the pile.** The most serious and the largest amounts go on top.
2. **Checks the paperwork.** Every item must name the bank line or invoice it came from, with the file and page. An item without evidence is flagged as a gap.
3. **Puts items in the "needs a person" tray.** The clerk never closes an item. A person must say approve, reject, or ask for more evidence, and must give their name.
4. **Writes the report.** One spreadsheet (CSV) and one PDF. Each finding lists its sources, its status, any human decision and a suggested follow-up.

## Rules the board can rely on
- A finding cannot become "resolved" unless a named person recorded a decision. The decision log cannot be edited or deleted.
- The report only reads. Generating it changes nothing.
- The words are careful: a duplicate payment is a *candidate*, never called fraud.
- The system never pays, refunds or moves money. It only suggests who to ask.
- The text of each finding is built from stored facts by a template, so it works with no AI at all.

## What was proved
178 automated tests pass. In them, the supplied data produces the seven findings from the bank and invoices (the eighth, the tax difference, is added by TAXORA); both report files are created; each finding lists its source ids; the same data gives byte-identical reports; and an attempt to close a finding without a human decision is refused.
