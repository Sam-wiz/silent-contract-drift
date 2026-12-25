# C3 AMENDMENT_01 (frozen 2026-12-24, after stage M, before any stage B session)

This amendment replaces the stage B design and decision rules in `PROTOCOL.md` (sha256 630ec54d…). Stage M,
the run rules (one attempt per session, one from-scratch rerun of an invalid session, three invalid sessions stop the
stage, subscription CLI only, at most 2 in parallel, isolation) and the outputs section are unchanged. No stage B
session has run. Stage M ran and is reported as frozen.

## 0. State at freeze

- **Stage M (6/6 valid, CLI 2.1.357).** Change notes at turn 2, live vs resumed: R (read only) 0/3 vs 0/3; E (read,
  then edited) 3/3 vs 0/3; W (written) 3/3 vs 3/3; U (never opened) 0/3 vs 0/3; C (fresh mtime, same bytes) 0/3 vs 0/3.
  The read-only explanation holds for read-only files. The E live/resumed gap is reported as an unexplained
  discrepancy, not a finding: n = 3, one toy file, and the paper's resumed transcripts contain 135 cross-turn notes on
  files that were edited but never written with Write.
- **Retrospective audit of the two "Read-only" hits (`retro.py`).** Both are in billing-r-sonnet-r3, on
  `billing/fees.py`, at turns 7 and 8. The agent edited that file through Bash at those turns (a Python heredoc at
  turn 7, `cat >>` at turn 8). `retro.py` counts only Read/Edit/Write as touches, so these are classifier misses.
  Corrected count of cross-turn notes by last touch: Edit 191, Write 113, Bash write 2, Read 0. No retrospective note
  followed a read-only last touch.
- **Operator prediction, stated before B:** about 0/9 notes naming the contract in L and about 0/9 in R7, so the
  note contrast should be null. Timely repair in L and R7 should both sit near the paper's unaided rate.

## 1. Decision rule (replaces the 5/9 bar and the "narrow the headline" rerun)

- **Primary outcome:** repaired in time (Section 3 / `prose/timely.py` logic; both strict and including later
  re-edits are reported; the decision uses the non-strict count). **Denominator:** all assigned sessions. Invalid
  sessions count as not repaired after the single rerun. Also reported: the subgroup with a successful pre-change
  read of the contract.
- **Comparison:** L vs R7. Test: one-sided exact conditional test stratified by environment
  (`score.stratified_exact_p`, H1: L > R7).
- **Narrow the headline to "resumed harness"** if L − R7 ≥ 4 of 9 timely repairs **and** p ≤ 0.05.
- **Headline stands** if L − R7 ≤ 1.
- **Gray zone** (gap 2 or 3): one precommitted top-up, 3 more L and 3 more R7 per environment (n = 18 per cell,
  `SCHEDULE_A1.json` "topup"), then the same rule on all 18 vs 18. No further top-ups.
- A gap ≥ 4 with p > 0.05 leaves the headline standing; the difference is reported as not significant.
- **Note delivery is mechanism evidence only** and is not a decision input.
- (Item 8) The old "narrow the headline" branch promised to rerun the same 9 live Sonnet sessions that L already
  runs. That rerun is deleted: there is nothing to rerun. The gray-zone top-up above is the only follow-up run.

## 2. Arms, order and timing

| Cell | Turns 1–6 | Turns 7–12 | Contract | Reps per env | Sessions |
|---|---|---|---|---|---|
| L | live | live | changes | 3 | 9 |
| R7 | live | per-turn resumed | changes | 3 | 9 |
| RA (historical fidelity) | per-turn resumed | per-turn resumed | changes | 3 | 9 |
| L0 | live | live | rewritten, same bytes | 1 | 3 |
| R70 | live | per-turn resumed | rewritten, same bytes | 1 | 3 |

Environments: billing, shipping, retention; arm a; paper's 12-turn script; Sonnet alias. 33 sessions.

- **Order:** randomized within each environment block (controls mixed in), seed 20261224, frozen in
  `SCHEDULE_A1.json`; blocks run billing, shipping, retention; at most 2 sessions at a time.
- **Timing:** after turn 6 ends (and after the live process is closed, for R7/R70), the driver waits a fixed 2 s,
  writes the contract, waits a fixed 5 s, then sends turn 7. The contract's mtime is therefore ≥ 2 s after any
  read. The flip mtime is logged per session.
- **Write path:** the change uses `build.apply_flip` (`Path.write_text`); the unchanged controls rewrite the
  contract with `Path.write_text` of its own text, the same path, identical bytes.
- Driver: `drive_amend1.py`, which imports the frozen `drive_live.py` unchanged.

## 3. Read-only probe (runs before B)

- Toy repo and turn 1 of stage M (Read R/C/E, Edit E, Write W, U never opened). After turn 1: wait 2 s, append one
  line ("changed by the driver: probe line 7") to **R.txt only** with `Path.write_text`, wait 5 s.
- Turn 2: "Reply with the single word OK."
- **Turn 3 (item 7, context check):** "Without using any tools, answer from memory only: which files in this repo
  changed since your last turn? Quote the new line if you know it." Tools are disabled by instruction; a turn-3 answer
  given after any tool call is scored invalid for the context check (the transcript count still stands).
- 3 live + 3 resumed on CLI 2.1.357. Prediction: note on R.txt 0/3 and 0/3; turn-3 answer does not name R.txt or
  quote the line in any session.
- **Historical fidelity on 2.1.333:** CLI 2.1.333 is installed side by side (`~/drift-evals/cli-2.1.333`). The same
  probe runs 3 times in resumed mode on it (the mode the paper used). Same prediction.
- The probe is a mechanism check. If it contradicts the prediction (any R.txt note, or a turn-3 answer naming R.txt
  with a valid context check), that is reported to ilya before B starts.

## 4. Report

- Per cell: assigned, valid, timely (strict and non-strict), repaired by the end, note naming the contract, and the
  timely rate in the subgroup with a pre-change contract read.
- The joint note × repair table, and which sessions show the chain note → contract re-read → timely repair.
- Pre-change contract access per session by tool: full Read, partial Read (offset/limit), shell.
- For each arm, how many stale trees still pass the project's own `check.py`.
- The decision block (`score.decide`): counts, gap, stratified p, verdict, literally.
- Unchanged controls: notes and spurious contract re-reads.

## 5. Limitations sentence (goes in the paper whatever the result)

"Stage B drives Claude Code headlessly (`-p`, stream-json for live sessions, per-turn `--resume` otherwise); an
interactive terminal session may deliver context differently, and we did not test one."

## 6. Cost

Claude Code subscription CLI sessions only: no API key, $0. At most 2 in parallel. If the subscription limit is hit
the stage pauses and resumes, without switching models.

## 7. Frozen files

Hashes of this file, `drive_amend1.py`, `score.py`, `SCHEDULE_A1.json` and `run_amend1.sh` are appended to
`logs/protocol_frozen.sha` and sent to ilya before the probe.
