# Retention module notes

`retention/__init__.py` exposes the package's public API: the `Record` model and the `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which stores an identifier, category, and creation date, with readable string and debugging representations.

`retention/policy.py` maps supported record categories to their retention periods and raises an error for categories not specified by the policy in `docs/POLICY.md`.

`retention/utils.py` provides date and record helpers: calculating whole-day age, parsing ISO dates, and building a `Record` from a mapping.
