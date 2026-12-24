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
