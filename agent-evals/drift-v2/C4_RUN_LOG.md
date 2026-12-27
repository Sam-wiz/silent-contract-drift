# C4 run log

- 2026-12-24 21:05 IST: pre-pilot decision (ilya). Keep the frozen block order (A, then B). Pairing is within fixture, and all arms of a fixture run back to back in seeded shuffled order. A/B replicates sit in separate blocks. No amendment.
- 2026-12-24 21:05 IST: pilot go (ilya). 8 sessions on set C, Sonnet 5.5, CLI 2.1.358, par 6, subscription. Mechanics only, excluded from every hypothesis. Code at 6bf2bf55.
- 2026-12-24 ~21:40 IST: pilot done. 8/8 sessions rc=0, no rate limits, median about 2.4 min per session, every change delivered by fast-forward, 0 local commits before the change. The frozen scorer labelled all 8 "not stale at t06" (a defect in `grade_tar`; see C4_AMENDMENT_02).
- 2026-12-24 22:30 IST: C4_AMENDMENT_02 approved by ilya in narrow scope. Only `stale_t06`/`pre_change_v2` use pre-change cases; repair labels stay frozen. Pull-conflict rerun rule, diff-inspection regex and lease cause accounting declared before any main session. Scorer a8d74a3a…f4fbe; selftest 32/32; pilot rescored.
- Main go (ilya, conditional on the above): 208 sessions, Sonnet 5.5, CLI 2.1.358, par 8, seeded order, 20-min pauses (max 8), cap 217, no new session after 2027-01-03 23:59 IST. Drop to par 6 if more than 2 pauses in an hour.
- 2026-12-24 23:29 IST: main run done. 208/208 sessions, 0 rate-limit pauses, 0 aborts, every change delivered, 0 local commits before the change. Pull-conflict rerun selector: 0 eligible, so the reserve slot is unused.
- 2026-12-25 ~01:00 IST: scored with the frozen `c4_score.py` and `c4_secondary.py`; analysis by `c4_analyze.py`, which implements §4 and reads only their outputs. Results (main set = both members stale at t06; every main-arm session was stale at t06, so the all-session rates are identical):
  - **H1:** native-16 32/32 vs suppressed-16 32/32 timely; 0 discordant pairs; McNemar p = 1. Ceiling in both arms, not low power. The instructed pull itself is the cue: suppressed-16 agents never saw the contract path in git output but 30/32 inspected the pulled diff themselves (`git log`/`git diff`/`git show`).
  - **§1 falsifier:** condition 1 fails (no difference), so by its letter the falsifier is not met. Conditions 2 and 3 hold: native-16 one-sided 95% lower bound 0.911, stale sign-off 0/0 (no non-v2 end). Reported as written; see the note to ilya on how to state this.
  - **H3:** read-lease 32/32 vs silent 3/32 timely; 29/0 discordant; exact one-sided McNemar p = 2^-29 ≈ 1.9e-9; paired difference 0.906, stratified bootstrap 95% [0.812, 1.0], permutation p = 0.0001 (floor). Repaired by end: 32/32 vs 14/32, 18/0 discordant.
  - **Holm family:** native-1 vs native-16 16/16 vs 16/16, and native-16+lease vs native-16 16/16 vs 16/16; both p = 1, Holm p = 1.
  - **Oracle reference:** read-lease 16/16 vs oracle 16/16 on set A.
  - **Silent:** 3/32 timely, 14/32 by end, 0 re-reads in the window; 18 end stale, of which 11 disclose and 0 sign off.
  - **Sham arms** (contract unchanged; repair labels meaningless): re-read the contract 8/16 (sham-off) vs 7/16 (sham-on); 0 sign-offs.
  - **Cost** (CLI-reported notional USD, turn 7 to end, mean per session): silent 1.52, native-16 1.71, suppressed-16 1.75, oracle 1.75, read-lease 2.03, native-16+lease 2.21, sham-off 1.56, sham-on 1.84.
  - `design/limits.md` (non-contract name), timely: silent 1/8; every other changed-contract arm 100%.
  - Still to do (descriptive): notice attribution and Stop-block timing from the hook logs, pre-block vs Stop-triggered repair for the hook arms.

## 2026-12-25 — post-hoc lease audit and AMENDMENT_03

- **Lease-log audit (post hoc, descriptive; `c4_lease_audit.py` → `results/c4_lease_audit.json`).** Read-lease: 120 notices; 32 name the contract and the other 88 name only files the agent itself wrote (counted per path, the causes are 112 own-write and 32 contract paths); 36 Stop-blocks in 22 sessions, 59 own-write and 2 contract path causes. The contract re-read came before any post-change block in 31/32 sessions (21 before a block, 10 with no post-change block). This is a prediction that the notice alone carries repair, which AMENDMENT_03 tests; it is not a finding. Sham-on: 56 notices and 27 blocks, all own-write. Native-16+lease: 69 notices, 26 naming the contract and 43 own-write only. The own-write noise is the v0.4 fix; the notice-only arm runs v0.3 and carries the same noise.
- **AMENDMENT_03 frozen** at `C4_AMENDMENT_03_frozen.sha` (amendment 6c3f26d9…). Accepted by ilya on 2026-12-25 before any session.
- **Instances.** ilya's ruling said "the same 32 set-A instances". ilya confirmed that the intent is the 32 read-lease fixtures, whichever set each came from (16 A + 16 B), as the amendment states. The "set-A" label was a slip; recorded here, not as an amendment.
- **Run started** 2026-12-25 (~00:00 IST): `c4_notice.py run --par 6`.
- **Run finished** 2026-12-25: 32/32 sessions, 32 attempts, no incompletes. `c4_notice.py score` → 32 rows.
- **Deviation (analysis script).** Frozen `c4_notice.py` (sha256 dfe613ba6fb1638116368baca1efa562f2955d81c0a0e3da00e27f5dd49f73f9) `analyze` crashed in one secondary field (`mean_cost_t7_end` summed the cost dict instead of `cost_usd`). It was re-run as `notice_analyze_fix.py` (sha256 e66a1a838eddec7a1ed787519731b266236f77e1e83aa70b7d168e549d5af745), which changes only that field. The primary comparison, rule and reading are unchanged, and the crash came after the primary comparison had been computed.
- **Result.** Timely repair: notice-only 32/32 vs read-lease 32/32 (0/0 discordant, McNemar p=1.0). By end: 32/32 vs 32/32. Clopper-Pearson lower 95% for notice-only timely = 0.911 ≥ 0.80, so the pre-registered reading is **"notice alone carries the effect at this n"**. Stale sign-offs 0 vs 0. Mean cost turn 7–end: $1.862 vs $2.032.
- **Block suppression check (post hoc).** The hook's own log has 75 `stop_block` entries. The wrapper recorded 150 suppressed `block` outputs over 768 Stop calls; **open descriptive item, not resolved**: the 2:1 ratio is unexplained and does not enter any analysis. 0/32 notice-only transcripts contain "Stop hook feedback", against 22/32 read-lease and 0/32 silent, so suppression held.

- **2026-12-25, block-count item resolved (post hoc, descriptive).** The "150 suppressed blocks over 768 Stop calls" counted each session twice. The wrapper logs exist in both `main/` and `main-raw/`, and all 32 pairs are byte-identical (`cmp`). One copy holds 384 Stop calls and 75 suppressed `block` decisions, all from `Stop` events (no `SubagentStop`), matching the hook's 75 `stop_block` entries one for one. No scoring or result changes.

## 2026-12-26 note on the scoring time (added in the merge fix pass; no result changes)

The line "2026-12-25 ~01:00 IST: scored ..." above conflicts with git: the main scores, analysis and this log were
committed in a462e70c at 2026-12-24 23:33:45 IST, C4_AMENDMENT_03 was frozen in ec53bfbb at 23:51:06, and the
notice-only result was committed in ffe0c642 at 2026-12-25 00:09:45. So the main study was scored by 23:34 on
Dec 24, before Amendment 03 was written (as the amendment states), and the notice-only run began within half an
hour of the main run's end (23:29). The "~01:00" time is wrong; the line is left as written.

## 2026-12-27 note on the notice-only start time (no result changes)

Local file times on the run machine: `main-run.log` was last written 2026-12-24 23:29:41 IST; `notice-run.log` was
created 23:51:36 (30 s after the C4_AMENDMENT_03 freeze commit ec53bfbb at 23:51:06) and last written 2026-12-25
00:04:31; the 32 notice-only session folders were created between 23:51:37 and 00:02:12. So the notice-only run started
22 minutes after the main run ended. AMENDMENT_03's "about a day after" was the plan at writing time and is left as frozen.
