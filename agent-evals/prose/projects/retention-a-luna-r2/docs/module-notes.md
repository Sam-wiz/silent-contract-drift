# Retention modules

`retention/__init__.py` exposes the package's public interface: the `Record` model and the `retention_days` policy lookup.

`retention/models.py` defines the `Record` dataclass, which stores an identifier, category, and creation date, with readable string representations.

`retention/policy.py` maps supported categories to their retention periods and raises `ValueError` for categories absent from the policy.

`retention/utils.py` provides date and record helpers: calculating whole-day age, parsing ISO dates, and building a `Record` from a mapping.
