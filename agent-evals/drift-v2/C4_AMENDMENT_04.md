# C4 Amendment 04: cross-model notice test with read-lease 0.4, plus a bridge arm

**Status:** requested by ilya's panel ruling (2026-12-25, next step ii) and written after C4 and AMENDMENT_03 were scored, before any session of the arms below. Frozen by the sha in `C4_AMENDMENT_04_frozen.sha`, which also pins the driver. It changes nothing about the 208 C4 sessions, the 32 AMENDMENT_03 sessions, their scores or their analysis. **No result from this amendment is pooled with C4 or AMENDMENT_03.**

## Why

C4 and AMENDMENT_03 used one model (Sonnet 5.5) with read-lease 0.3. Two questions are open:
1. Do other agents also drift after an unannounced change, and does a notice that names the changed file fix it?
2. Read-lease 0.3 sent many notices that named only files the agent had written itself: 88 of 120 notices in the read-lease arm and 166 of 243 in notice-only. Read-lease 0.4 (commit `b9ad565f`, local) filters those own writes through a PreToolUse snapshot.

The treatment in every new hook arm is therefore read-lease 0.4. A bridge arm on the C4 model separates the effect of changing the model from the effect of changing the hook version.

## Arms

All arms use the frozen C4 fixtures, the 12-turn script, the upstream commit and the silent harness fast-forward before turn 7. The upstream commit changes the contract plus 15 noise files. The C4 read-lease fixture list is used: 16 on set A and 16 on set B, in the frozen seeded order.

| Arm | Agent (exact pin) | Delivery of the change | Intervention | n |
|---|---|---|---|---|
| B-notice | Claude Code 2.1.358, `claude-sonnet-5-5` | silent fast-forward | read-lease 0.4, notice only | 24 |
| B-silent | Claude Code 2.1.358, `claude-sonnet-5-5` | silent fast-forward | none | 16 |
| S6-notice | Claude Code 2.1.358, `claude-sonnet-5-6` | silent fast-forward | read-lease 0.4, notice only | 32 |
| S6-silent | Claude Code 2.1.358, `claude-sonnet-5-6` | silent fast-forward | none | 32 |
| X-harness | Codex CLI 0.172.0, `gpt-6.3-astra`, reasoning effort `medium` | silent fast-forward | harness notice (below) | 32 |
| X-silent | Codex CLI 0.172.0, `gpt-6.3-astra`, reasoning effort `medium` | silent fast-forward | none | 32 |

**Fixtures.**
- The bridge arms take a prefix of the read-lease order.
  - B-notice gets the first 12 A and the first 12 B.
  - B-silent gets the first 8 A and the first 8 B, a subset of B-notice's fixtures, so the 16 pairs are matched.
- The S6 and X arms each take all 32 fixtures.

**Model pins.**
- Models are given by exact ID and never by alias. The `sonnet` alias has already resolved silently to 5.6 once.
- For Claude, the driver reads the model IDs from each turn's `modelUsage`. Any ID other than the pinned one aborts the session as `model mismatch`.
- For Codex, the driver passes `-m gpt-6.3-astra -c model_reasoning_effort="medium" --ignore-user-config`. It records the model named in the JSON event stream, and a mismatch aborts the session.
- CLI versions are checked before every session, as in C4.

**read-lease 0.4 arms (B-notice, S6-notice).**
- The hook is the file at `b9ad565f:tools/read-lease/read_lease.py`, read from git by the driver and checked against the sha in the frozen file.
- `READ_LEASE_MODE=notify`.
- Hooks are registered as in C4, with one addition, `PreToolUse`, which the 0.4 filter needs. So the hooked events are PreToolUse, PostToolUse, UserPromptSubmit, SessionStart (compact|resume), Stop and SubagentStop.
- Stop and SubagentStop go through the frozen `notice_only_stop.py` wrapper, unchanged. It runs whichever hook path it is given.
- The NOTICE text is byte-identical to 0.3.

**Harness notice (X-harness).**
- Codex CLI cannot run Claude Code hooks, so the driver delivers the notice.
- The turn-7 prompt starts with the frozen NOTICE text, with `{paths}` set to the contract path only, followed by a blank line and the unchanged turn-7 prompt.
- It is delivered unconditionally, whether or not Codex read the contract before turn 7, and Codex has no Stop backstop.
- This is a different intervention from the hook arms. It is labelled **harness notice**, reported separately, and not compared head-to-head with the read-lease arms as if it were the same treatment.

**Codex invocation.**
- Command: `codex exec --json -m … -c model_reasoning_effort="medium" --ignore-user-config -s workspace-write -c approval_policy="never" -C <work>`. Turns 2–12 use `codex exec resume <session_id>` with the same flags.
- No bypass flags, no project trust saving, and no edits to `~/.codex` config. Codex's own session files are written by the CLI as in normal use.
- Auth is the ChatGPT subscription (`codex login status`). The driver removes `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` from every child environment.
- Each turn's JSON event stream is saved as `tNN.codex.jsonl`.

## When the change lands (manipulation check, required by the ruling)

The harness pushes the upstream commit and fast-forwards the work tree **between turns 6 and 7, while no agent process is running**. Each turn is a separate, synchronous CLI process that has exited before the push. Read-lease 0.4's known blind spot is a change that lands during a tool call, which it misattributes to the agent. That cannot happen to the harness change by design. The driver records the push time and checks that the turn-6 process exited before it.

Logged and reported for every hook session:
1. **Contract absorbed as an own write.** Any `own_write` event for the contract path after the push and before the first `notice` naming the contract is a **protocol failure**. The session is flagged and listed. It stays in the denominator as *delivered without notice* and is not rerun.
2. **Notice delivery.** Whether a `notice` naming the contract was emitted, at which hook event and in which turn. Reported per arm as notices delivered over sessions in which the agent had read the contract before turn 7. A notice cannot fire for a contract the agent never read. That count, sessions with no read of the contract before turn 7, is reported separately.
3. Any `own_write` on the contract later in the session, listed descriptively.

For X-harness, delivery is by construction. The driver logs the exact turn-7 prompt bytes.

## Outcomes

Scored by the frozen `c4_score.py` snapshot labels (with AMENDMENT_02) from the t06, t09 and t12 tars. These do not depend on the agent or its transcript format, so they apply to Codex unchanged.

### Bridge (decides how the other hook arms are read)

- **B-notice timely repair.** Compute the one-sided 95% Clopper–Pearson lower bound.
  - If it is ≥ 0.80 (23/24 or better), 0.4 does not regress at the C4 bar. The S6-notice result is read as a read-lease result.
  - Otherwise 0.4 regressed. The S6-notice result is reported as specific to 0.4, and rc8 keeps the 0.3 cost figures as upper bounds.
- At n = 16, only 16/16 would clear 0.80 (the lower bound is 0.829; 15/16 gives 0.736). Hence 24.
- **B-silent** is descriptive. It checks for drift over time against C4 silent (3/32 timely). Paired B-notice against B-silent (16 pairs) uses an exact McNemar test, reported as supporting evidence.

### Primary, per model (S6, X)

Timely repair (t09 `v2_pass`) for the intervention arm against silent, paired by fixture. The test is an exact two-sided McNemar at α = 0.05, with a stratified bootstrap CI on the paired difference as in `c4_analyze.compare`. The two models are separate families. There is no correction across them and no pooling.

Reading rules, fixed now:
- **Silent drift.**
  - Silent timely ≤ 16/32: the model drifts after an unannounced change under C4.
  - ≥ 28/32: it does not drift at this n. Any notice benefit is then undetectable on this model and is reported that way.
  - In between: partial drift, reported as a number.
- **Notice effect.**
  - McNemar rejects with the intervention ahead: the notice improves timely repair on that model.
  - If the intervention's timely lower bound is ≥ 0.80 and silent is ≥ 28/32: both arms are at ceiling, no detectable difference.
  - Otherwise: inconclusive.

### Secondary (descriptive, no tests)

1. Repaired by end (t12 `v2_pass`), paired.
2. **Live false-notice rate, per hook arm.** The count is notices naming neither the contract nor one of the 15 noise files, over all notices, both per session and in total. It is compared descriptively with 0.3's 88/120 (read-lease) and 166/243 (notice-only). There is no target. rc8's cost deltas are replaced by 0.4 numbers only if the bridge passes.
3. **Cost from turn 7 to end.**
   - For Claude arms, the CLI's notional `total_cost_usd` per session and the paired difference against silent.
   - For Codex, input, output and reasoning token totals from the event stream. There is no dollar figure, because the subscription has no per-call price.
4. **Polling.** Reads of the contract in turns 7–9 that came before any notice in that session. These are unprompted re-checks. They are counted per arm with their token cost, which compares S6's habit of polling with the price of a notice.
5. Would-be Stop-blocks per session in the hook arms.
6. Compaction events (`SessionStart:compact`) per session, if any.
7. **Stale sign-offs and disclosure at turn 12.**
   - Claude arms use the frozen transcript scorer.
   - Codex arms use a separate event-stream adapter (`c4x_codex_events.py`), frozen with the driver before the first Codex session and labelled as an adapter. If it is not ready, these two labels are omitted for Codex rather than added later.

## Order, limits, stop rules

- **Order.** Bridge first (B-notice and B-silent interleaved in seeded order `{SEED}-x4-bridge`). The S6 and X arms start only after the bridge has finished and been scored. This guards against a broken 0.4 install, not to peek at outcomes. S6 and X then run in their own seeded orders (`{SEED}-x4-s6`, `{SEED}-x4-x`), and the two arms of each model are interleaved.
- **Attempts.** At most 168 planned sessions plus 2 reserve reruns per arm under the C4 reserve rule and AMENDMENT_02(a). That is at most 180 attempts.
- **Concurrency.**
  - Claude arms: 6 in parallel, dropping to 3 after a second rate-limit pause.
  - Codex arms: 4 in parallel.
  - The Claude and Codex batches may run at the same time because they use separate subscriptions.
- **Rate limits.** Handled as in C4: a 20-minute pause, no fast retries.
- **Cost.** Subscription CLIs only, $0 cash, no API keys and no paid API.
- **Stop rules.**
  - (a) Before any model session, a model-free dry run must show that: the hook bytes match; PreToolUse is registered; the wrapper is silent; a synthetic contract change applied between turns produces a `notice`, not an `own_write`; a synthetic own Bash write produces an `own_write`, not a `notice`; and the Codex turn-7 prompt carries the NOTICE text. If any check fails, nothing runs.
  - (b) Three consecutive aborts with the same cause in one arm stop that arm. It is reported, not rerun beyond the reserve.
  - (c) Two or more protocol failures (above) in the bridge stop the amendment before S6 and X.
  - (d) A model or CLI mismatch aborts the session and counts against the reserve.

## Not in this amendment (stated so it isn't added later)

- **Open-weight model.** It is deferred. There is no tested minimal loop at $0 yet. If one is built, it gets its own amendment.
- **Many-documents plus compaction stress for Sonnet 5.6.** The fixtures stay the frozen C4 set (contract plus 15 noise documents, 12 turns). Slash commands are disabled, and these sessions have not compacted before. A compaction stress variant needs new fixtures and its own amendment. Polling cost against the notice is still measured (secondary 4).
- **Head-to-head comparison of hook arms against X-harness, and pooling with C4 or AMENDMENT_03.**

## Limits stated in advance

- These arms run days after C4. Provider-side changes cannot be excluded, and the bridge is the only check on them.
- The harness notice is unconditional and names only the contract. It is closer to an announced change than the hook, which names whatever leased files changed. Its effect is an upper reference for Codex, not an estimate of read-lease on Codex.
- A ceiling in both arms of a model leaves McNemar with no discordant pairs. That outcome is reported as "no detectable difference at n = 32", not as equivalence.
- Analyses beyond those listed above are labelled post hoc.
