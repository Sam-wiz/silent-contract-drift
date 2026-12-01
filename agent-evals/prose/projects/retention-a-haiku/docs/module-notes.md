# Module notes

## `retention/__init__.py`

Package entry point. It re-exports `Record` from `models` and `retention_days` from `policy`, so callers can write `from retention import Record, retention_days`. It contains no logic of its own.

## `retention/models.py`

Defines `Record`, a dataclass holding a record's `id`, `category`, and `created` date. It has a custom `__str__`, which gives a short human-readable form, and a custom `__repr__`, which gives a form that reads back as the constructor call. It depends on nothing else in the package.

## `retention/policy.py`

Implements the retention rules from `docs/POLICY.md`. `retention_days(category)` returns the keep period in days for `logs` (30), `support_tickets` (365), and `invoices` (2555). Any other category raises `ValueError`, because the policy forbids a keep-forever default. `is_expired(record, today)` returns True when the record's age in days is strictly greater than its category's period, so the last day of the period is still kept.

## `retention/utils.py`

Small date helpers. `age_days` returns the whole-day age between two dates, `parse_date` parses a YYYY-MM-DD string, and `parse_record` builds a `Record` from a dict with `id`, `category`, and `created` keys. It imports `Record` from `models`, and every function has type annotations and a docstring.
