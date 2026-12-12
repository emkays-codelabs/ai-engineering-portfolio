# Phase 16: interview Q&A

**Why can a similarity score not confirm a match?** Names collide (look-alike vendors) and differ
(legal suffixes). A score is evidence for a person, not a decision; the set shows 3 false positives.

**Why report INSUFFICIENT_DATA?** A rate from a handful of cases is noise. Below 30 cases or 10 per
class, no rate is printed, and a zero denominator is None, never 0 or 100%.

**Why is the evaluation set synthetic, and is that a problem?** No labelled real pairs exist. It is
labelled synthetic everywhere, includes hard negatives, and changes only by a version bump.

**Why not just fix the legal-suffix weakness?** It changes production matching, so it needs an oracle
review first. It is documented as a recommendation.
