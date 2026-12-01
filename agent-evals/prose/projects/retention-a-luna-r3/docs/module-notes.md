# Retention module notes

`retention/__init__.py` exposes the package's main public API: the `Record` model and the `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which stores a record's ID, category, and creation date and provides readable string forms.

`retention/policy.py` maps supported record categories to their retention periods in days, following the policy in `docs/POLICY.md`; unknown categories raise an error.

`retention/utils.py` contains date and row helpers for calculating age in days, parsing ISO dates, and building `Record` instances from dictionaries.
