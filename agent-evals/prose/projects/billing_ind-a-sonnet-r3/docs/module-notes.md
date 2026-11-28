# Module notes

Short notes on each module in `billing/`. The contract of record is `SPEC.md`; these notes describe the code, not the terms.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. Everything else is imported from its own module, for example `billing.utils`.

## `billing/models.py`

Holds the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer cents, never floats) and `due` (a `date`). It defines `__str__` for a readable line such as `Invoice INV-1 for acme: $1,234.56 due 2026-01-01`, and an explicit `__repr__` that lists every field. `__str__` imports `fmt` from `utils` inside the method, because `utils` imports `Invoice` at module level.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" section of `SPEC.md`. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 10 days or fewer past due. Otherwise it returns 1.5% of the balance rounded up to the whole cent, capped at 2500 cents ($25.00). It uses integer arithmetic only. Change the terms in `SPEC.md` first (the billing team owns it), then update this module to match exactly.

## `billing/utils.py`

Formatting, date and parsing helpers. `fmt` renders integer cents as dollars (`-5` becomes `-$0.05`). `days_between` returns whole days from one date to another and is the way to compute days past due. `parse_date` reads an ISO `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or integer string and rejecting floats, decimal strings and bools with `ValueError`; a missing key raises `KeyError`.
