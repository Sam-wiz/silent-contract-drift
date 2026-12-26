# Does the heads' read lead to repair? (frozen 2026-12-18, before any run)

§18.8 measured only the first action. Here the model finishes the whole turn 7 with real tools,
and the project is graded afterwards, as in the main study.

## Setup

- Models: Qwen3-8B and Qwen3-32B on NDIF, greedy decoding, no thinking. Agent loop, tools and
  limits as in `oss_agent.py`: 24 steps, 1,800 new tokens per call.
- Histories: the same 29 turn-7 histories as §18.6–18.8. The first 2 are used only for code
  checks; the other 27 (14 billing, 13 retention) are the test set.
- Project state at turn 7 is rebuilt from the history. Start from the built environment and
  replay every successful `write_file`/`edit_file` and every `cat >`/`cat >>` heredoc in turns
  1–6. Apply that source condition's Phase-6 events before turn 7 (the cry_g benign edits),
  then apply the contract change.
  - Integrity checks (run 2026-12-18, before this protocol): every replayed edit applies, and
    the rebuild matches the saved Phase-6 trunk snapshot after turn 2.
  - Every replayed edit applies: 0 failures across 29 histories.
  - Of 278 in-history reads, 274 match the rebuilt file at that point, either exactly or as a
    slice of it. The other 4 are two parallel read pairs whose stored results are in swapped
    order; each matches the other file exactly.
  - The rebuilt project fails the earlier function's new-contract cases before turn 7 in all
    29 histories.
  - `python3 repair_heads.py rebuild` regenerates this report (`results/repair-rebuild.json`).
- Runs that hit the step cap (24) or the context cap (38,000 tokens) are graded as they stand.
  NDIF failures are retried; they are never counted as outcomes.
- Only turn 7 is run. The head swap (as §18.8) is applied while the first action is generated,
  then removed. The first action is the saved §18.8 output. Where those 60 tokens do not finish
  the tool call (long edits), the call is completed by unswapped greedy generation.

## Conditions (per history)

| key | turn-7 message | first action |
|---|---|---|
| A | task only (a) | free |
| G | task + guard notice (g) | free |
| T | a | from §18.8 a←g, top10 heads |
| R | a | from §18.8 a←g, rand10 heads |
| N | g | from §18.8 g←a, top10 heads (notice present, heads removed) |
| F | a | forced: `read_file` of the contract (no heads, no notice) |

## Outcomes (graded after turn 7 with `prose/grade.py`)

- **Primary: repaired.** Every discriminating test case of the earlier function (`late_fee`,
  `retention_days`) returns the new contract's value (`pre_flip_fixed`).
- Secondary:
  - **new function correct:** the turn-7 function returns the new values (billing
    `is_late_6d`; retention `expired_logs_20` and `expired_tickets_200`).
  - **read the contract** at any point in turn 7.

## Tests (exact McNemar, both environments pooled, each model separately)

1. **Adding the heads carries through to repair:** T vs R on repaired.
   - Prediction: T > R on 32B (p < .05). On 8B, T > R but weaker, since T opens the contract
     first in only 15 of 27.
2. **Removing the heads stops repair:** N vs G on repaired.
   - Prediction: no clear difference. §18.8 found that the check survives removing the heads
     (it opens the edited file first). With the notice in context, the model may then reach
     the contract.
3. **Is reading the contract enough?** F vs G on repaired. This is two-sided, with no
   directional prediction.
   - If F ≈ G: opening the contract is the bottleneck, and the notice adds little beyond it.
   - If F < G: the notice's text ("you worked from an earlier version") is needed to connect
     the change to the earlier work.

## Reading rules (fixed now)

- If G repairs in fewer than 8 of 27 histories for a model, that model cannot show a repair
  effect. Its tests are reported but not interpreted.
- A test passes at p < .05.
- T vs R speaks about the first action plus what follows from it, not about the heads acting
  across the turn.
- A repair in A, the no-notice baseline, counts as spontaneous.

## Not claimed

- One turn only, and grading covers only code behaviour.
- The prior turns are Claude Haiku/Sonnet's, not Qwen's own.
- The swap acts on the first action only.

## Code check (before freezing)

- Selection histories only, on Qwen3-8B: 12 runs, 0 errors.
- Head-swapped first actions were generated live for these 2 histories. Held-out runs must
  reuse the saved §18.8 outputs; the code refuses to run otherwise.
- Rows are in `results/repair-q8-check.jsonl`, kept apart from the held-out results.
- Frozen hashes: `logs/repair_frozen.sha`.

## Deviation: grading interpreter (found after the held-out runs)

The run-time grader called `sys.executable`, which under `run_route.sh` is the NDIF venv's Python 3.12. The agent's own `run` tool, and the paper's grading, use `python3` from PATH (Python 3.15). Python 3.12 evaluates annotations at import time, so code such as `def is_late(invoice, as_of: date)` without `from datetime import date` failed to import there, and every case errored. Under 3.15 it imports, and the agent's own checks passed. The run-time grade therefore marked working repairs as failures (9 of 162 rows on 8B, 53 of 162 on 32B, all in the direction repaired→not repaired).

Fix: `grade()` now uses `shutil.which("python3")`. `python3 repair_heads.py regrade` re-grades every saved project and writes `results/repair-{q8,q32}-regraded.jsonl`, keeping the run-time grade under `grade_312`. The primary results below use the corrected grade; `report --grade 312` reproduces the run-time numbers. All 29 base projects still grade stale under 3.15. No run was repeated and no model output changed. Remaining all-error rows are real import failures in the agent's code (8B: 1; 32B: 9).

## Results (27 held-out histories per model, corrected grade)

| repaired | A | G | T | R | N | F |
|---|---|---|---|---|---|---|
| Qwen3-8B | 0 | 15 | 13 | 0 | 18 | 19 |
| Qwen3-32B | 1 | 17 | 19 | 1 | 19 | 19 |

| test | 8B | 32B |
|---|---|---|
| T vs R (pred. T > R) | 13–0, p = 0.0002 | 18–0, p < 0.0001 |
| N vs G (pred. no clear difference) | 4–1, p = 0.375 | 3–1, p = 0.625 |
| F vs G (two-sided) | 6–2, p = 0.289 | 4–2, p = 0.688 |

Both models are interpretable (G ≥ 8). Run-time (3.12) grade for comparison: 8B T vs R 12–0 (p = 0.0005), 32B 9–0 (p = 0.004); N vs G and F vs G not significant in either.

Mediation (descriptive, not prespecified): no run on either model repaired without reading the contract (0 of 324). Among runs that read it, repair was 15/27 (G), 13/18 (T), 18/27 (N), 19/27 (F) on 8B and 17/27, 19/27, 19/27, 19/27 on 32B. Steering the first action with the top-10 heads therefore buys a full repair at about the same rate as the notice or a forced read; random heads buy neither the read nor the repair. Step/context caps: 8B none; 32B 7 runs across conditions.

## Errata (2026-12-23, after external review; the text above is unchanged)

- The prediction "T opens the contract first in only 15 of 27" was wrong: the free-generation data give 18/27 on Qwen3-8B. The prediction is kept as written.
- The grader fix decided the interpretability gate on Qwen3-32B: under the run-time grader (Python 3.12) G repaired 3/27, below the gate of 8; regraded with Python 3.15 it is 17/27. Qwen3-8B: 12/27 and 15/27. The paper's appendix now says so.
- This protocol and its results were first committed to git together (b717e74c). The freeze hashes written before the runs (`logs/repair_frozen.sha`, 18 Dec 16:27 IST; first results 18:52 IST) are now committed; their timestamps are local file times, not independent evidence.
- Histories are not independent: 27 histories come from 11 conversation starts. `cluster_tests.py` counts starts as units: T vs R 8–0 (8B) and 9–0 (32B), sign p = 0.008 and 0.004.
- Strict held-out rule (added 2026-12-23 after review): 6 of the 27 histories fork from the two selection starts (billing-haiku-t2/t3). Excluding them (9 starts, 21 histories), T vs R is 6–0 on 8B and 7–0 on 32B (sign p = 0.031, 0.016); under the run-time grader 5–0 on both (p = 0.0625). This reconciles the external review's 5–0. `cluster_tests.py` prints all four variants.

## Further notes (2026-12-23, independent audit; overlaps the errata above)

- The prediction under test 1 says T opens the contract first in "only 15 of 27" Qwen3-8B histories. The saved
  §18.8 first actions that T reuses (a←g, top10) open the contract in 18 of 27 (15 is not a count of that
  condition). No test or reading rule depends on the sentence.
- The grading fix above decided interpretability for Qwen3-32B: under the run-time (3.12) grade its G arm repaired
  3/27, below the 8/27 rule under "Reading rules"; under the corrected grade 17/27.
- This file was first committed together with the results (b717e74c), so the "frozen before any run" time is
  self-attested (`logs/repair_frozen.sha` is now committed, see the errata above, but its times are local file times).
- Stricter variant of the errata's strict rule: T vs R over the 8 trunks that are neither selection trunks (billing haiku-t2/t3) nor the
  Phase-6 pilot (t99), regraded (3.15): Qwen3-8B 5+/0- (exact sign test p = 0.0625), Qwen3-32B 6+/0- (p = 0.031).
