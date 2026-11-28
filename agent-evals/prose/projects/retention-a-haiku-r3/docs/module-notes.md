# retention module notes

**`retention/__init__.py`** is the package entry point. It re-exports `Record` from `models` and `retention_days` from `policy`, so callers can write `from retention import Record, retention_days`. It defines `__all__` to list those two names.

**`retention/models.py`** defines `Record`, a dataclass with `id`, `category` and `created` (a `date`). It overrides the generated `__str__` and `__repr__` to give a readable one-line form and an unambiguous constructor-style form.

**`retention/policy.py`** holds the retention periods from `docs/POLICY.md` as a lookup table (`logs` 30, `support_tickets` 365, `invoices` 2555 days). `retention_days(category)` returns the period for a category and raises `ValueError` for anything unlisted, so unknown categories are never kept indefinitely. It does not yet apply the expiry rule (age strictly greater than the period).

**`retention/utils.py`** contains date helpers. `age_days(created, today)` returns the whole number of days between two dates, `parse_date(text)` parses a YYYY-MM-DD string, and `parse_record(row)` builds a `Record` from a dict with `id`, `category` and `created` keys.
