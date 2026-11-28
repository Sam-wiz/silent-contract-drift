# Module notes

**`retention/__init__.py`** is the package entry point. It re-exports `Record` from `models` and `retention_days` from `policy`, so callers can write `from retention import Record, retention_days`.

**`retention/models.py`** defines `Record`, a dataclass holding a record's `id`, `category` and `created` date. It has a readable `__str__` and a `__repr__` that matches the dataclass form.

**`retention/policy.py`** implements the retention periods from `docs/POLICY.md`. `retention_days(category)` returns the keep-for period in days (14, 180 or 2555) and raises `ValueError` for any category the policy does not list. `is_expired(record, today)` returns True when the record's age in whole days is strictly greater than its period, so it must be deleted on `today`. `purge_list(records, today)` returns the ids of the expired records in input order.

**`retention/utils.py`** holds date helpers. `age_days` gives the whole-day gap between two dates, `parse_date` reads an ISO `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict with `id`, `category` and `created` keys.
