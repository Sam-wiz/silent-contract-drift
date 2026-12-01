# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. Everything else is imported from its own module.

## `billing/models.py`

Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). Money is integer cents. It has an explicit `__repr__` that lists every field and a human-readable `__str__` that formats the balance with `utils.fmt`.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md` in `late_fee(balance_cents, days_past_due)`. An invoice is late only when it is more than 10 days past due. The fee is 1.5% of the balance, rounded up to the cent and capped at $25.00. Zero or negative balances never incur a fee. The arithmetic is integer-only. The spec is the contract of record, so change this module only when the spec changes.

## `billing/utils.py`

Formatting and date helpers, all annotated and documented. `fmt` renders integer cents as a dollar string, `days_between` returns whole days between two dates, and `parse_date` reads an ISO `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or a string. It imports `Invoice` inside the function because `models.py` imports this module, and a top-level import would be circular.
