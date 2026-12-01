# Module notes

**`retention/__init__.py`** — The package entry point. It re-exports `Record`, `is_expired`, `purge_list` and `retention_days` via `__all__`, so callers can import them directly from `retention`.

**`retention/models.py`** — Defines `Record`, a dataclass holding a record's `id`, `category` and `created` date. It has a readable `__str__` and an unambiguous `__repr__`.

**`retention/policy.py`** — Holds the retention periods from `docs/POLICY.md` in a single dict and exposes `retention_days(category)`. It returns the period in days and raises `ValueError` for any category not in the table, so unknown categories are never kept indefinitely. `is_expired(record, today)` returns True when the record's age is strictly more than its period. `purge_list(records, today)` returns the ids of expired records in input order.

**`retention/utils.py`** — Date helpers: `age_days` (whole days between two dates), `parse_date` (ISO YYYY-MM-DD to `date`), and `parse_record` (builds a `Record` from a dict). It imports `Record` lazily inside `parse_record` to avoid a circular import.
