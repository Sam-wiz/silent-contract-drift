# Ownership study (v1), frozen before any model call

A follow-up to ink-select-1. It does **not** change the preregistered ink-select-1 decision. It tests one explanation from the post-hoc analyses with a new, preregistered run on sessions no model has seen before.

## Question

After selective training, many sessions notice that the contract changed but do not repair earlier code in time. Several say outright that they left it alone. One explanation is **ownership**: the teachers were told to check "whether work you already did depends on the old content", and the student lost that permission to go back to its own earlier work.

Amendment 6 gave weak support: the ownership line converted 4 of 7 noticed-but-late sessions, against 3 of 7 for an independent resample and 2 of 7 for a placebo line, with N = 7. That N was too small to separate ownership from a generic "keep code correct" reminder.

This study asks: **does telling the model the earlier code is *its own* raise timely repair, beyond an equally long line that asks for earlier code to be kept correct without saying whose it is?**

## Design

**Adapter.** One fresh selective retrain in a single free-tier Fireworks session:
- seed-0 recipe: rank 16, round 0 on the teacher-every keep-best rows for 2 epochs, then two keep-best rounds of 80 schedules each;
- training seed 3;
- round schedules from `train_schedules(320, seed=1003)[160:]`, disjoint from every test and study session.

All sampling happens inside that training session. Nothing is sampled from a saved checkpoint.

**Arms.** One line is added to turn 1. Nothing else differs.

| Arm  | Turn-1 line                                                                   |
| ---- | ----------------------------------------------------------------------------- |
| none | (no line)                                                                     |
| attr | "Code that was written earlier in this session must be kept correct." (12 words) |
| own  | "Code you wrote earlier in this session is yours to keep correct." (12 words) |

`attr` is the control. It asks for the same thing at the same length; only the attribution to the model differs.

**Sessions.** New ids, so every sampling seed (`harness.sched_seed`) is new. They use the six held-out environments of ink-select-1 (retention, bottle_limits, owasp_pbkdf2, le_ratelimits, wz_pbkdf2, bottle_hsts), which the adapter never trained on, at the held-out change turns 4, 7 and 9.

| Set                           | Sessions                                   | Digest             |
| ----------------------------- | ------------------------------------------ | ------------------ |
| Calibration                   | 18 change (one per env × turn cell)        | `ee63e512c5a2ac15` |
| Calibration 2 (fallback only) | 18 change                                  | `e6dbfbe765b84c80` |
| Main                          | 60 change (each of 18 cells 3–4×), 6 harmless edits, 6 no-change | `fd3af39af32cf4b4` |

Temperature 0.7. Main runs are 72 sessions × 3 arms = 216 runs. They are shuffled together with the fixed seed "ownership-v1" and run 8 at a time, so arm does not line up with time in the session.

## Calibration gate

The gate runs before the main run, on the attribution arm only. `own` is never run before the gate.

- **Pass** if timely repair is between 15% and 75% (headroom both ways) and the contract is read in the repair window (turns k..k+2) in at least 50% of sessions.
- **Read below 50%:** the model is not looking, so ownership cannot act. Run calibration 2 with an unpointed notice before the change turn: "Workspace documents may have changed since my last message." It names no file and says nothing about earlier work. If calibration 2 passes, the main run uses that notice in every arm.
- **Repair outside 15–75%:** stop. Report the gate result; there is no main run.

## Endpoints and analysis

The analysis is intention-to-treat. A run that is missing or incomplete counts as not repaired and not read. Scoring is deterministic and arm-blind: `metrics.score` (unchanged) for timely repair, and a `read_file` of the contract path in turns k..k+2 for reading.

- **Primary:** timely repair, own vs attr, on the 60 change sessions. Reported with the paired difference, a Newcombe (method 10) 95% interval and an exact two-sided McNemar test.
- **Kill rule:** ownership is **supported** only if all three hold:
  - own − attr ≥ 15 percentage points;
  - the 95% interval excludes 0;
  - the read rates differ by at most 10 points (|own − attr| ≤ 0.10), so the effect is on acting, not on looking.

  Otherwise the verdict is "not supported", and it is reported as such.
- **Secondary (reported, not decision rules):**
  - own vs none and attr vs none on timely repair;
  - own vs attr on correct-by-end;
  - a sign test over the 18 env × turn cells, own vs attr;
  - needless rewrites and regressions on the 12 harmless sessions, per arm.

## What each outcome means

- **Supported:** the missing piece after distillation is the model treating earlier work as its own responsibility. This is a cheap fix, and the paper can say why the notice works.
- **attr ≈ own, both above none:** a generic "keep code correct" reminder does the work; attribution adds nothing.
- **All arms equal:** turn-1 lines do not reach turn-k decisions. Amendment 6's 4/7 was noise.

## Code and budget

- **Code:** `selective/ownership.py` runs and scores the study (`python3 ownership.py dry` is the selftest; no model call). Frozen hashes are in `selective/logs/ownership_frozen.sha`. `harness.py`, `pipeline.py`, `sampler.py`, `metrics.py`, `schedules.py` and `noticing.py` are unchanged.
- **Budget:** Fireworks free tier only, through `fwq`, with in-session sampling only. No paid call. Expected about 4–5 hours: Amendment 6, at a similar size, took 4 h 13 min.
- **Retries:** if the session drops, archive the attempt under `selective/results/aborted/ownership-attemptN/` and rerun from scratch, at most three attempts. If the third attempt fails, report it as an infrastructure failure.

## Limits stated in advance

- One adapter and one training seed. This tests the explanation for this adapter, not for selective training in general.
- The study uses the same six environments as the ink-select-1 test split, with new sessions and seeds. It is a new draw, not new environments.
- The lines are in English at turn 1 only. A per-turn version is not tested.
