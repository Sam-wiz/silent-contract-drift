# ink-select-1 run record (2026-12-19 to 2026-12-23)

The plan, arms, digests and S1–S4 decision rule are in `PREREG.md`, committed as 386f83d4 before any model call, with six dated amendments (5 and 6 are post hoc). Code is in `../../selective/`. The user approved on 2026-12-19: free tier only; time-of-change edits first; check the tool question first; commit the success criterion before training.

## Setup
- Fireworks Serverless Training API, `training_tier="free"`, base `inkling-2-small`. Every stage went through the shared `fwq` queue.
- All sampling ran inside the live training session that wrote the weights. No saved checkpoint was sampled through a separate client.
- LoRA rank 16, 2 epochs, learning rate 1e-4, batch size 4. Selective training adds 2 keep-best rounds of 80 fresh training-split schedules, 1 epoch each.
- Splits: 160 training schedules (digest d44a7a5fbcf75de1) and 40 test schedules (d0ac830d47a13c5c).
- Cost: month-to-date billed usage read $1.78 at the smoke stage and $1.81 on 2026-12-22. The $1.78 is ink-drift-1's out-of-session sampling on 2026-12-09, which was expected to keep rising as billing lagged (to about $2–2.5). The +$0.03 is not attributed by `fwq spend`, so its source is not verified; all ink-select-1 sampling was in-session. No paid tier was requested and `FW_PAID_APPROVED` was never set.

## Stages
| Stage | Output (`selective/results/`) | Notes |
|---|---|---|
| Smoke (Amendment 1) | `smoke/` | 2 training-split sessions, plumbing only |
| Baselines | `eval-untrained/` | untrained, prompt-only and guard on test; `tools=none` for the untrained model |
| Teachers | `teacher-always/`, `teacher-every/` | 160 training-split sessions each; both 92/112 timely |
| Selective s0 | `select-s0*`, `eval-select-s0/` | rerun after an HTTP 503 outage (Amendment 2); `tools=none` run once |
| Always s0 | `always-s0/`, `eval-always-s0/` | |
| Selective s1 | `select-s1*`, `eval-select-s1/` | rerun after a training-call timeout (Amendment 3) |
| Always s1 | `always-s1/`, `eval-always-s1/` | rerun after the provider dropped the adapter (Amendment 4) |
| Post hoc B, D | `posthoc-*` | Amendment 5; launched with `~/drift-evals/ink-select-1/chain6.sh` |
| Post hoc E | `posthoc-e-select-s2*` | Amendment 6; launched with `~/drift-evals/ink-select-1/chain7.sh` |

Aborted attempts are under `results/aborted/`. They were never scored on the test split. Each rerun started from scratch with unchanged arms, data and rule. Logged retried training calls in the four final runs: 0.

## Decision
**Fail.** S1 and S3 fail. S2 and S4 pass on the point-estimate rule, but their intervals do not establish non-inferiority. Numbers are in `results/criteria.json` and `results/paper_numbers.json`, and the write-up is REPORT.md §19.

## Post hoc
- A: `results/indist.json`.
- C: `../../selective/NOTICING.md`.
- B and D: `results/posthoc_d.json` and the post-hoc manifests, analysed with `posthoc_d.py` under the Amendment 5 rules. Both runs finished on attempt 1 (2026-12-23); Fireworks month-to-date spend unchanged at $1.81.
  - D, selective: post-hoc decision-rule outcome **deferral** (5 of 7 noticed-but-late sessions converted; all 4 explicit deferrals); timely 15 → 20 of 28, McNemar p = 0.125.
  - D, always-reread: N = 2, descriptive only; timely 20 → 17 of 28.
  - Untrained with the line: 3/28.
  - B: always-reread retrain 35/46 timely in distribution (teachers 82%).
- Released: score rows for every post-hoc tag, `posthoc_d.json` and `indist.json` under `selective/released/`.
- E (Amendment 6): `results/posthoc_e.json`, scored by `posthoc_e_score.py`. Finished on attempt 1 (2026-12-23); spend unchanged at $1.81. Primary rule **not supported**: of 7 noticed-but-late sessions the ownership line converted 4, the placebo 3 and a second rollout without the line 2 (limit 1.75). Timely 15/13/18/15 of 28 (no line, second rollout, line, placebo).
