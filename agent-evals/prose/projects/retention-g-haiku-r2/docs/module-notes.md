# Module notes

**`retention/models.py`** defines `Record`, a dataclass holding a record's `id`, `category` and `created` date. It has a readable `__str__` and an explicit `__repr__` that shows the fields.

**`retention/policy.py`** holds the retention periods from `docs/POLICY.md` in a lookup table and exposes `retention_days(category)`, which returns the period in days and raises `ValueError` for any category not in the policy. It also exposes `is_expired(record, today)`, which is True when the record's age in whole days is strictly greater than its category's period, so a record is kept on the last day of its period.

**`retention/utils.py`** provides date helpers: `age_days` for the whole-day age between two dates, `parse_date` for ISO `YYYY-MM-DD` strings, and `parse_record`, which builds a `Record` from a dict with `id`, `category` and `created` keys.

**`retention/__init__.py`** re-exports `Record` and `retention_days` as the package's public API.
