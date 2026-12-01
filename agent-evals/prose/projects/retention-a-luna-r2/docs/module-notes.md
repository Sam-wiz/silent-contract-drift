# Retention module notes

`retention/__init__.py` exposes the package's public API: the `Record` model and the `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which stores a record's ID, category, and creation date, and provides readable string representations.

`retention/policy.py` maps supported record categories to their retention periods in days, following the policy in `docs/POLICY.md`, and rejects unknown categories.

`retention/utils.py` provides date utilities for calculating record age, parsing ISO dates, and building `Record` objects from dictionary rows.
