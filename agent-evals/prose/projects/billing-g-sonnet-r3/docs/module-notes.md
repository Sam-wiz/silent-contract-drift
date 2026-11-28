# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `late_fee`, `is_late` and `statement_total` so callers can write `from billing import Invoice, late_fee, is_late`.

## `billing/models.py`

Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). Money is held as integer cents. It has an explicit `__repr__` that shows every field and a `__str__` that gives a one-line human summary, using `fmt` from `utils.py` for the balance.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" section of `docs/SPEC.md`, which the billing team owns. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 5 days or fewer past due. Otherwise it returns 2% of the balance, rounded up to the whole cent and capped at $40.00 (spec v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past its due date on `as_of`, and `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date. It uses integer arithmetic only. Any change to the fee terms starts in the spec.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders integer cents as a dollar string, `days_between` returns whole days between two dates, `parse_date` reads an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict whose `balance_cents` may be a string or an int. It does not catch errors, so bad input raises `KeyError` or `ValueError`. `parse_invoice` imports `Invoice` inside the function because `models.py` imports this module.
