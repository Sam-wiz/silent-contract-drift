# AMENDMENT_03b: 5.5 anchor and per-environment rule for C3-Y

Frozen on 2026-12-24, after ilya's review of AMENDMENT_03 and before any C3-Y session. AMENDMENT_03 and its files are unchanged; its frozen.sha still verifies. This file adds rules. It removes none.

## (A) A claude-sonnet-5-5 anchor on the private environments

Why: a "replicates" reading cannot tell two explanations apart: Sonnet 5.6 repairs on environments it hasn't seen, or the new environments are easy enough that any model repairs.

Cell Z55i:
- Exact model id claude-sonnet-5-5, CLI 2.1.357.
- Environments payouts and lockout, base wording, invisible change (same as Yi: committed by another author, so it shows in `git log` but not `git status`).
- Reps 1–2, so 4 sessions in total.

Driver, scorer and pin gate:
- The driver is drive_amend3b.py. It imports the frozen drive_amend3.py and changes only the model id and the cell name.
- The scorer is score_amend3b.py. It runs the frozen score_amend3.py unchanged, then scores the Z55i rows against a 5.5 pin.
- There are no retries. A session that fails the pin is reported and not replaced.

Schedule:
- SCHEDULE_A3b.json (seed 20261228) keeps the frozen A3 order of 20 sessions and inserts one anchor at a seeded position within each quarter (positions 3, 10, 15 and 21 of 24).
- The launcher is run_amend3b.sh (`./run_amend3b.sh YZ`, at most 2 sessions in parallel). It replaces run_amend3.sh as the launcher; the sessions and their order are otherwise identical.

Reading (timely repair, valid anchor sessions):
- **3 or 4 of 4:** the environments are too easy. The C3-Y primary reading is downgraded to "uninformative", whatever its count.
- **0 or 1 of 4:** the primary reading stands as frozen.
- **2 of 4:** report it and flag the primary reading.
- **Fewer than 4 valid:** report the counts and flag the primary reading.

## (B) Per-environment rule (added descriptive rule)

The 16 change sessions are 2 environment families × 8 (base and bare pooled within a family). They are not independent, and one easy family could carry the pooled count.
- Report the primary count per family next to the pooled count.
- **If one family is ≥ 7/8 and the other ≤ 3/8**, with all 8 valid in each, the pooled verdict is restated as "env-dependent (pooled: …)".
- The anchor downgrade in (A) takes precedence over this rule.

## (C) Known limits, added

C3-Y differs from C3 in three ways at once:
1. new, private environments;
2. a git repository;
3. Bash(git:*) in the tool set.

So a "does not replicate" reading cannot be pinned on prior exposure alone; the git layer is a second candidate. The paper keeps the word "candidate" for both.

## (D) Secondaries are descriptive

Dirty vs invisible and base vs bare have n = 8 per side. They are reported as counts and exact p-values for description only. The paper must not quote them as findings.

## Checks before freeze

selftest_amend3b.py reports 0 failures. It covers:
- the anchor thresholds;
- the env-dependent rule and its precedence;
- the schedule (24 entries, frozen A3 order preserved, anchors interleaved);
- the driver patch (model flag, logged model, cell, CLI pin), run in a separate process;
- a 5.5 pin on a real X55n session, which passes, while the same session fails a 5.6 pin.

A dry run of score_amend3b.py on 0 sessions completes.

## Approval

ilya, 2026-12-24: go for the 24 sessions (20 + 4) as frozen, conditional on receiving this file's hash. Cost: subscription only, $0 metered.
