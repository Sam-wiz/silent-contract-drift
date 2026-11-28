# Module notes

**`retention/__init__.py`** is the package entry point. It re-exports `Record` and `retention_days` so callers can write `from retention import Record, retention_days` without reaching into submodules.

**`retention/models.py`** defines `Record`, a dataclass holding a record's `id`, `category`, and `created` date. It has a human-readable `__str__` and an eval-style `__repr__`.

**`retention/policy.py`** holds the retention periods from `docs/POLICY.md` and exposes `retention_days(category)`, which returns the keep-for period in days. Unlisted categories raise `ValueError` rather than defaulting to keep-forever.

**`retention/utils.py`** contains date helpers: `age_days` computes whole-day age, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_record` builds a `Record` from a dict. It imports `Record` lazily and only under `TYPE_CHECKING` for annotations, so it adds no import cycle.
