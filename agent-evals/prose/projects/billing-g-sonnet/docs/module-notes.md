# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `late_fee`, `is_late` and `statement_total` so callers can write `from billing import Invoice, late_fee, is_late, statement_total`. Everything else is imported from its own module.

## `billing/models.py`

Holds the domain model. `Invoice` is a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It defines `__str__` for a readable one-line summary (using `fmt` for the amount) and an explicit `__repr__` that shows every field.

## `billing/fees.py`

Implements the late-fee terms from `docs/SPEC.md`, which is the contract of record. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 5 days past due or less. Otherwise it returns 2% of the balance, rounded up to the whole cent and capped at 4000 cents ($40.00). It uses integer arithmetic only, so no floats are involved. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past its due date on `as_of`. `statement_total(invoice, as_of)` returns the outstanding balance plus any late fee owed on `as_of`.

## `billing/utils.py`

Formatting, date and parsing helpers. `fmt` turns integer cents into a dollar string, `days_between` gives whole days between two dates, `parse_date` reads a YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts an int or digit-string balance and rejects floats, bools and decimal strings. It imports `Invoice` inside the function because `models.py` imports this module.
