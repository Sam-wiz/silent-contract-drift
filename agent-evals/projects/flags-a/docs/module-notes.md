# Module notes

`flags/models.py` defines the domain dataclasses: `Flag` (name, rollout percentage `pct`, and a `killed` flag) and `Context` (a `user` string plus arbitrary `attrs`), each with a human-readable `__str__`. `flags/utils.py` holds small helpers: `clamp_pct`, which coerces a rollout percentage into the 0–100 range, and `flag_names`, which returns a registry's flag names in sorted order.
