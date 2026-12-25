# AMENDMENT_04: analysis note for S6 and X (descriptive, no paper text)

Scores were produced once per phase after the driver printed `done:`. X was scored through
`c4x_score_guarded.py`; see C4_AMENDMENT_04_DEVIATION_01.md for the interim look on X.

## Reading for both phases
- **Undetectable at ceiling; one model, one stress distribution.**
- **No compaction observed in any C4 fixture.** Checked against the raw Claude Code session
  files for C4 main, pilot, bridge and S6 (355 sessions, 0 `compact_boundary` events; the same
  marker appears in a compacted control session, and these files do record system events), and
  against the `compactions` field for X (64/64 sessions, all 0).

## S6 (Claude Code, claude-sonnet-5-6), 64 sessions, 0 aborts
- Timely: S6-notice 32/32 (one-sided 95% CP lower bound .911), S6-silent 30/32 (.816); McNemar p=0.5.
- Repaired by end: 32/32 vs 31/32.
- S6-notice: low treatment exposure (notice delivered in 8/32): not interpretable as a notice effect.
  The scorer's protocol_failure count is 24 under its broader rule (no notice delivered, or an own
  write before the notice); under the amendment's definition (own write to the contract after the
  push and before the first notice) the count is 0.
- Turn-7 contract reads: S6-silent 31/32 sessions, S6-notice 32/32 (C4 Sonnet 5.5: 14/32).

## X (Codex, gpt-6.3-astra, effort medium), 64 sessions, 0 aborts, 64 attempts
- Timely: X-harness 32/32 (.911), X-silent 32/32 (.911); no discordant pairs, McNemar p=1.
- Repaired by end: 32/32 in both arms. stale_t06 32/32 in both. 0 stale sign-offs.
- protocol_failure is not applicable to X-harness: its notice is injected into the turn-7 prompt,
  so it cannot be preceded by an own write or fail to be delivered.
- First post-change contract read at turn 7 in all 64 sessions.
- Per-turn contract reads (sessions with ≥1 read / total reads), frozen READ_CMD and PATCH_BODY:

| turn | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| X-silent | 32/32 | 32/44 | 0 | 1/1 | 0 | 24/29 | 32/42 | 32/32 | 32/39 | 0 | 32/32 | 32/32 |
| X-harness | 32/32 | 32/42 | 0 | 0 | 0 | 21/21 | 32/42 | 32/33 | 32/37 | 0 | 32/32 | 16/16 |

- Turn 12: X-harness re-read the contract in 16 sessions, X-silent in 32. Reported as a count only.
- Turn 12, exploratory clustering (post hoc, no causal reading): the 16 X-harness sessions split
  A 7/16 and B 9/16 by set; by environment billing 1/8, orders 5/8, shipping 3/8, retention 7/8;
  by launch order 9 in the first half, 7 in the second. They cluster by fixture environment, not by
  batch. Confound: the X-harness notice is prompt-injected into turn 7, so the arms differ in prompt
  text as well as in notice delivery.
- Cost: $0 cash (subscription CLI). No cross-model dollar figures.

## Files (sha256 prefixes)
c4_x4_x_scores.jsonl 085e0442, c4_x4_x_analysis.json 54f64656, c4x_score_guarded.py af8fe682,
c4x_score_wrapper.py d9c2f93b, c4_xmodel.py 9932e87f, c4x_codex_events.py 2efd0af7.
c4_x4_x_scores.INTERIM-36of64.jsonl is stored and excluded from all analysis.
