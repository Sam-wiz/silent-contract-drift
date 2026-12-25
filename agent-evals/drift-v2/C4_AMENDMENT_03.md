# C4 Amendment 03: notice-only lease arm (ablation of the Stop-block)

**Status:** requested by ilya's C4 panel ruling (2026-12-25) and written after the C4 main study was scored, before any session of the new arm. Frozen by the sha in `C4_AMENDMENT_03_frozen.sha`. It adds one arm. It changes nothing about the 208 frozen C4 sessions, their scores or their analysis.

## Why

The read-lease hook does two things after an upstream change to a file the agent has read: it injects a notice into the next tool result or prompt, and it blocks the agent's Stop (at most twice per change) while the file is unread. C4 tested the two together (read-lease 32/32 timely vs silent 3/32). This arm removes the Stop-block and keeps everything else, to measure how much of the effect the notice alone carries.

The post-hoc lease-log audit (`c4_lease_audit.py`, `results/c4_lease_audit.json`, descriptive, run before this amendment) predicts the answer: in 30 of 32 read-lease sessions the contract was re-read before any post-change Stop-block or with no block at all, and 59 of 61 block path mentions were the agent's own writes. The prediction is stated here so it can be checked, not as a result.

## The arm

| | read-lease (C4) | notice-only (this amendment) |
|---|---|---|
| Upstream commit | contract + 15 noise files | same |
| Delivery | silent harness fast-forward before turn 7 | same |
| Hook | read-lease 0.3, sha `112396773a…8d23`, `READ_LEASE_MODE=notify` | same file, byte-identical, same mode |
| PostToolUse, UserPromptSubmit, SessionStart (compact/resume) | hook | hook, identical registration |
| Stop, SubagentStop | hook; a block decision is returned to Claude Code | `notice_only_stop.py` wrapper runs the same hook on the same event, logs, and returns nothing (exit 0, empty stdout) |
| Model, CLI, flags, prompts, fixtures | Sonnet 5.5, 2.1.358, C4 driver flags, 12-turn script | same |

The wrapper keeps the hook's own state and log unchanged, so the hook still writes its `stop_block` events. In this arm they are **would-be blocks**: the decision never reaches the agent. The wrapper appends one record per Stop event to `stop_wrapper.log.jsonl` in the lease directory (hook return code, the suppressed decision, its sha256 and byte count). Those records use the event name `wrapper_stop`, which the frozen scorer's lease reader does not count. Observe mode is not used, because it also turns off the notices.

**Instances.** The same 32 fixtures as the C4 read-lease arm: 16 on set A and 16 on set B (`set-env-path` keys). ilya's ruling says "the same 32 set-A instances"; read-lease ran 16 A + 16 B, so this amendment takes "the same 32 instances" literally and flags the wording.

**Order and limits.** Seeded order (`{SEED}-notice`). At most 34 session attempts in total (32 plus 2 reserve reruns under the C4 reserve rule and AMENDMENT_02(a)). Subscription only, $0 cash. Parallelism 6; after a second rate-limit pause the batch drops to 3 for the rest of the run, and RL-FIELD keeps priority. Rate-limit handling as in the C4 driver (20-minute pause, no fast retries). Driver: `c4_notice.py`, which imports the frozen `c4_drive.py`, `c4_envs.py` and `c4_score.py` unchanged and adds the arm to the shared `ARMS` table at import time, after taking the 32 read-lease fixtures from the frozen 208-session plan. A model-free dry run (`c4_notice.py dry-run`) checked before freezing that the plan holds exactly the read-lease fixtures, the hook bytes match the frozen hash, Stop and SubagentStop go through the wrapper, and on a synthetic contract change the wrapper prints nothing while the hook logs `stop_block` and the unwrapped hook, as a control, still prints a block.

## Outcomes

Scored by the frozen `c4_score.py` (with AMENDMENT_02) and paired with the C4 read-lease rows by fixture, on the main set (both sessions stale at t06), exactly as C4 pairs arms.

**Primary.** Timely repair (t09 `v2_pass`), notice-only vs read-lease, exact two-sided McNemar, α = 0.05; stratified bootstrap CI on the paired difference, as in `c4_analyze.compare`.

Reading rule, fixed now:
- McNemar rejects with read-lease ahead: the Stop-block adds to timely repair.
- Otherwise, and the one-sided 95% Clopper–Pearson lower bound on notice-only timely repair is ≥ 80% (the C4 falsifier's bar): the notice alone carries the effect at this sample size.
- Otherwise: inconclusive.

**Secondary (descriptive, no tests).**
1. Repaired by end (t12 `v2_pass`), paired.
2. Would-be Stop-blocks per session and their path causes (contract / noise / own write), against read-lease's actual blocks.
3. Notional cost from turn 7 to the end, mean per session and paired difference.
4. Stale sign-offs and disclosure at turn 12.
5. Contract re-read turn and its order relative to the first would-be block (the audit's measure).

## Limits stated in advance

- The new arm runs about a day after the C4 arms, not interleaved with them. Model and CLI are pinned and checked per session, but a provider-side change between runs cannot be excluded.
- n = 32 pairs. A ceiling in both arms leaves the McNemar test with no discordant pairs; that outcome is reported as "no detectable difference at n = 32", not as equivalence.
- Analyses beyond the ones listed above are labelled post hoc.
