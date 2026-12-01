# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. It contains no logic of its own.

## `billing/models.py`

Defines the `Invoice` dataclass, with fields `id`, `customer`, `balance_cents` (integer cents), and `due` (a `date`). It adds a human-readable `__str__` that uses `fmt` for the amount, and an explicit `__repr__` that lists every field. It imports `fmt` from `utils.py`.

## `billing/fees.py`

Implements the v1.3 late-fee terms from `docs/SPEC.md`. `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`; it looks only at timing. `late_fee(balance_cents, days_past_due)` charges 2% of the balance, rounded up to the whole cent, capped at $40.00, and returns zero within the grace period or for zero or negative balances. All arithmetic is integer cents.

## `billing/utils.py`

Formatting and date helpers. `fmt` turns integer cents into a dollar string. `days_between` returns the whole-day difference between two dates. `parse_date` parses an ISO `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string and rejecting floats. It imports `Invoice` inside the function to avoid a circular import with `models.py`.
