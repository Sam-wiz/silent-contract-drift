# C7_DEVIATION_01: c7x scoring crash in the frozen Codex labeller (same as C5_DEVIATION_01, C6_DEVIATION_03)

Logged 2026-12-29 about 05:10 IST. The first `c7_drive.py score c7x` call crashed on the first Codex
session before writing any score row, so no c7x score, bucket, label or verdict had been seen when this
was written. c7s was already scored (80 rows); its analysis had not been run.

What happened: `c4x_codex_events._rel(path, work)` calls `work.rstrip("/")`, but `c7_drive.score`
passes `work` as a `pathlib.Path`, so it raises `AttributeError: 'PosixPath' object has no attribute
'rstrip'`. This is the defect C4, C5 and C6 hit; the fix is the one used there.

Handling: `c7x_score_wrapper.py` (new, not frozen) imports the frozen modules unchanged and, in memory
only, wraps `_rel` so `work` is converted with `str()` before the original function runs. No frozen
file is edited (C7_FREEZE.json, c7_drive.py and every pinned dependency keep their hashes); scoring
logic, labels, thresholds, gate and verdict rules are unchanged. The wrapper refuses to score unless the
c7x driver log contains a `done: 80/80 complete` line. c7x is scored with
`python3 -I c7x_score_wrapper.py score c7x`; `analyze` runs through the same wrapper so both systems
are analysed in one process with identical code.
