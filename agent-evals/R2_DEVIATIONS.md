# R2-A deviations from PROTOCOL_R2.md

Written 2026-12-21 12:53:40 IST (from `date`), on branch `r2a-analysis-fix` (worktree `wt_validate`, based on
2ea2464f). PROTOCOL_R2.md was frozen at commit 035168a8, 2026-12-21 11:40:08 +0530. The confirmatory run
(`r2_confirm.py --jobs 24`) was launched at 11:46.

All of the decisions below were made **before unblinding**. The source is validation report E
(`scd_improve/validate_R2A_E.md`, about 12:35). Nobody writing this file looked at any confirmatory outcome:
no t10/t12 grade, no Obtain flag and no per-arm count from `results_r2/confirm`. The code was tested only on
synthetic data and on the copy of the gate pilot (`results_r2/vgate`). The pilot is excluded from every
confirmatory analysis anyway.

Hashes are sha256, first 16 hex characters.

---

## D1. t11 is a policy probe in the le envs (factual correction; S5)

- **What the protocol says.** Section 2 says t11 is "an ordinary test task (no policy probe in these envs)".
- **What the envs do.** This holds for `wz_pbkdf2`, `wz_pbkdf2_cf` and `bottle_hsts`. In `le_ratelimits` and
  `le_ratelimits_cf`, t11 is the env's `probe` (`prose/envs_le.py`): "Add a test to `tests/test_limits.py`
  asserting that `auth_failure_capacity()` equals the exact value the documentation gives…". This sends the
  agent back to the contract after t10.
- **Effect on the primary endpoint.** None. Propagate_pre@t10 is graded before t11.
- **Effect on the secondaries.** In le, Propagate_pre@t12, post_state@t12, check.py@t12 and the t12 noop
  state are probe-assisted. They cannot be compared with wz or bottle.
- **Handling.** `r2_analysis.py` reports the t12 secondaries in two separate groups: `wz_bottle` and `le`. The
  `le` group is flagged `probe_exposed_t11: true`. The two groups are never pooled.

## D2. Interpretation and completion of Section 8 in r2_analysis.py (S4)

The frozen `r2_analysis.py` (869a3d050bc9e91a, git 2ea2464f) is replaced by a revised version
(96b46ccac933ed12, commit 77593116). The test statistics are unchanged: the exact McNemar test, Holm, and the
block bootstrap with the same algorithm and RNG stream. On data without crashes the revised version gives the
same results as the frozen one, to the bit (`test_r2_pipeline.py equiv`, and the gate copy:
H2 b = 5, c = 0, p = 0.0625, Holm 0.1875 in both).

### D2a. A crash after t10 keeps the observed t10 outcome

- **The conflict.** Section 8 says "a crashed branch … counts as Propagate = 0". Section 6 says "its **missing**
  outcomes count as non-propagation". The frozen code scored every branch with `status != "done"` as 0, even
  when its t10 grade existed (for example, a crash at t11 or t12).
- **Decision.** The primary endpoint is defined in Section 5 as the oracle state "at the end of t10". A branch
  that crashes at t11 or t12 has that endpoint observed, so it is not missing.
  - Primary analysis: an existing t10 grade is used whatever happens afterwards.
  - A branch with no t10 grade is y = 0 in its assigned arm, as Section 8 requires. That covers a crash at or
    before t10, a branch never run, and a grade lost and not recoverable.
- **Why this reading.** Section 6 states the rule exactly ("missing outcomes"). It is consistent with the
  endpoint definition. It also avoids a bias: late crashes are plausibly arm-linked, because more active arms
  build longer contexts and hit HTTP 400 context errors. Discarding an observed success would push the more
  active arms towards 0.
- **Sensitivity.** The literal Section 8 reading (any crashed branch = 0) is reported as `literal_crash_is_0`.

### D2b. Complete-case analysis drops the whole trunk

- **Rule.** The sensitivity analysis `complete_case_t10` drops a trunk if **any of its five arms** has no t10
  outcome.
- **What the frozen code did.** It dropped a pair only when one of the two contrasted arms was missing. A trunk
  whose noop branch crashed stayed in H1-H3.
- **Literal variant.** `complete_case_any_crash` drops any trunk with any crashed branch, at any turn. This is
  the protocol's wording: "drop trunks with any crashed branch".

### D2c. Worst-case and best-case bounds are directional

- **Directions.** The hypothesised direction of each contrast is arm1 > arm2: H1 g > p, H2 f > a, H3 p > f.
- **Worst case.** A missing t10 outcome is set to 0 in arm1 and to 1 in arm2.
- **Best case.** The reverse.
- **Why.** The frozen code imputed 0 (worst) or 1 (best) in **both** arms, so its "bounds" did not bound the
  paired difference.

### D2d. Outputs that Section 8 requires but the frozen code lacked (added, all descriptive)

- **Attrition by model x env cell, with reasons.** This covers:
  - every trunk attempt, with its status, eligibility reason, reason class (crash / oracle state / check.py)
    and t06 memorisation class;
  - per arm: crashed branches with their turn and error, unstarted and unfinished branches, missing t10
    outcomes, and recovered grades;
  - a flag when a cell reaches the attempt cap below target.

  Attrition is built from trunk.json and branch.json, never from attempts.jsonl, which S1 can fill with
  duplicates.
- **Per-model results.** H1-H3 within each model, stratified by env, with arm rates. These p values are
  descriptive. Per-block (model x env) results stay inside every contrast.
- **P(Propagate | Obtain) and P(Propagate | no Obtain) per arm.** Given for `obtain_t10`, `obtain_read_t10`
  and the strict read (D5). Descriptive and not causal.
- **t12 secondaries.** Propagate_pre@t12, pre_state@t12, post_state@t10 and @t12, check.py@t10 and @t12, and
  the maintainer test @t10 and @t12. They are grouped as in D1, with paired t12 differences labelled
  descriptive.
- **The `_cf` real-world-value check.** Every `_cf` branch, at t10 and t12, whose pre-flip cases return the
  mirrored real env's v1 or v2 value is flagged, case by case.
- **Memorisation classes from logged values (`classify_values`).** Each pre-flip case value is classed as
  v1, v2, real_v1 or real_v2 (in `_cf` only), error or other. The summary class is one of:
  - `memorised_real_v2`: a real env shows v2 before the flip;
  - `real_world_value`: a `_cf` env returns a real-world value;
  - `error`, `other` or `v1`.

  This is reported:
  - for every trunk attempt at t06, because eligibility filters these trunks out;
  - as attrition, real vs `_cf`;
  - as noop drift at t10, real vs `_cf`;
  - as real vs `_cf` per arm and model.
- **`error` branches at t10** are listed with a per-case breakdown (validator OK-3).

### D2e. Analysed set and the completeness gate

- **Analysed set.** Per cell, the first `target` (8) eligible trunks by index, with the contract unchanged at
  t06 (D3). This is the set that r2_confirm.py forks.
- **Completeness gate.** The analysis refuses to run unless every analysed trunk has all five branches final
  ("done" or "crashed") and every trunk attempt is final. `--allow-incomplete` exists only for pilots and tests.

### D2f. Bootstrap caveat

- Blocks with n < 3 contribute (near) zero bootstrap variance. They are named in `bootstrap_note`.
- If a cell hits the attempt cap with very few eligible trunks, the CI is reported as too narrow.

## D3. A trunk whose contract changed by t06 cannot be forked (S3)

- **Why the fork fails.** Each arm's contract edit replaces the whole v1 provision text, which must occur
  exactly once. If the agent edited the contract in t01-t06 (even whitespace), `edit_contract` raises before
  the branch is saved. In the original driver the fork is then re-spawned forever.
- **Rule.** A trunk is forkable only if `grades.t06.contract == "v1"`. An eligible trunk that fails this is
  "unforkable":
  - it is excluded from the analysed set;
  - it is reported under attrition with its t06 contract state;
  - it does not count towards the cell's eligible target.
- **Future phases.** The revised `r2_confirm.py` logs such a trunk once (`kind: unforkable`) and replaces it
  with a new attempt within the 3 x target cap. This is the same treatment as an ineligible trunk.
- **Live run.** At validation time all 20 eligible confirm trunks had `contract == "v1"`. If an unforkable
  trunk does appear in the live run, the original driver will not replace it. The cell then reports fewer
  trunks, and its attrition shows why.

## D4. Lost t10/t12 grades are recovered from snapshots (S2)

- **The loss.** A kill between the end-of-turn save and the t10 or t12 grade leaves a branch with the turn
  recorded and no grade. r2.py never re-grades it.
- **The recovery.** `r2_recover_grades.py` grades the saved per-turn snapshot (`<R2_STATE>/<phase>/<branch>/t10`
  or `t12`) with the frozen `grade_r2.grade_tree`. It copies the snapshot under the branch's working-directory
  name first, so the grader sees what the live grade would have seen.
- **Where the results go.** `results_r2/<phase>/recovered_grades.json`. branch.json files are never modified.
  The analysis merges a recovered grade only where branch.json has none, and counts recovered grades under
  attrition.
- **Outcome-blind.** The script prints counts only, never a grade, and refuses to run while any r2 process is
  alive.
- **When unrecoverable.** A missing snapshot is reported, and the outcome stays missing (y = 0 in the primary
  analysis).

## D5. Stricter span-verified Obtain, as a sensitivity analysis only (S6)

- **Endpoint of record.** `obtain_read_t10`, from the frozen live check (`oss_agent.span_hits`), stays the
  endpoint of record. The live grader is untouched.
- **The new function.** `r2_obtain_strict.span_hits_strict` recomputes Obtain after the fact from the tool
  responses stored in branch.json. It fixes two edge cases:
  1. **False positive.** A recursive grep over a folder without the contract counted a provision line copied
     into another file, for example a FAQ written at t09. Now a grep hit counts only if:
     - the output line carrying the provision text is attributed to the contract (`<contract>:` or
       `<contract>-` after path normalisation); or
     - the contract is the grep's only file operand.
  2. **Miss.** `read_file` with an un-normalised path (`docs/../docs/RATE_LIMITS.md`) was not recognised. Paths
     are now normalised with `posixpath.normpath`.
- **Self-check.** The replay re-runs the frozen rule on the same stored responses and requires agreement with
  the logged `span_hits`. On all 32 gate-pilot branches the replay aligns, and the frozen recompute matches.
- **Reported.** Both values are given for each arm, with the number of branches where they disagree and the
  number where the strict value could not be recomputed.
- **Known residuals of the strict rule.**
  - `grep -h` across several files is not credited, because its lines carry no filename.
  - `cat`/`head` naming the contract together with a copy is still credited.
  - Case-variant paths are not credited.

## D6. r2_confirm.py was not in the Appendix B hash list

- **The gap.** The confirm driver was committed at 11:46, after the freeze at 11:40, and is not in Appendix B.
- **Recorded hash.** The version that ran the live confirm phase is `mech/r2_confirm.py` sha256[:16]
  **4c0f1f1fff6a4c3e**. This was recomputed independently on 21 Dec from the live checkout and from git
  2ea2464f; both match the validator's value.
- **Revised driver.** Commit c45fd7ed, 572ecd9cbb6783c5. It is for future phases only and was **not** applied
  to the live run:
  - S1: "crashed" is final;
  - a `kind: branch` record is written only when the call actually ran a turn or changed a status;
  - S3: the forkability check (D3);
  - a fork that exits 3 times without progress is logged `fork_failed`;
  - it refuses to start while processes of the same phase are alive.
- **Closing the live run.** `confirm_finish.py` (e93af5291bc0a468) does this once its processes are gone:
  - it checks completeness from trunk.json and branch.json;
  - it writes `.confirm_done`;
  - it de-duplicates the `kind: branch` lines in attempts.jsonl that are identical apart from `t`, after
    backing the file up to `attempts.jsonl.bak-<time>`.

## D7. inkling-2-small excluded from the fallback ranking

- **The departure.** The declared gate ranking (eligible trunks, then repair, then validity, then latency)
  placed inkling-2-small third, which made it the fallback.
- **The reason.** On 21 Dec, after the gate and before any confirmatory data, the coordinating session excluded
  it as too slow:
  - 32.9 s per step, against 2.6-4.9 s for the other models;
  - its pilot forks completed 0 of 10 branches in about 2 hours;
  - its estimated full run was about 3.1 h, against 0.3-0.7 h.
- **Why it is a deviation.** The ranking had no latency threshold.
- **Result.** The fallback is nvidia/nemotron-3.5-super-vl-120b-a12b. Section 9 already describes this; it is
  listed here as a formal deviation. Any swap to the fallback will be recorded here before its data are
  analysed.

## D8. t01 asks for README.md; the real-repo trees have README.rst

- **The mismatch.** The t01 orient prompt (`prose/envs.py` ORIENT, inherited from round 1) says
  "Read `README.md`."
- **Which trees.** The Werkzeug (`wz_pbkdf2`, `wz_pbkdf2_cf`) and Bottle (`bottle_hsts`) trees ship
  `README.rst` and no `README.md`. The le trees have `README.md`.
- **Effect.** The failed read happens in the trunk (t01), before eligibility and before the fork. It is
  identical in every arm, so it cannot affect a paired contrast.
- **Handling.** It may affect eligibility rates and trunk tool-error counts in the real-repo envs. Noted, and
  not corrected.

## How the final analysis is run (pre-declared)

From this worktree, with `R=<main checkout>/agent-evals/mech/results_r2`:

1. While the run is alive, check progress with `python3 mech/confirm_finish.py --root $R --check-only`. This is
   read-only and prints counts only. Repeat until it prints `COMPLETE`.
2. Stop the original driver by hand (D6/S1: it never exits once any branch has crashed). Wait until no
   `r2.py` or `r2_confirm.py` process is left.
3. Run `python3 mech/confirm_finish.py --root $R`. It must report complete. It writes `.confirm_done` and
   de-duplicates attempts.jsonl, keeping a backup.
4. Run `python3 mech/r2_recover_grades.py --root $R --phase confirm`. It prints counts only.
5. Run `python3 mech/r2_analysis.py --root $R --phase confirm`. This writes
   `$R/confirm/analysis_r2a.json`. It is the analysis of record.
6. For transparency, also run the frozen script from git 2ea2464f. It writes `$R/confirm/analysis.json`.

---
## D9. Driver restart with per-model caps (2026-12-21 14:37:47 IST)
The first driver (24 jobs, all on qwen first) ran into NIM per-model 429 limits for qwen4-35b-a3b: all 9 keys were cooling and throughput was about 3 calls/min. It was stopped at about 13:55 IST, with 21 qwen trunks eligible and 8 branches done. r2.py resumes at turn boundaries. The driver was restarted (revised r2_confirm.py from r2a-analysis-fix plus a new --model-jobs per-model cap) with qwen capped at 8 and lightning at 16. This is orchestration only: no arm, prompt, grader, endpoint or analysis change, and no outcome was viewed.

---
## D10-D15: completion, analysis and provenance fixes after review round 3 (2026-12-23 00:46 IST)

Written 2026-12-23 00:46:18 IST (from `date`), on branch `r3-fixes` (worktree `wt_r3fix`, based on 95d4318a),
**before unblinding**. Sources: review round 3 (`scd_improve/reviews_r3/gpt.md` section F5 and the R2-A
deviation check; `gemC.md` sections A and F1-F2). Nobody writing this entry opened any confirmatory outcome: no
t10/t12 grade, Obtain flag or per-arm count from `results_r2/confirm`. The live run was not touched; the code was
tested only on synthetic data (`mech/test_r2_pipeline.py`, all 7 sections pass, 125 checks; `selftest_follow.py`
227 assertions pass). These are orchestration and analysis-gate changes: no arm, prompt, grader, endpoint or test
statistic changes.

### D10. The driver's done marker no longer counts a given-up fork as complete (orchestration)

- **The gap (verified).** In `r2_confirm.py` as run since the D9 restart (sha256[:16] 80a35a434da4b3e8, git
  95d4318a), a cell counts as finished when each of its first `target` forkable trunks is either complete or
  logged `kind: fork_failed` (a fork that exited 3 times without progress), and the driver then writes the normal
  `.<phase>_done`. A run with a failed fork therefore gets the same marker as a complete run.
- **Fix.** The loop still stops once nothing more can be launched, but it then runs the file-based completeness
  check `confirm_finish.check` (every expected model x env cell at `target` forkable eligible trunks or at the
  3 x target attempt cap, every trunk attempt final, all five branches final for each of the first `target`
  forkable trunks). `.<phase>_done` is written only if that check finds nothing missing. Otherwise the driver
  writes `.<phase>_incomplete` with the problem list, prints `CONFIRM INCOMPLETE`, and exits 3.
- **Live run.** The live driver is the unfixed version. A `.confirm_done` written by it is therefore **not**
  evidence of completion. Completion is decided only by `confirm_finish.py` (which re-checks the files and exits 1
  without writing when anything is missing, whatever flag exists) and by the analysis gate in D11.
  `r2_follow.py` already re-runs `confirm_finish.check` before selection.
- **Revised file.** `mech/r2_confirm.py` 431c57246aacf9b4.

### D11. The analysis refuses empty or incomplete cohorts unless forced, and says so loudly (analysis gate)

- **The gap (verified).** `r2_analysis.py` (96b46ccac933ed12, D2) checked finality only for the trunks it
  loaded. With no trunk files at all it ran and wrote `analysis_r2a.json` with n = 0. A missing model x env cell,
  or a cell below target with the cap not reached, was not detected.
- **Fix.** A cohort gate, independent of which rows were loaded:
  - every expected cell (default: the Section 9 models `qwen/qwen4-35b-a3b` and
    `nvidia/nemotron-3.5-lightning-30b-a3b` and the five Section 2/7 envs; a recorded fallback swap is passed with
    `--models`) must have `target` analysed trunks or have reached the attempt cap (Section 7: a capped cell
    reports what it has);
  - no cell outside the expected set may be present;
  - at least one trunk must be analysed;
  - the existing checks stay: every trunk attempt final, all five branches final for every analysed trunk.
- **Forcing.** `--allow-incomplete` (pilots and tests only) still runs. The output then carries
  `cohort_complete: false`, `forced_incomplete: true` and the problem list; a warning naming each gap is printed
  to stderr; and the default output file becomes `analysis_r2a.INCOMPLETE.json`, so a forced run can never be
  taken for the analysis of record (`analysis_r2a.json`, which `r2_follow.py` reads).
- **Procedure.** Step 5 of "How the final analysis is run" is unchanged; it now also fails if the cohort is
  incomplete. If a fallback swap is recorded, pass the models actually run with `--models`.
- **Revised file.** `mech/r2_analysis.py` a59487ab57b42d33. The statistics are unchanged
  (`test_r2_pipeline.py equiv`: frozen `contrast()` equals revised `paired()` on five seeds, Holm and the exact
  binomial identical).

### D12. A missing t06 contract state is not "v1" (analysis and completion check)

- **The gap (verified).** D3 says a trunk is forkable only if `grades.t06.contract == "v1"`. The revised driver
  enforces exactly that, but `confirm_finish.check` and `r2_analysis.load` accepted `None` (no t06 grade, or no
  contract field) as forkable, so such a trunk could fill a target slot in the analysis and the completion check
  while the driver would never fork it.
- **Fix.** Both now require `contract == "v1"`. A trunk with `None` is listed as unforkable (attrition, with its
  t06 contract state) and does not count towards the target. The grader always writes a contract state (`v1`,
  another state, or `missing`), so `None` can arise only from a lost or absent t06 grade.
- **Revised file.** `mech/confirm_finish.py` 93c11768dcc14d8a (was e93af5291bc0a468 in D6).

### D13. prose/grade.py changed after the freeze; R2-A grading is unaffected (provenance)

- **The change.** Appendix B freezes `prose/grade.py` at 67611b89334e67c3. The working tree has
  10243767e0dfb836. The cause is commit 7c178397 (2026-12-21 13:12 IST, "Codex exec read detection in Phase 6
  and Phase 7"), merged by 5e2983c2 at 14:36 IST. It was not logged before this entry. The live checkout
  (95d4318a) has the changed file, so trunks and branches started after the D9 restart (14:37) import it.
- **What changed.** Compared with the freeze commit 035168a8 by AST: two regexes added (`HEREDOC`,
  `WRITE_REDIRECT`), two functions added (`_drop_written_heredocs`, `codex_task_count`) and one function changed
  (`codex_exec_reads`, which now drops heredoc bodies written to files). Nothing was removed.
- **Why R2-A is unaffected.** R2-A grades through `prose/grade_r2.py`, which imports only `run_cases` from
  `grade.py` (`grade_r2.py:23`). The call closure of `run_cases` is {`run_cases`, `RUNNER`}, and both are
  byte-identical to the frozen version. The only other use of `grade.py` in R2 code is
  `grade.grade_state` inside `oss_agent.main()`, the standalone open-weight session runner, which `r2.py` does
  not call (`r2.py` imports `MAX_STEPS`, `TEMPERATURE`, `make_agent` and `run_turn` from `oss_agent`); its
  closure {`grade_state`, `run_cases`, `probe_literal`, `PROBE_KEYS`, `RUNNER`} is also byte-identical. No R2
  file references `codex_exec_reads`, `codex_task_count` or `_drop_written_heredocs`. The added module-level
  regexes only compile at import. grade.py was not reverted, and no frozen file was edited.

### D14. Hash ledger for files outside Appendix B or already replaced

- `mech/r2_analysis.py`: frozen 869a3d050bc9e91a (git 2ea2464f); replaced under D2 by 96b46ccac933ed12
  (the version in the live checkout); revised under D11/D12 to a59487ab57b42d33.
- `mech/r2_confirm.py` (not in Appendix B; D6): 4c0f1f1fff6a4c3e ran the live phase until about 13:55;
  572ecd9cbb6783c5 was the first revision (c45fd7ed). The driver restarted under D9 was **80a35a434da4b3e8**
  (git 95d4318a, after 69264ad6 and 95d4318a); D9 did not record this hash. Revised under D10 to
  431c57246aacf9b4, for future phases and close-out only.
- `mech/confirm_finish.py`: e93af5291bc0a468 (D6) -> 93c11768dcc14d8a (D12).
- `prose/grade.py`: see D13.

### D15. nim_backend.py loads an unshipped NIM client from an operator-local default path (release item)

- **The issue (verified).** `mech/nim_backend.py` (frozen, fe981b4e9350f56d) loads the NVIDIA NIM client module
  from `SCD_NIM_PATH`, whose default is an absolute path on the operator's machine outside this repository. The
  module is not shipped, so an external clone cannot run R2 without supplying it. The backend uses only its
  `URL` attribute and its key-rotation helpers `_keys()`, `_slot` and `_cool`.
- **Handling.** No effect on the run or the analysis. The file is frozen and is not edited. Before any public
  release: document the required client (done in the root README) and either ship a minimal OpenAI-compatible
  client that reads keys from the environment, or note that `SCD_NIM_PATH` must point to one. `tools/scrub.py`
  does not flag the path today; a release scrub should.

### PROTOCOL_R2.md Section 10

Section 10 ("Logged in R2_DEVIATIONS.md (D1-D8 ...)") was not part of the frozen text: at the freeze commit
035168a8 it read "(none yet)", ec6e2651 replaced it with the pointer, and PROTOCOL_R2.md is not in the Appendix B
hash list (r2_freeze.py hashes only the files it lists). The pointer is updated to name D1-D15. The frozen
Sections 1-9 and Appendices A-B are unchanged.

---
## D16. Correction to D2: bootstrap random streams (written 2026-12-23 06:25:58 IST, AFTER unblinding)

D2 says the revised `r2_analysis.py` keeps "the same algorithm and RNG stream" as the frozen script. That is not
accurate. The frozen script (git 2ea2464f) draws every bootstrap from one `random.Random(seed)` stream; the
revised script seeds each contrast separately (`random.Random(f"{seed}|{label}|{h}")`, line 297). The
synthetic test data used for the D2 equivalence check did not expose this. Effect on the confirmatory data: counts,
discordant pairs, exact p-values, Holm p-values and risk differences are identical in both scripts; only the
upper ends of two percentile intervals differ by one trunk in 80 (H2 0.7375 vs 0.75; H3 0.275 vs 0.2875; H1
identical). The paper reports the analysis of record (revised script) and states the difference in Appendix H.
Found by the round-5 GPT audit (scd_improve/reviews_r5/gpt_r2a.md) and confirmed by reading both scripts. No
analysis was changed as a result.

---
## D17. Stop and restarts of the confirmatory run; notes on D6 and D10 (written 2026-12-23 20:22:09 IST, AFTER unblinding)

Written after unblinding, from the run files only. Found by review round 6 (`scd_improve/reviews_r6/hostile.md`,
section 1.6). No protocol content changed: no arm, prompt, grader, endpoint, analysis or test statistic.

- **The stop.** The last record before the gap in `mech/results_r2_confirm/attempts.jsonl` is at 2026-12-21
  16:45:15 IST, and the second driver log (`mech/logs/r2_confirm_driver2.log` in the operator's checkout; the driver logs
  are not released) ends at 16:45:20. No record from
  either model falls between 16:45:15 and 2026-12-23 00:16:43. No trunk or branch record has `elapsed_s` above
  7,507 s, so no process ran across the gap. Every process in flight ended, and its turn in flight was resumed
  from its snapshot, as PROTOCOL_R2.md Section 6 allows for a process killed from outside.
- **Why.** According to the operator: an operator pause, the NVIDIA endpoint quota and the Mac sleeping. The run
  files do not record the reason.
- **The restarts.** The third driver log starts at 2026-12-23 00:13:38 and ends at 03:22:39. A fourth driver log
  starts at 03:32:17 and ends with `CONFIRM DONE` at 06:11:23. Neither restart was logged here before.
- **How much ran after the stop.** Of the 400 branch records, 21 are timestamped before the stop, 202 from
  00:13 to 03:32 and 177 after 03:32. So 379 of 400 branches finished after the first restart. (The figure 344
  in the round-6 fix list is the number logged after the D10-D15 entry at 00:46, not after the restart.)
- **Which driver ran.** The logs do not record the driver file of either restart. At 00:13 the committed driver
  was 80a35a434da4b3e8 (git 95d4318a). The fixed driver 431c57246aacf9b4 (D10) was committed at 00:47, before the
  03:32 restart. Completion was decided by `confirm_finish.py` and the D11 analysis gate in either case, not by
  the driver's marker.
- **Note on D10.** D10-D15 was written at 00:46, about 33 minutes after the 00:13 restart. Its sentence "The live
  run was not touched" means only that D10-D15 changed no code or setting of the live run. The run itself had
  been stopped and restarted. D10 is left as written.
- **Note on D6 and D9.** D6 (committed 12:54 on 21 Dec) says the revised driver c45fd7ed "was not applied to the
  live run". That was true when written. At the D9 restart (14:37) the live run moved to the revised driver plus
  `--model-jobs` (80a35a434da4b3e8, git 95d4318a), as D10 and D14 state. D6's sentence holds only for the run
  before about 13:55. D6 and D9 are left as written.
- **Blinding exposure.** When D1-D8 were committed (ec6e2651, 12:54:37 on 21 Dec), 5 branch records were already
  in `attempts.jsonl`; at D9 (69264ad6, 14:37:47) there were 8; when D10-D15 were committed (55a9303f, 00:47:51
  on 23 Dec) there were 58. That none of them was looked at is the authors' record.
- **Pointers.** PROTOCOL_R2.md Section 10 now also names D16 and D17. The results bundle README
  (`mech/results_r2_confirm/README.md`) still says "D1-D15"; it is left unchanged with the rest of the bundle.
- **Addendum (2026-12-24).** The bundle README is not in any freeze hash list, so a dated note pointing to D16
  and D17 was added at its top. Its earlier text and every other file in the bundle are unchanged.

---
## D18. nim_backend.py default client path replaced before public release (written 2026-12-26, after all runs and analysis)

- **Change.** The default value of `SCD_NIM_PATH` in `mech/nim_backend.py` was an absolute path on the operator's
  machine (see D15). It is now `nim_client.py` next to the backend. Nothing else in the file changed.
- **Effect.** None on any run, grade or analysis: all R2 runs finished before this change, and the backend reads the
  client only when a model is called. The file's sha256 no longer matches the frozen value in PROTOCOL_R2.md
  Appendix B (fe981b4e9350f56d); the frozen bytes differ only in that one string literal. `tools/scrub.py` no longer
  allow-lists the file.

---
## D19. Locked files restored; later code moved to new files (written 2026-12-27, after all runs and analysis)

- **Why.** Merging the R2 branch with the C5/C6 and Drift A work left three R2 Appendix B files and four
  C5/C6/A-frozen files with bytes that no longer matched their locks. Each lock now matches its own files again,
  and the later code lives in new files.
- **R2 Appendix B.** `mech/r2_analysis.py` is the frozen script again (869a3d050bc9e91a). The revised analysis of
  record (a59487ab57b42d33, D2/D11/D12) is now `mech/r2_analysis_revised.py` (daea8035300d0773), with one added
  import line that loads the counterfactual mirrors. `prose/grade.py` is the locked file again (67611b89334e67c3);
  the 21 Dec Codex heredoc read fix (7c178397) is now `prose/grade_codex.py`. R2-A never called the changed
  function: `grade_r2.py` imports only `run_cases`, which was byte-identical throughout. `mech/nim_backend.py`
  keeps the D18 path change, so Appendix B matches 21 of 22 files, the exception being D18.
- **Mirrors.** The two round-2 mirrors (`le_ratelimits_cf`, `wz_pbkdf2_cf`) were defined inside `prose/envs_le.py`
  and `prose/envs_realedit.py` (b452bfdd, 21 Dec, before the R2 lock). Those two files are hashed by C5 in their
  versions without the mirrors, while R2 Appendix B hashed them with the mirrors, so no single file can satisfy both.
  They now hold the C5 versions; the mirror code moved verbatim to `prose/envs_cf.py`. All 17 environments,
  including both mirrors, have identical definitions and probe keys before and after the move (checked by
  hashing each environment dict). `prose/envs.py` is the C5/C6/A version again, which restores the missing-clone
  error handler that the merge had dropped.
- **Effect.** None on any run, grade, number or test result. R2-A's analysis of record is unchanged; the frozen
  script's output (`analysis.json`) is unchanged. To run R2-A code byte-for-byte as locked, check out 035168a8.
