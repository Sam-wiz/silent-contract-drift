# Retention module notes

`retention/__init__.py` exposes the package's public API: the `Record` model, the `retention_days` policy lookup, the `is_expired` decision, and the `purge_list` helper.

`retention/models.py` defines the `Record` dataclass, which stores a record's ID, category, and creation date, and provides readable string representations.

`retention/policy.py` maps supported record categories to their retention periods, rejects unknown categories, determines whether a record has exceeded its period, and lists expired record IDs in input order.

`retention/utils.py` provides helpers for calculating record age, parsing ISO dates, and building a `Record` from a row dictionary.
