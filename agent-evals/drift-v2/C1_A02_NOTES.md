# Notes for C1 Amendment 02 (draft inputs, not frozen)

## claude-sonnet-5-6 dates (sourced 2026-12-24 for A01 §3)
- Public release: **2026-12-21**. Sources: Claude Platform docs, Sonnet 5.6 overview
  (https://platform.claude.com/docs/en/models/sonnet-5-6/overview: "Released December 21, 2026");
  Claude changelog (https://claude.com/changelog/claude-opus-5-6-and-sonnet-5-6, dated Dec 21, 2026).
- Stated training-data cutoff and reliable knowledge cutoff: **Oct 2026** (same docs page).
- Issue: C1_CANDIDATES.jsonl covers committer dates up to 2026-12-01, so every candidate predates the
  release date and the A01 §3 release-date exposure split is degenerate (all "before").
  Proposal for A02, for ilya's ruling: keep the frozen release-date split as written (reported, all
  edits on one side), and add a secondary, labelled split at the stated training cutoff
  (doc v2 date after 2026-10-31 vs on or before), month-granular, with the caveat that a stated cutoff
  is not proof of non-exposure.

## claude-sonnet-5-5 dates (sourced 2026-12-24, same way)
- Public release: **2026-09-28** ("Released September 28, 2026", https://platform.claude.com/docs/en/models/sonnet-5-5/overview).
- Stated training-data cutoff and reliable knowledge cutoff: **Jun 2026** (same page).

## ilya ruling (2026-12-24) to encode in A02
1. Keep the frozen release-date split for 5.6; report it verbatim as "all candidates predate the 5.6
   release; this split is uninformative by construction".
2. Post hoc secondary split at each model's stated training cutoff: 5.6 at Oct 2026 (doc v2 date after
   2026-10-31 vs on/before); 5.5 at Jun 2026 (after 2026-06-30 vs on/before). Month granularity. Caveat:
   a stated cutoff is not proof of non-exposure. Report n per side; if a side has < 5 edits, counts
   only, no reading.
3. Text must say the 5.6 exposure test rests on C3-Y's private environments, not on C1; C1 is a
   real-edit generality test.
4. Triage: owner full-diff check on every proposal (exclusions AND forwards) among the 211 candidates
   with a truncated or empty prefetched patch; report both counts and overturns.
5. Freeze A02 and send its hash to ilya before the first C1 session.
6. Confirmed by ilya: for 5.5 report only the cutoff split, not the release-date split.
