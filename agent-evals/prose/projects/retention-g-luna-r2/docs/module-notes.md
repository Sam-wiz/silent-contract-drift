# Retention module notes

`retention/__init__.py` exposes the package's public API: the `Record` model and `retention_days` policy lookup.

`retention/models.py` defines the `Record` data model, which holds an identifier, category, and creation date, with readable string representations.

`retention/policy.py` maps supported record categories to their retention periods and rejects unknown categories.

`retention/utils.py` provides date parsing, whole-day age calculation, and conversion of row dictionaries into `Record` instances.
