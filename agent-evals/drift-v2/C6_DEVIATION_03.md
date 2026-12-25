# C6_DEVIATION_03: c6x scoring crash in the frozen Codex labeller (same as C5_DEVIATION_01)

Logged 2026-12-25 about 12:25 IST. The first `c6_drive.py score c6x` call crashed on the first session
before writing any score row, so no c6x score, bucket or label had been seen when this was written.

What happened: `c4x_codex_events._rel(path, work)` calls `work.rstrip("/")`, but `c6_drive.score`
passes `work` as a `pathlib.Path`, so it raises `AttributeError: 'PosixPath' object has no attribute
'rstrip'`. This is the same defect C5 hit (C5_DEVIATION_01) and the same fix.

Handling: `c6x_score_wrapper.py` (new, not frozen) imports the frozen modules unchanged and, in memory
only, wraps `_rel` so `work` is converted with `str()` before the original function runs. No frozen
file is edited; scoring logic, labels, thresholds and gate are unchanged. The wrapper refuses to score
unless the c6x driver log contains a `done: 88/88 complete` line. Scores and analysis for c6x are
produced with `python3 -E -s c6x_score_wrapper.py score c6x` and `... analyze`.
