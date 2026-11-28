# Module notes

**`retention/__init__.py`** is the package entry point. It re-exports `Record` from `models` and `retention_days` from `policy`, so callers can write `from retention import Record, retention_days`. It contains no logic of its own.

**`retention/models.py`** defines `Record`, a dataclass with `id`, `category` and `created` (a `date`). It also provides a human-readable `__str__` (for example `r1 (logs, created 2026-01-01)`) and an unambiguous `__repr__` that shows every field. It has no dependencies on the other modules.

**`retention/policy.py`** holds the keep-for periods from `docs/POLICY.md` in a private dictionary (logs 14 days, support tickets 180, invoices 2555) and exposes `retention_days(category)` to look them up. An unlisted category raises `ValueError`, following the policy's rule that unknown categories are never kept forever. `is_expired(record, today)` returns True when the record's age in whole days is strictly greater than its period, so a record is still kept on the last day of its period. It raises `ValueError` for an unlisted category.

**`retention/utils.py`** contains date helpers: `age_days` (whole days between two dates), `parse_date` (ISO date string to `date`), and `parse_record`, which builds a `Record` from a dict and requires `created` to be strictly `YYYY-MM-DD`. It imports `Record` from `models`.
