# Module notes

## `retention/__init__.py`

Package entry point. It re-exports `Record` and `retention_days` so callers can import them directly from `retention`, and lists them in `__all__`.

## `retention/models.py`

Domain models. Holds the `Record` dataclass (`id`, `category`, `created`). It has a readable `__str__` and an unambiguous `__repr__`, both showing `created` as an ISO date.

## `retention/policy.py`

Retention logic that implements `docs/POLICY.md`. `retention_days(category)` returns the keep period in days for `logs`, `support_tickets` or `invoices`, and raises `ValueError` for any other category. `is_expired(record, today)` applies the expiry rule: a record is expired when its age in whole days is strictly greater than its category's period, so the last day of the period is still kept.

## `retention/utils.py`

Date helpers. `age_days` gives the age in whole days, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict with keys `id`, `category` and `created`.
