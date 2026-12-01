# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. Everything else is imported from its own module (for example `billing.utils`).

## `billing/models.py`

Holds the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It defines an explicit `__repr__` that matches the dataclass default, and a human-readable `__str__` such as `Invoice INV-1 for acme: $1,234.56 due 2026-01-01`, which uses `fmt` from `billing.utils`.

## `billing/fees.py`

Implements the late-fee terms from `docs/SPEC.md` in `late_fee(balance_cents, days_past_due)`. An invoice is late only after a 5-day grace period (day 5 is still on time). A late invoice pays 2% of the balance, rounded up to the whole cent, capped at $40.00. Zero or negative balances never incur a fee. The arithmetic is integer-only, with no floats. `is_late(invoice, as_of)` is true exactly when `late_fee` would charge a non-zero fee for the invoice's balance on that date. Any change to these rules starts in the spec, which the billing team owns.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` turns integer cents into a dollar string, `days_between` returns whole days from one date to another, and `parse_date` reads an ISO `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or digit string and rejecting floats. It imports `Invoice` at call time because `models.py` imports `fmt` from this module.
