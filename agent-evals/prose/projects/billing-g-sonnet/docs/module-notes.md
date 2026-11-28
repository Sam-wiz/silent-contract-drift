# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. Anything else lives in its own module and is imported from there.

## `billing/models.py`

Holds the domain model. `Invoice` is a dataclass with `id`, `customer`, `balance_cents` (integer cents, never floats) and `due` (a `date`). It defines a readable `__str__`, which formats the balance with `fmt` from `billing/utils.py`, and an explicit `__repr__`.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" section of `docs/SPEC.md`, which is the contract of record and is owned by the billing team. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 5 or fewer days past due. Otherwise it returns 2% of the balance, rounded up to the whole cent using integer arithmetic, capped at 4000 cents ($40.00). `is_late(invoice, as_of)` is true when the invoice is more than 5 days past its due date on `as_of`; it depends only on dates. Both share the `GRACE_DAYS` constant (spec v1.3). If the spec changes, this module must change to match it.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` turns integer cents into a dollar string, `days_between` gives whole days from one date to another, `parse_date` reads an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict with `id`, `customer`, `balance_cents` and `due`. `parse_invoice` imports `Invoice` inside the function because `models.py` imports this module for `fmt`.
