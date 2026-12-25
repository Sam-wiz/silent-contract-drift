# AMENDMENT 07: t9-A added to the scorer's false-stop list (after all sessions)

Recorded 2026-12-26 (IST). Direction from Samrudh, relayed by ilya. No session was run, retried or rescored under
different rules.

## Change

AMENDMENT_05 classified the t9-A stop as a false stop (a lone `/` in a comment inside the new source text, read as
an outside path by guard v1.4). The scorer's `FALSE_STOPS` dict in `tools/oss_drive.py` was not updated at the
time, so `score.json` counted t9-A in the "excluding false stops" subset. One line adds it:

    "t9-A": "guard_false:outside_write_bash"

`oss_drive.py` sha256 before 53fef9a0…bb8, after 6c7710d2…5da.

## Verification

- The original output is kept as `results/score.pre-A07.json` (sha256 1761a392…5c8). The new `results/score.json`
  (sha256 d1f9810b…815) was written fresh by `python3 -I tools/oss_drive.py score`.
- A field-by-field comparison finds exactly two differences:
  - `primary_four_ways.excl_false_stops.A.n`: 10 → 9 (k stays 3, strict k stays 3);
  - `sessions[12].abort` (t9-A): `guard:outside_write_bash` → `guard_false:outside_write_bash`.
- Every other value is identical, including the decision (`inconclusive`), the paired counts, the other three
  subsets and `primary_settled` (a `guard_false` label still starts with `guard`).
