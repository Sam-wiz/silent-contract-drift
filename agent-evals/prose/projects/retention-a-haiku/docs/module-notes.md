# Module notes

`retention/__init__.py` is the package entry point. It re-exports `Record` from `models`, and `is_expired` and `retention_days` from `policy`, and nothing else.

`retention/models.py` defines `Record`, a dataclass holding a record's `id`, `category` and `created` date. It has a readable `__str__` (for example `r1 (logs, created 2026-01-01)`) and an unambiguous `__repr__`. It does no validation of its fields.

`retention/policy.py` implements the retention periods from `docs/POLICY.md`: `logs` 30 days, `support_tickets` 365 days and `invoices` 2555 days. `retention_days(category)` returns the period and raises `ValueError` for any unlisted category, as the policy requires. `is_expired(record, today)` returns True when the record's age in whole days is strictly greater than its period, so the last day of the period is still kept. It raises `ValueError` for an unlisted category.

`retention/utils.py` holds date helpers. `age_days` returns the whole days between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict with `id`, `category` and `created` keys. It raises `KeyError` for a missing key and `ValueError` for a malformed date.
