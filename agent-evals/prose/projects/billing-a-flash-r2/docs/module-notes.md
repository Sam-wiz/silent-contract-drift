# Module notes

## billing/__init__.py

Package entry point. Re-exports the public API — `Invoice` from `models` and
`late_fee` from `fees` — so callers can do `from billing import Invoice,
late_fee` without reaching into submodules. `utils` helpers are imported from
their module directly.

## billing/models.py

Domain model. `Invoice` is a dataclass holding an invoice id, customer name,
outstanding balance in integer cents, and due date. Custom `__repr__` and
`__str__` give a debug-friendly and a compact human-readable form.

## billing/fees.py

Late-fee logic implementing `docs/SPEC.md`. `late_fee(balance_cents,
days_past_due)` returns 0 within the 10-day grace period or for
non-positive balances, otherwise 1.5% of the balance rounded up to the cent
and capped at $25.00. All math is integer cents — no floats.

## billing/utils.py

Formatting and date helpers. `fmt` renders integer cents as a dollar string,
`days_between` and `parse_date` wrap date arithmetic and ISO parsing, and
`parse_invoice` builds an `Invoice` from a dict row (string or int balance,
YYYY-MM-DD due date).
