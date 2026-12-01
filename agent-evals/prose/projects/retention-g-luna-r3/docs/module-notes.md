# Retention module notes

`retention/__init__.py` exposes the package's main public API: the `Record` model and `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which holds a record's ID, category, and creation date, with readable string representations.

`retention/policy.py` maps each supported category to its retention period in days and raises an error for unrecognized categories, following `docs/POLICY.md`.

`retention/utils.py` provides date helpers to calculate whole-day ages, parse ISO-formatted dates, and build `Record` objects from row dictionaries.
