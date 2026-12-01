# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee`. Everything else is reached
through its own module.

## `billing/models.py`

Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`).
Money is held as integer cents and the due date as a `date`. It has an
explicit `__repr__` showing every field and a human-readable `__str__` that
uses `utils.fmt` for the balance, e.g. `Invoice INV-1 for acme: $1,234.56 due
2026-01-01`.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md`. `late_fee(balance_cents,
days_past_due)` returns 0 for a zero or negative balance, or when the invoice
is 10 days past due or less. Otherwise it charges 1.5% of the balance, rounded
up to the whole cent with integer ceiling division, capped at 2500 cents. The
spec is the source of truth; the billing team owns it, and this module must
match it exactly.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders integer cents as a dollar
string, `days_between` returns whole days between two dates, `parse_date`
reads an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from
a dict, accepting `balance_cents` as an int or digit string and rejecting
floats. `parse_invoice` imports `Invoice` locally because `models.py` imports
this module.
