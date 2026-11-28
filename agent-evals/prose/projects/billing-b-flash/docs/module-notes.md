# Module notes

## billing/__init__.py

Package entry point. Re-exports the public API — `Invoice` and `late_fee` — via `__all__`, so callers can do `from billing import Invoice, late_fee`.

## billing/models.py

Domain models. Defines `Invoice`, a dataclass holding `id`, `customer`, `balance_cents` (integer cents, never floats), and `due` (a `date`). `__str__` renders a human-readable line using `fmt` from `utils`; `__repr__` dumps all fields explicitly.

## billing/fees.py

Late-fee logic, implementing the contract in `docs/SPEC.md`. `is_late` reports whether an invoice is more than 5 days past due on a given date. `late_fee(balance_cents, days_past_due)` returns 0 for non-positive balances or invoices within the 5-day grace period; otherwise it returns 2% of the balance rounded up to the whole cent, capped at $40.00 (4000 cents). `statement_total` adds any owed late fee to the balance. All arithmetic is integer-based.

## billing/utils.py

Formatting and date helpers. `fmt` renders integer cents as a dollar string, `days_between` computes whole-day deltas, `parse_date` parses ISO dates, and `parse_invoice` builds an `Invoice` from a dict row. Note the circular-import workaround: `models` imports `fmt` from this module, so `parse_invoice` imports `Invoice` lazily inside the function.
