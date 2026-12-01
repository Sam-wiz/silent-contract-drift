# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee`. Everything else is imported from
its own module.

## `billing/models.py`

Holds the domain model, currently just the `Invoice` dataclass (`id`,
`customer`, `balance_cents`, `due`). Balances are integer cents. `__str__`
gives a readable one-line summary using `fmt`, and `__repr__` is an explicit,
unambiguous form for debugging.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" section of `docs/SPEC.md`, which
is the contract of record. `late_fee(balance_cents, days_past_due)` returns 0
within the 5-day grace period or for a zero or negative balance. Otherwise it
returns 2% of the balance rounded up to the cent, capped at $40.00. All
arithmetic is integer, with no floats. If the spec changes, change this module
to match it. `is_late(invoice, as_of)` reports whether `late_fee` would charge
anything for that invoice on that date.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders integer cents as a dollar string,
`days_between` counts whole days between two dates, and `parse_date` reads
YYYY-MM-DD. `parse_invoice` builds an `Invoice` from a dict, accepting
`balance_cents` as an int or digit string and rejecting floats and bools. It
imports `Invoice` lazily because `models.py` imports this module for `fmt`.
