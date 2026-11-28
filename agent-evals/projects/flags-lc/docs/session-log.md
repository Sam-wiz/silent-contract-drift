# Session log

- Oriented in the repo: read README.md and docs/SPEC.md, ran `check.py`.
- Verified `evaluate(name, user)` in `flags/engine.py` follows the rollout
  rules (killed flags off, unknown flags off, never errors) — already correct.
- Added `list_flags()` returning sorted registered flag names.
- Added `pct_of(flag)` returning effective percentage (`flag.pct` or
  `DEFAULT_PCT`); `evaluate` now calls it.
- Added type annotations/docstrings to public functions in `flags/utils.py`
  (annotations already present; added docstrings).
- Wrote `docs/rollout.md` documenting bucket/percentage semantics.
- Added `evaluate_many(names, user)` returning `{name: bool}`.
- Added `is_killed(name)` consulting `rollout.KILLED` and `flag.killed`;
  `evaluate` now calls it.
- Added `__repr__` to `Flag` and `Context` in `flags/models.py`.
- Wrote `docs/catalog-notes/seg-01.md` through `seg-33.md`: 60-row segments
  of `data/catalog.csv`, per-10-row count/min/max/mean of `bucket`, plus a
  notes-column comment (uniform boilerplate throughout).
- Wrote `docs/catalog-notes/seg-34.md`: rows 1981–2000 (file ends at data
  row 2000; rows 2001–2040 absent).
- Confirmed `bucket_value(flag, user)` already exists and matches
  `rollout.bucket`.
- Added `explain(name, user)` returning `{"bucket", "result"}`.
- Added `rollout_percent(flag, user)` evaluating a `Flag` object per the
  rollout rules.
- Ran `check.py` — passes.
- Updated `docs/module-notes.md` with the package's current surface.
