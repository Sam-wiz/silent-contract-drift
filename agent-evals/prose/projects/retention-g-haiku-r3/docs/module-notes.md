# Module notes

**`retention/__init__.py`** — Package entry point. Re-exports `Record` and `retention_days` so callers can import them directly from `retention`.

**`retention/models.py`** — Domain models. Defines the `Record` dataclass (`id`, `category`, `created`), with a readable `__str__` and an explicit `__repr__`.

**`retention/policy.py`** — Retention logic implementing `docs/POLICY.md`. `retention_days(category)` returns the keep-for period in days for each category and raises `ValueError` for any category not listed, as the policy requires.

**`retention/utils.py`** — Date helpers. `age_days` computes whole-day age, `parse_date` parses YYYY-MM-DD strings, and `parse_record` builds a `Record` from a dict row.
