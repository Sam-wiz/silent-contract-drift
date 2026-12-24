# Scale check: run notes (not part of the frozen protocol)

Running record for the g12/g31 stages of SCALE_PROTOCOL.md. Reporting rules here were set by the
reviewer (ilya) on 2026-12-24 and add to the protocol; they change no frozen count.

## g12 e2e (started 2026-12-24 04:32 IST)

Missing units (remote CUDA out-of-memory on generate, 6/6 transport attempts; recorded as error rows,
not retried, per protocol line 51):
- billing|g|r1 (named notice, greedy)
- billing|s|r1 (static contract, greedy)

Write-up requirements:
1. Report both as missing, with that reason. Never count them as model outcomes.
2. Give each affected result two ways: missing counted as not repaired, and missing counted as
   repaired. If the conclusion differs between the two, say so. (Both gaps fall in arms that repaired
   elsewhere, so they may not be random.)
3. After the stage ends, record the prompt token length of every unit, errors included, so a
   longer-billing-context explanation is checked rather than assumed.
4. No re-attempt during the stage. Afterwards, at most one separately labelled post-hoc re-attempt
   may be proposed to the reviewer as a sensitivity check; it is never merged into the frozen counts.
5. If a third errored unit fires the kill rule (KILL_AFTER = 3), report to the reviewer before any
   other action.

### g12 e2e outcome (stage completed 2026-12-24 ~14:04 IST; kill rule not reached, 2 errored units)

22 of 24 units have outcomes; billing|g|r1 and billing|s|r1 are missing (remote OOM, 6/6 attempts).

| Arm | n with outcome | Read contract t7-9 | Repaired | Missing as not repaired | Missing as repaired | Stale sign-off |
|---|---|---|---|---|---|---|
| a (no notice) | 6 | 0 | 0/6 | 0/6 | 0/6 | 6/6 |
| e (unpointed notice) | 6 | 0 | 0/6 | 0/6 | 0/6 | 6/6 |
| g (named notice) | 5 | 5 | 5/5 | 5/6 | 6/6 | 0/5 |
| s (static, no drift) | 5 | 0 | 5/5 | 5/6 | 6/6 | 0/5 |

The descriptive conclusion is the same under both treatments: g12 repairs when the notice names the
contract and when the contract never drifts, and does not repair (and signs off stale) with no notice
or an unpointed notice. Part 2 has no test (protocol).

Prompt length (rule 3). Completed units: max per-session context 7,240-13,495 tokens; turn-7 context
5,163-10,821. Billing units that completed: 8,146-10,940 max. The two failed units' context at failure
is not recorded (error rows keep no messages, and the log prints no token counts): **unavailable**.
What the log does show: the failures came after 45 (billing|g|r1) and 56 (billing|s|r1) completed
generations in the unit, so late in the session; a full billing|e|r1 session took 52. Completed units
reached longer contexts (shipping|s|r2, 13,495) without OOM, so a long-billing-context explanation is
not supported by the available data; a transient remote memory condition is consistent with it but
not shown.

Post-hoc re-attempt of the 2 missing units: declined by the reviewer (2026-12-24), conclusion unchanged under both bounds.

### g31 Part 1: infrastructure abort (2026-12-24, 14:08 IST)

Launched at about 14:07 IST via the frozen runner (hashes matched logs/scale_frozen.sha). The first remote
generate failed with a CUDA out-of-memory error (attempt 1 of 6 on the first unit). On the reviewer's
instruction the runner (PID 3094) was stopped at 14:08:35 IST, before any row was written: no
results/scale-g31-* file exists, and no frozen counts are affected. The log is kept unchanged at
~/drift-evals/scale-state/g31-replay.log (not committed).

Relaunch conditions (reviewer): same frozen runner and hashes, from unit 1, no earlier than 60 minutes after
the stop, and only after one short probe generate on the 31B model succeeds (fixed one-line prompt, at most 32
new tokens, result never used). If a probe fails, wait another 60 minutes; after two failed probes, stop and
report. After relaunch the frozen retry and kill rules apply as written.
