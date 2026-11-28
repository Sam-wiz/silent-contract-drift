# Module notes

**`retention/__init__.py`** is the package entry point. It re-exports `Record`, `is_expired` and `retention_days` so callers can write `from retention import Record, is_expired, retention_days`, and its `__all__` lists exactly those three names.

**`retention/models.py`** holds the domain model. `Record` is a dataclass with an `id`, a `category` and a `created` date. It defines a readable `__str__` and an unambiguous constructor-style `__repr__`, and it keeps the dataclass equality.

**`retention/policy.py`** implements the retention periods from `docs/POLICY.md`. `retention_days(category)` returns 14 for `logs`, 180 for `support_tickets` and 2555 for `invoices`, and raises `ValueError` for any other category, so unknown categories are never kept forever. `is_expired(record, today)` returns True only when the record's age is strictly greater than its category's period, so a record is still kept on the last day of its period. It propagates the `ValueError` for unknown categories.

**`retention/utils.py`** contains date helpers. `age_days` returns the whole-day difference between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict with `id`, `category` and `created` keys. The functions are annotated and documented, and `parse_record` does not validate the category.
