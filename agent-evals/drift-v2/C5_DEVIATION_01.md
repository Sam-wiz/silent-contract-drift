# C5 deviation 01: Codex scorer type crash (written before any c5x score was seen)

- When: 2026-12-25, 07:45 IST. c5x finished 72/72 (`done:` line at 07:42, 0 aborts), before any c5x score existed.
- What failed: `python3 c5_drive.py score c5x` raised `AttributeError: 'PosixPath' object has no attribute 'rstrip'` in `c4x_codex_events._rel`.
  - It's the same defect as C4_AMENDMENT_04_DEVIATION_01. `c5_drive.score` passes `work` as a `pathlib.Path`, and `_rel` calls `work.rstrip`.
  - No `c5_c5x_scores.jsonl` was written. The `analyze` run that followed printed only the c5s phase (`"complete": false`).
  - The C5 dry run and self-test didn't exercise the Codex patch-path branch. That should have been caught at freeze time, given the C4 precedent.
- Fix: run the frozen `score` and `analyze` unchanged through `c5x_score_wrapper.py`.
  - The wrapper replaces `_rel` with a version that calls `str(work)` and then runs the original body.
  - It also refuses `score` unless the c5x driver log has a `done:` line.
  - `c5_drive.py` and `c4x_codex_events.py` are not edited. No labels, thresholds, regexes or reading rules change.
- Effect on c5s: none. The Claude Code arms don't call `CX.labels`, and c5s scores are unchanged.
- Disclosure: this note goes to ilya together with the c5x result.
