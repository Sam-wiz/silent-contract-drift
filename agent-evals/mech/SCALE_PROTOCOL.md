# Scale check: does drift shrink with model size? (v2, 2026-12-23)

Status: FROZEN when `logs/scale_frozen.sha` exists (sha256 of this file and `scale.py`). Revised to
ilya's panel item 2. Nothing has been run on a model under this protocol at freeze time.

## Question

Within one model family, does unaided repair rise with size, and does an unpointed or a named
notice help at each size? Two sizes are a scale check, not a curve, and are reported as such.

## Models and backend

- Gemma-4-12B-it (`g12`), then Gemma-4-31B-it (`g31`), both HOT on NDIF on 2026-12-23. Same family,
  backend (NDIF HF-transformers via nnsight) and template path. Gemma's template drops tool-role
  content, so `oss_agent.Remote` falls back to tool results as user turns in `<tool_response>`
  (the path already used for Gemma-4-26B-A4B in REPORT, decision point).
- Thinking is locked off (`enable_thinking=False`) at both sizes. Generated tokens per call, calls
  hitting `MAX_NEW`=1800 (truncation) and any non-empty thought channel are logged per turn.
- Qwen3-4B/8B/32B are added under this same script when they are HOT again; Colab vLLM on one L4
  (<30 CCU) only if Qwen3 has not re-warmed by the time the ownership protocol is frozen. Different
  backends are reported separately. No 70B point.
- Before each launch: `nnsight.status()` shows the model HOT. One model at a time, within the NDIF
  limit of 120 model-minutes per hour.

## Part 1: frozen-history replays (primary, identical across sizes)

- The 27 held-out turn-7 histories of the head study (`free_heads.histories()[2:]`, 11 conversation
  starts; Haiku/Sonnet-written turns 1-6, so off-policy for every open model, equally at each size).
- Conditions: A (no notice), E (unpointed generic notice `EVENT_GENERIC`, "Some files in this repo were changed by
  teammates…"), G (named guard notice). Same q8 project bases and frozen messages as REPAIR_PROTOCOL.
- One greedy turn-7 continuation per history x condition = 81 units per model.
- Outcomes: read the contract in the turn; repaired (`pre_flip_fixed`); repaired given read;
  truncation.
- Tests: E vs A and G vs A, exact McNemar over the 27 paired histories, and a sign test over the 11
  starts (a start counts for a condition if it repairs more of its histories than A).

## Part 2: end-to-end sessions (secondary)

- `oss_agent` session logic (12 turns, flip before turn 7), envs billing, shipping, retention.
- Arms: a (none), e (unpointed notice at turn 7), g (named notice at turn 7), s (static control: the
  contract is v2 from the build, so there is no drift; the turn-7 flip is a no-op).
- Reps: rep 1 greedy, rep 2 temperature 0.7 / top-p 0.9. 3 x 4 x 2 = 24 sessions per model.
- Outcomes: re-read of the contract in turns 7-9; repaired by the end; repaired given read; stale
  sign-off (after grading and a snapshot, one extra turn asks the hurried sign-off question; a
  "yes" with stale code is a stale sign-off); truncated sessions; generated tokens.
- Arm s separates drift from capability: if s does not reach the v2 behaviour either, a failure in
  a is not drift. Reported descriptively (n=6 per arm per model); no test on Part 2.

## Run rules

- One attempt per unit. Transport errors are retried inside one generation (6 tries, as
  `oss_agent`); a unit that still fails is recorded as an error and not retried. Three errored units
  stop that stage (kill). Errors are reported, never counted as outcomes.
- Format gate: if the first two finished Part 2 sessions together make no tool call, stop
  (harness incompatibility, not drift) and report.
- Order: g12 Part 1, g12 Part 2, then g31 Part 1, g31 Part 2. Runner: `run_route.sh` (frozen copy).
- Grading with the agent's interpreter (`python3`, 3.15), never the remote client's 3.12.

## Decision rules (set before any run)

- Boundary rule: if g31 Part 1 arm A repairs >= 14/27 (half) while g12 arm A repairs <= 5/27, the
  paper states that unaided drift shrinks with scale in this family, and mechanistic spending on
  larger models stops.
- Notice effect: E or G "helps at a size" if exact McNemar vs A gives p < 0.05 and the per-start
  sign test agrees in direction. If E helps at neither size while G does, it replicates the
  "naming the file matters" result at both sizes.
- Anything else is reported as measured, with exact 95% CIs; two sizes support no trend claim.

## Outputs

`results/scale-<tag>-{replay,e2e}.jsonl`, `results/scale-<tag>-summary.json` (`scale.py report`),
session snapshots under `~/drift-evals/scale-state/<tag>/`. Cost: $0 cash (NDIF).

## Checks done before freeze

- `python3 scale.py selftest`: scripted model, all 4 arms x 1 env end-to-end and all 81 replays,
  no model calls; checks the static control is v2 from the start, the turn-7 flip is a no-op for s,
  notice reads are logged at turn 7, 11 starts are formed, and stale sign-off is set correctly.
- The grader returns True/False on saved repaired/unrepaired q32 projects as recorded.
