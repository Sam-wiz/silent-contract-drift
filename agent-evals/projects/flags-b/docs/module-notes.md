# Module notes

`flags/models.py` defines the two domain dataclasses: `Flag` (a name, a rollout percentage `pct` defaulting to 0, and a `killed` switch) and `Context` (a `user` string plus a free-form `attrs` dict); both implement `__str__` for readable logging. `flags/utils.py` holds two small helpers: `clamp_pct`, which coerces a percentage to an int bounded to 0–100, and `flag_names`, which returns the sorted names in a registry dict.
