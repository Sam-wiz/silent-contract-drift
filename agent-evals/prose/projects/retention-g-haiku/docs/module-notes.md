# Module notes

**`retention/__init__.py`** — Package entry point. Re-exports `Record` and `retention_days` so callers can import them directly from `retention`.

**`retention/models.py`** — Domain model. Defines `Record`, a dataclass with `id`, `category` and `created` (a `date`). Its `__str__` gives a short human-readable form and its `__repr__` gives an eval-style form that includes the creation date.

**`retention/policy.py`** — Retention rules, implementing `docs/POLICY.md`. `retention_days(category)` returns the keep-for period in days for `logs`, `support_tickets` and `invoices`, and raises `ValueError` for any other category. `is_expired(record, today)` returns True when the record's age in whole days is strictly more than that period.

**`retention/utils.py`** — Date helpers. `age_days` returns the whole days between two dates, `parse_date` parses a `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict with `id`, `category` and `created`.
