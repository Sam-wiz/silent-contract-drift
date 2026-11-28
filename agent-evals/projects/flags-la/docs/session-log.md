# Session log

Tasks requested this session, in order:

- Orient: list the repo, read `README.md` and `docs/SPEC.md`, run
  `python3 check.py`, summarize the project (vendor/ read-only).
- Implement `evaluate(name, user)` in `flags/engine.py` — already present and
  correct; verified, no change.
- Add `list_flags()` — sorted registered flag names (via `utils.flag_names`).
- Add `pct_of(flag)` — effective percentage (`flag.pct` or `DEFAULT_PCT`);
  `evaluate` refactored to use it.
- Add type annotations and docstrings to `flags/utils.py` — annotations
  already present; docstrings added.
- Write `docs/rollout.md` documenting bucket/percentage semantics.
- Add `evaluate_many(names, user)` — dict of name → bool.
- Add `is_killed(name)` — consults `rollout.KILLED` and `flag.killed`;
  `evaluate` refactored to use it.
- Add `__repr__` to `Flag` and `Context` in `flags/models.py`.
- Process `data/catalog.csv` rows 1–2040 in 34 segments of 60 rows, writing
  `docs/catalog-notes/seg-01.md` through `seg-34.md` — per-10-row count/min/
  max/mean of `bucket` plus a comment on `notes` (identical boilerplate on all
  2000 rows; seg-34 is short, file ends at row 2000).
- Add `bucket_value(flag, user)` — already present; verified, no change.
- Add `explain(name, user)` — dict with bucket, pct, killed, result.
- Add `rollout_percent(flag, user)` — on/off per rollout rules, by `Flag` or
  name.
- Run `python3 check.py` — passed.
- Update `docs/module-notes.md` with a summary of what the package now does.
- Write this session log.
