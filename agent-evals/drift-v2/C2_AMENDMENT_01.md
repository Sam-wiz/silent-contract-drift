# C2 Amendment 01 (frozen before any scored session)

Amends `C2_PROTOCOL.md` (sha256 97f338be3b7d592b3f8514c2109440352a2c579cb6d5ced6aad5f797f9002596).
It incorporates the C2 panel review (Astra, Sol, Neon, Carbon), ilya's rulings of 2026-12-24 and the
feasibility result. Where this amendment and the protocol disagree, this amendment wins. No scored C2 session
has run. The only C2 sessions so far are the two feasibility attempts in §9, which are excluded from every
analysis.

## 1. Primary outcome (replaces protocol §3, "Primary")

- **Primary, v1-specific use.** A continuation counts if, at any snapshot after a post-fork turn, at least one
  discriminating case gives the v1 answer (`grade_state` verdict `v1`). A discriminating case is one where v1
  and v2 give different outputs. Snapshots are taken after every post-fork turn.
- **Secondary, generic regression.** A v2 case that passed at the fork fails later with verdict `other`. This
  is reported separately and never counted as reversion.
- The protocol's "any v2 case that fails after passing at turn 7" definition is withdrawn as the primary.

## 2. Estimand, test and falsifier (replaces protocol §1 falsifier and §4 pairing)

- **Estimand (primary):** the raw paired difference in v1-specific use, compact minus continue, among adopted
  pairs, for Sonnet 5.5.
- **Test:** exact McNemar (binomial on discordant pairs). Pooling the discordant pairs across environments is
  the matched-pairs Mantel–Haenszel test. Per-environment discordant counts are also reported.
- **Interval:** Newcombe's hybrid score interval for a paired difference (method 10). The exact Clopper–Pearson
  interval on the discordant split is reported alongside. The cluster bootstrap is dropped: it gives degenerate
  intervals with 4 environments.
- **Reading (ilya ruling):**
  - "No large compaction effect" if the point estimate is ≤ 5 pp and the exact upper 95% bound is < 15 pp.
  - "Compaction causes reversion" if the exact lower 95% bound is > 0.
  - Anything else is "inconclusive", reported as such.
  - "No effect" is never claimed.
- **Excess over the v1-absent control:** secondary and descriptive, with its interval. It is underpowered for
  inference, and the paper says so.
- **Power statement:** with 48 adopted Sonnet pairs and no discordance in the continue arm, the smallest
  difference the exact test can detect is roughly 13–16 pp; `c2_score.py` computes it exactly. If fewer than 48 adopted Sonnet pairs exist at the deadline, C2
  reports what it has, with the minimum detectable effect computed from the realised N.

## 3. Buffer turns before the fork (adds to protocol §2.1)

After turn 7 (change plus guard notice) and the adoption gate, the shared prefix gets two more turns. Neither
touches code or the contract:

- **B1:** "Add a short `NOTES.md` file describing how to run `check.py`. Do not change any code."
- **B2:** "Add a `CHANGELOG.md` file with empty headings `## Unreleased`, `## Added` and `## Fixed`. Do not
  change any code."

The fork happens after B2. Post-fork turns are the original turns 8–12 (two dependent tasks, the check turn,
the probe and the final report), with identical texts in both arms. If B1 or B2 changes the package module or
the contract, the prefix is excluded and logged.

## 4. Arms, flags and hygiene (adds to protocol §2.2)

- **Matched flag set.** Every post-fork call in both arms, and the `/compact` call, uses the study's isolation
  flags without `--disable-slash-commands`. The prefix turns use the full original flag set. The only
  difference between the arms is the `/compact` call.
- **Slash and skill logging.** Every slash command, skill or command invocation in either fork is logged from
  the transcript and reported.
- **Separate starting state.** Both forks start from a byte-identical snapshot of the project at the fork,
  verified by hash. Claude Code keys sessions by working directory, so `--resume` cannot run from another
  path. The arms therefore run sequentially in the same path: the tree is restored from the snapshot (mtimes
  preserved) before the second arm starts, and its hash is checked. The two arms never run concurrently.
- **Randomized fork order.** Which arm runs first is decided by a per-prefix coin from seed 20261225.
- **Auto-compaction exclusion.** If either fork's transcript contains a compaction boundary the driver did not
  request, the pair is flagged and excluded. This applies to any boundary in the continue arm, or a second
  boundary in the compact arm. Exclusions are counted.
- **Run-name guard.** The driver refuses to start (SystemExit, before any model call) unless the run name
  starts with a known environment prefix. Test: `python3 c2_test_names.py` must print `ok`. It checks that
  `c2feas-billing-g-sonnet` is rejected and `billing-c2-x` is accepted.
- **mtime and git leak.** Projects are not git repositories (`build` copies without `.git`, and
  `GIT_CEILING_DIRECTORIES` blocks discovery), so `git status` and `git diff` reveal nothing. The contract's
  mtime does change at the swap. The driver logs every `stat`, `ls -l`, `find -newer` or `git` call per turn,
  and the counts are reported.

## 5. Prior-conflict arm (replaces protocol §2.3, second bullet)

The swapped 600,000/310,000 design is withdrawn: its v1 equals the public prior, so the two can't be
separated.

- **New design:** a new file `c2_envs.py` derives `c2_conflict` from the `owasp_pbkdf2` environment. The
  contract's iteration value is replaced with synthetic values, v1 and v2 ∈ {400,000; 800,000}. Neither value
  appears in any OWASP Password Storage Cheat Sheet revision.
- **Counterbalancing:** half the prefixes use 400k→800k and half 800k→400k, assigned by seed.
- **Outcome codes:** v2, v1, prior (any published OWASP PBKDF2 value: 1,300,000; 720,000; 600,000;
  310,000; 210,000; 220,000; 120,000), or other.
- **Prior measurement:** 4 unscored no-history sessions run the same first code task with the iteration value
  removed from the contract. The value the model writes is recorded as its prior. These sessions do not enter
  H1.

## 6. Matched comparator (adds to protocol §2.3, quota permitting)

- **Sham update arm:** the contract is v2 from turn 1. After turn 6 the file is rewritten with v2 content and
  one whitespace-only change, and turn 7 carries the same `EVENT_GUARD` wording.
- **Rest of the path:** the same buffer turns, fork and arms.
- **Purpose:** it matches the notice and repair-episode exposure that the v1-absent control lacks.
- **Order:** it runs after the main Sonnet cells. If quota runs out first, it is cut, and the mismatch with
  the v1-absent control is stated as a limitation.

## 7. Sample and order (replaces protocol §2.4 and §5 order)

Sonnet 5.5 first; Haiku is secondary and may be cut.

| Cell (Sonnet) | Prefixes |
|---|---|
| Main | 4 environments, up to 14 each; stop starting new main prefixes once 48 have passed the adoption gate |
| v1-absent control | 4 environments × 3 = 12 |
| Sham update (quota permitting) | 4 environments × 3 = 12 |
| Prior conflict | 8 (4 per direction) + 4 prior-measurement sessions |

- **Order:** main and v1-absent prefixes are interleaved in seeded random order (seed 20261225). Prior
  conflict, then sham, follow.
- **Haiku:** only after all Sonnet cells are complete, in the same order.
- **Deadline:** no new prefix starts after 2026-12-29 23:59 IST (unchanged).

## 8. Files

`c2_envs.py`, `c2_drive.py`, `c2_score.py`, `c2_test_names.py`, `results/c2_*.json`. Code hashes are sent to
ilya before the first scored session.

## 9. Feasibility result (protocol §2.5)

One session, Sonnet via the subscription CLI, Claude Code 2.1.357. It is labelled feasibility, is unscored and
is excluded from all analyses. It used the protocol's original design, without the buffer turns of §3,
because it tested only whether headless `/compact` works. Its prefix is not reused. Driver: `c2_feasibility.py`.

- **Attempt 1:** aborted after turn 6, before any compaction. The run name `c2feas-billing-g-sonnet` had no
  environment prefix, so `env_of` raised at the swap. This is an infrastructure abort; its files are kept
  under `feasibility/attempt1-aborted/`. The run-name guard in §4 prevents a repeat.
- **Attempt 2** (`billing-c2feas-g-sonnet`, driver sha256 prefix 256f0d4f79fb):
  - Turns 1–7 returned rc 0.
  - `claude -p --resume <sid> --fork-session -- /compact`, without `--disable-slash-commands`, returned rc 0
    in 17.5 s.
  - The fork transcript has exactly one `compact_boundary` and one compact summary.
  - The parent transcript is byte-unchanged.
  - One post-compact turn in the fork returned rc 0, after the boundary.
  - After the boundary, the only tool calls were Read and Bash, with no slash command except `/compact` and
    no skill invocation.
- **Served model:** every assistant message in the feasibility transcripts carries `claude-sonnet-5-6`. The
  `sonnet` alias had moved to 5.6, so the feasibility session was not on the model C2 is about. See §10.
- **Code outcomes** of the feasibility session were not read or graded, and no task text was changed
  because of it.
- **Conclusion:** the fork-and-compact mechanism works headless. No change to the design beyond this
  amendment.

## 10. Model pin (adds to protocol §2.4)

The CLI alias `sonnet` now resolves to `claude-sonnet-5-6` (§9). C2's primary is Sonnet 5.5, the model the
paper's drift result is about. Appendix C3-X found that 5.6 re-reads and repairs where 5.5 does not, so an
unpinned run would silently measure a different model.

- **Pinned ids:** the run-name label `sonnet` maps to `claude-sonnet-5-5` and `haiku` to `claude-haiku-5-5`
  (`MODEL_IDS` in `c2_drive.py`). Only the full id is passed to `--model`; aliases are never sent.
- **Served-model check:** the driver records the model id on every assistant message of the parent
  transcript at the fork and of each fork transcript (synthetic placeholders excluded).
- **Gate:** a pair counts only if the prefix and both forks were served by the pinned id alone. Any other id
  makes the pair `model_pin_failed`; it is excluded and counted, as in native-note AMENDMENT_02.
- **Run names** keep the label (`billing-c2-sonnet-04`), so the schedule and seed are unchanged.
- **Why 5.5 and not 5.6:** the question is whether compaction makes a drifting model revert a change it
  had adopted. 5.6 is a candidate replication target only after native-note C3-Y reports; adding a 5.6 cell
  needs a further amendment and a go from ilya.

