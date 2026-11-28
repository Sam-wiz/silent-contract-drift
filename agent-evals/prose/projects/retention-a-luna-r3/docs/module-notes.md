# Retention module notes

`retention/__init__.py` exposes the package's public interface: the `Record` model and the `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which stores a record's ID, category, and creation date, with readable string and representation formats.

`retention/policy.py` maps each supported category to its retention period in days and raises `ValueError` for categories not covered by the policy.

`retention/utils.py` provides date helpers to calculate age in whole days and parse ISO dates or row dictionaries into `Record` objects.
