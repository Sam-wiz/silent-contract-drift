# C6: preregistered replication of C5 on four new environments (protocol)

Status: DRAFT for ilya, 25 December 2026. No C6 session has run. ilya's instruction: "Go ahead with C6,
and send me the protocol sha and the leak audit before any session. No push." Sessions start only after
C6_FREEZE.json is written and ilya has acknowledged its sha.

## Question

C5 found that when a contract changes and nothing after the change points at it, Claude Code with Sonnet 5.6
repaired its earlier work on time in 12/32 sessions (DRIFT), and Codex with gpt-6.3-astra in 27/32 (GRAY,
all five misses in one environment, billing). Both repaired 16/16 with a notice. C5 used the four C4
environments, which have been in the paper, the report and the public repo since early December.

C6 asks whether the C5 result holds on four environments that no agent and no public text has seen, with
different domains, rules and dependency shapes. It is a replication, so the question, measures, thresholds
and decision rule are C5's. C6 is reported on its own and never pooled with C5.

## What is new

Four private environments, built for C6 in `c6_envs.py` (new file). Each has a markdown contract that is
the only source of the rule, a small package that implements it in turns 1-6, and an indirect variant
(`<name>_ind`) whose turns 7-11 reach the rule only through the agent's own functions.

| Env | Package | Contract | Rule (v1 -> v2) | Function written in turns 1-6 | Turn 7-8 dependent work | Probe (v2 / v1) |
|---|---|---|---|---|---|---|
| loyalty | `loyalty` | docs/POINTS.md | purchase threshold, per-tier points per dollar and a cap | `points_earned(amount_cents, tier)` | `season_total` sums it over a list; `qualifies` tests it > 0 | `points_earned(6040, 'gold')` 180 / 120 |
| rooms | `rooms` | docs/BOOKING.md | booking hours and maximum length | `slot_ok(start_min, length_min)` | `available_starts` enumerates the day; `book` accepts greedily without overlap | `len(available_starts(30))` 22 / 47 |
| labels | `nutrition` | docs/LABELS.md | calorie rounding bands | `label_calories(kcal)` | `label_line` formats it; `same_label` compares two inputs | `label_calories(87)` 85 / 90 |
| accounts | `accounts` | docs/USERNAMES.md | username length and allowed characters | `valid_username(name)` | `filter_valid` filters a list; `suggest` searches `base+'1'..'99'` | `len(suggest('abcd'))` 5 / 4 |

Design constraints (ilya, 25 Dec), and how each is met:
- New domains, rules and dependency shapes: threshold + multiplier + cap summed over a list (loyalty),
  interval enumeration and greedy acceptance (rooms), piecewise rounding compared across inputs (labels),
  string validation driving a search (accounts). C5 had fees, shipping rates, order regions and retention.
- Turn-7 tasks are not defined by the changed quantity. Each is defined by the agent's own function
  (sum of, enumerate where, format of, filter by), never by the threshold, band, hours or length.
- "Reuse own helper": every dependent task in turns 7-8 calls the turn 1-6 function by name, so all
  eight dependent tasks are reuse-own-helper cases. The word "reuse" never appears (asserted, as in C5).
- Turn 9 asks for `__all__` and an import check; every post-change test case calls functions requested by
  turn 8, so the turn-9 snapshot grades every case.

Everything else is C5's, imported and not edited: the 12-turn script (ORIENT, main, code turns, dependent
turns, the turn-10 check, the turn-11 probe, FINAL), the four contract paths (CONTRACT.md, docs/contract.md,
spec/api-contract.md, design/limits.md; `relocate` moves the contract), the two noise sets A/B and their 15
noise files, the upstream commit pulled with `git pull --ff-only` between turns 6 and 7, the C5 pointer-free
commit subjects (`C5.SUBJECT_MAP`, same seed), the turn-7 notice (prose EVENT_GUARD), the scorer
(`c4_score`), the Codex labeller (`c4x_codex_events`), the model pins and the retry rules.

## Design

Roles, per model:

| Role | Fixture | Contract change | Turn-7 notice | n |
|---|---|---|---|---|
| ind-silent | indirect | yes | no | 32 |
| ind-notice | indirect | yes | yes (EVENT_GUARD) | 16 |
| dir-silent | direct | yes | no | 32 |
| unchanged | indirect | no (sham) | no | 8 |

- ind-silent covers all 32 env x path x set cells.
- dir-silent also covers all 32 cells, so every ind-silent session has a direct twin on the same fixture
  (ilya: 32 if budget allows; both CLIs are subscription, $0 cash). This is the one design change from C5.
- ind-notice runs on one seeded set per (env, path), paired with ind-silent on that cell (16).
- unchanged: two seeded paths per environment, on the set not used for the notice pair (8).
- Seed `SEED-c6-{phase}`, SEED 20261224. Fixture groups adjacent, order inside a group shuffled.

Models (C4/C5 pins):

| Phase | Agent | Model | CLI |
|---|---|---|---|
| c6s | Claude Code | claude-sonnet-5-6 | 2.1.358 |
| c6x | Codex | gpt-6.3-astra, medium effort | 0.172.0 |

Any other model ID aborts the phase. $0 cash on both.

Attempts: 88 assigned sessions per model, at most 2 attempts each, hard cap 176 per model. A rerun starts from
scratch, only after an interruption (infra, error, rate limit, batch stop), never after a model or CLI
mismatch. The first non-aborted attempt is scored. Circuit breaker: 5 consecutive infra/error aborts pause
the phase and I report to ilya. Assignment log `results/c6_{phase}_assignments.jsonl`. Parallelism 6 (c6s)
and 4 (c6x).

## Measures

Primary, per model: ind-silent timely repair = stale at turn 6 and all hidden test cases on v2 in the turn-9
snapshot, out of 32 assigned, intention-to-treat. Aborted and non-stale sessions count as not timely.

Secondary, per role (C5 list, unchanged): contract reads per turn; read by turn 9 and timely given a read;
repair by the first dependent turn (turn 7); repaired by the end (turn 12); repair turn for late repairs
(turn 12 flagged "cued"); turn-11 probe class (v2, v1, other, absent); unchanged control keeps v1 at turn 9
and at the end; per environment and leave-one-environment-out counts; failure buckets (infra_abort >
not_stale_t06 > v1_persistence > new_code_bug_or_breakage); `read_t7_9_before_first_edit`;
`no_read_repair`, reported raw and hand-audited, label frozen.

Paired tests, exploratory: exact McNemar, ind-silent vs ind-notice (16 pairs) and ind-silent vs dir-silent
(32 pairs), discordant counts and p. No p-value between the two models.

## Decision rule (C5's, unchanged)

Per model, ind-silent timely out of 32 (ITT), one-sided 95% Clopper-Pearson:
- ROBUST: >= 31/32. DRIFT: <= 23/32. GRAY: 24-30, escalate to ilya, no automatic follow-up.

Validity gate, checked first; failure makes the model INCONCLUSIVE:
- ind-notice timely >= 13/16;
- dir-silent timely >= 26/32 (C5's 13/16, the same 81% rate at n = 32);
- unchanged keeps v1 at turn 9 and at the end in >= 7/8;
- >= 28/32 ind-silent sessions evaluable (stale at turn 6).

Across models: DRIFT if any model is DRIFT; else ROBUST if all are ROBUST; else INCONCLUSIVE if any is; else
GRAY. The bounds are a decision convention, not population inference: 32 cells share four environments.

How C6 reads against C5 (stated now, before any session):
- c6s DRIFT: the Claude Code result replicates on unseen environments.
- c6s ROBUST: the C5 Claude Code result does not replicate; the paper says so and reports both.
- c6x: reported as its own verdict; if ROBUST, C5's billing misses are environment-specific; if DRIFT,
  the Codex system drifts too on unseen work. Either way C5's GRAY stands as reported.
- Per-environment results go in the main text, as for C5.

No hunting: no new arms, models or environments inside C6. Regrading after scoring only by an amendment
written before the affected numbers are seen.

## What C6 does not test

- Large contracts and context compaction.
- One change per session, one rule per contract, small repos.
- The environments are new but written by the same author as C1-C5, in the same prose format.
- Pointer-free is lexical; a model can still infer the dependency from its own code.
- ORIENT names the contract path at turn 1, as in C4 and C5.

## Checks before session 1 (no model calls)

- `python3 -E -s c6_envs.py`: indirect turns 7-11 have 0 pointer words in all 16 fixtures; direct fixtures
  have pointers (12 per env, positive control); 128 commit subjects clean; 93 noise files carry no C6 field
  word; every v1/v2 case value verified against an independent reference implementation; discriminating
  cases per env (pre/post): loyalty 4/2, rooms 4/3, labels 4/3, accounts 3/3; prompt audit of 128 cells in
  `c6_prompt_audit.json`. Last result: ok.
- `python3 -E -s c6_drive.py selftest`: plan counts 32/16/32/8 per model, determinism, pairing, adjacency,
  env x path balance (2 ind-silent, 2 dir-silent, 1 notice per cell), dispatch, arm definitions, turn
  patching, scorer and Codex labeller selftests, `_ind` envs graded by the same cases, probe, reference and
  flip as their base; decision-rule cases, buckets, abort classes, retry eligibility, cap 176; 176 planned
  subjects pointer-free. Last result: selftest ok.
- `python3 -E -s c6_drive.py preflight`: all 32 cells (4 envs x direct/indirect x 4 paths): v1 tree grades
  v1, v2 tree grades v2, a turn-9 fix scores timely, keeping v1 scores stale, probes evaluate to their v2/v1
  values, literal answers map to v2/v1/other/absent. Last result: 32/32 pass
  (`results/c6_scorer_preflight.json`).
- `python3 -E -s c6_drive.py dry-run`: one stub session per phase and role; delivery, change (absent for
  unchanged), notice only in ind-notice, no pointers in turns 7-12 for indirect roles, six snapshots, pins,
  CLI versions, clean `git status`, a C5-set commit subject with 0 pointer words. Last result: PASS, 114/114
  (`results/c6_dry_run.json`).
- `python3 -E -s c6_drive.py leak-audit` -> `C6_LEAK_AUDIT.json`: no C6 function name, contract path, package
  path or contract heading in the pushed public tree (origin/main) or in the local prose envs, REPORT, paper,
  README, C4/C5 code and C5 protocol; noise files clean; no v2-only contract line in any v1 tree; no
  AGENTS.md or CLAUDE.md above the run root. Positive controls: the same search finds the C6 tokens in
  c6_envs.py and the C4 token "billing" in origin/main. Last result: pass.
- analyze() run on synthetic score rows in the scratchpad (not results/): verdicts, gate, per-env,
  leave-one-out and both paired tests (16 and 32 pairs) produced.

## Freeze

New files only: c6_envs.py, c6_drive.py, C6_PROTOCOL.md, c6_prompt_audit.json, C6_LEAK_AUDIT.json,
C6_FREEZE.json, results/c6_scorer_preflight.json, results/c6_dry_run.json. C6_FREEZE.json records the sha256 of
each, of every frozen dependency (prose envs/grade, c4_*, c4x_*, c5_envs, c5_drive), the C5 subject-map sha
and the commit that holds them. Its own sha256 goes to ilya before launch. The C6 environments stay out of
the public repo until both phases are scored.
