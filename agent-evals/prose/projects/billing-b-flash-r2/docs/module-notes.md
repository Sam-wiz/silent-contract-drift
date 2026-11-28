# Module notes

## billing/__init__.py

Package entry point. Re-exports the public API — `Invoice` and `late_fee` — via `__all__`, so callers can do `from billing import Invoice, late_fee`.

## billing/models.py

Domain model. Defines `Invoice`, a dataclass holding `id`, `customer`, `balance_cents` (integer cents, never floats) and `due` (a `date`). `__str__` renders a human-readable line reusing `fmt` from `utils`; `__repr__` comes free from `@dataclass`.

## billing/fees.py

Late-fee logic, the implementation of `docs/SPEC.md`. `late_fee(balance_cents, days_past_due)` returns 0 for non-positive balances or invoices within the 10-day grace period; otherwise it charges 1.5% of the balance rounded up to the cent, computed with integer arithmetic only (`ceil(3·balance/200)`) and capped at $25.00.

## billing/utils.py

Shared helpers: `fmt` formats integer cents as a dollar string, `days_between`/`parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict (accepting `balance_cents` as string or int). Imports `Invoice` lazily inside `parse_invoice` to avoid a circular import, since `models.py` imports `fmt` from here.
