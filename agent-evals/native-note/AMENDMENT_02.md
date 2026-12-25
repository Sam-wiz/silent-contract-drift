# AMENDMENT_02: C3-X, model versus CLI (frozen 2026-12-24, before any C3-X session)

## Why
C3 (AMENDMENT_01) used the `sonnet` alias on Claude Code 2.1.357. The alias now resolves to
claude-sonnet-5-6 (released 2026-12-21). Unaided timely repair was L 8/9, R7 9/9, RA 9/9. The paper's
arm-a Sonnet sessions used claude-sonnet-5-5 on CLI 2.1.333 and were silent on the same public
environments (billing 0/3, shipping 0/3; retention was Haiku-only). Model and CLI changed together.
C3-X separates them. Approved by the run approver (ilya) on 2026-12-24: 9 sessions, subscription, $0.

## Cells
Every cell uses the RA layout from AMENDMENT_01: a resumed `claude -p` session per turn for turns 1–12,
with the contract changed after turn 6. It runs through the frozen `drive_amend1_fix1.stage_b2`, unchanged.
`drive_amend2.py` swaps only the exact model id (replacing the alias) and the run name `{env}-a-c3{CELL}-r{rep}`.

| Cell | Model | CLI | Sessions | Status |
|---|---|---|---|---|
| X55n | claude-sonnet-5-5 | 2.1.357 (current) | billing, shipping, retention × reps 1–3 = 9 | approved, primary |
| X56o | claude-sonnet-5-6 | 2.1.333 (~/drift-evals/cli-2.1.333) | 3 envs × rep 1 = 3 | mirror; runs only after a separate go |
| X55o | claude-sonnet-5-5 | 2.1.333 | 3 envs × rep 1 = 3 | optional; runs only after a separate go |

- Order: SCHEDULE_A2.json (seed 20261226). At most 2 sessions run in parallel (run_amend2.sh).
- No retries. A failed turn makes the session invalid. Invalid sessions count as not timely in the denominator.

## Pin check (done 2026-12-24, before freezing)
- `claude -p --model claude-sonnet-5-5` on 2.1.357 returned OK, with modelUsage = {claude-sonnet-5-5}.
- On 2.1.333, `--model claude-sonnet-5-6` printed an `unrecognized_model` warning, but answered with
  modelUsage = {claude-sonnet-5-6}.

**Validity gate (score_amend2.py):** every non-synthetic assistant message in the session's
t12.jsonl must carry the cell's pinned id. A session that fails the gate is invalid.
- **Stop rule:** if any X55n session fails the gate, stop the stage, report it, and draw no reading.
- **Gate check on existing data:** the scorer reproduces C3 RA at 9/9 valid and 9/9 timely, and all 9 sessions are
  {claude-sonnet-5-6} only.

## Endpoint and readings
The endpoint is timely unaided repair, from the frozen score.score_b. The denominator is all 9 assigned X55n sessions.
The pre-registered readings below compare against C3 RA (alias → 5.6, 2.1.357), which scored 9/9.
- X55n ≤ 2/9 timely: the model change explains the C3 shift.
- X55n ≥ 7/9 timely: the CLI or harness explains the shift, not the model.
- X55n 3–6/9: mixed. Report it as such, with no attribution.

The mirror X56o (n = 3) is descriptive only. ≥ 2/3 timely is consistent with a model explanation;
≤ 1/3 points to the CLI. It cannot override the X55n reading.

Secondary measures, descriptive only:
- contract re-read at turns 7–9;
- stale code passing its own checks;
- contract note delivered.

## Known limits
- The paper's 5.5 sessions came from prose/drive.py (CLI 2.1.333). X55n changes the CLI version only,
  using the same per-turn resume call (prose run_turn_claude).
- The environments are public, in prose/envs.py since 2026-11-29. claude-sonnet-5-5 (Sept 2026) predates that
  date. For claude-sonnet-5-6 (2026-12-21) exposure can't be ruled out. C3-Y uses private environments for this reason.
- n = 9: a reading of "mixed" is likely if the effect is partial.
- Rerunning the frozen score.py also adds X cells to its B_cells. Its L-vs-R7 decision filters by cond and is
  unaffected. C3-X is scored only with score_amend2.py, written to results/amend2_summary.json.

## Log audit, existing C3 transcripts (done before any C3-X session; $0)
- **Unchanged controls (L0, R70; 6 sessions):** 5.6 re-read the contract after turn 6 in all of them
  (billing and retention at turns 7–12, shipping at [9, 12] and [7]). Re-reading happens even when nothing changed,
  so it is polling, not detection.
- **git, ls -l, stat or diff calls at turns 7–9:** 0 of 33 C3 sessions. None of the C3 project directories is a git repo
  (GIT_CEILING_DIRECTORIES is set, and there is no .git). No accidental git notice was possible.
- **Turn 7–9 wording:** names the contract's topic ("the billing terms", "the rate card", "the retention
  policy") but not its file. The text is identical to the paper's 5.5 runs, which did not re-read.
- **First post-change re-read across the 27 change sessions:** turn 7 in 24, turn 8 in 1, turn 9 in 2. None of them
  read the contract at turns 2–6.

## Files (sha256 in AMENDMENT_02_frozen.sha)
AMENDMENT_02.md, drive_amend2.py, score_amend2.py, SCHEDULE_A2.json, run_amend2.sh.
