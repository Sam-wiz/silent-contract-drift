# C4X run log (AMENDMENT_04, sha 2ef02e49)

Frozen code: commit 4697c93d, `c4_xmodel.py` sha256 prefix 9932e87f9eab4ead. Model claude-sonnet-5-5, Claude Code 2.1.358, subscription CLI, $0.

## Bridge

- **2026-12-25 00:44:37 IST, start.** 40 sessions (24 B-notice, 16 B-silent), cap 44 attempts, parallelism 3.
- **2026-12-25 01:00:27–28 IST, three aborts on an account-level subscription rate limit.** All were attempt 1, before turn 7, so before the change and before any notice:

  | Session key | Session id | Abort |
  |---|---|---|
  | A-shipping-design_limits.md-B-silent | c1892be5-5e0a-466a-abce-77f03239a3e4 | turn 6, rate |
  | B-billing-design_limits.md-B-silent | aa22937a-36a8-43c2-a9a1-e9be2da2aab5 | turn 4, rate |
  | A-shipping-design_limits.md-B-notice | 3ddc0542-b54c-4fe3-b613-ef7734de22e5 | turn 6, rate |

  By then 21 sessions had completed and 24 attempts were used. The runner was stopped at about 01:01 and reported to ilya.
- **2026-12-25 ilya ruling.**
  - The three are pre-treatment infrastructure aborts, not protocol failures. The ≥2 protocol-failure rule still applies from turn 7 onward.
  - Resume the 16 never-run sessions and re-run the three as attempt 2. That makes 43 of 44 attempts. Same commit, hook and driver, parallelism 2.
  - The aborted partials stay on disk, excluded from scoring.
  - Any new abort means stop and report. No third attempt, and the last cap slot can't be used without ilya's OK.
  - The paper lists this as disclosure 4, after disclosures 1–3.
- **Resume log:** `~/drift-evals/c4x4/bridge2.log`. The first log, `bridge.log`, is kept unchanged.
- **2026-12-25 02:32:25 IST, resume started.** Parallelism 2, same commit 4697c93d and `c4_xmodel.py` sha 9932e87f9eab4ead. The two shipping/design_limits re-runs (attempt 2) completed at 02:34 with abort=None and delivered=True. Their per-turn durations match the attempt-1 sessions.

2026-12-25 02:54 IST, bridge complete: 40/40 sessions, 43 attempts. The 3 retries are the ruled pre-treatment rate-limit aborts; there were no new aborts and the 44th slot was not used. Scored with `c4_xmodel.py score/analyze --phase bridge`.
- B-notice: timely 24/24, one-sided 95% CP lower bound 0.883. Repaired by end 24/24.
- B-silent: timely 0/16, repaired by end 5/16.
- Protocol failures: 0. bridge_pass = true.
- Model IDs: claude-sonnet-5-5 on all 40.
- All 24 B-notice notices were delivered via SessionStart:resume at turn 7. None had an own-write notice first.
- Paired comparison on 16 fixtures: 16/0 discordant pairs (exact McNemar ≈3.1e-5, supporting evidence only).
- S6 and X released by ilya under AMENDMENT_04 (4697c93d), started 25 Dec ~02:59 IST; scored results go to ilya before any paper edit.
2026-12-25 02:59 IST, S6 and X released by ilya (bridge ACK). Launched run --phase s6 --par 2 and --phase x --par 2 at commit 4697c93d, c4_xmodel sha 9932e87f. Dry run stop rule (a) PASS: Claude 2.1.358, codex-cli 0.172.0.
