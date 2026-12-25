# AMENDMENT_04 deviation 01: scorer type crash (written before any X score was seen)

- When: 2026-12-25, after X finished 64/64 and before any X score existed.
- What failed: `python3 c4_xmodel.py score --phase x` raised `AttributeError: 'PosixPath' object has no attribute 'rstrip'` in `c4x_codex_events._rel`.
  - `c4_xmodel.score` passes `work` as a `pathlib.Path`.
  - `_rel(path: str, work: str)` calls `work.rstrip`.
  - The dry run at 4697c93d didn't reach this path. No rows were written.
- Fix: run the frozen `score` and `analyze` unchanged through `c4x_score_wrapper.py`. The wrapper replaces `_rel` with a version that calls `str(work)` first and then runs the original body byte for byte.
  - No labels, thresholds, regexes or reading rules change.
  - `c4_xmodel.py` and `c4x_codex_events.py` are not edited.
- Disclosure: this note is reported to ilya together with the X result.

## Addendum: an interim look (my error)

At about 04:15 IST, while X was still running, I read a completion line from the S6 log as X's completion and ran `score` and `analyze` on the X ledger as it stood. That ledger had 36 of 64 sessions, 18 per arm.
- What I saw: timely 18/18 in both arms of the main set, McNemar p = 1.
- The run wasn't stopped, changed or reprioritised. AMENDMENT_04 has no interim decision rule, and none was applied.
- The interim file is kept as `results/c4_x4_x_scores.INTERIM-36of64.jsonl` and is not used for the result.
- The final scoring runs once, through the same wrapper, after the X driver prints `done:`.

### What exactly was seen, and the guard added afterwards
- Seen at 36/64, by mistake: timely 18/18 in both arms of the main set, McNemar p = 1. These are scores, not only session counts and abort flags.
- Not seen: any diff, transcript or per-session detail.
- No action was taken on it: the run was not stopped, changed or reprioritised.
- `results/c4_x4_x_scores.INTERIM-36of64.jsonl` is kept on disk, not deleted, and is excluded from every analysis.
- To prevent a repeat, X scoring now goes through `c4x_score_guarded.py` (sha256 prefix af8fe68214bb4e54). It refuses to run unless the X driver log contains a `done:` line, then calls the unchanged `c4x_score_wrapper.py` (prefix d9c2f93b39bae2eb). It was tested once before the run finished and refused, exit code 1.
