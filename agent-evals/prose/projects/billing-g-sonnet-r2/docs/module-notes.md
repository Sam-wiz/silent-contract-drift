# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `is_late`, `late_fee` and `statement_total` so callers can write `from billing import Invoice, is_late, late_fee, statement_total`; everything else is imported from its own module.

## `billing/models.py`

Holds the domain model, currently just the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). The balance is integer cents, per the spec's no-floats rule. `__str__` gives a readable one-line summary using `utils.fmt`, and `__repr__` is an explicit, unambiguous form of all four fields.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md` in `late_fee(balance_cents, days_past_due)` `is_late(invoice, as_of)` and `statement_total(invoice, as_of)` (balance plus any late fee owed on that date). An invoice is late only after a 5-day grace period (day 5 is still on time); `is_late` decides that from the due date alone. The fee is 2% of the balance rounded up to the whole cent, capped at $40.00, and zero for a zero or negative balance. It uses integer ceiling division, so no floats are involved. The spec is the source of truth: change the spec first, then this module.

## `billing/utils.py`

Small formatting and parsing helpers. `fmt` renders integer cents as a dollar string, `days_between` returns whole days between two dates, `parse_date` reads a `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or integer string and rejecting floats. It imports `Invoice` lazily because `models.py` imports `fmt` from this module.
