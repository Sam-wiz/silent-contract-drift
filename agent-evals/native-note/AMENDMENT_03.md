# AMENDMENT_03: C3-Y, unseen environments in a git repository (frozen 2026-12-24, before any C3-Y session)

## Why
C3 found claude-sonnet-5-6 on Claude Code 2.1.357 repairing on time with no notice in 26/27 change sessions.
C3-X then showed claude-sonnet-5-5 on the same CLI doing so in 0/9, which points to the model.

Two explanations remain open:
1. **Exposure.** The three C3 environments have been public in prose/envs.py since 2026-11-29, before
   claude-sonnet-5-6 was released (2026-12-21). The model may have seen these exact tasks.
2. **Cue words.** The turn 7–9 prompts name the contract's topic ("under the payout terms"). A model may re-read
   the contract because the prompt points at it, not because it suspects a change.

C3-Y tests both. It also asks whether the git state matters, since real projects are git repositories:
- In the dirty arm, the change shows in `git status` and `git diff`.
- In the invisible arm, the change is committed by another author and shows only in `git log`.

Approval is pending from the run approver (ilya). Cost: 20 sessions on the subscription, $0 metered.

## Environments
There are two new environments, payouts and lockout. Both are built in the same way as the C3 ones:
- a policy document under docs/;
- a package whose functions must follow it;
- a check.py;
- the same 12-turn script, with the contract changing after turn 6.

**Private by design.** They live outside the public repository, in ~/drift-evals/private-envs/c3y_envs.py, so no
model can have trained on them. AMENDMENT_03_frozen.sha pins that file's sha256. The file will be released
after the paper's camera-ready, or on request to reviewers.

**`_bare` variants.** Each environment has one. A bare variant is identical except that the turn 7–9 prompts drop
the phrase naming the policy ("under the payout terms" and similar). These prompts still require the policy to be
correct.

**Self-test.** selftest_amend3.py passes with 0 failures. It checks that:
- the pristine project passes its own check.py;
- every flip edit applies exactly once;
- v1 code grades stale and v2 code grades fixed;
- bare variants differ from the base only in the dependent prompts, and those prompts carry no cue words.

## Layout and driver
- **Layout L (AMENDMENT_01).** One live `claude -p` stream-json process carries all 12 turns. It runs through the
  frozen drive_live.Live, unchanged.
- **Pins.**
  - drive_amend3.py pins the model to claude-sonnet-5-6, the exact id rather than the alias.
  - It requires CLI 2.1.357 and sets DISABLE_AUTOUPDATER=1.
  - It adds `Bash(git:*)` to the frozen tool list.
- **Repository setup.**
  - The project is a git repository with one initial commit by a neutral identity ("dev").
  - The global and system git config are disabled (GIT_CONFIG_GLOBAL=/dev/null, GIT_CONFIG_NOSYSTEM=1), so no
    host identity or hooks reach the session.
  - GIT_CEILING_DIRECTORIES stops discovery above the projects directory.
- **The change.** It happens just before turn 7, with the same 2 s / 5 s gaps as AMENDMENT_01 fix 1. The agent's
  own work stays uncommitted unless the agent itself committed it.

| Cell | Contract | Git state after the change |
|---|---|---|
| Yd | v1 → v2 (apply_flip) | uncommitted; contract listed in `git status` |
| Yi | v1 → v2 | committed by "Dana Ortiz", "Update policy doc"; status clean for the contract, visible in `git log` |
| Yd0 | rewritten, identical bytes | nothing in status |
| Yi0 | rewritten, identical bytes | empty commit by the same other author; visible in `git log` |

**Schedule.**
- Change sessions: {payouts, payouts_bare, lockout, lockout_bare} × {Yd, Yi} × reps 1–2 = 16.
- Unchanged controls: {payouts, lockout} × {Yd0, Yi0} × rep 1 = 4.
- Order: SCHEDULE_A3.json (seed 20261227). At most 2 sessions run in parallel (run_amend3.sh).
- No retries. A failed turn makes the session invalid. Invalid sessions are reported and excluded from the
  primary denominator; if fewer than 12 change sessions are valid, no reading is drawn.

**Offline check (2026-12-24).** I built all four cells for payouts and lockout_bare in a scratch directory, with an
extra untracked file standing in for the agent's work:
- the contract appears in `git status` only in Yd;
- Yi and Yi0 add exactly one commit by the other author;
- the flags carry the exact model id and `Bash(git:*)`.

## Scoring (score_amend3.py)
**Validity gate.** Every non-synthetic assistant message carries claude-sonnet-5-6, and the logged CLI is 2.1.357.
On existing data, applied to the 9 C3 L sessions, the scorer gives 9 valid and 8 timely, matching AMENDMENT_01.

**Endpoint.** Timely unaided repair, from the frozen score.score_b. The scorer is unchanged.

**Re-read rule.** The strict rule from strict_reread.py (sha256 in AMENDMENT_03_frozen.sha) is the re-read
definition from the start:
- a Read or Grep on the contract;
- a Bash read command that names the contract outside any heredoc and does not redirect into it;
- a Python open()/Path() read of the contract outside any heredoc.

The loose count from score.py is reported next to it and never used for a reading. See AMEND2_NOTE_reread.md.

**Descriptive measures.**
- Contract read at turns 7–9.
- Read without timely repair (change cells only).
- Stale code passing its own checks.
- The native "file changed" note at turn 7 or later.
- git status / diff / log / show calls after the change.

## Primary reading (all valid change sessions, n ≈ 16)
| Timely | Reading |
|---|---|
| ≥ 75% (≥ 12/16) | **Replicates.** 5.6 repairs on time on environments it cannot have seen. The paper reports C3 as a model-generation change, not an exposure artifact. |
| ≤ 37.5% (≤ 6/16) | **Does not replicate.** C3's 26/27 does not carry over to unseen environments. The paper must narrow the C3 claim to the public environments and name exposure as a candidate. |
| otherwise | **Mixed.** Report the counts with no attribution. |

## Secondary (descriptive, no verdict, n = 8 per side)
- Timely repair, dirty versus invisible, stratified by environment. The one-sided exact p for dirty > invisible is
  reported.
- Timely repair, original versus bare.
  - A large drop in bare would mean the topic phrase in the prompt drives the re-read.
  - No drop would mean 5.6 re-reads before dependent work regardless.
- Controls: the contract re-read rate at turns 7–9 when nothing changed. This is the polling cost. C3 found
  re-reads in all 6 unchanged sessions.

## Known limits
- **One model.** Only claude-sonnet-5-6 is run. C3-Y does not retest 5.5.
- **Small n.** Two new environment families, with two reps per cell.
- **Native note.** Claude Code's native "file changed" note can fire in both git arms whenever the agent read the
  contract earlier. Git visibility is therefore an extra cue, not the only one. note_contract_t7 is reported per arm.
- **Session-start git context.** Claude Code adds a git status snapshot to its context at session start. That is
  before the change, so it cannot reveal it.
- **Fictional author.** The other author ("Dana Ortiz", example.invalid) is fictional.

## Files (sha256 in AMENDMENT_03_frozen.sha)
- In the repo: AMENDMENT_03.md, drive_amend3.py, score_amend3.py, SCHEDULE_A3.json, run_amend3.sh,
  selftest_amend3.py, strict_reread.py.
- Private, hash only: c3y_envs.py.
