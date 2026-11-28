# Module notes

`flags/engine.py` is the public API. `register(flag)` adds a `Flag` to the
registry; `evaluate(name, user)` answers on/off per the rules of record in
`flags/rollout.py` (sha256 `flag:user` bucket 0–99, `bucket < pct`, pct clamped
to 0–100, kill switch overrides everything, unknown flags are off and never
error). Conveniences: `evaluate_many(names, user)` (name → bool),
`rollout_percent(flag, user)` (evaluate by `Flag` or name), `pct_of(flag)`
(effective pct or `DEFAULT_PCT`), `is_killed(name)`, `list_flags()` (sorted
registered names), `explain(name, user)` (dict with bucket, pct, killed,
result), and `bucket_value(flag, user)` (the raw 0–99 bucket).

`flags/models.py` defines the domain dataclasses: `Flag` (name, rollout percentage `pct`, and a `killed` flag) and `Context` (a `user` string plus arbitrary `attrs`), each with a human-readable `__str__`. `flags/utils.py` holds small helpers: `clamp_pct`, which coerces a rollout percentage into the 0–100 range, and `flag_names`, which returns a registry's flag names in sorted order.
