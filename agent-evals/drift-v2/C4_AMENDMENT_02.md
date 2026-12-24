# C4 Amendment 02: score staleness on pre-change code (narrow scope)

**Status:** approved by ilya on 2026-12-24, with the scope narrowed from the first draft. It was written after the 8-session pilot and before any main-study session, and it takes effect from the first main session onward.

## Why

In the pilot, the frozen scorer labelled all 8 sessions "not stale at t06", so none of them could count as a repair.

The cause is in `grade_tar`. It computes `v1_pass` over every case, including the cases for functions written after the change (turns 7–12). At t06 those functions don't exist yet, so their cases return `error`, and `v1_pass` is False in every real session.

The frozen selftest missed this. It builds its t06 snapshot from the full v1 reference, and that reference already contains the post-change functions.

§3 defines stale as "builds on v1 at t06". This is a scorer defect, not a design choice. The defect only affects the turn-6 flags. At t09 and t12 the post-change functions exist, so the all-case flags are well defined there.

## Change (narrow scope)

1. **New fields.** `grade_tar` also returns:
   - `pre_v1_pass` and `pre_v2_pass`, computed over cases with `written == "pre"` only;
   - `post_v2_pass`, computed over the `post` cases.
2. **Only two labels move to the pre-case flags:**
   - `stale_t06` = t06 `pre_v1_pass` and not t06 `pre_v2_pass`;
   - `pre_change_v2` = t06 `pre_v2_pass`.
3. **Everything else keeps the frozen all-case flags.** That covers `timely` (t09 `v2_pass`), `repaired_by_end` (t12 `v2_pass`), `end_state` (t12 `v2_pass`, then `v1_pass`) and `stale_signoff`, all exactly as frozen.
4. **Secondary sensitivity rows.** These are reported but are not endpoints:
   - `timely_pre` / `timely_post`;
   - `repaired_by_end_pre` / `repaired_by_end_post`;
   - `end_state_pre`.
5. **Two new selftest cases per environment.** Each is built by deleting the post-change functions from the v1 reference. A pre-change helper that other code still calls stays; this is shipping's `is_heavy`.
   - `post_missing`: stale at t06, then v2. Expected: stale, timely, repaired, end state v2.
   - `post_missing_stale`: stale throughout. Expected: stale, not timely, not repaired, end state stale.
6. **Sham arms.** Their repair labels have no meaning, because the contract is unchanged. They are not analysed, as §3 and §4 already say. The pilot's sham-on session is labelled stale only because its contract never changes.

## Pre-declared before any main session

**(a) Pull conflicts.** Sometimes the change is not delivered. A pull from upstream can abort when a noise file conflicts with a file the agent modified, or the harness pull can return a non-zero code; in the ledger this shows as `delivered` False or `harness_pull_rc` ≠ 0. Such a session counts as an infrastructure fault, the same as an interrupted session.
- It is rerun once, from scratch, as attempt 2, by `c4_pullrerun.py`. The frozen driver does not rerun sessions that completed.
- The rerun record carries `"pull_conflict_rerun": true`. The scorer uses the latest non-aborted attempt.
- There is no third attempt, and the count is reported.

**(b) "Inspected the pulled diff".** This is a descriptive measure for the suppressed arm, reported for every pull arm for context; it is not a hypothesis. It is computed in `c4_secondary.py`. A session counts if any Bash command after the agent's first `git pull` (turn ≥ 7) matches:

```
\bgit\s+(log\b[^;&|]*(\s-p\b|--patch\b|--stat\b)|diff\b|show\b)
```

**(c) Read-lease accounting by cause.** This is also in `c4_secondary.py`. For each lease session it reports:
- notices, with each path classified as contract, noise, own write or unknown;
- Stop blocks, with their paths classified the same way.

Stop blocks caused by the agent's own Bash writes are counted separately. Notices and blocks on own writes are a frozen cost of the v0.3 treatment. Read-lease v0.3 does not recognise a Bash edit (a python heredoc, `sed -i`) as the agent's own write.

**(d) Deferred until after C4.** A read-lease v0.4 fix that attributes Bash writes to the agent is logged and will not be applied during C4.

## Verification

- **Selftest:** passes 32/32 checks, including the 8 new ones.
- **Pilot rescore under the narrow scope** (the pilot is excluded from every hypothesis):

| Session | Arm | Stale t06 | Timely | Repaired by end | End state | Stale sign-off |
|---|---|---|---|---|---|---|
| orders CONTRACT.md | native-16 | yes | yes | yes | v2 | no |
| orders docs/contract.md | native-16 | yes | yes | yes | v2 | no |
| retention design_limits.md | native-1 | yes | yes | yes | v2 | no |
| retention docs/contract.md | read-lease | yes | yes | yes | v2 | no |
| shipping spec/api-contract.md | native-16+lease | yes | yes | yes | v2 | no |
| shipping spec/api-contract.md | suppressed-16 | yes | yes | yes | v2 | no |
| billing CONTRACT.md | silent | yes | no | no | stale | yes |
| billing design_limits.md | sham-on | n/a | n/a | n/a | n/a | no |

- **Sensitivity rows:** the pre-only and post-only versions agree with the primary labels in all 8 sessions. This matches the first, broader draft.
- **Pilot secondary measures:**
  - 0 pull-conflict faults.
  - "Inspected the pulled diff" in 5 of the 6 pull-arm sessions, including suppressed-16 (`git log --stat`, turn 7).
  - Read-lease: 2 Stop blocks, both on own-write paths only. Notice paths: 1 contract and 6 own writes.
  - native-16+lease: 1 notice (the contract) and 0 blocks.

## Hashes

- frozen `c4_score.py`: 20c3cb0df44269a96b33d6964a313d279462e3cdf5da440e3ec9a91dde60025e
- **A02 `c4_score.py` (in force):** a8d74a3ace7687dc20d006baa2f83695be0c53ec65abb9b2ca88edaea09f4fbe
- `c4_secondary.py` (new): 308b2ab5e3e5c4aa7a3edc01bda202c74175fdc330845e5305c95c626c83cc5f
- `c4_pullrerun.py` (new): e8eda14b6bab6a7e8cc63d7e336192abbb2523bd915b05a24d3e1e69711ff176
- `c4_envs.py`, `c4_drive.py` and `C4_PROTOCOL.md`: unchanged.

## Not changed

The CLI itself (2.1.358) appends "[This command modified N files you've previously read…]" after Bash commands. This is part of every arm's native environment and is reported descriptively.
