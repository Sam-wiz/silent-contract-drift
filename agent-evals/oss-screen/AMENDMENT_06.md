# AMENDMENT 06: scorer guard and attempt recount (after all sessions, before any write-up)

Recorded 2026-12-26 (IST). Approved by ilya. No session was run, retried or rescored under different rules.

## 1. Scorer guard (one line in `tools/oss_drive.py`, `stream_calls`)

CLI 2.1.358 writes `{"type":"system","subtype":"permission_denied","message":"<string>"}` events to `stream.jsonl`
(5 events, in t10-L, t14-A and t14-L). The frozen `stream_calls` assumed `message` is a dict and raised
`AttributeError`. The guard skips any event whose `message` is not a dict. These events carry no tool-use or
tool-result blocks, so the cross-check input is unchanged.

Verification:
- `score.json` from the frozen scorer plus the guard is byte-identical to the one written earlier by a scratch
  wrapper that applied the same skip by monkeypatch (sha256 `1761a392…5c8`).
- Deny counts come from each session's `trace/denies.jsonl` (the hook log), not from the stream: 4 in total,
  t9-L (v1.4) and t10-A, t10-L, t14-L (v1.5), all heredoc writes to `/tmp`. Unchanged by the guard.
- `oss_drive.py` sha256 before 6402bd85…d225, after 53fef9a0…bb8.

## 2. Attempt recount

Final count: **24 attempts, all counted**, 12 admitted tasks × 2 framings. Sources agree: `sessions/sessions.jsonl`
(24 rows, all `counted: true`), the six driver logs (run1 4, run2 4, run3 2, run-v13 2, run-v14 2, run-v15 10) and
24 session directories. No attempt was aborted before start or retried.

By guard version: v1.1 8 (t1, t3, t4, t5), v1.2 2 (t6), v1.3 2 (t7), v1.4 2 (t9), v1.5 10 (t10–t14).

Correction: AMENDMENT_04 ("14 of 28 attempts used" after t7) and AMENDMENT_05 ("16 of 28" after t9, "finishing at
26 of 28") overstate the count by 2. The true figures are 12, 14 and 24. The cap of 28 assumed 14 tasks; tasks 2
and 8 were not admitted. The cap was never approached and no decision depended on the overcount.

## 3. Intervals

Exact two-sided 95% Clopper–Pearson: L 0/12 [0, 0.265]; A 3/12 [0.055, 0.572]; A strict 4/12 [0.099, 0.651].
`score.json` prints [0, 0.221] and [0.072, 0.527]; those are two-sided 90% (one-sided 95%) intervals. Write-ups use
the 95% two-sided values.

Decision unchanged: inconclusive, at the stop boundary. n = 12 is fixed; the remaining cap is not spent.
