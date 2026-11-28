# Module notes

`flags/models.py` defines the two domain dataclasses: `Flag` (a name, a rollout
percentage `pct` defaulting to 0, and a `killed` switch defaulting to False) and
`Context` (a `user` string plus a free-form `attrs` dict); both implement
`__str__` for readable logging. `flags/utils.py` holds the small helpers that
operate on those models and the registry: `clamp_pct`, which coerces a value to
an int and bounds it to 0–100, and `flag_names`, which returns a registry's flag
names in sorted order.
